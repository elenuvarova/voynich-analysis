#!/usr/bin/env python3
"""Independent, standard-library recheck of the Codex work of the afternoon of 15 December 2026 (branch outsource/arena-order,
commits 99a4cfa..5b9af9c; findings section 163).

    python3 -I recheck/recheck_codex3.py
Nothing under scripts/ or under the Codex branches is imported; words and the split come from recheck_codex.py, first lines of
paragraphs are read here from data/ZL3b-n.txt (locus type @ or *, or the mark <%>).

 1. First lines of paragraphs: 706 of 3961 lines (193 pages of section 162); words with p or f 1573, of them 1314 in first lines.
 2. Neighbours that both have p or f: 272, of them 250 in first lines. Expected when words are shuffled in the page 99.8, in the page
    with first lines kept apart 224.5, in the line 262.7 (place in line and both edge glyphs kept).
 3. Which order of two inner words of a line with the same edge glyphs is the true one, learned only from such swaps on other bifolia:
    glyphs at the space (G) 57.4 %, mean of 100 other choices 56.4 %; lengths and inner glyphs (M) 53.6 %, mean 53.8 %.
 4. New, not a number of Codex: his forecast gains the same with true and with false line breaks. Here: likeness of the inner glyphs of
    two words d places apart, in one line and with a line break between them (no first or last word of a line; first lines left out)."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import math
import random
import re
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recheck_codex as R

GL = re.compile('cth|ckh|cph|cfh|ch|sh|.')
memo = {}


def gl(w):
    if w not in memo:
        memo[w] = GL.findall(w)
    return memo[w]


def alike(a, b):
    return a == b or R.near(a, b)


def book():
    """[(page, lang, sheet, fold, first line?, paragraph, words)] for the 193 pages of section 162."""
    src = defaultdict(list)
    for l in (R.ROOT / 'data/ZL3b-n.txt').read_text(encoding='latin-1').splitlines():
        m = re.match(r'<(f\w+)\.\d+,(.)P\w*>\s*(.*)', l)
        if m:
            t = re.sub(r'<![^>]*>', '', m[3])
            src[m[1]].append((m[2] in '@*' or '<%>' in t, t))
    import json
    meta = {p['page']: p for p in json.loads((R.ROOT / 'data/pages.json').read_text())}
    pages = R.load()
    fold = R.folds(pages)
    out, par = [], 0
    for p in pages:
        raw = [l['raw'] for l in meta[p['page']]['lines'] if l['loc'].startswith('P')]
        assert len(raw) == len(src[p['page']])
        due, n, first = True, 0, True
        for r, (mark, _) in zip(raw, src[p['page']]):
            due = due or mark
            ws = [w for w in re.split('[.,]+', r) if w and not R.bad(w)]
            if ws:
                assert ws == p['lines'][n]
                par += due
                out.append((p['page'], p['lang'], p['sheet'], fold[p['sheet']], due, par, ws, meta[p['page']]['meta']['I']))
                due, n = False, n + 1
    size = Counter()
    for r in out:
        size[r[7]] += len(r[6])
    return [r for r in out if size[r[7]] >= 1000]


def place(i, n):
    return 'one' if n == 1 else 'first' if i == 0 else 'last' if i == n - 1 else 'mid'


def pf_pairs(rows, draws=1000):
    has = lambda w: bool({'p', 'f'} & set(gl(w)))
    count = lambda ls: [sum(has(a) and has(b) and not alike(a, b) for a, b in zip(l, l[1:])) for l in ls]
    ls = [r[6] for r in rows]
    c = count(ls)
    print(f'строк {len(rows)}, слов {sum(map(len, ls))}, первых строк {sum(r[4] for r in rows)}; слов с p/f {sum(has(w) for l in ls for w in l)}, '
          f'в первых строках {sum(has(w) for r in rows if r[4] for w in r[6])}')
    print(f'соседних пар p/f {sum(c)}, в первых строках {sum(x for x, r in zip(c, rows) if r[4])}')
    rng = random.Random(163001)
    for name, key in (('страница', lambda n, r: r[0]), ('страница, первые строки отдельно', lambda n, r: (r[0], r[4])), ('строка', lambda n, r: n)):
        cell = defaultdict(list)
        for n, r in enumerate(rows):
            for i, w in enumerate(r[6]):
                cell[key(n, r), place(i, len(r[6])), gl(w)[0], gl(w)[-1]].append((n, i))
        cell = [v for v in cell.values() if len(v) > 1 and any(has(ls[n][i]) for n, i in v)]
        v = []
        for _ in range(draws):
            o = [l[:] for l in ls]
            for at in cell:
                x = [ls[n][i] for n, i in at]
                rng.shuffle(x)
                for (n, i), w in zip(at, x):
                    o[n][i] = w
            v.append(sum(count(o)))
        print(f'  ожидается, перестановки «{name}»: {statistics.mean(v):.1f} ± {statistics.stdev(v):.1f}')


def feats(a, b, kind):
    a, b = gl(a), gl(b)
    if kind == 'G':
        return [('L', *a[-2:], '|', b[0]), ('R', a[-1], '|', *b[:2])]
    return [(min(len(a), 8), min(len(b), 8))] + [(x, '|', y) for x in set(a[1:-1]) or {''} for y in set(b[1:-1]) or {''}]


def order(rows, seed):
    rng, qs = random.Random(seed), []
    for r in rows:
        ws = r[6]
        n = Counter(ws)
        c = [(i, j) for i, j in combinations(range(1, len(ws) - 1), 2)
             if n[ws[i]] == n[ws[j]] == 1 and (gl(ws[i])[0], gl(ws[i])[-1]) == (gl(ws[j])[0], gl(ws[j])[-1])]
        if not c:
            continue
        i, j = rng.choice(c)
        o = ws[:]
        o[i], o[j] = ws[j], ws[i]
        e = sorted({i - 1, i, j - 1, j})
        if any(alike(x[k], x[k + 1]) for x in (ws, o) for k in e):
            continue
        qs.append((r[3], [(s, x[k], x[k + 1]) for x, s in ((ws, 1), (o, -1)) for k in e]))
    out = []
    for kind in 'GM':
        d = []
        for f, ps in qs:
            c = Counter()
            for s, a, b in ps:
                for k in feats(a, b, kind):
                    c[k] += s
            d.append((f, c))
        ok = 0
        for f in range(3):
            s, q = Counter(), Counter()
            for g, c in d:
                if g != f:
                    for k, v in c.items():
                        s[k] += v
                        q[k] += v * v
            for g, c in d:
                if g == f:
                    m = sum(v * s[k] / (20 + q[k]) for k, v in c.items())
                    ok += .5 if abs(m) < 1e-10 else m > 0
        out.append(100 * ok / len(qs))
    return len(qs), out


def breaks(rows):
    """Likeness = product of the presence of inner glyphs minus their mean on the page; bootstrap over bifolia."""
    by = defaultdict(list)
    for r in rows:
        if not r[4]:
            by[r[0], r[5]].append(r)
    mean, n = defaultdict(Counter), Counter()
    for r in rows:
        if not r[4]:
            for w in r[6][1:-1]:
                n[r[0]] += 1
                mean[r[0]].update(set(gl(w)[1:-1]))
    acc = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    for ls in by.values():
        t = [(w if 0 < i < len(r[6]) - 1 else None, k) for k, r in enumerate(ls) for i, w in enumerate(r[6])]
        pg, sh = ls[0][0], ls[0][2]
        gs = sorted(mean[pg])
        v = [None if w is None else [(g in gl(w)[1:-1]) - mean[pg][g] / n[pg] for g in gs] for w, _ in t]
        for d in range(3, 9):
            for i in range(len(t) - d):
                if v[i] and v[i + d] and t[i + d][1] - t[i][1] <= 1 and not alike(t[i][0], t[i + d][0]):
                    q = acc[d, t[i][1] != t[i + d][1]][sh]
                    q[0] += sum(a * b for a, b in zip(v[i], v[i + d]))
                    q[1] += 1
    rng, sh = random.Random(163002), sorted({r[2] for r in rows}, key=str)
    pack = lambda d, c: {s: acc[d, c][s] for s in sh if s in acc[d, c]}

    def diff(pick):
        """mean over d of (one line - across the break), weights = harmonic numbers of pairs"""
        a = w = 0.0
        lv = [0.0, 0.0]
        for d in range(3, 9):
            x = [[sum(pk.get(s, (0, 0))[k] for s in pick) for k in (0, 1)] for pk in T[d]]
            h = x[0][1] * x[1][1] / (x[0][1] + x[1][1])
            m = [p / q for p, q in x]
            a, w, lv = a + h * (m[0] - m[1]), w + h, [lv[0] + h * m[0], lv[1] + h * m[1]]
        return a / w, lv[0] / w, lv[1] / w
    T = {d: (pack(d, False), pack(d, True)) for d in range(3, 9)}
    o = diff(sh)
    b = [diff([rng.choice(sh) for _ in sh])[0] for _ in range(1000)]
    print(f'сходство внутренних знаков на расстоянии 3–8 слов: в одной строке {o[1]:+.4f}, через перенос {o[2]:+.4f}, разность {o[0]:+.4f} ± {statistics.stdev(b):.4f} '
          f'(z {o[0] / statistics.stdev(b):.1f}); пар {sum(v[1] for d in T for v in T[d][0].values())} и {sum(v[1] for d in T for v in T[d][1].values())}')


def main():
    rows = book()
    pf_pairs(rows)
    q = [order(rows, s) for s in range(100)]
    for k, name in enumerate(('G, знаки у пробела', 'M, длины и середина')):
        v = sorted(x[1][k] for x in q)
        print(f'порядок двух слов строки, {name}: верно {statistics.mean(v):.1f} % (от {v[0]:.1f} до {v[-1]:.1f} по 100 выборам), вопросов около {statistics.median(x[0] for x in q):.0f}')
    breaks(rows)


if __name__ == '__main__':
    main()
