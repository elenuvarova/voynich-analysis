"""Section 90: Parisel's four signatures (arXiv 2604.19762) on our comparison texts.

Parisel (2026) calibrates four signatures per Currier language on RF1b-e and reports that no generator he tried (a slot
generator, a Cardan grille after Rugg) reaches all four. He did not run Naibbe, Timm's self-citation generator or a
scribal rule on verse. His measures are reimplemented here in the standard library. His repository has no licence, so
its code is not run: data/parisel/repo (scripts/fetch_parisel.sh, commit 5d50101b) is read only for his folio map,
his copy of RF1b-e and his published numbers, which our code must reproduce (gate G1).

  Sig1 E->S   classes per glyph from the tested chunk (start if s > 2e, end if e > 2s); share of in-line word pairs
              whose last glyph is end-class and the next first glyph start-class; mean over 10 chunks;
              pass if in [max(ref - 15, 50), min(ref + 15, 98)] (per cent).
  Sig2        on the whole block: glyphs with (s+1)/(e+1) > 100 and glyphs with (e+1)/(s+1) > 100; pass if both exist.
  Sig3        (published) plug-in MI(last glyph; first glyph of the next word), mean over 10 chunks;
              pass if >= max(0.10, ref / 2). Printed, not used for the verdict.
  Sig3*       (changed before the run, findings.md section 90) the same MI on the whole block minus its mean over
              20 shuffles of the words inside their lines; pass if >= half the manuscript's value for that language.
  Sig4        rank-frequency of word-initial glyphs: Zipfian if R2 > 0.85 and CV > 0.8, Plateau if CV < 0.5, else
              Intermediate; modal label over chunks; pass unless Plateau (a tie that includes Plateau fails, flagged).
Glyphs: his greedy tokenizer over 58 EVA strings for EVA texts; single letters for texts in other alphabets (his rule
for English). Manuscript: his parse of RF1b-e (all loci, commas removed, words of one sign or with non-letters
dropped), his folio map, folios in string order. Other texts: every whitespace token, lines of >= 2 words (his
verifier's reading of generated text).
Every text is cut into blocks of whole lines with as many words as the manuscript language (A 9,892, B 19,640),
10 chunks per block, so that chunk sizes match the reference.
Rule (before the run): a text reaches 4/4* against a language if more than half of its blocks, all seeds pooled,
pass Sig1, Sig2, Sig3* and Sig4. A conclusion about the mechanism needs the vocabulary too (section 56 tolerances:
h2 0.15 bits, hapax share 5 points, mean length 0.3 signs).

usage:
  sh scripts/fetch_parisel.sh
  python3 -I scripts/parisel_sig.py --list       # the comparison texts and their sizes, nothing measured
  python3 -I scripts/parisel_sig.py --selftest   # G1: his Table 1 and his English control reproduced
  python3 -I scripts/parisel_sig.py --gates      # G1-G6 on the manuscript, its shuffles and random strings
  python3 -I scripts/parisel_sig.py --real       # gates, then every comparison text
  python3 -I scripts/parisel_sig.py --robust     # ZL3b / RF1b-e, comma setting, three tokenisers (descriptive)
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import math
import os
import random
import re
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, 'data/parisel/repo')
RF = os.path.join(ROOT, 'data/RF1b-e.txt')
SEED = 9001
N_CHUNKS = 10
N_SHUF = 20
NON_PLATEAU = ('Zipfian', 'Intermediate')
TOL = dict(h2=0.15, hapax=0.05, mlen=0.30)

# his tokenizer: the slot generator's prefix and suffix pools (signatures_v27.py PREFIX_CORE, SUFFIX_CORE,
# BRIDGE_CANDIDATES[:2]); entries with a digit never match EVA and are kept only so the list is his
_PRE = ['o', 'a', 'q', 'd', 's', 't', 'k', 'p', 'f', 'c', 'ch', 'sh', 'ck', 'cth', 'cph', 'ok', 'ot', 'ol', 'or',
        'k2', 't2', 'p2', 'f2', 'd2', 's2', 'ch2', 'sh2', 'ckh', 'cth2', 'cfh']
_SUF = ['o', 'a', 'dy', 'dl', 'dm', 'ds', 'dar', 'dal', 'iin', 'in', 'ir', 'iir', 'iiir', 'al', 'am', 'an', 'ar',
        'ain', 'aiin', 'ey', 'ed', 'es', 'edy', 'eey', 'eedy', 'ly', 'ry', 'ny', 'my', 'ldy']
GRAPHEMES = sorted(set(_PRE) | set(_SUF), key=lambda x: (-len(x), x))

# his English control (signatures_v27.make_english_control; Melville, public domain)
MOBY = ("Call me Ishmael Some years ago never mind how long precisely having little or no money in my purse and "
        "nothing particular to interest me on shore I thought I would sail about a little and see the watery part of "
        "the world It is a way I have of driving off the spleen and regulating the circulation Whenever I find myself "
        "growing grim about the mouth whenever it is a damp drizzly November in my soul whenever I find myself "
        "involuntarily pausing before coffin warehouses and bringing up the rear of every funeral I meet and "
        "especially whenever my hypos get such an upper hand of me that it requires a strong moral principle to "
        "prevent me from deliberately stepping into the street and methodically knocking peoples hats off then I "
        "account it high time to get to sea as soon as I can This is my substitute for pistol and ball With a "
        "philosophical flourish Cato throws himself upon his sword I quietly take to the ship")


# ---------- his reading of the manuscript ----------

def need_repo():
    if not os.path.isdir(REPO):
        sys.exit('data/parisel/repo is missing: run  sh scripts/fetch_parisel.sh')


def folio_map():
    """His folio -> Currier language map, read as data from verifier.py."""
    need_repo()
    t = open(os.path.join(REPO, 'verifier.py'), encoding='utf-8').read()
    body = t[t.index('def build_folio_language_map'):t.index('FOLIO_LANG_MAP = ')]
    m = dict(re.findall(r'"(f\d+[rv])":\s*"([AB])"', body))
    assert len(m) == 185, len(m)
    return m


def parse_rf(path):
    """His parse_manuscript: {folio: [line words]}; <-> is a word break, commas removed (uncertain spaces joined),
    words of one sign or containing anything but letters dropped."""
    out, cur = {}, None
    for raw in open(path, encoding='utf-8'):
        raw = raw.rstrip('\n')
        m = re.match(r'^<(f\d+[rv]\d?)[\.\w]*>', raw)
        if m:
            cur = re.sub(r'(\d+[rv])\d*$', r'\1', m.group(1))
            continue
        if raw.startswith('#') or not raw.strip():
            continue
        m = re.match(r'^<([^>]+)>\s+(.*)', raw)
        if m:
            content = re.sub(r'<->', '.', m.group(2))
            f = re.match(r'(f\d+[rv])', m.group(1))
            if f:
                cur = f.group(1)
            toks = re.split(r'[.\s]+', content)
        else:
            if not cur:
                continue
            toks = re.split(r'[.\s]+', raw)
        clean = []
        for t in toks:
            t = re.sub(r'[{}$!?*%=,]', '', t.strip())
            if t and len(t) > 1 and t.isalpha():
                clean.append(t)
        if clean:
            out.setdefault(cur, []).append(clean)
    return out


def lang_lines(fs, fmap, lang, folios=None):
    """Lines of one language, folios in string order (his get_sentences_for_language)."""
    return [s for f in sorted(x for x, l in fmap.items() if l == lang and (folios is None or x in folios))
            for s in fs.get(f, []) if len(s) >= 2]


# ---------- tokenisers ----------

def greedy(graphemes):
    cache = {}

    def tok(w):
        r = cache.get(w)
        if r is None:
            r, i = [], 0
            while i < len(w):
                for g in graphemes:
                    if w.startswith(g, i):
                        r.append(g); i += len(g); break
                else:
                    r.append(w[i]); i += 1
            cache[w] = r
        return r
    return tok


TOK_HIS = greedy(GRAPHEMES)


def tok_chars(w):
    return list(w.lower())


def tok_glyphs(w):
    import pagecov as pc
    return pc.glyphs(w)


def pretok(lines, tok):
    return [[t for t in (tok(w) for w in l) if t] for l in lines]


# ---------- his metrics, on tokenised lines ----------

def edge_counts(ts):
    sc, ec = Counter(), Counter()
    for l in ts:
        for t in l:
            sc[t[0]] += 1; ec[t[-1]] += 1
    return sc, ec


def es_pct(ts):
    sc, ec = edge_counts(ts)
    cls = {}
    for g in set(sc) | set(ec):
        s, e = sc[g], ec[g]
        cls[g] = 'start' if s > 2 * e else 'end' if e > 2 * s else 'ambig'
    es = tot = 0
    for l in ts:
        for a, b in zip(l, l[1:]):
            es += cls.get(a[-1]) == 'end' and cls.get(b[0]) == 'start'
            tot += 1
    return 100. * es / tot if tot else 0.


def bilateral(ts, thr=100.):
    sc, ec = edge_counts(ts)
    se = sorted(g for g in set(sc) | set(ec) if (sc[g] + 1) / (ec[g] + 1) > thr)
    ee = sorted(g for g in set(sc) | set(ec) if (ec[g] + 1) / (sc[g] + 1) > thr)
    return se, ee


def boundary_mi(ts):
    trans = Counter((a[-1], b[0]) for l in ts for a, b in zip(l, l[1:]))
    if not trans:
        return 0.
    tot = sum(trans.values())
    cc, tc = Counter(), Counter()
    for (c, t), n in trans.items():
        cc[c] += n; tc[t] += n
    ht = -sum(v / tot * math.log2(v / tot + 1e-15) for v in tc.values())
    htc = sum(-(n / tot) * math.log2(n / cc[c] + 1e-15) for (c, t), n in trans.items())
    return max(ht - htc, 0.)


def zipf_shape(ts):
    sc = Counter(t[0] for l in ts for t in l)
    if len(sc) < 3:
        return 0., 0., 'insufficient'
    f = sorted(sc.values(), reverse=True)
    x = [math.log(i + 1) for i in range(len(f))]
    y = [math.log(v + 1e-10) for v in f]
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx
    a0 = my - b * mx
    ss_res = sum((c - (a0 + b * a)) ** 2 for a, c in zip(x, y))
    ss_tot = sum((c - my) ** 2 for c in y)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.
    mean = statistics.fmean(f)
    cv = statistics.pstdev(f) / mean if mean > 0 else 0.
    shape = 'Zipfian' if r2 > .85 and cv > .8 else 'Plateau' if cv < .5 else 'Intermediate'
    return r2, cv, shape


def chunks(lines, n):
    """His chunking: n chunks of equal numbers of lines, the last takes the rest; chunks of < 5 lines skipped."""
    n = min(n, len(lines))
    if n < 1:
        return []
    k = len(lines) // n
    out = [lines[i * k:(len(lines) if i == n - 1 else (i + 1) * k)] for i in range(n)]
    return [c for c in out if len(c) >= 5]


def modal_shape(shapes):
    c = Counter(shapes)
    top = max(c.values())
    tied = sorted(s for s, v in c.items() if v == top)
    if len(tied) > 1:
        if 'Plateau' in tied or 'insufficient' in tied:
            return 'tie+Plateau'
        return 'Zipfian' if 'Zipfian' in tied else tied[0]
    return tied[0]


def net_mi(ts, seed, n=N_SHUF):
    obs = boundary_mi(ts)
    rng = random.Random(seed)
    null = []
    for _ in range(n):
        sh = []
        for l in ts:
            l = list(l); rng.shuffle(l); sh.append(l)
        null.append(boundary_mi(sh))
    return obs - statistics.fmean(null), obs


def measure(lines, tok, n_chunks=N_CHUNKS, seed=SEED):
    """All four signatures of one block of lines (lists of words)."""
    ts = pretok(lines, tok)
    per = []
    for c in chunks(ts, n_chunks):
        r2, cv, sh = zipf_shape(c)
        per.append(dict(es=es_pct(c), mi=boundary_mi(c), r2=r2, cv=cv, shape=sh))
    se, ee = bilateral(ts)
    net, raw = net_mi(ts, seed)
    return dict(es=statistics.fmean(p['es'] for p in per), mi=statistics.fmean(p['mi'] for p in per),
                r2=statistics.fmean(p['r2'] for p in per), cv=statistics.fmean(p['cv'] for p in per),
                shape=modal_shape([p['shape'] for p in per]), se=se, ee=ee, net=net, raw=raw,
                words=sum(len(l) for l in lines), lines=len(lines), chunks=len(per))


def judge(r, ref):
    lo, hi = max(ref['es'] - 15, 50), min(ref['es'] + 15, 98)
    f = dict(s1=lo <= r['es'] <= hi,
             s2=bool(r['se']) and bool(r['ee']),
             s3=r['mi'] >= max(.10, ref['mi'] * .5),
             s3hi=r['mi'] <= ref['mi'] * 2,
             s3s=r['net'] >= ref['net'] * .5,
             s4=r['shape'] in NON_PLATEAU)
    f['all'] = f['s1'] and f['s2'] and f['s3s'] and f['s4']
    f['pub'] = f['s1'] and f['s2'] and f['s3'] and f['s4']
    return f


def blocks(lines, target):
    """Consecutive blocks of whole lines (>= 2 words) with at least `target` words; the rest is dropped."""
    out, cur, n = [], [], 0
    for l in lines:
        if len(l) < 2:
            continue
        cur.append(l); n += len(l)
        if n >= target:
            out.append(cur); cur, n = [], 0
    return out


def fmt(r, f=None):
    s = (f'E→S {r["es"]:5.1f}  Se/Ee {len(r["se"])}/{len(r["ee"])}  MI(опубл.) {r["mi"]:.4f}  '
         f'MI* {r["net"]:+.4f}  форма {r["shape"]:<12} (R² {r["r2"]:.3f}, CV {r["cv"]:.2f})')
    if f:
        s += '  ' + ' '.join(('+' if f[k] else '−') + n for k, n in (('s1', '1'), ('s2', '2'), ('s3', '3'),
                                                                      ('s3s', '3*'), ('s4', '4')))
    return s


# ---------- reference ----------

def references(fs=None, fmap=None, tok=TOK_HIS, n_chunks=N_CHUNKS):
    fs = fs if fs is not None else parse_rf(RF)
    fmap = fmap or folio_map()
    out = {}
    for lang in 'AB':
        ls = lang_lines(fs, fmap, lang)
        out[lang] = measure(ls, tok, n_chunks, SEED + (1 if lang == 'A' else 2))
        out[lang]['lines_list'] = ls
    return out


def published():
    """His published numbers: Table 1 (README of the repository) and the controls in signatures_A/B.txt."""
    need_repo()
    t = open(os.path.join(REPO, 'README.md'), encoding='utf-8').read()
    pub = {}
    for m in re.finditer(r'VMS Currier ([AB]) reference:\s+E->S:\s+([\d.]+)%\s+MI:\s+([\d.]+)\s+'
                         r'Bilateral: YES \(Se=(\d+), Ee=(\d+)\)\s+Shape:\s+(\w+) \(R²=([\d.]+), CV=([\d.]+)\)\s+'
                         r'Words:\s+(\d+)', t):
        pub[m.group(1)] = dict(es=float(m.group(2)), mi=float(m.group(3)), se=int(m.group(4)), ee=int(m.group(5)),
                               shape=m.group(6), r2=float(m.group(7)), cv=float(m.group(8)), words=int(m.group(9)))
    for lang in 'AB':
        s = open(os.path.join(REPO, f'signatures_{lang}.txt'), encoding='utf-8').read()
        m = re.search(r'VMS \(dialect ref\)\s+([\d.]+)\s+ref', s)
        pub[lang]['es_full'] = float(m.group(1))
        m = re.search(r'VMS \(dialect ref\).*?YES\s+([\d.]+)\s*([\d]*)\s+ref', s, re.S)
        pub[lang]['mi_full'] = float(m.group(1) + m.group(2))
        m = re.search(r'CTRL: English \(Moby Dick\)\s+([\d.]+) .*?\s([\d.]+)\s*\[', s)
        pub[lang]['en'] = (float(m.group(1)), float(m.group(2)))
    return pub


def english_control():
    """His make_english_control: 169 words cut into lines of 6-15 (Random(999)), lines of >= 3 words."""
    ws, rng, i, out = MOBY.split(), random.Random(999), 0, []
    while i < len(ws):
        n = rng.randint(6, 15); s = ws[i:i + n]
        if len(s) >= 3:
            out.append(s)
        i += n
    return out


def g1(refs):
    """Replication of his Table 1 and English control. -> bool"""
    pub = published()
    ok = True
    print('== G1. Повтор его таблицы 1 (наш код против опубликованного)')
    for lang in 'AB':
        r, p = refs[lang], pub[lang]
        conds = [('E→S (полная точность)', abs(r['es'] - p['es_full']) < 1e-9, f'{r["es"]:.10f} / {p["es_full"]}'),
                 ('MI (полная точность)', abs(r['mi'] - p['mi_full']) < 1e-9, f'{r["mi"]:.12f} / {p["mi_full"]}'),
                 ('Se, Ee', (len(r['se']), len(r['ee'])) == (p['se'], p['ee']),
                  f'{len(r["se"])}, {len(r["ee"])} / {p["se"]}, {p["ee"]}'),
                 ('форма', r['shape'] == p['shape'], f'{r["shape"]} / {p["shape"]}'),
                 ('R²', round(r['r2'], 3) == p['r2'], f'{r["r2"]:.4f} / {p["r2"]}'),
                 ('CV', round(r['cv'], 2) == p['cv'], f'{r["cv"]:.3f} / {p["cv"]}'),
                 ('слов', r['words'] == p['words'], f'{r["words"]} / {p["words"]}')]
        for name, c, v in conds:
            print(f'   {lang}: {name:<22} {"совпало" if c else "НЕ СОВПАЛО"}  ({v})')
            ok &= c
        print(f'   {lang}: знаки на краях: начало {" ".join(r["se"])}; конец {" ".join(r["ee"])}')
    en = measure(english_control(), tok_chars, n_chunks=1)
    for lang in 'AB':
        c = round(en['es'], 1) == pub[lang]['en'][0] and round(en['mi'], 4) == pub[lang]['en'][1]
        print(f'   английский образец ({lang}): E→S {en["es"]:.1f}, MI {en["mi"]:.4f} / опубл. '
              f'{pub[lang]["en"][0]}, {pub[lang]["en"][1]}  {"совпало" if c else "НЕ СОВПАЛО"}')
        ok &= c
    print(f'   английский образец: {en["words"]} слов, {en["lines"]} строк, форма {en["shape"]}')
    his = parse_rf(os.path.join(REPO, 'RF1b-e.txt'))
    ours = parse_rf(RF)
    diff = sum(1 for f in set(his) | set(ours) if his.get(f) != ours.get(f))
    hr = references(his)
    same = all(abs(hr[l]['es'] - refs[l]['es']) < 1e-12 and abs(hr[l]['mi'] - refs[l]['mi']) < 1e-12 for l in 'AB')
    print(f'   его копия RF1b-e против нашей: страниц с разницей {diff}; числа A и B {"те же" if same else "другие"}')
    print('G1', 'пройдены' if ok else 'НЕ ПРОЙДЕНЫ')
    return ok


# ---------- gates on the manuscript ----------

def shuffle_in_lines(lines, rng, frac=1.):
    idx = list(range(len(lines)))
    pick = set(rng.sample(idx, round(frac * len(idx)))) if frac < 1 else set(idx)
    out = []
    for i, l in enumerate(lines):
        l = list(l)
        if i in pick:
            rng.shuffle(l)
        out.append(l)
    return out


def shuffle_across(lines, rng):
    ws = [w for l in lines for w in l]
    rng.shuffle(ws)
    out, k = [], 0
    for l in lines:
        out.append(ws[k:k + len(l)]); k += len(l)
    return out


def random_strings(lines, rng):
    """Uniform letters a-z, words of 2-6 letters (his CTRL: random strings, 1-3 + 1-3 letters), same line lengths."""
    al = 'abcdefghijklmnopqrstuvwxyz'
    return [[''.join(rng.choice(al) for _ in range(rng.randint(1, 3) + rng.randint(1, 3))) for _ in l] for l in lines]


def gates(refs):
    ok = g1(refs)
    print('\n== Опорные значения рукописи (RF1b-e, его разбор и его знаки; 10 кусков, MI* на всём блоке)')
    for lang in 'AB':
        r = refs[lang]
        print(f'   {lang}: {r["words"]} слов, {r["lines"]} строк; {fmt(r)}; сырая MI блока {r["raw"]:.4f}')
        print(f'      пороги: Sig1 [{max(r["es"] - 15, 50):.1f}, {min(r["es"] + 15, 98):.1f}]; Sig3 опубл. ≥ '
              f'{max(.1, r["mi"] / 2):.4f}; Sig3* ≥ {r["net"] / 2:.4f}')

    print('\n== G2 (описание). Рукопись против своего и чужого языка')
    for a in 'AB':
        for b in 'AB':
            f = judge(refs[a], refs[b])
            print(f'   {a} против порогов {b}: {fmt(refs[a], f)}  → 4/4* {"да" if f["all"] else "нет"}, '
                  f'4/4 опубл. {"да" if f["pub"] else "нет"}')

    print('\n== G3. Отрицательные проверки: порядок слов разрушен — Sig3 должен не пройти, Sig1, Sig2, Sig4 — остаться')
    g3 = {'s3': True, 's3s': True}
    keep = True
    for lang in 'AB':
        ref, ls = refs[lang], refs[lang]['lines_list']
        cases = []
        for k in range(3):
            cases.append((f'перемешано внутри строк, зерно {k + 1}',
                          shuffle_in_lines(ls, random.Random(SEED + 100 + k)), TOK_HIS, True))
        for k in range(3):
            cases.append((f'перемешано по всему языку, зерно {k + 1}',
                          shuffle_across(ls, random.Random(SEED + 110 + k)), TOK_HIS, True))
        cases.append(('случайные строки a–z', random_strings(ls, random.Random(SEED + 120)), tok_chars, False))
        for name, L, tok, kp in cases:
            r = measure(L, tok, seed=SEED + 130)
            f = judge(r, ref)
            print(f'   {lang}, {name:<34} {fmt(r, f)}')
            g3['s3'] &= not f['s3']
            g3['s3s'] &= not f['s3s']
            if kp:
                keep &= f['s1'] and f['s2'] and f['s4']
        g3['s3s'] &= judge(ref, ref)['s3s']
    print(f'   Sig3 в опубликованном виде: {"проходит проверку" if g3["s3"] else "НЕ проходит проверку (признак не видит порядка слов)"}')
    print(f'   Sig3*: {"проходит проверку" if g3["s3s"] else "НЕ проходит проверку"}')
    print(f'   Sig1, Sig2, Sig4 у перемешанной рукописи {"сохранились все" if keep else "сохранились не все"} (описание)')
    ok &= g3['s3s']

    print('\n== G4. Разрешение Sig3*: часть строк перемешана (75 % целы — должен пройти, 25 % целы — не пройти)')
    g4 = {}
    for lang in 'AB':
        ref, ls = refs[lang], refs[lang]['lines_list']
        good = True
        for frac, want in ((.25, True), (.75, False)):
            for k in range(3):
                L = shuffle_in_lines(ls, random.Random(SEED + 150 + 10 * k + int(frac * 4)), frac)
                r = measure(L, TOK_HIS, seed=SEED + 140)
                f = judge(r, ref)
                good &= f['s3s'] == want
                print(f'   {lang}: целых строк {100 * (1 - frac):.0f} %, зерно {k + 1}: MI* {r["net"]:+.4f} '
                      f'(доля от рукописи {r["net"] / ref["net"]:.2f}) → {"проходит" if f["s3s"] else "не проходит"}'
                      f'{"" if f["s3s"] == want else "  ← не так, как нужно"}')
        g4[lang] = good
        print(f'   {lang}: G4 {"пройдены" if good else "НЕ пройдены: ответы Sig3* по этому языку от 0,25 до 0,75 значения рукописи — «не решено»"}')

    print('\n== G5. Пороги с чётных листов, проверка на нечётных, и наоборот (по 5 кусков, размер куска тот же)')
    fs, fmap = parse_rf(RF), folio_map()
    num = lambda f: int(re.match(r'f(\d+)', f).group(1))  # noqa: E731
    halves = {'чётные': {f for f in fmap if num(f) % 2 == 0}, 'нечётные': {f for f in fmap if num(f) % 2 == 1}}
    g5 = True
    for lang in 'AB':
        h = {k: measure(lang_lines(fs, fmap, lang, v), TOK_HIS, 5, SEED + 160) for k, v in halves.items()}
        for a, b in (('нечётные', 'чётные'), ('чётные', 'нечётные')):
            f = judge(h[a], h[b])
            g5 &= f['all']
            print(f'   {lang}: {a} против порогов с листов «{b}»: {fmt(h[a], f)}  → 4/4* {"да" if f["all"] else "НЕТ"}'
                  f' (опубл. {"да" if f["pub"] else "нет"})')
    print('G5', 'пройдены' if g5 else 'НЕ ПРОЙДЕНЫ')
    ok &= g5

    print('\n== G6 (описание). Рукопись одним куском, как он оценивал генераторы')
    for lang in 'AB':
        r = measure(refs[lang]['lines_list'], TOK_HIS, 1, SEED + 170)
        f = judge(r, refs[lang])
        print(f'   {lang}: {fmt(r, f)}  → Sig3 опубл. {"проходит" if f["s3"] else "не проходит"}')
    print('\nВОРОТА', 'пройдены' if ok else 'НЕ ПРОЙДЕНЫ (G1, G3 для Sig3*, G5)')
    return ok, g4


# ---------- comparison texts ----------

def read_lines(path):
    return [l.split() for l in open(os.path.join(ROOT, path), encoding='utf-8') if not l.startswith('#') and l.strip()]


def files(pattern, seeds=(19, 55, 7)):
    out = []
    for s in seeds:
        p = pattern.format(s=s)
        if not os.path.exists(os.path.join(ROOT, p)):
            return None
        out.append(read_lines(p))
    return out


def texts():
    """-> list of (name, group, [lines per seed], tokenizer). Missing files are named with the command that makes them."""
    import naibbe as NB
    import pagecov as pc
    out, missing = [], []

    def add(name, group, runs, tok, how):
        if runs is None:
            missing.append((name, how))
        else:
            out.append((name, group, runs, tok))

    M = NB.ms_lines()
    width = int(statistics.median(sum(len(pc.glyphs(w)) for w in l) for l in M if l))
    shape = [len(l) for l in M]
    V = [w for l in M for w in l]

    def on_shape(ws):
        res, k = [], 0
        for n in shape:
            if k + n > len(ws):
                break
            res.append(ws[k:k + n]); k += n
        return res

    # Naibbe (sections 55, 57b)
    import naibbe_context as NC
    if os.path.exists(os.path.join(ROOT, NC.AUTHOR_CT_PATH)):
        pars = [l.split() for l in open(os.path.join(ROOT, NC.AUTHOR_CT_PATH), encoding='utf-8') if l.strip()]
        add('Naibbe, шифротекст автора (55)', 'Naibbe', [[l for _, l in NC.layout_paragraphs_with_par(pars, width)]],
            TOK_HIS, '')
        T = NC.load_naibbe_tables()
        q, tr = NC.estimate_manuscript_tables(M)
        ch = NC.respace_paragraphs(NC.load_plaintext_paragraphs(), seed=NC.RESPACE_SEED)
        for key, mode, reset, label in (('base', 'base', False, 'база'), ('a', 'a', False, '(а) правило q-'),
                                        ('b', 'b', False, '(б) полная таблица'), ('b0', 'b0', False, '(б0)'),
                                        ('a+v', 'a', True, '(а)+(в)'), ('b+v', 'b', True, '(б)+(в)'),
                                        ('b0+v', 'b0', True, '(б0)+(в)')):
            _, lwp = NC.encrypt_corpus(ch, mode, T, q, tr, width, seed=NC.VARIANT_SEEDS[key], line_reset=reset)
            add(f'Naibbe {label} (57б)', 'Naibbe', [[l for _, l in lwp]], TOK_HIS, '')
    else:
        missing.append(('Naibbe', 'sh scripts/fetch_data.sh'))

    # Timm & Schinner (sections 38, 56, 57a, 58a)
    add('Тимм, по умолчанию (38)', 'Тимм', files('data/gibberish/timm_4200_s{s}.txt'), TOK_HIS,
        'sh scripts/fetch_data.sh')
    add('Тимм, лист + voynich (42)', 'Тимм', files('data/gibberish/timm_sheet_voynich_4200_s{s}.txt'), TOK_HIS,
        'sh scripts/fetch_data.sh')
    add('Тимм + правила раздела 56', 'Тимм', files('data/gibberish/timm_rules_s{s}.txt'), TOK_HIS,
        'python3 -I scripts/timm_rules.py')
    add('Тимм C19 (57а)', 'Тимм', files('data/gibberish/timm_full/C19_stat_err10_s{s}.txt'), TOK_HIS,
        './scripts/fetch_timm_full.sh && python3 -I scripts/timm_full.py --sweep')
    add('Тимм C19 + правила 56', 'Тимм', files('data/gibberish/timm_full/C19_stat_err10_rules56_s{s}.txt'), TOK_HIS,
        'python3 -I scripts/timm_full.py --eval C19_stat_err10')
    add('Тимм C19 + полная таблица', 'Тимм', files('data/gibberish/timm_full/C19_stat_err10_full_s{s}.txt'), TOK_HIS,
        'python3 -I scripts/timm_full.py --eval C19_stat_err10')
    add('Тимм C19, порядок по стыку, строка (58а)', 'Тимм', files('data/gibberish/order_junction/a_C19_строка_s{s}.txt'),
        TOK_HIS, 'python3 -I scripts/order_junction.py --full')
    add('Тимм C19, порядок по стыку, 3 строки', 'Тимм', files('data/gibberish/order_junction/a_C19_окно3_s{s}.txt'),
        TOK_HIS, 'python3 -I scripts/order_junction.py --full')
    # section 21 generator, with and without its junction weights (58a)
    add('генератор раздела 21 без стыка', 'генераторы', files('data/gibberish/order_junction/b0_raw_s{s}.txt'),
        TOK_HIS, 'python3 -I scripts/order_junction.py --full')
    add('генератор раздела 21 со стыком', 'генераторы', files('data/gibberish/order_junction/b1_raw_s{s}.txt'),
        TOK_HIS, 'python3 -I scripts/order_junction.py --full')
    for w, lab in (('строка', 'строка'), ('окно3', '3 строки')):
        p = f'data/gibberish/order_junction/c_naibbe_{w}.txt'
        add(f'Naibbe автора, порядок по стыку, {lab} (58а)', 'Naibbe',
            [read_lines(p)] if os.path.exists(os.path.join(ROOT, p)) else None, TOK_HIS,
            'python3 -I scripts/order_junction.py --full')

    # slot template (section 10), grille (section 24), Airapetian (section 78)
    import slotgen as SG
    _, indep, chain = SG.fit(V)
    add('слотовый шаблон, ячейки независимо (10)', 'генераторы',
        [on_shape(SG.gen_indep(indep, len(V), random.Random(SEED + 50 + k))) for k in range(3)], TOK_HIS, '')
    add('слотовый шаблон, цепочка ячеек (10)', 'генераторы',
        [on_shape(SG.gen_chain(chain, len(V), random.Random(SEED + 53 + k))) for k in range(3)], TOK_HIS, '')
    import simple as SI
    vl = voy.lines(voy.load(os.path.join(ROOT, 'data/pages.json')))
    vp, last = [], None
    for l in vl:
        if l['page'] != last:
            vp.append([]); last = l['page']
        vp[-1].append(l['words'])
    gshape = [[len(l) for l in p] for p in SI.take_pages(vp)]
    gV = [w for l in vl for w in l['words']]
    target, best = len(set(gV)) / len(gV), None
    for rows in (100, 300, 1000, 3000):
        for cards in (10, 30, 100):
            g = [w for p in SI.grille(gshape, gV, random.Random(1), rows, cards) for l in p for w in l]
            d = abs(len(set(g)) / len(g) - target)
            if best is None or d < best[0]:
                best = (d, rows, cards)
    add(f'решётка Рагга ({best[1]} строк, {best[2]} карт; 24)', 'генераторы',
        [[l for p in SI.grille(gshape, gV, random.Random(s), best[1], best[2]) for l in p] for s in (1, 2)],
        TOK_HIS, '')
    import rule_variants as RV
    for p in (.34, .42):
        add(f'Айрапетян, p = {p} (78)', 'генераторы',
            [RV.slot_text(len(V), p, SEED + 60 + k) for k in range(3)], TOK_HIS, '')

    # verse and the A13 rule (sections 77a, 85), Wilkins and English (section 66)
    import narrow_rule as NR
    import sandhi as sd
    dante = NR.load_dante()
    add('Данте (буквы)', 'другие алфавиты', [[l for l in sd.flat(dante) if l]], tok_chars, '')
    base_ws = [w for l in sd.flat(dante) for w in l]
    bc = Counter(base_ws)
    base_hapax = sum(v == 1 for v in bc.values()) / len(bc)
    names = ['Цезарь', 'Данте', 'Немецкая проза', 'Декамерон']  # order of narrow_rule.load_bases()
    idx, picked = 0, []
    for name in names:
        for kind in NR.KINDS:
            for n in NR.NS:
                for tset in NR.TSETS:
                    for p in NR.PROBS:
                        if name == 'Данте':
                            chs, _ = NR.apply_rule(dante, kind, n, tset, p, NR.SEED + 1000 + idx, cross=False)
                            ls = [l for l in sd.flat(chs) if l]
                            within = NB.junction(ls)
                            acr = sd.across(chs)[0]
                            c = Counter(w for l in ls for w in l)
                            hap = sum(v == 1 for v in c.values()) / len(c)
                            if .15 <= within <= .21 and acr / within <= .15 and abs(hap - base_hapax) <= .02:
                                picked.append((f'({kind}) n={n} {tset} p={p}', ls))
                        idx += 1
    assert len(picked) == 16, f'A13: отобрано {len(picked)} вариантов, в разделе 85 было 16'
    for tag, ls in picked:
        add(f'A13 {tag}', 'A13', [ls], tok_chars, '')
    for f, lab in (('philosophical.txt', 'Уилкинс (66)'), ('english.txt', 'английский (66)')):
        p = os.path.join('data/philosophical', f)
        add(lab, 'другие алфавиты', [read_lines(p)] if os.path.exists(os.path.join(ROOT, p)) else None, tok_chars,
            'python3 -I scripts/philosophical.py')
    return out, missing


def score_text(runs, tok, refs, seed):
    """-> {lang: dict(blocks, pass fractions, mean values)}"""
    res = {}
    for lang in 'AB':
        ref = refs[lang]
        rs = []
        for k, ls in enumerate(runs):
            for b in blocks(ls, ref['words']):
                r = measure(b, tok, seed=seed + k)
                rs.append((r, judge(r, ref)))
        n = len(rs)
        agg = {key: sum(f[key] for _, f in rs) for key in ('s1', 's2', 's3', 's3s', 's4', 'all', 'pub')}
        res[lang] = dict(n=n, agg=agg,
                         es=statistics.fmean(r['es'] for r, _ in rs) if n else float('nan'),
                         mi=statistics.fmean(r['mi'] for r, _ in rs) if n else float('nan'),
                         net=statistics.fmean(r['net'] for r, _ in rs) if n else float('nan'),
                         bil=statistics.fmean(bool(r['se']) and bool(r['ee']) for r, _ in rs) if n else float('nan'),
                         shapes=Counter(r['shape'] for r, _ in rs),
                         passed=n > 0 and agg['all'] > n / 2, passed_pub=n > 0 and agg['pub'] > n / 2)
    return res


def vocab(runs):
    """h2, hapax share, mean length in pagecov signs (naibbe.basics, as sections 55-57), mean over runs."""
    import naibbe as NB
    vals = [NB.basics(ls)[:3] for ls in runs]
    return tuple(statistics.fmean(v[i] for v in vals) for i in range(3))


def real(refs, g4):
    import naibbe as NB
    msb = NB.basics(NB.ms_lines())
    print(f'\n== Словарь рукописи (ZL3b, как в разделе 56): h2 {msb[0]:.2f}, гапаксы {100 * msb[1]:.1f} %, '
          f'длина {msb[2]:.2f} знака; допуски h2 ±{TOL["h2"]}, гапаксы ±{100 * TOL["hapax"]:.0f} п. п., '
          f'длина ±{TOL["mlen"]}')
    ts, missing = texts()
    if missing:
        print('\nНет файлов (раздел для них не считается; команда, которая их создаёт):')
        for name, how in missing:
            print(f'   {name}: {how}')
    print(f'\n== Тексты: {len(ts)}. В каждой ячейке: доля блоков, прошедших признак; «4/4*» — Sig1, Sig2, Sig3*, Sig4 '
          f'вместе (вывод), «4/4 опубл.» — с опубликованным Sig3')
    rows = []
    for i, (name, group, runs, tok) in enumerate(ts):
        sc = score_text(runs, tok, refs, SEED + 1000 + 10 * i)
        h2, hap, ln = vocab(runs)
        voc = abs(h2 - msb[0]) <= TOL['h2'] and abs(hap - msb[1]) <= TOL['hapax'] and abs(ln - msb[2]) <= TOL['mlen']
        words = statistics.fmean(sum(len(l) for l in ls) for ls in runs)
        rows.append((name, group, sc, (h2, hap, ln, voc), words, len(runs)))
        print(f'\n-- {name}  [{group}; слов {words:.0f}, прогонов {len(runs)}; h2 {h2:.2f}, гапаксы {100 * hap:.1f} %, '
              f'длина {ln:.2f} → словарь {"в допусках" if voc else "вне допусков"}]')
        for lang in 'AB':
            s = sc[lang]
            a = s['agg']
            if not s['n']:
                print(f'   {lang}: блоков нет (текст короче {refs[lang]["words"]} слов)')
                continue
            und = ''
            if not g4[lang] and .25 <= s['net'] / refs[lang]['net'] <= .75:
                und = '  (Sig3* в зоне «не решено»: G4 не пройдены)'
            shp = ', '.join(f'{k} {v}' for k, v in sorted(s['shapes'].items()))
            print(f'   {lang}: блоков {s["n"]}; E→S {s["es"]:5.1f}; двусторонность {s["bil"]:.2f}; MI опубл. '
                  f'{s["mi"]:.4f}; MI* {s["net"]:+.4f} ({s["net"] / refs[lang]["net"]:.2f} от рукописи); форма {shp}')
            print(f'      прошли: Sig1 {a["s1"]}/{s["n"]}, Sig2 {a["s2"]}/{s["n"]}, Sig3 опубл. {a["s3"]}/{s["n"]}, '
                  f'Sig3* {a["s3s"]}/{s["n"]}, Sig4 {a["s4"]}/{s["n"]} → 4/4* {"ДА" if s["passed"] else "нет"} '
                  f'({a["all"]}/{s["n"]}); 4/4 опубл. {"да" if s["passed_pub"] else "нет"} ({a["pub"]}/{s["n"]}){und}')

    print('\n================ СВОДКА ================')
    print(f'  {"текст":<46} {"A: 4/4*":>8} {"B: 4/4*":>8} {"A опубл.":>9} {"B опубл.":>9}  {"падает на (A; B)":<22} словарь')
    for name, group, sc, (h2, hap, ln, voc), words, nr in rows:
        def miss(s):
            if not s['n']:
                return '—'
            return ','.join(k for k, key in (('1', 's1'), ('2', 's2'), ('3*', 's3s'), ('4', 's4'))
                            if s['agg'][key] <= s['n'] / 2) or '—'
        cell = lambda s, k: '—' if not s['n'] else ('да' if s[k] else 'нет')  # noqa: E731
        print(f'  {name:<46} {cell(sc["A"], "passed"):>8} {cell(sc["B"], "passed"):>8} '
              f'{cell(sc["A"], "passed_pub"):>9} {cell(sc["B"], "passed_pub"):>9}  '
              f'{miss(sc["A"]) + "; " + miss(sc["B"]):<22} {"в допусках" if voc else "вне"}')
    both = [r[0] for r in rows if r[2]['A']['passed'] and r[2]['B']['passed']]
    anyl = [r[0] for r in rows if r[2]['A']['passed'] or r[2]['B']['passed']]
    full = [r[0] for r in rows if (r[2]['A']['passed'] or r[2]['B']['passed']) and r[3][3]]
    pub_any = sum(1 for r in rows if r[2]['A']['passed_pub'] or r[2]['B']['passed_pub'])
    s3pub = sum(1 for r in rows for l in 'AB' if r[2][l]['n'] and r[2][l]['agg']['s3'] > r[2][l]['n'] / 2)
    nl = sum(1 for r in rows for l in 'AB' if r[2][l]['n'])
    print(f'\n  4/4* хотя бы против одного языка: {len(anyl)} из {len(rows)}; против обоих: {len(both)}')
    print(f'  из них со словарём в допусках: {len(full)}' + (f' — {", ".join(full)}' if full else ''))
    print(f'  4/4 по опубликованному правилу хотя бы против одного языка: {pub_any} из {len(rows)}')
    print(f'  Sig3 в опубликованном виде прошли {s3pub} из {nl} пар «текст × язык»')
    return rows


# ---------- robustness ----------

def robust():
    """Reference recalibrated per setting; how many texts change their 4/4* verdict (descriptive)."""
    import naibbe as NB  # noqa: F401
    fmap = folio_map()
    print('== Устойчивость (на вывод не влияет): пороги пересчитаны для каждой настройки')
    settings = []
    for src, path in (('RF1b-e', 'data/pages_rf.json'), ('ZL3b', 'data/pages.json')):
        P = voy.load(os.path.join(ROOT, path))
        for commas in ('join', 'split'):
            fs = {}
            for l in voy.lines(P, kind=None, commas=commas):
                f = re.sub(r'(\d+[rv])\d*$', r'\1', l['page'])
                ws = [w for w in l['words'] if len(w) > 1 and w.isalpha()]
                if ws:
                    fs.setdefault(f, []).append(ws)
            settings.append((f'{src}, запятые {commas}', fs))
    toks = (('его знаки', TOK_HIS), ('знаки pagecov', tok_glyphs), ('буквы', tok_chars))
    ts, _ = texts()
    base = None
    for sname, fs in [('RF1b-e, его разбор', parse_rf(RF))] + settings:
        for tname, tok in toks:
            refs = references(fs, fmap, tok)
            verdict = {}
            for i, (name, group, runs, ttok) in enumerate(ts):
                use = tok if ttok is TOK_HIS else ttok
                sc = score_text(runs, use, refs, SEED + 1000 + 10 * i)
                verdict[name] = (sc['A']['passed'], sc['B']['passed'])
            if base is None:
                base = verdict
            ch = [n for n in verdict if verdict[n] != base[n]]
            print(f'  {sname:<22} {tname:<14} A: E→S {refs["A"]["es"]:5.1f} MI {refs["A"]["mi"]:.3f} MI* '
                  f'{refs["A"]["net"]:+.3f} {refs["A"]["shape"]:<12} B: E→S {refs["B"]["es"]:5.1f} MI '
                  f'{refs["B"]["mi"]:.3f} MI* {refs["B"]["net"]:+.3f} {refs["B"]["shape"]:<12} '
                  f'4/4* A {sum(v[0] for v in verdict.values())}, B {sum(v[1] for v in verdict.values())}; '
                  f'сменили вывод: {len(ch)}' + (f' ({"; ".join(ch)})' if ch else ''))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    need_repo()
    if '--robust' in args:
        robust()
        return
    if '--list' in args:
        ts, missing = texts()
        for name, group, runs, tok in ts:
            print(f'  {name:<46} {group:<16} прогонов {len(runs)}, слов {[sum(len(l) for l in r) for r in runs]}, '
                  f'строк {[len(r) for r in runs]}, знаки {"его" if tok is TOK_HIS else "буквы"}')
        for name, how in missing:
            print(f'  НЕТ: {name}: {how}')
        return
    refs = references()
    if '--selftest' in args:
        sys.exit(0 if g1(refs) else 1)
    ok, g4 = gates(refs)
    if '--real' in args:
        if not ok:
            print('\nВорота не пройдены: прогона по текстам нет.')
            sys.exit(1)
        real(refs, g4)


if __name__ == '__main__':
    main()
