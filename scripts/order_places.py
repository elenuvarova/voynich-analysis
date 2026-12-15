"""Section 161: is the word order beyond the edge glyph (157) one set of habits for the whole book, or does it change from part to part?

Features of a pair of neighbours are those of null 3 of 157: (last two glyphs, first), (last, first two), the two lengths, every pair
of inner glyphs. r = observed - expected count of a feature in a piece of text; expected from shuffles inside page x place in line x
edge glyphs (null 1 of 157). For two pieces u, v the agreement is the sum over features of r_u r_v / E over the sum of e_u e_v / E
(E = the expected count in the whole text), i.e. a mean product of relative excesses; chance gives zero.
LEAF   odd lines against even lines of the same leaf
PART   different bifolia of the same part
OTHER  different parts
D1 = PART - OTHER, D2 = LEAF - PART. Both are compared with texts drawn from one set of weights for all parts, fitted to the same
text: words stay on their pages, so that a difference in vocabulary is already in the comparison.
Own share = (D1 - D1 under one set of rules) / PART.

usage: python3 -I scripts/order_places.py --gates | --real | --rules"""
import multiprocessing
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_parts as O
from pair_transfer import Form, leaf

DRAWS, MIN_E = 120, 5.0
KINDS = ('LEAF', 'PART', 'OTHER')


class Text(O.Text):
    """The fit of 157 without its ban on pairs of two frequent words: here the weights are the model, not a control."""
    def table(self, ids, full):
        c = Counter()
        for (a, b), n in Counter((ids[i], ids[j]) for i, j in self.links[1]).items():
            if not self.like(a, b):
                for k in self.keys(a, b, full):
                    c[k] += n
        return c


def measure(rows, seed, letters=False):
    """rows carry leaf, bif, part."""
    T, rng = Text(rows, letters), random.Random(seed)
    units = sorted({(r['part'], r['bif'], r['leaf'], r['odd']) for r in rows})
    ui = {u: k for k, u in enumerate(units)}
    lu = [ui[r['part'], r['bif'], r['leaf'], r['odd']] for r in rows]
    links = [(i, j, lu[T.line[i]]) for i, j in T.links[1]]
    memo = {}

    def count(ids):
        c = defaultdict(lambda: [0] * len(units))
        for i, j, u in links:
            k = (ids[i], ids[j])
            if k not in memo:
                memo[k] = () if T.like(*k) else T.keys(*k, True)
            for f in memo[k]:
                c[f][u] += 1
        return c

    shuf, tot = [], {}
    for _ in range(DRAWS):
        c = count(T.shuffle(rng))
        shuf.append(c)
        for f, v in c.items():
            tot[f] = [x + y for x, y in zip(tot[f], v)] if f in tot else v
    ex = {f: [x / DRAWS for x in v] for f, v in tot.items() if sum(v) >= MIN_E * DRAWS}
    group = {g: [ui_[:g] for ui_ in units] for g in (1, 2, 3)}

    def products(v):
        """Sums of v_u v_w over pairs of units: the same leaf, other bifolia of the part, other parts."""
        s = {}
        for g in (1, 2, 3):
            t = defaultdict(float)
            for k, x in zip(group[g], v):
                t[k] += x
            s[g] = sum(x * x for x in t.values())
        return (s[3] - sum(x * x for x in v)) / 2, (s[1] - s[2]) / 2, (sum(v) ** 2 - s[1]) / 2

    den = {}
    for f, e in ex.items():
        den[f] = [x / sum(e) for x in products(e)]
    sets = {'все': (1, 2, 3, 4), 'G': (1, 2), 'M': (3, 4)}
    D = {s: [sum(d[k] for f, d in den.items() if f[0] in t) or 1 for k in range(3)] for s, t in sets.items()}
    zero = [0] * len(units)

    def stat(c):
        num = {s: [0.0] * 3 for s in sets}
        for f, e in ex.items():
            p = products([x - y for x, y in zip(c.get(f, zero), e)])
            for s, t in sets.items():
                if f[0] in t:
                    for k in range(3):
                        num[s][k] += p[k] / sum(e)
        return {s: [a / b for a, b in zip(num[s], D[s])] for s in sets}

    null = [stat(c) for c in shuf]
    mean, sd = statistics.mean, statistics.pstdev
    base = {s: [mean(n[s][k] for n in null) for k in range(3)] for s in sets}
    o = stat(count(T.ids))
    W, ids = T.fit(rng, True)
    one = []
    for _ in range(DRAWS):
        T.sweep(ids, W, rng, O.SWEEPS)
        one.append(stat(count(ids)))
    r = dict(n=len(T.w), parts=Counter(x['part'] for x in rows for _ in x['words']))
    for s in sets:
        R = [o[s][k] - base[s][k] for k in range(3)]
        H = [[n[s][k] - base[s][k] for n in one] for k in range(3)]
        q = dict(R=R, z=[R[k] / sd(n[s][k] for n in null) for k in range(3)], H=[mean(h) for h in H])
        for name, a, b in (('D1', 1, 2), ('D2', 0, 1)):
            h = [x - y for x, y in zip(H[a], H[b])]
            q[name], q[name + 'H'], q['z' + name] = R[a] - R[b], mean(h), (R[a] - R[b] - mean(h)) / sd(h)
        r[s] = q
    return r


