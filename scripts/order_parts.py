"""Section 157: what the word order beyond the edge glyph (59a, N3 of 156) is made of.

T  the excess of word MI of neighbours over null 1: words moved inside page x place in line x first and last glyph.
G  glyph rule: how much of T null 2 gives. Null 2 moves words in the same cells, but with weights on (last two glyphs, first
   glyph) and (last glyph, first two glyphs) of neighbours. The weights are learned only from pairs in which at least one word
   is outside the 200 most frequent, so that pairs of frequent words do not pass for a rule of glyphs.
M  inner glyphs: what null 3 gives over null 2. Null 3 also has weights on the lengths of the two words and on every pair of their
   inner glyphs, learned in the same way.
L  line vocabulary: the same excess over null 1 for words 3-5 places apart in the line (mean), where no neighbour rule acts.
P  = T - G - M - L: pairs of words.
MI and the filter of similar words are those of word_order.py (top 200 words, the rest one class).

usage: python3 -I scripts/order_parts.py --gates | --real | --power"""
import multiprocessing
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import word_order as WO

SEED, ITERS, SWEEPS, DRAWS, ALPHA, STEP = 157001, 25, 6, 60, 1.0, 0.7
FAR = (3, 4, 5)


class Weights(dict):
    """Log weight of a pair of neighbours, key = left type * N + right type, worked out when first asked for."""
    def __init__(self, T, th, full):
        self.T, self.th, self.full = T, th, full

    def __missing__(self, k):
        a, b = divmod(k, self.T.N)
        v = self[k] = sum(self.th[x] for x in self.T.keys(a, b, self.full))
        return v


