#!/usr/bin/env python3
"""Independent, standard-library recheck of three numbers from the Codex work of 15 December 2026 (findings section 160).

    python3 -I recheck/recheck_codex2.py
Nothing under scripts/ or under the Codex branches is imported; the page parser and the split are those of recheck_codex.py.

 1. Word order on unseen bifolia (branch outsource/arena-gen, choice.py): two inner words of a line with the same first and last
    glyph are swapped, and a rule chooses the true order. G: how often the two glyphs on each side of the space met in the two
    other folds, without pairs that share a word with the one tested. W: how often the whole pair met there. Codex: G 55.4 %,
    W 53.8 % of 1177 lines; W 45.6 % of 384 when two glyphs are fixed. He swaps one random pair of places in each line; here
    the choice of places is repeated with 50 seeds; z is that of the sign test over the lines of one choice.
 2. Local memory (branch outsource/arena-order, memory.py): after a word that stood before an inner word in an earlier line at
    most 400 positions back, how often does the same continuation follow. Codex: 234 of 12098, 1.93 %.
    New here: the same count when the words are shuffled inside the page among places with the same edge glyphs.
 3. The rule his second generator uses: after a word with an even number of glyphs the next word has an e more often. Difference
    in percentage points within language x last glyph. Codex: manuscript -0.45, his generators +26 and +47."""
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


def gl(w, memo={}):
    if w not in memo:
        memo[w] = GL.findall(w)
    return memo[w]


def alike(a, b):
    return a == b or R.near(a, b)


def choice(lines, k, seed):
    """lines: (fold, words). -> (n, G percent, W percent, sums of signs for p)"""
    rng = random.Random(seed)
    edge = lambda w, n: (tuple(gl(w)[:n]), tuple(gl(w)[-n:]))
    tasks, whole, form, left, right = [], Counter(), Counter(), Counter(), Counter()

    def learn(f, a, b):
        if not alike(a, b):
            t = (tuple(gl(a)[-2:]), tuple(gl(b)[:2]))
            whole[f, a, b] += 1
            form[(f,) + t] += 1
            left[f, a, t] += 1
            right[f, b, t] += 1
    for f, ws in lines:
        for a, b in zip(ws, ws[1:]):
            learn(f, a, b)
        c = [(i, j) for i, j in combinations(range(1, len(ws) - 1), 2) if edge(ws[i], k) == edge(ws[j], k)]
        if not c:
            continue
        i, j = rng.choice(c)
        if ws[i] == ws[j] or (k == 1 and edge(ws[i], 2) == edge(ws[j], 2)):
            continue
        o = ws[:]
        o[i], o[j] = ws[j], ws[i]
        e = sorted({i - 1, i, j - 1, j})
        if not any(alike(x[q], x[q + 1]) for x in (ws, o) for q in e):
            tasks.append((f, [[(x[q], x[q + 1]) for q in e] for x in (ws, o)]))
    out = {'G': [], 'W': []}
    for f, (true, false) in tasks:
        s = {'G': [0, 0], 'W': [0, 0]}
        for side, ps in enumerate((true, false)):
            for a, b in ps:
                t = (tuple(gl(a)[-2:]), tuple(gl(b)[:2]))
                w = sum(whole[g, a, b] for g in range(3) if g != f)
                n = sum(form[(g,) + t] - left[g, a, t] - right[g, b, t] for g in range(3) if g != f) + w
                s['W'][side] += math.log2(1 + w)
                s['G'][side] += math.log2(1 + n)
        for m in s:
            d = s[m][0] - s[m][1]
            out[m].append(0 if abs(d) < 1e-9 else 1 if d > 0 else -1)
    return out


def memory(pages, horizon=400):
    last, tick, n, hit = {}, 0, 0, 0
    for p in pages:
        for ws in p['lines']:
            for i in range(1, len(ws) - 1):
                k = (p['lang'], ws[i - 1])
                if k in last and tick + i + 1 - last[k][0] <= horizon:
                    n += 1
                    hit += last[k][1] == ws[i]
            tick += len(ws)
            for i in range(1, len(ws) - 1):
                last[p['lang'], ws[i - 1]] = (tick, ws[i])
    return hit, n


def parity(pages):
    c = defaultdict(lambda: [[0, 0], [0, 0]])
    for p in pages:
        for ws in p['lines']:
            for a, b in zip(ws, ws[1:]):
                if not alike(a, b):
                    c[p['lang'], gl(a)[-1]][len(gl(a)) % 2]['e' in b] += 1
    v = w = 0
    for (n0, e0), (n1, e1) in c.values():
        x, y = n0 + e0, n1 + e1
        if x and y:
            v += x * y / (x + y) * (e0 / x - e1 / y)
            w += x * y / (x + y)
    return 100 * v / w


def shuffled(pages, rng):
    out = []
    for p in pages:
        cell = defaultdict(list)
        ls = [ws[:] for ws in p['lines']]
        for a, ws in enumerate(ls):
            for b, w in enumerate(ws):
                pos = 'single' if len(ws) == 1 else 'first' if b == 0 else 'last' if b == len(ws) - 1 else 'mid'
                cell[pos, gl(w)[0], gl(w)[-1]].append((a, b))
        for v in cell.values():
            x = [ls[a][b] for a, b in v]
            rng.shuffle(x)
            for (a, b), w in zip(v, x):
                ls[a][b] = w
        out.append(dict(p, lines=ls))
    return out


def main():
    pages = R.load()
    fold = R.folds(pages)
    print('слов', sum(len(l) for p in pages for l in p['lines']))
    for name, keep in (('A и B', 'AB'), ('A', 'A'), ('B', 'B')):
        lines = [(fold[p['sheet']], l) for p in pages if p['lang'] in keep for l in p['lines']]
        for k in (1, 2):
            runs = [choice(lines, k, s) for s in range(50)]
            for m in ('G', 'W') if k == 1 else ('W',):
                acc = sorted(50 + 50 * statistics.mean(r[m]) for r in runs)
                z = statistics.median(sum(r[m]) / math.sqrt(sum(map(abs, r[m])) or 1) for r in runs)
                print(f'выбор порядка, {name}, закреплено знаков {k}, {m}: строк {statistics.median(len(r[m]) for r in runs):.0f}, верно '
                      f'{acc[25]:.1f} % (от {acc[0]:.1f} до {acc[-1]:.1f} по 50 выборам мест), медиана z {z:.1f}')
    rng = random.Random(160001)
    hit, n = memory(pages)
    q = [100 * a / b for a, b in (memory(shuffled(pages, rng)) for _ in range(100))]
    print(f'то же продолжение в пределах 400 позиций: {hit} из {n}, {100 * hit / n:.2f} %; если перемешать слова страницы между местами с теми '
          f'же крайними знаками, {statistics.mean(q):.2f} ± {statistics.stdev(q):.2f} % (z {(100 * hit / n - statistics.mean(q)) / statistics.stdev(q):.1f})')
    print(f'«e» в слове после чётного слова минус после нечётного: {parity(pages):+.2f} п. п.')


if __name__ == '__main__':
    main()
