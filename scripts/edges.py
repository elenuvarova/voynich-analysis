"""Test 11. Do words know about the line and about their neighbours?
1. Line-start gallows and line-end m: strip them and check whether the rest is a word known from mid-line,
   against the same stripping applied to mid-line words.
2. Coupling of the last sign of a word with the first sign of the next: mutual information minus the value
   after shuffling words inside each line.
3. Word length by position in the line.
usage: edges.py pages.json latin.words macer.raw redup_dir"""
import os, sys, re, math, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb

STARTS = 'ptkf'


def vlines(P, **kw):
    """Paragraph lines with at least 3 readable words, with paragraph-start flag ('@' or '*' in IVTFF)."""
    out = []
    for p in P:
        if kw.get('lang') and p['meta'].get('L') != kw['lang']: continue
        for l in p['lines']:
            if not l['loc'].startswith('P'): continue
            ws = [w for w in voy.split_raw(l['raw']) if not voy.bad(w)]
            if len(ws) >= 3: out.append((l['type'] in '@*', ws))
    return out


def stripping(L):
    mid = Counter(w for _, ws in L for w in ws[1:-1])
    print("== 1. срезаем знак строки: становится ли остаток словом из середины строки")
    print(f"  {'что срезаем':34s}{'где':28s}{'слов':>6s}{'остаток — слово':>16s}{'из них частых (≥5)':>20s}")
    rows = [('первый знак p/t/k/f', 'первое слово абзаца', [ws[0] for f, ws in L if f]),
            ('первый знак p/t/k/f', 'первое слово строки (не абзаца)', [ws[0] for f, ws in L if not f]),
            ('первый знак p/t/k/f', 'середина строки', [w for _, ws in L for w in ws[1:-1]])]
    for what, where, ws in rows:
        for ch in STARTS:
            c = [w for w in ws if w.startswith(ch) and len(w) > 2]
            if len(c) < 20: continue
            r = [w[1:] for w in c]
            known = sum(1 for x in r if mid[x] > 0) / len(c); freq = sum(1 for x in r if mid[x] >= 5) / len(c)
            print(f"  {what[:-7] + ch:34s}{where:28s}{len(c):6d}{known:16.0%}{freq:20.0%}")
    print()
    for where, ws in [('последнее слово строки', [ws[-1] for _, ws in L]), ('середина строки', [w for _, ws in L for w in ws[1:-1]])]:
        c = [w for w in ws if w.endswith('m') and len(w) > 2]
        print(f"  {where}: слов на -m {len(c)} ({len(c) / len(ws):.1%})")
        for rep in ['', 'n', 'in', 'iin', 'r', 'l', 'y', 's']:
            r = [w[:-1] + rep for w in c]
            print(f"     -m → -{rep or '∅':4s} остаток — слово из середины строки: {sum(1 for x in r if mid[x] > 0) / len(c):4.0%},"
                  f" частое (≥5): {sum(1 for x in r if mid[x] >= 5) / len(c):4.0%}")


def mi(pairs):
    c = Counter(pairs); n = len(pairs); a = Counter(x for x, _ in pairs); b = Counter(y for _, y in pairs)
    return sum(v / n * math.log2(v * n / (a[x] * b[y])) for (x, y), v in c.items())


def entropy(xs):
    c = Counter(xs); n = len(xs); return -sum(v / n * math.log2(v / n) for v in c.values())


def edge(lines_, rng, k=20):
    """Excess MI between last sign of word i and first sign of word i+1 inside lines, over in-line shuffles."""
    pr = [(a[-1], b[0]) for ws in lines_ for a, b in zip(ws, ws[1:])]
    m = mi(pr); h = entropy([y for _, y in pr]); nulls = []
    for _ in range(k):
        sh = [voy.shuffled(ws, rng) for ws in lines_]
        nulls.append(mi([(a[-1], b[0]) for ws in sh for a, b in zip(ws, ws[1:])]))
    m0 = sum(nulls) / k; sd = (sum((x - m0) ** 2 for x in nulls) / k) ** .5
    # same, inside words: last sign of the first half vs first sign of the second half (a yardstick)
    return len(pr), m, m0, sd, h


def lengths(name, lines_):
    by = Counter(); n = Counter()
    for ws in lines_:
        for i, w in enumerate(ws):
            pos = 'посл.' if i == len(ws) - 1 else (str(i + 1) if i < 6 else '7+')
            by[pos] += len(w); n[pos] += 1
    order = ['1', '2', '3', '4', '5', '6', '7+', 'посл.']
    print(f"  {name:38s}" + ''.join(f"{by[o] / n[o]:6.2f}" if n[o] else '     —' for o in order))


if __name__ == '__main__':
    rng = random.Random(8)
    P = voy.load(sys.argv[1]); L = vlines(P)
    stripping(L)

    texts = [('Войнич, все', [ws for _, ws in L]),
             ('Войнич, A', [ws for _, ws in vlines(P, lang='A')]),
             ('Войнич, B', [ws for _, ws in vlines(P, lang='B')]),
             ('Войнич, без первых и последних слов строк', [ws[1:-1] for _, ws in L if len(ws) >= 4])]
    lat = open(sys.argv[2]).read().split()[:35000]
    texts.append(('латынь (Цезарь), строки по 9', [lat[i:i + 9] for i in range(0, len(lat), 9)]))
    M, _ = nb.macer(sys.argv[3]); texts.append(('Макер, строки стиха', [l for p in M for l in p if len(l) >= 3]))
    for k, name in [('ms', 'малайский'), ('vi', 'вьетнамский'), ('tr', 'турецкий')]:
        t = re.findall(r'[^\W\d_]+', open(os.path.join(sys.argv[4], k + '.txt'), encoding='utf-8').read().lower())[:35000]
        texts.append((name + ', строки по 9', [t[i:i + 9] for i in range(0, len(t), 9)]))

    print("\n== 2. связь последнего знака слова с первым знаком следующего (внутри строки)")
    print(f"  {'текст':42s}{'пар':>7s}{'MI':>7s}{'перемеш.':>9s}{'избыток':>9s}{'σ перем.':>9s}{'доля от H(перв.)':>17s}")
    for name, ls in texts:
        n, m, m0, sd, h = edge(ls, rng)
        print(f"  {name:42s}{n:7d}{m:7.3f}{m0:9.3f}{m - m0:9.3f}{sd:9.3f}{(m - m0) / h:17.1%}")

    print("\n== 3. средняя длина слова по месту в строке")
    print(f"  {'текст':38s}" + ''.join(f"{o:>6s}" for o in ['1', '2', '3', '4', '5', '6', '7+', 'посл.']))
    for name, ls in texts[:2] + texts[2:3] + texts[4:6]:
        lengths(name, ls)

    print("\n== 4. то же для связи слов: что идёт после слова на -y, -n, -l, -r (внутри строки)")
    V = [ws for _, ws in L]
    pr = [(a[-1], b[0]) for ws in V for a, b in zip(ws, ws[1:])]
    first = Counter(b for _, b in pr); nf = len(pr)
    for end in 'ynlrs':
        c = Counter(b for a, b in pr if a == end); n = sum(c.values())
        top = sorted(c, key=lambda x: -(c[x] / n) / (first[x] / nf))[:4]
        print(f"  после -{end} ({n}): " + ', '.join(f"{x}- ×{(c[x] / n) / (first[x] / nf):.2f}" for x in top if c[x] >= 20))
