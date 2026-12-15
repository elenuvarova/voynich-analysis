"""Section 159: is the order left over in language B (157) local, i.e. do pairs of neighbours come back on the same page?

Coincidences: two tokens of the same ordered pair of neighbours in two different lines. They are counted on the same page and on
different leaves, in the text and in draws of null 3 of 157 (page, place, edge glyphs, rules of glyphs). All words take part.
The same is counted for words 3-5 places apart: words that simply crowd in neighbouring lines bring such pairs back too.
  D_page = ln(near / its null) - ln(far / its null), same page, 1-3 lines apart;  D_leaf = the same between leaves
A copy of a recent piece of text gives D_page > 0 and D_leaf about 0; fixed pairs of words give both; crowding of words neither.

usage: python3 -I scripts/local_pairs.py --gates | --real | --book FILE.json [A|B]"""
import multiprocessing
import json
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_parts as O
from pair_transfer import leaf

DRAWS, SEED = 200, 159001
BANDS = ('1', '2-3', '4-8', '9+')


def band(d):
    return 0 if d == 1 else 1 if d <= 3 else 2 if d <= 8 else 3


def measure(T, seed=SEED):
    rng = random.Random(seed)
    page, lf = [T.rows[l]['page'] for l in T.line], [leaf(T.rows[l]['page']) for l in T.line]
    links = [T.links[1], [x for d in O.FAR for x in T.links[d]]]

    def count(ids):
        """[near, far] x [same page by distance in lines (4 bands), different leaves]"""
        out = []
        for ls in links:
            at = defaultdict(list)
            for i, j in ls:
                if not T.like(ids[i], ids[j]):
                    at[ids[i], ids[j]].append(i)
            c = [0] * 5
            for v in at.values():
                if len(v) < 2:
                    continue
                n = len(v)
                by = Counter(lf[i] for i in v)
                c[4] += (n * n - sum(x * x for x in by.values())) // 2
                for x in range(n):
                    for y in range(x + 1, n):
                        if page[v[x]] != page[v[y]]:
                            break
                        d = T.line[v[y]] - T.line[v[x]]
                        if d:
                            c[band(d)] += 1
            out += c
        return out

    W, ids = T.fit(rng, True)
    draws = []
    for _ in range(DRAWS):
        T.sweep(ids, W, rng, O.SWEEPS)
        draws.append(count(ids))
    obs, m = count(T.ids), [statistics.mean(x) for x in zip(*draws)]
    lg = lambda c, ix: math.log((sum(c[i] for i in ix) + .5) / (sum(m[i] for i in ix) + .5))

    def d(c):
        return [lg(c, (0, 1)) - lg(c, (5, 6)), lg(c, [4]) - lg(c, [9]), lg(c, (0, 1)), lg(c, (5, 6))] + [lg(c, [b]) for b in range(4)]
    o, null = d(obs), [d(c) for c in draws]
    z = [(x - statistics.mean(c)) / (statistics.pstdev(c) or 1) for x, c in zip(o, zip(*null))]
    return dict(D=o[0], zD=z[0], out=o[1], zout=z[1], near=o[2], far=o[3], bands=o[4:], zb=z[4:], n=len(T.w),
                obs=sum(obs[:2]), exp=sum(m[:2]), pairs=len(T.links[1]))



def verdict(r):
    if r['zD'] <= 3:
        return 'местного повтора нет'
    return 'местный' if r['D'] >= 2 * max(r['out'], 0) else 'общий'


def show(tag, r):
    print(f'{tag:<30} слов {r["n"]:>6}; повторов пары через 1-3 строки {r["obs"]} при {r["exp"]:.1f}; D_page {r["D"]:+.3f} (z {r["zD"]:.1f}), '
          f'D_leaf {r["out"]:+.3f} (z {r["zout"]:.1f}); соседи {r["near"]:+.3f}, дальние {r["far"]:+.3f}; через строк '
          + ', '.join(f'{b}: {x:+.2f} (z {z:.1f})' for b, x, z in zip(BANDS, r['bands'], r['zb']))
          + f' — {verdict(r)}' + (f'; P по 157 {r["P"]:+.4f}' if 'P' in r else ''), flush=True)


# ---------- gates ----------

def plant_copy(T, ids, rng, p):
    """After a word the continuation it had last time on this page (up to 10 lines back) is brought from the same cell."""
    cell = {i: c for c in T.cells for i in c}
    last = {}
    for i in range(len(ids)):
        j = T.next[i]
        if j < 0:
            continue
        k = (T.rows[T.line[i]]['page'], ids[i])
        if k in last and T.line[i] - T.line[last[k]] in range(1, 11) and j in cell and rng.random() < p:
            y = ids[T.next[last[k]]]
            src = [s for s in cell[j] if ids[s] == y and s > j]
            if src and ids[j] != y:
                s = rng.choice(src)
                ids[j], ids[s] = ids[s], ids[j]
        last[k] = i
    return ids


