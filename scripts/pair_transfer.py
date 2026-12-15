"""Section 158: is the order left over in language B (157) pairs of words? Transfer between halves of the leaves.

Expected counts of every pair of frequent neighbours come from null 3 of 157 (page, place, edge glyphs, rules of glyphs learned
from pairs with a rare word; pairs of two frequent words are never seen by the fit). t = (observed - expected) / sqrt(expected).
SAME  the product of t in one half of the leaves and t of the same pair in the other half: above zero only if the excess
      belongs to the pair and not to chance
MATE3 the same product for a pair and all other pairs with the same three glyphs on each side of the space, rare words too,
      taken together in the other half; MATE2 the same with two glyphs. A rule that looks at the form of the word holds for
      the mates, a tie between two particular words does not.
FAR   SAME for words 3-5 places apart (the clustering of words in a line)
All are sums of t1 t2 over sums of sqrt(e1 e2), i.e. a mean squared relative excess, and can be compared with each other.
K = max(MATE3, MATE2) / SAME: near 1 for a rule of form, near 0 for pairs of words.
20 random halvings of the leaves; z against draws of null 3 that go through the same halvings.

usage: python3 -I scripts/pair_transfer.py --gates | --real"""
import multiprocessing
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_parts as O

SPLITS, DRAWS, MIN_E, SEED = 20, 200, 2.0, 158001


def leaf(page):
    m = re.match(r'f?\d+', str(page))
    return m[0] if m else str(page)


