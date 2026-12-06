#!/usr/bin/env python3
"""Independent recheck of headline numbers of sections 64-66. Standard library; never imports from scripts/.
Run: python3 -I recheck/recheck_64_66.py. Deterministic seeds.
Definitions (written here from the section texts, not copied from the code):
  junction = MI(last char of word, first char of next word, same line) - mean over 20 in-line shuffles of word order;
  nears    = adjacent word pairs (both >= 3 signs, differ by one substitution/insertion/deletion) per 1000 words.
"""
from pathlib import Path
from collections import Counter
import glob, json, math, random, re, unicodedata as U

ROOT = Path(__file__).resolve().parents[1]
SEED = 6466
N = 34857

def mi(pairs):
    c = Counter(pairs); n = len(pairs)
    a = Counter(x for x, _ in pairs); b = Counter(y for _, y in pairs)
    return sum(v / n * math.log2(v * n / (a[x] * b[y])) for (x, y), v in c.items())

def junction(lines, signs=lambda w: w, n_shuf=20, seed=SEED):
    lines = [[signs(w) for w in l] for l in lines]
    pr = lambda ls: [(a[-1], b[0]) for l in ls for a, b in zip(l, l[1:])]
    obs = mi(pr(lines)); rng = random.Random(seed); null = []
    for _ in range(n_shuf):
        sh = []
        for l in lines:
            l = list(l); rng.shuffle(l); sh.append(l)
        null.append(mi(pr(sh)))
    return obs - sum(null) / len(null)

def ed1(a, b):
    if a == b or abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b): a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))

def nears(ws):
    return 1000 * sum(1 for a, b in zip(ws, ws[1:]) if len(a) >= 3 and len(b) >= 3 and ed1(a, b)) / len(ws)

def manuscript_lines():
    # paragraph lines (locus type P); an uncertain space (',') or '.' separates words; words with ? or * dropped
    out = []
    for p in json.loads((ROOT / 'data/pages.json').read_text()):
        for l in p['lines']:
            if not l['loc'].startswith('P'): continue
            ws = [w for w in re.split(r'[.,]+', l['raw']) if w and '?' not in w and '*' not in w]
            if ws: out.append(ws)
    return out

def txt_lines(name):
    return [l.split() for l in (ROOT / 'data/philosophical' / name).read_text().splitlines() if l.split()]

def row(label, mine, theirs, fmt='{:.3f}', scale=1.0):
    m, t = mine * scale, theirs * scale
    d = abs(m - t)
    rel = d / abs(t) if t else 0
    v = 'совпало' if (d < 0.0051 * (1 if scale == 1 else scale) and rel < 0.03) or rel < 0.01 else ('близко' if rel < 0.10 else 'расходится')
    print(f'  {label:<44} моё {fmt.format(m):>9}   findings {fmt.format(t):>9}   {v}')

# ---- 1. manuscript and philosophical outputs ----
print('1. Стык (избыток MI последнего и первого знака, бит; минус 20 перемешиваний слов внутри строки)')
ms = manuscript_lines()
print(f'  рукопись: строк {len(ms)}, слов {sum(map(len, ms))}, знаки = символы EVA как записаны')
row('рукопись (символы EVA)', junction(ms), 0.181)
# glyph-level variant (ch, sh, ckh... one sign) to show how much the sign definition matters
g = lambda w: tuple(re.findall(r'ckh|cth|cph|cfh|ch|sh|.', w))
row('рукопись (глифы ch/sh/ckh... один знак), справочно', junction(ms, g), 0.181)

texts = {n: txt_lines(n + '.txt') for n in ('english', 'philosophical', 'random')}
find = {'english': (0.088, None), 'philosophical': (0.082, (4.9, 36.8, 3.32, 16.7)), 'random': (0.080, (7.3, 35.4, 3.28, 2.8))}
for n, ls in texts.items():
    row(f'{n}.txt', junction(ls), find[n][0])

# ---- 2. vocabulary measures ----
print('\n2. Словарь и соседи ±1 знак (слова всех строк подряд)')
for n, ls in texts.items():
    ws = [w for l in ls for w in l]
    c = Counter(ws)
    print(f'  {n}.txt: слов {len(ws)}, разных {len(c)}')
    mine = (100 * len(c) / len(ws), 100 * sum(1 for v in c.values() if v == 1) / len(c), sum(map(len, ws)) / len(ws), nears(ws))
    if find[n][1] is None:
        print('    findings для английского: разных 9,2 %, гапаксы 44,1 %, длина 4,36, ±1 знак 1,3')
        ref = (9.2, 44.1, 4.36, 1.3)
    else:
        ref = find[n][1]
    for lab, m, t, f in zip(('разных, %', 'гапаксы среди типов, %', 'средняя длина слова', '±1 знак на 1000 слов'), mine, ref, ('{:.1f}', '{:.1f}', '{:.2f}', '{:.1f}')):
        row('  ' + lab, m, t, f)
ws = [w for l in ms for w in l]
row('  рукопись: ±1 знак на 1000 слов', nears(ws), 25.5, '{:.1f}')

# ---- 3. Ramayana with and without sandhi ----
print('\n3. «Рамаяна»: стык с сандхи и без (первые 34 857 слов, полустишия, границы слов — как в издании)')

def ramayana():
    S, Un = [], []
    k = 0
    for f in sorted(glob.glob(str(ROOT / 'data/sandhi/dcs/*.conllu'))):
        surf, rows = None, []
        def flush():
            nonlocal k
            if surf is None or k >= N: return
            toks, unsd, inside = [], [], set()
            for r in rows:
                if '-' in r[0]:
                    a, b = map(int, r[0].split('-')); inside |= set(range(a, b + 1)); toks.append(r[1]); unsd.append([])
                elif int(r[0]) in inside: unsd[-1].append(r[2])
                else: toks.append(r[1]); unsd.append([r[2]])
            nf = lambda t: U.normalize('NFC', t)
            if [nf(t) for t in toks] != [nf(t) for t in surf]: return
            clean = lambda w: ''.join(c for c in nf(w.lower()) if c.isalpha() or c == "'" or c == '’')
            ws = [clean(t) for t in toks]; us = [clean(''.join(u)) for u in unsd]
            if not all(ws) or not all(us): return
            m = min(len(ws), N - k)
            S.append(ws[:m]); Un.append(us[:m]); k += m
        for line in open(f, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.startswith('# text = '):
                flush(); surf, rows = line[9:].split(), []
            elif line and line[0].isdigit():
                c = line.split('\t'); m = re.search(r'Unsandhied=([^|]+)', c[9])
                rows.append((c[0], c[1], m.group(1) if m else c[1]))
        flush()
        if k >= N: break
    return S, Un

S, Un = ramayana()
print(f'  полустиший {len(S)}, слов {sum(map(len, S))} (findings: пропущено 76 из ~14 тыс. полустиший, слов 34 857)')
asp = lambda w: tuple(re.findall(r'kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|ai|au|.', w))
for lab, sg in (('символы по одному', lambda w: w), ('придыхательные и ai/au — один знак (как в repo)', asp)):
    a, b = junction(S, sg), junction(Un, sg)
    print(f'  [{lab}]')
    row('  с сандхи', a, 0.786)
    row('  без сандхи', b, 0.088)
    print(f'    отношение с/без: моё {a / b:.1f}, findings {0.786 / 0.088:.1f}; качественно (сандхи >> без): {"да" if a > 3 * b else "НЕТ"}')