def plant_crowd(T, ids, rng, p):
    """Words come back within three lines, each on its own."""
    cell = {i: c for c in T.cells for i in c}
    for i in range(len(ids)):
        if i in cell and rng.random() < p:
            near = [k for k in cell[i] if 0 < T.line[i] - T.line[k] <= 3]
            if near:
                y = ids[rng.choice(near)]
                src = [s for s in cell[i] if ids[s] == y and T.line[s] > T.line[i] + 3]
                if src and ids[i] != y:
                    s = rng.choice(src)
                    ids[i], ids[s] = ids[s], ids[i]
    return ids


def gate_job(a):
    tag, kinds, seed, scale = a
    T = O.Text(O.ms_rows('B'))
    rng = random.Random(seed)
    ids = T.shuffle(rng)
    for k in kinds:
        if k in 'cr':
            ids = (plant_copy if k == 'c' else plant_crowd)(T, ids, rng, scale)
        else:
            f, s = O.PLANTS[k]
            ids = f(T, ids, rng, s * scale)
    U = O.with_ids(T, ids)
    r = measure(U, seed + 1)
    if kinds in ('', 'c', 'p'):
        r['P'] = U.parts(seed + 2)['P']
    return tag, r


def gates():
    jobs = []
    for s in (1, 2):
        for n, (name, k, sc) in enumerate((('ничего', '', 1), ('повтор куска, всегда', 'c', 1), ('повтор куска, через раз', 'c', .5), ('пары слов', 'p', .4),
                                           ('кучность слов', 'r', .7), ('правило знаков (G)', 'g', 1), ('правило середины (M)', 'm', 1),
                                           ('сгущение строки', 'l', .9))):
            jobs.append((f'{name}, {s}', k, 159100 + 10 * n + s, sc))
    for tag, r in O.pool_map(gate_job, jobs):
        show(tag, r)


# ---------- the run ----------

SEEDS, SIZE = (159001, 159002, 159003), 23078
TEXTS = [('ms', 'рукопись, язык B'), ('ms', 'рукопись, язык A'), ('ms', 'рукопись целиком')] + [('ref', x) for x in O.REFS] + [
    ('enc', 'r2_24'), ('gen', 'r2_23'), ('timm', 'генератор Тимма')]


def timm():
    """The first lines of a long run of Timm's generator, 29 lines to a page, two pages to a leaf."""
    rows, n = [], 0
    with open('data/gibberish/timm_4200_s19.txt', encoding='utf-8') as f:
        ls = [l.split() for l in f if l.strip() and not l.startswith('#')]
    for k, ws in enumerate(ls):
        n += len(ws)
        if n > SIZE:
            break
        rows.append(dict(page=f'f{k // 58 + 1}{"rv"[k // 29 % 2]}', words=ws))
    return O.Text(rows)


def book(path, lang):
    import arena2 as B
    with open(path, encoding='utf-8') as f:
        return O.Text(O.rows_of(json.load(f), B.ms()['shape'], lang))


def real_job(a):
    kind, x, seed = a
    if kind == 'ms':
        T = O.Text(O.ms_rows(x[-1] if x[-1] in 'AB' else None))
    elif kind == 'ref':
        O.SIZE = SIZE
        T = O.reference(x)
    elif kind == 'timm':
        T = timm()
    elif kind == 'book':
        T = book(*x)
    else:
        import arena2 as B
        text, _ = B.score(f'arena/{kind}/{x}/cand.py', 11, kind == 'enc', False, show=False)
        T = O.Text(O.rows_of(text, B.ms()['shape'], 'B'))
    return a, measure(T, seed)


def real():
    res = defaultdict(list)
    for (k, x, _), r in O.pool_map(real_job, [(k, x, s) for k, x in TEXTS for s in (SEEDS if k == 'ms' else SEEDS[:1])]):
        res[k, x].append(r)
    for (k, x), rs in res.items():
        r = dict(rs[0], **{f: statistics.mean(q[f] for q in rs) for f in ('D', 'zD', 'out', 'zout', 'near', 'far', 'exp')})
        for f in ('bands', 'zb'):
            r[f] = [statistics.mean(v) for v in zip(*(q[f] for q in rs))]
        show(x if k in ('ms', 'ref', 'timm') else f'{k} {x}', r)
        if x == 'рукопись, язык B':
            answer = verdict(r)
    print(f'\nитог (язык B): {answer}')


if __name__ == '__main__':
    a = sys.argv
    files = [os.path.abspath(f) for f in a if f.endswith('.json')]
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in a:
        gates()
    elif '--real' in a:
        real()
    elif '--book' in a:
        for (_, (f, _), _), r in O.pool_map(real_job, [('book', (f, 'A' if 'A' in a else 'B'), SEEDS[0]) for f in files]):
            show('/'.join(f.split('/')[-2:]), r)