SEE, DIFF, LOW, HIGH = 3.0, 3.0, 0.25, 0.6   # a shared rule finer than the features leaves up to 0.21 on the gates


def own(q):
    """Share of the agreement inside a part that other parts do not have, beyond what one set of rules gives."""
    return (q['D1'] - q['D1H']) / q['R'][1]


def verdict(r, s='все'):
    q = r[s]
    if max(q['z'][1:]) <= SEE:
        return 'внутри листа' if q['z'][0] > SEE and q['zD2'] > DIFF else 'не видно'
    if q['zD1'] <= DIFF or own(q) < LOW:
        return 'одни на все части'
    return 'свои у каждой части' if own(q) >= HIGH else 'общие и свои'


def show(tag, r):
    print(f'{tag}: слов {r["n"]} (' + ', '.join(f'{k} {v}' for k, v in sorted(r['parts'].items())) + f') — {verdict(r)}')
    for s in ('все', 'G', 'M'):
        q = r[s]
        print(f'    {s:<4}' + '; '.join(f'{k} {a:+.4f} (z {z:.1f}; при одних правилах {h:+.4f})' for k, a, z, h in zip(KINDS, q['R'], q['z'], q['H']))
              + ''.join(f'; {d} {q[d]:+.4f} при {q[d + "H"]:+.4f} (z {q["z" + d]:.1f})' for d in ('D1', 'D2')) + (f'; доля своего {own(q):.0%}' if q['z'][1] > SEE else ''), flush=True)


# ---------- texts ----------

def ms_rows(lang=None, by='section', only=None):
    import json
    meta = {p['page']: p['meta'] for p in json.load(open('data/pages.json'))}
    import arena as A
    import arena2 as B
    S = B.ms()
    out, seen = [], Counter()
    for l in A.views(S['text'], S['shape'])[4]:
        m = meta[l['page']]
        if lang and l['lang'] != lang or only and m['I'] != only:
            continue
        part = {'section': m['I'], 'lang': l['lang'], 'quire': m['Q']}[by]
        seen[l['page']] += 1
        out.append(dict(page=l['page'], words=l['words'], leaf=leaf(l['page']), bif=m.get('Q', '') + m.get('B', ''), part=part,
                        odd=seen[l['page']] % 2))
    size = Counter(r['part'] for r in out for _ in r['words'])
    return [r for r in out if size[r['part']] >= 1000]