def transfer(T, seed=SEED):
    rng = random.Random(seed)
    lv = [leaf(T.rows[l]['page']) for l in T.line]
    leaves = sorted(set(lv))
    li = {x: k for k, x in enumerate(leaves)}
    lv = [li[x] for x in lv]
    links = [(0, i, j) for i, j in T.links[1]] + [(1, i, j) for d in O.FAR for i, j in T.links[d]]
    good = {}

    G = [O.WO.glyph(x, T.letters) for x in T.types]
    end = {n: [g[-n:] for g in G] for n in (2, 3)}
    start = {n: [g[:n] for g in G] for n in (2, 3)}
    nl = len(leaves)

    def count(ids):
        """(kind, ...) -> counts by leaf; kinds: 0 the pair, 1 the pair 3-5 apart, 2 / 3 all pairs with these glyphs"""
        c = {}
        for f, i, j in links:
            a, b = ids[i], ids[j]
            k = (a, b)
            if k not in good:
                good[k] = None if T.like(a, b) else T.top[a] and T.top[b]
            if good[k] is None:
                continue
            ks = [(f, a, b)] if good[k] else []
            if not f:
                ks += [(n, end[n][a], start[n][b]) for n in (2, 3)]
            for q in ks:
                if q not in c:
                    c[q] = [0] * nl
                c[q][lv[i]] += 1
        return c

    W, ids = T.fit(rng, True)
    draws = []
    for _ in range(DRAWS):
        T.sweep(ids, W, rng, O.SWEEPS)
        draws.append(count(ids))
    tot = {}
    for d in draws:
        for k, c in d.items():
            tot[k] = [x + y for x, y in zip(tot[k], c)] if k in tot else c
    ex = {k: [x / DRAWS for x in c] for k, c in tot.items()}
    keys = sorted(k for k, c in ex.items() if k[0] < 2 and sum(c) >= MIN_E)
    zero = [0] * nl
    mate = {n: [(k, (n, end[n][k[1]], start[n][k[2]])) for k in keys if k[0] == 0] for n in (2, 3)}
    halves = []
    for _ in range(SPLITS):
        h = list(range(nl))
        rng.shuffle(h)
        halves.append((h[:nl // 2], h[nl // 2:]))

    def half(c, k, h):
        v = c.get(k, zero)
        return sum(v[l] for l in h)

    E = [[{k: half(ex, k, s) for k in set(keys) | {m for n in (2, 3) for _, m in mate[n]}} for s in h] for h in halves]

    def stats(c):
        out = []
        for h, e in zip(halves, E):
            o = [{k: half(c, k, s) for k in e[0]} for s in h]
            num, den = [0.0] * 4, [0.0] * 4

            def add(i, o1, e1, o2, e2):
                # t1 t2 = (o1-e1)(o2-e2) / sqrt(e1 e2); a floor on e keeps tiny expectations from ruling the sum
                q = (max(e1, .25) * max(e2, .25)) ** .5
                num[i] += (o1 - e1) * (o2 - e2) / q
                den[i] += q
            for k in keys:
                add(k[0], o[0][k], e[0][k], o[1][k], e[1][k])
            for n in (2, 3):
                for k, m in mate[n]:
                    for x, y in ((0, 1), (1, 0)):
                        e2 = e[y][m] - e[y][k]
                        if e2 >= 1:
                            add(n, o[x][k], e[x][k], o[y][m] - o[y][k], e2)
            out.append([a / b if b else 0.0 for a, b in zip(num, den)])
        return [statistics.mean(x) for x in zip(*out)]

    obs = count(T.ids)
    o, null = stats(obs), [stats(d) for d in draws]
    z = [(x - statistics.mean(c)) / (statistics.pstdev(c) or 1) for x, c in zip(o, zip(*null))]
    pairs = [k for k in keys if k[0] == 0]
    best = sorted(((sum(obs.get(k, zero)) - sum(ex[k])) / sum(ex[k]) ** .5, k) for k in pairs)[::-1][:12]
    return dict(S=o[0], FAR=o[1], M2=o[2], M3=o[3], zS=z[0], zF=z[1], z2=z[2], z3=z[3], n=len(T.w), pairs=len(pairs), leaves=nl,
                best=[(T.types[k[1]], T.types[k[2]], sum(obs.get(k, zero)), sum(ex[k]), sum(x > 0 for x in obs.get(k, zero)))
                      for _, k in best])


MIN_S, LOW, HIGH = 0.07, 0.25, 0.5   # the floor: a rule of inner glyphs (M) leaks up to 0.045 on the gates


def nature(r):
    if r['zS'] <= 3 or r['S'] < MIN_S:
        return 'не повторяется'
    if r['FAR'] >= r['S'] / 2:
        return 'сгущение строки'
    k = max(r['M2'], r['M3']) / r['S']
    return 'пары слов' if k <= LOW else 'правило формы' if k >= HIGH else 'не различить'



def show(tag, r):
    print(f'{tag:<32} слов {r["n"]:>6}, листов {r["leaves"]:>3}, пар {r["pairs"]:>4}: SAME {r["S"]:+.4f} (z {r["zS"]:.1f}), MATE3 {r["M3"]:+.4f} '
          f'(z {r["z3"]:.1f}), MATE2 {r["M2"]:+.4f} (z {r["z2"]:.1f}), K {max(r["M2"], r["M3"]) / r["S"]:.2f}; FAR {r["FAR"]:+.4f} (z {r["zF"]:.1f})'
          f' — {nature(r)}' + (f'; P по 157 {r["P"]:+.4f}' if 'P' in r else ''), flush=True)


# ---------- gates ----------

class Form(dict):
    """A rule of form outside the features of null 3: a random sign for (last three glyphs, first three glyphs)."""
    def __init__(self, T, rng, s, n=3):
        self.T, self.rng, self.s, self.n, self.sign = T, rng, s, n, {}

    def __missing__(self, k):
        a, b = divmod(k, self.T.N)
        g = lambda x: O.WO.glyph(self.T.types[x], self.T.letters)
        q = (g(a)[-self.n:], g(b)[:self.n])
        if q not in self.sign:
            self.sign[q] = self.rng.choice((-self.s, self.s))
        v = self[k] = self.sign[q]
        return v


def gate_job(a):
    tag, kinds, seed, scale = a
    T = O.Text(O.ms_rows('B'))
    rng = random.Random(seed)
    ids = T.shuffle(rng)
    for k in kinds:
        if k == 'f':
            ids = T.sweep(ids, Form(T, rng, 1.2 * scale), rng, 20)
        else:
            f, s = O.PLANTS[k]
            ids = f(T, ids, rng, s * scale)
    U = O.with_ids(T, ids)
    r = transfer(U, seed + 1)
    if 'p' in kinds or not kinds:
        r['P'] = U.parts(seed + 2)['P']
    return tag, r


def gates():
    jobs = []
    for s in (1, 2):
        for n, (name, k, sc) in enumerate((('ничего', '', 1), ('пары слов', 'p', .4), ('пары слабее', 'p', .25), ('правило трёх знаков', 'f', 1),
                                           ('правило знаков (G)', 'g', 1), ('правило середины (M)', 'm', 1),
                                           ('сгущение строки', 'l', .9), ('пары и правило трёх', 'fp', .6))):
            jobs.append((f'{name}, {s}', k, 158100 + 10 * n + s, sc))
    for tag, r in O.pool_map(gate_job, jobs):
        show(tag, r)


# ---------- the run ----------

SEEDS, SIZE = (158001, 158002, 158003), 23078
TEXTS = [('ms', 'рукопись, язык B'), ('ms', 'рукопись целиком')] + [('ref', x) for x in O.REFS] + [
    ('enc', 'r2_24'), ('enc', 'r2_14'), ('enc', 'r2_21'), ('gen', 'r2_23')]


def real_job(a):
    kind, x, seed = a
    if kind == 'ms':
        T = O.Text(O.ms_rows('B' if x.endswith('B') else None))
    elif kind == 'ref':
        O.SIZE = SIZE
        T = O.reference(x)
    else:
        import arena2 as B
        text, _ = B.score(f'arena/{kind}/{x}/cand.py', 11, kind == 'enc', False, show=False)
        T = O.Text(O.rows_of(text, B.ms()['shape'], 'B'))
    return a, transfer(T, seed)


def real():
    jobs = [('ms', x, s) for k, x in TEXTS if k == 'ms' for s in SEEDS] + [(k, x, SEEDS[0]) for k, x in TEXTS if k != 'ms']
    res = defaultdict(list)
    for (k, x, _), r in O.pool_map(real_job, jobs):
        res[k, x].append(r)
    for (k, x), rs in res.items():
        r = dict(rs[0], **{f: statistics.mean(q[f] for q in rs) for f in ('S', 'FAR', 'M2', 'M3', 'zS', 'zF', 'z2', 'z3')})
        show(x if k in ('ms', 'ref') else f'{k} {x}', r)
        if k == 'ms':
            print('    по зёрнам SAME: ' + ', '.join(f'{q["S"]:+.4f}' for q in rs))
            print('    пары: ' + ', '.join(f'{a} {b} {n} при {e:.1f} ({l} л.)' for a, b, n, e, l in rs[0]['best']))
        if x == 'рукопись, язык B':
            verdict = nature(r)
    print(f'\nитог (язык B): {verdict}')


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