class Text:
    """rows: dict(page, words, [positions]); letters: one letter = one glyph."""
    def __init__(self, rows, letters=False):
        self.rows = rows
        w, cell, line, self.links = [], defaultdict(list), [], {d: [] for d in (1, 2) + FAR}
        for li, r in enumerate(rows):
            s, ws = len(w), r['words']
            for i, x in enumerate(ws):
                pos = r['positions'][i] if 'positions' in r else WO.position(i, len(ws))
                cell[(r['page'], pos) + WO.boundary(x, 1, letters)].append(s + i)
                w.append(x)
                line.append(li)
                for d in self.links:
                    if i >= d:
                        self.links[d].append((s + i - d, s + i))
        self.w, self.line, self.letters = w, line, letters
        self.cells = [c for c in cell.values() if len({w[i] for i in c}) > 1]
        self.types = sorted(set(w))
        tid = {x: k for k, x in enumerate(self.types)}
        self.ids = [tid[x] for x in w]
        f = Counter(w)
        top = set(sorted(f, key=lambda x: (-f[x], x))[:200])
        self.top = [x in top for x in self.types]
        G = [WO.glyph(x, letters) for x in self.types]
        l2, f2 = sorted({g[-2:] for g in G}), sorted({g[:2] for g in G})
        self.l2n, self.f2n = l2, f2
        a, b = {x: k for k, x in enumerate(l2)}, {x: k for k, x in enumerate(f2)}
        self.L2, self.F2 = [a[g[-2:]] for g in G], [b[g[:2]] for g in G]
        self.len = [min(len(g), 8) for g in G]
        self.inner = [tuple(sorted(set(g[1:-1]))) or ('',) for g in G]
        self.N = len(self.types)
        self.prev, self.next = [-1] * len(w), [-1] * len(w)
        for i, j in self.links[1]:
            self.next[i], self.prev[j] = j, i
        self.sim = {}

    def like(self, a, b):
        k = (a, b)
        if k not in self.sim:
            self.sim[k] = WO.similar(self.types[a], self.types[b])
        return self.sim[k]

    def mi(self, ids, d):
        c = Counter()
        for (a, b), n in Counter((ids[i], ids[j]) for i, j in self.links[d]).items():
            if not self.like(a, b):
                c[a if self.top[a] else -1, b if self.top[b] else -1] += n
        return WO.mi(c)

    def frequent(self, ids):
        """Counts of neighbour pairs of two frequent, not similar words."""
        c = Counter((ids[i], ids[j]) for i, j in self.links[1])
        return Counter({(a, b): n for (a, b), n in c.items() if self.top[a] and self.top[b] and not self.like(a, b)})

    def shuffle(self, rng, ids=None):
        out = (ids or self.ids)[:]
        for c in self.cells:
            v = [out[i] for i in c]
            rng.shuffle(v)
            for i, x in zip(c, v):
                out[i] = x
        return out

    def keys(self, a, b, full):
        """The features of a neighbour pair of types: (table, value)."""
        la, fb = self.L2[a], self.F2[b]
        k = [(1, la, self.f2n[fb][0]), (2, self.l2n[la][-1], fb)]
        if full:
            k.append((3, self.len[a], self.len[b]))
            k += [(4, x, y) for x in self.inner[a] for y in self.inner[b]]
        return k

    def table(self, ids, full):
        """Feature counts of the neighbours with at least one word outside the top 200."""
        c = Counter()
        for (a, b), n in Counter((ids[i], ids[j]) for i, j in self.links[1]).items():
            if not (self.top[a] and self.top[b]) and not self.like(a, b):
                for k in self.keys(a, b, full):
                    c[k] += n
        return c

    def moves(self):
        """(position, its cell) for a random choice of a word that can move."""
        return [(i, c) for c in self.cells for i in c]

    def sweep(self, ids, W, rng, n):
        """n sweeps of Metropolis swaps inside the cells; W (Weights) holds the log weights."""
        mv, N, prev, nxt = self.moves(), self.N, self.prev, self.next
        rnd, M = rng.random, len(mv)
        for _ in range(n * M // 2):
            i, c = mv[int(rnd() * M)]
            j = c[int(rnd() * len(c))]
            a, b = ids[i], ids[j]
            if a == b:
                continue
            ln = {prev[i], i, prev[j], j} - {-1}
            old = sum(W[ids[k] * N + ids[nxt[k]]] for k in ln if nxt[k] >= 0)
            ids[i], ids[j] = b, a
            dlt = sum(W[ids[k] * N + ids[nxt[k]]] for k in ln if nxt[k] >= 0) - old
            if dlt < 0 and rnd() >= math.exp(dlt):
                ids[i], ids[j] = a, b
        return ids

    def fit(self, rng, full):
        obs, th, ids, avg, kept = self.table(self.ids, full), defaultdict(float), self.shuffle(rng), defaultdict(float), 0
        for it in range(ITERS):
            self.sweep(ids, Weights(self, th, full), rng, 3)
            exp = self.table(ids, full)
            step = STEP if it < ITERS // 2 else STEP / 4
            for k in obs.keys() | exp.keys():
                s = step / 2 if k[0] > 2 else step
                th[k] = max(-4, min(4, th[k] + s * math.log((obs[k] + ALPHA) / (exp[k] + ALPHA))))
            if it >= ITERS // 2:
                kept += 1
                for k, v in th.items():
                    avg[k] += v
        return Weights(self, defaultdict(float, {k: v / kept for k, v in avg.items()}), full), ids

    def parts(self, seed=SEED):
        rng = random.Random(seed)
        o = {d: self.mi(self.ids, d) for d in self.links}
        n1 = {d: [] for d in self.links}
        for _ in range(DRAWS):
            ids = self.shuffle(rng)
            for d in n1:
                n1[d].append(self.mi(ids, d))
        n2, pairs = {}, Counter()
        for full in (False, True):
            W, ids = self.fit(rng, full)
            n2[full] = []
            for _ in range(DRAWS):
                self.sweep(ids, W, rng, SWEEPS)
                n2[full].append(self.mi(ids, 1))
                if full:
                    pairs.update(self.frequent(ids))
        mean = statistics.mean
        e = {d: o[d] - mean(n1[d]) for d in o}
        T, G, M, L = e[1], mean(n2[False]) - mean(n1[1]), mean(n2[True]) - mean(n2[False]), mean(e[d] for d in FAR)
        z = (o[1] - mean(n2[True])) / statistics.pstdev(n2[True])
        ob = self.frequent(self.ids)
        best = sorted(((ob[k] - pairs[k] / DRAWS) / math.sqrt(pairs[k] / DRAWS + 1), k) for k in ob)[::-1][:15]
        return dict(best=[(self.types[a], self.types[b], ob[a, b], pairs[a, b] / DRAWS) for _, (a, b) in best], T=T, G=G, M=M, L=L, P=T - G - M - L, e=e, z=z, zT=T / statistics.pstdev(n1[1]), n=len(self.w))


def show(tag, r):
    s = (lambda x: f'{x / r["T"]:.0%}') if abs(r['zT']) > 3 else (lambda x: '—')
    print(f'{tag:<34} слов {r["n"]:>6}  T {r["T"]:+.4f} (z {r["zT"]:.1f}) = знаки G {r["G"]:+.4f} ({s(r["G"])}) + середина M {r["M"]:+.4f} ({s(r["M"])}) + строка L {r["L"]:+.4f} '
          f'({s(r["L"])}) + пары P {r["P"]:+.4f} ({s(r["P"])}); сверх знаков z {r["z"]:.1f}; по расстояниям '
          + ' '.join(f'{d}: {v:+.4f}' for d, v in sorted(r['e'].items())), flush=True)


# ---------- texts ----------

def ms_rows(pick=None):
    import arena2 as B
    S = B.ms()
    return rows_of(S['text'], S['shape'], pick)


def rows_of(text, shape, pick=None):
    import arena as A
    L = A.views(text, shape)[4]
    pages = {p: k for k, p in enumerate(dict.fromkeys(l['page'] for l in L))}
    return [dict(page=l['page'], words=l['words']) for l in L
            if pick is None or pick == l['lang'] or pick == pages[l['page']] % 2]


def with_ids(T, ids):
    it = iter(ids)
    return Text([dict(r, words=[T.types[next(it)] for _ in r['words']]) for r in T.rows], T.letters)


class Signs(dict):
    """A random sign of size s for every value of the chosen tables."""
    def __init__(self, rng, s, tables):
        self.rng, self.s, self.t = rng, s, tables

    def __missing__(self, k):
        v = self[k] = self.rng.choice((-self.s, self.s)) if k[0] in self.t else 0.0
        return v


def plant_glyphs(T, ids, rng, s):
    return T.sweep(ids, Weights(T, Signs(rng, s, (1, 2)), False), rng, 20)


def plant_inner(T, ids, rng, s):
    return T.sweep(ids, Weights(T, Signs(rng, s, (3, 4)), True), rng, 20)


def plant_pairs(T, ids, rng, p):
    """For 40 frequent words a fixed follower; with probability p it is brought from the same cell to stand next."""
    cell = {i: c for c in T.cells for i in c}
    f = Counter(T.ids)
    for x in [k for k, _ in sorted(f.items(), key=lambda t: (-t[1], t[0]))[:40]]:
        c = Counter()
        at = [i for i, v in enumerate(ids) if v == x and T.next[i] in cell]
        for i in at:
            c.update({ids[j] for j in cell[T.next[i]]})
        c = [y for y, _ in sorted(c.items(), key=lambda t: (-t[1], t[0])) if T.top[y] and not T.like(x, y)][:8]
        if not c:
            continue
        y = rng.choice(c)
        for i in at:
            j = T.next[i]
            src = [k for k in cell[j] if ids[k] == y and k != j]
            if ids[i] == x and src and rng.random() < p:
                k = rng.choice(src)
                ids[j], ids[k] = ids[k], ids[j]
    return ids


def plant_lines(T, ids, rng, s):
    """Every word type belongs to one of four groups; words of a group gather in lines, in no order."""
    g = [rng.randrange(4) for _ in T.types]
    cnt = defaultdict(int)
    for i, v in enumerate(ids):
        cnt[T.line[i], g[v]] += 1
    mv = T.moves()
    for _ in range(20 * len(mv) // 2):
        i, c = rng.choice(mv)
        j = rng.choice(c)
        a, b, x, y = g[ids[i]], g[ids[j]], T.line[i], T.line[j]
        if x != y and a != b:
            d = s * ((cnt[x, b] - cnt[x, a] + 1) + (cnt[y, a] - cnt[y, b] + 1))
            if d < 0 and rng.random() >= math.exp(d):
                continue
            cnt[x, a] -= 1
            cnt[x, b] += 1
            cnt[y, b] -= 1
            cnt[y, a] += 1
        ids[i], ids[j] = ids[j], ids[i]
    return ids


PLANTS = dict(g=(plant_glyphs, 1.3), m=(plant_inner, 0.5), l=(plant_lines, 0.9), p=(plant_pairs, 1.0))


def gate_job(a):
    tag, kinds, seed, scale = a[:4]
    T = Text(ms_rows(*a[4:]))
    rng = random.Random(seed)
    ids = T.shuffle(rng)
    for k in kinds:
        f, s = PLANTS[k]
        ids = f(T, ids, rng, s * scale)
    return tag, with_ids(T, ids).parts(seed + 1)


def pool_map(f, jobs):
    with multiprocessing.get_context('spawn').Pool(8) as pool:
        return list(pool.imap(f, jobs, chunksize=1))


def gates():
    jobs = []
    for s in (1, 2):
        jobs += [(f'Г0 ничего не заложено, {s}', '', 157100 + s, 1), (f'Г1 правило знаков, {s}', 'g', 157200 + s, 1),
                 (f'Г2 сгущение строки, {s}', 'l', 157300 + s, 1), (f'Г3 пары слов, {s}', 'p', 157400 + s, 1),
                 (f'Г4 правило середины, {s}', 'm', 157500 + s, 1), (f'Г5 знаки и пары, {s}', 'gp', 157600 + s, 0.7)]
    for tag, r in pool_map(gate_job, jobs):
        show(tag, r)


def power():
    """After the result: can the measure see pairs in a text as small as language A?"""
    for name, k, sc in (('ничего', '', 1), ('пары', 'p', 1), ('знаки', 'g', 1)):
        for lang in 'AB':
            rs = [r for _, r in pool_map(gate_job, [('', k, 157700 + s, sc, lang) for s in range(8)])]
            print(f'язык {lang}, заложено: {name:<7}' + '; '.join(
                f'{x} {statistics.mean(r[x] for r in rs):+.4f} ± {statistics.stdev(r[x] for r in rs):.4f}' for x in 'TGMLP')
                + f'; P > 0 у {sum(r["P"] > 0 for r in rs)} из 8', flush=True)


# ---------- the run ----------

SEEDS = (157001, 157002, 157003)
CANDS = [('gen', 'r2_23'), ('gen', 'r2_22'), ('gen', 'r2_24'), ('enc', 'r2_24'), ('enc', 'r2_11'), ('enc', 'r2_14'), ('enc', 'r2_21')]
REFS, SIZE = ('Цезарь', 'Данте', '«Декамерон»'), 34309
SETS = [('рукопись', None), ('рукопись, язык A', 'A'), ('рукопись, язык B', 'B'), ('рукопись, чётные страницы', 0),
        ('рукопись, нечётные страницы', 1)]


def reference(name):
    import units
    lines = {'Цезарь': lambda: units.chop([open('data/ref/latin.words', encoding='utf-8').read().split()]),
             'Данте': lambda: units.chapters('data/verse/dante.txt', True),
             '«Декамерон»': lambda: units.chop(units.chapters('data/verse/decameron.txt', True))}[name]()
    out, n = [], 0
    for r in WO.reference(lines).rows:
        if n + len(r['words']) > SIZE:
            break
        n += len(r['words'])
        out.append(r)
    return Text(out, True)


def real_job(a):
    kind, x, seed = a
    if kind == 'ms':
        T = Text(ms_rows(dict(SETS)[x]))
    elif kind == 'ref':
        T = reference(x)
    else:
        import arena2 as B
        text, _ = B.score(f'arena/{kind}/{x}/cand.py', 11, kind == 'enc', False, show=False)
        T = Text(rows_of(text, B.ms()['shape']))
    return a, T.parts(seed)


def average(rs):
    r = {k: statistics.mean(x[k] for x in rs) for k in ('T', 'G', 'M', 'L', 'P', 'z', 'zT', 'n')}
    r['n'] = int(r['n'])
    r['e'] = {d: statistics.mean(x['e'][d] for x in rs) for d in rs[0]['e']}
    return r


NAMES = dict(G='правило знаков', M='правило середины слова', L='сгущение строки', P='пары слов')


def main_source(r):
    k = max(NAMES, key=lambda k: r[k])
    return NAMES[k] if r[k] >= r['T'] / 2 else 'смешанное'


def real():
    jobs = [('ms', t, s) for t, _ in SETS for s in SEEDS] + [('ref', x, SEEDS[0]) for x in REFS] + [c + (SEEDS[0],) for c in CANDS]
    res = defaultdict(list)
    for (kind, x, _), r in pool_map(real_job, jobs):
        res[kind, x].append(r)
    R = {k: average(v) for k, v in res.items()}
    for (kind, x), r in R.items():
        show(x if kind in ('ms', 'ref') else f'{kind} {x}', r)
        print(f'    главный источник: {main_source(r) if r["zT"] > 3 else "остатка нет"}')
    m = R['ms', 'рукопись']
    print('\nрукопись по зёрнам: ' + '; '.join(' '.join(f'{k} {r[k]:+.4f}' for k in 'TGMLP') for r in res['ms', 'рукопись']))
    print('пары частых слов сверх всех правил (рукопись, зерно 1): ' + ', '.join(
        f'{a} {b} {n} при {e:.1f}' for a, b, n, e in res['ms', 'рукопись'][0]['best']))
    pairs = m['P'] >= 0.25 * m['T'] and m['P'] >= 0.012 and R['ms', 'рукопись, язык A']['P'] > 0 and R['ms', 'рукопись, язык B']['P'] > 0
    print(f'\nитог: главный источник — {main_source(m)}; настоящие пары слов — {"есть" if pairs else "не показаны"}')


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--power' in sys.argv:
        power()
    elif '--real' in sys.argv:
        real()