def ref_rows(name, size=23078, parts=3):
    O.SIZE = size
    rows = O.reference(name).rows
    pages = list(dict.fromkeys(r['page'] for r in rows))
    k = {p: i for i, p in enumerate(pages)}
    seen, out = Counter(), []
    for r in rows:
        i = k[r['page']]
        seen[i] += 1
        out.append(dict(r, leaf=i // 2, bif=i // 4, part=i // 4 * parts // (len(pages) // 4 + 1), odd=seen[i] % 2))
    return out


# ---------- gates ----------

class Both(dict):
    """Signs shared by all parts and / or signs of this part."""
    def __init__(self, *signs):
        self.signs = signs

    def __missing__(self, k):
        v = self[k] = sum(s[k] for s in self.signs)
        return v


TABLES = dict(g=((1, 2), 1.3), m=((3, 4), 0.5))


def signs(rng, kinds, scale):
    return [O.Signs(rng, TABLES[k][1] * scale, TABLES[k][0]) for k in kinds]


def gate_job(a):
    """common / own: kinds of rules shared by the book / drawn anew for every value of `by`; odd: a plant of 157 or 158."""
    tag, common, own, by, scale, seed, odd = a
    rows, rng = ms_rows('B'), random.Random(seed)
    T = O.Text(rows)
    ids = T.shuffle(rng)
    if common or own:
        shared, cells = signs(rng, common, scale), T.cells
        for k in sorted({r[by] for r in rows}):
            T.cells = [c for c in cells if rows[T.line[c[0]]][by] == k]
            T.sweep(ids, O.Weights(T, Both(*shared, *signs(rng, own, scale)), True), rng, 20)
        T.cells = cells
    if odd == 'f':
        T.sweep(ids, Form(T, rng, 1.2), rng, 20)
    elif odd:
        f, s = O.PLANTS[odd]
        ids = f(T, ids, rng, s * scale)
    it = iter(ids)
    rows = [dict(r, words=[T.types[next(it)] for _ in r['words']]) for r in rows]
    U = O.Text(rows)
    t = U.mi(U.ids, 1) - statistics.mean(U.mi(U.shuffle(rng), 1) for _ in range(20))
    return f'{tag}, T {t:+.4f}', measure(rows, seed + 1)


def gates():
    jobs = []
    for s in (1, 2):
        for n, (tag, c, o, by, sc, odd) in enumerate((
                ('ничего', '', '', 'part', 1, ''), ('одни правила', 'gm', '', 'part', .5, ''), ('одни правила, слабее', 'gm', '', 'part', .3, ''),
                ('свои правила', '', 'gm', 'part', .5, ''), ('свои правила, слабее', '', 'gm', 'part', .3, ''),
                ('общие и свои поровну', 'gm', 'gm', 'part', .4, ''), ('свои у каждого листа', '', 'gm', 'leaf', .5, ''),
                ('одно правило трёх знаков', '', '', 'part', 1, 'f'), ('одни пары слов', '', '', 'part', .5, 'p'),
                ('сгущение строки', '', '', 'part', .9, 'l'))):
            jobs.append((f'{tag}, {s}', c, o, by, sc, 161300 + 10 * n + s, odd))
    for tag, r in O.pool_map(gate_job, jobs):
        show(tag, r)


# ---------- the run ----------

SEEDS = (161001, 161002, 161003)
MS = {'язык B по темам': dict(lang='B'), 'язык A по темам': dict(lang='A'), 'языки A и B': dict(by='lang'),
      'травник, языки A и B': dict(by='lang', only='H'), 'травник A по тетрадям': dict(lang='A', by='quire', only='H')}


def real_job(a):
    name, seed = a
    return a, measure(ms_rows(**MS[name]), seed) if name in MS else measure(ref_rows(name), seed, True)


def real():
    res = defaultdict(list)
    for (name, _), r in O.pool_map(real_job, [(n, s) for n in MS for s in SEEDS] + [(n, SEEDS[0]) for n in O.REFS]):
        res[name].append(r)
    for name, rs in res.items():
        r = dict(rs[0])
        for s in ('все', 'G', 'M'):
            r[s] = {k: [statistics.mean(x) for x in zip(*(q[s][k] for q in rs))] if isinstance(v, list) else statistics.mean(q[s][k] for q in rs)
                    for k, v in rs[0][s].items()}
        show(name, r)
        if len(rs) > 1:
            print('    по зёрнам: ' + ', '.join(f'{verdict(q)} (zD1 {q["все"]["zD1"]:.1f})' for q in rs))
        if name == 'язык B по темам':
            v = verdict(r)
    print(f'\nитог (язык B по темам): {v}')


def rules():
    """After the result: the strongest features of the whole book and their observed / expected ratio in every part
    and for words three places apart in the line, where a rule of neighbours does not act."""
    rows = ms_rows()
    for r in rows:
        r['part'] = ('A ' if r['page'] in LANG_A else 'B ') + r['part']
    size = Counter(r['part'] for r in rows for _ in r['words'])
    T, rng = Text(rows), random.Random(SEEDS[0])

    def count(ids):
        c = Counter()
        for i, j in T.links[1]:
            if not T.like(ids[i], ids[j]):
                for f in T.keys(ids[i], ids[j], True):
                    c[f, rows[T.line[i]]['part']] += 1
        for i, j in T.links[3]:
            if not T.like(ids[i], ids[j]):
                for f in T.keys(ids[i], ids[j], True):
                    c[f, 'far'] += 1
        return c
    obs, ds = count(T.ids), [count(T.shuffle(rng)) for _ in range(300)]
    parts = [p for p in sorted(size) if size[p] >= 2000]
    allp = sorted(size)
    names = {1: lambda f: f'..{T.l2n[f[1]][0] if len(T.l2n[f[1]]) > 1 else "^"}{T.l2n[f[1]][-1]} {f[2]}..',
             2: lambda f: f'..{f[1]} {"".join(T.f2n[f[2]])}..', 3: lambda f: f'длины {f[1]} и {f[2]}',
             4: lambda f: f'внутри {f[1] or "—"} и {f[2] or "—"}'}
    out = []
    for f in {k[0] for k in obs}:
        s = [sum(d[f, p] for p in allp) for d in ds]
        e, sd, o = statistics.mean(s), statistics.pstdev(s), sum(obs[f, p] for p in allp)
        if e >= 40:
            out.append(((o - e) / sd, f, o, e))
    out.sort(reverse=True)
    n = sum(abs(x[0]) > 4 for x in out)
    print(f'признаков с ожиданием от 40: {len(out)}; отклонились больше чем на 4 сигмы: {n}')
    same = tot = 0
    near = []
    for z, f, o, e in sorted(out, key=lambda x: -abs(x[0]))[:n]:
        rs = []
        for p in parts:
            ep = statistics.mean(d[f, p] for d in ds)
            rs.append((p, obs[f, p] / ep if ep >= 10 else None))
            if ep >= 10:
                tot += 1
                same += (obs[f, p] > ep) == (z > 0)
        fs = [d[f, 'far'] for d in ds]
        fr, fz = obs[f, 'far'] / statistics.mean(fs), (obs[f, 'far'] - statistics.mean(fs)) / statistics.pstdev(fs)
        near.append((fr - 1) / (o / e - 1) < 1 / 3)
        print(f'{names[f[0]](f):<22} через два слова ×{fr:.2f} (z {fz:+.1f}){" " if near[-1] else "*"} {o:>5} при {e:>7.1f} (×{o / e:.2f}, z {z:+.1f})  ' + '  '.join(f'{p} ' + (f'{x:.2f}' if x else '—') for p, x in rs))
    print(f'* — через два слова остаётся не меньше трети отклонения: {near.count(False)} из {len(near)} (сгущение в строке, а не правило соседей)')
    print(f'знак отклонения в части тот же, что в книге: {same} из {tot}')


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
    elif '--rules' in sys.argv:
        LANG_A = {r['page'] for r in ms_rows(lang='A', by='lang')}
        rules()
