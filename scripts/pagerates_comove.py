"""Section 32, steps 1a and 1b. Which frequent words rise and fall together from page to page, and can merging
look-alike glyphs give the manuscript the flat core of frequent units that prose has?

1a. Pairs of units with >= 50 tokens, classed by how they differ (glyphs for EVA: ch, sh, cth, ckh, cph, cfh count as
    one; letters for other texts): one edit at the start / inside / at the end; distance >= 2 and sharing the first
    two glyphs only, the last two only, both, or neither the first nor the last glyph. Per class: G = sum B0_uv /
    sum D0_uv (pagecov.py) and the share of the pair's own variation, sum B0_uv / sum D0_uv sqrt(g0_u g0_v);
    null SD of G from shuffles within strata, 95 % interval of the share from a block bootstrap over pages.
1b. Pre-registered merges of look-alike glyphs (list MERGES). Decisive: G of the pairs of frequent words that a merge
    joins. Spellings of one flat word push each other out (G < 0) and only then can a merge give a flat unit; words
    that rise and fall together (G > 0) cannot. (A first design compared the merged top 31 with random merges of
    matched size; its known-answer test failed - random merges flatten as much - so it was dropped.)
    Descriptive: units with 150+ tokens, coverage and median sigma of the top 31, flat units after the merge.

usage: python3 -I scripts/pagerates_comove.py --selftest
       python3 -I scripts/pagerates_comove.py [--text voynich|voynich-slh|voynich-inner|caesar|boccaccio|...]
       [--merges] [--nshuf N] [--nboot N]
"""
import math
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import units as un

MIN_TOK = 50


# ---------- pair classes ----------

def edit1_pos(a, b):
    """Position class of a single edit between glyph lists a and b, or None if the distance is not 1."""
    if a == b:
        return None
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return None
    if la == lb:
        diff = [i for i in range(la) if a[i] != b[i]]
        if len(diff) != 1:
            return None
        i, n = diff[0], la
    else:
        s, l = (a, b) if la < lb else (b, a)
        i = 0
        while i < len(s) and s[i] == l[i]:
            i += 1
        if s[i:] != l[i + 1:]:
            return None
        n = len(l)
    return 'одна правка: начало' if i == 0 else ('одна правка: конец' if i == n - 1 else 'одна правка: внутри')


CLASSES = ['одна правка: начало', 'одна правка: внутри', 'одна правка: конец', 'общие 2 первых знака',
           'общие 2 последних знака', 'общие начало и конец', 'только первый или последний знак',
           'ничего общего (ни первого, ни последнего знака)']


def pair_class(a, b):
    e = edit1_pos(a, b)
    if e:
        return e
    s2, e2 = a[:2] == b[:2], a[-2:] == b[-2:]
    if s2 and e2:
        return 'общие начало и конец'
    if s2:
        return 'общие 2 первых знака'
    if e2:
        return 'общие 2 последних знака'
    if a[0] == b[0] or a[-1] == b[-1]:
        return 'только первый или последний знак'
    return 'ничего общего (ни первого, ни последнего знака)'


# ---------- 1a ----------

def comove(pages, split, extra=None, n_shuf=100, n_boot=200, seed=3202, label=''):
    """Class table for one text. split: token -> list of glyphs. extra: dict name -> predicate(a, b) on glyph lists
    for additional classes (e.g. Latin lemma proxy); pairs may belong to one extra class besides their main class."""
    T = pc.Text(pages)
    units = T.band(MIN_TOK)
    gl = {u: split(u) for u in units}
    vec = {u: T.vec(u) for u in units}
    g0 = {u: T.self_m(u, vec=vec[u])[0] / T.self_m(u, vec=vec[u])[1] for u in units}
    cls = defaultdict(list)
    for i, u in enumerate(units):
        for v in units[i + 1:]:
            cls[pair_class(gl[u], gl[v])].append((u, v))
            for name, pred in (extra or {}).items():
                if pred(gl[u], gl[v]):
                    cls[name].append((u, v))
    names = [c for c in CLASSES if cls.get(c)] + [c for c in (extra or {}) if cls.get(c)]

    # per-class, per-stratum, per-page terms (for totals and the page bootstrap)
    def class_terms(T_, vec_, pairs):
        b = [[0.0] * s['m'] for s in T_.strata]
        d = [[0.0] * s['m'] for s in T_.strata]
        v = [[0.0] * s['m'] for s in T_.strata]
        for u, w in pairs:
            own = math.sqrt(max(g0[u], 0.0) * max(g0[w], 0.0))
            for si, (s, (Cu, yu, du), (Cw, yw, dw)) in enumerate(zip(T_.strata, vec_[u], vec_[w])):
                if Cu == 0 or Cw == 0:
                    continue
                k = 1.0 / (2.0 * (s['N'] - 1.0))
                bs, ds, vs = b[si], d[si], v[si]
                for t, p in enumerate(s['ps']):
                    bs[t] += du[t] * dw[t] + (yu[t] * Cw + yw[t] * Cu) * (1.0 - p) * k
                    dd = Cu * Cw * p * p
                    ds[t] += dd; vs[t] += dd * own
        return b, d, v

    terms = {c: class_terms(T, vec, cls[c]) for c in names}
    tot = lambda x: sum(map(sum, x))
    G = {c: tot(terms[c][0]) / tot(terms[c][1]) for c in names}
    share = {c: tot(terms[c][0]) / tot(terms[c][2]) if tot(terms[c][2]) > 0 else float('nan') for c in names}

    # null: shuffles within strata (denominators do not change)
    rng = random.Random(seed)
    nullG = defaultdict(list)
    for _ in range(n_shuf):
        Ts = pc.Text(pc.shuffled(T.pages, rng))
        vs = {u: Ts.vec(u) for u in units}
        for c in names:
            num = 0.0
            for u, w in cls[c]:
                num += Ts.cross_m(vs[u], vs[w])[0]
            nullG[c].append(num / tot(terms[c][1]))

    # circular block bootstrap over pages within strata (as pagerates.py, L = 5)
    rng = random.Random(seed + 1)
    boot = defaultdict(list)
    for _ in range(n_boot):
        mult = []
        for s in T.strata:
            m = s['m']; lb = min(5, m); pm = [0] * m; drawn = 0
            while drawn < m:
                st = rng.randrange(m)
                for off in range(lb):
                    if drawn < m:
                        pm[(st + off) % m] += 1; drawn += 1
            mult.append(pm)
        for c in names:
            b, _, v = terms[c]
            nb_ = sum(x * y for bs, ms in zip(b, mult) for x, y in zip(bs, ms))
            nv = sum(x * y for vs_, ms in zip(v, mult) for x, y in zip(vs_, ms))
            if nv > 0:
                boot[c].append(nb_ / nv)

    print(f'\n-- {label}: единиц с {MIN_TOK}+ вхождениями {len(units)}, пар {len(units) * (len(units) - 1) // 2}, '
          f'слоёв {len(T.strata)}, страниц {sum(s["m"] for s in T.strata)}')
    print(f"  {'класс пары':50s} {'пар':>5s}  {'G':>7s} {'SD нуля':>8s} {'z':>6s}  {'доля общего':>11s} {'95 % ДИ':>15s}")
    out = {}
    for c in names:
        sd = statistics.pstdev(nullG[c]); mu = statistics.mean(nullG[c])
        lo, hi = pc_q(boot[c], 0.025), pc_q(boot[c], 0.975)
        z = (G[c] - mu) / sd if sd > 0 else float('nan')
        print(f'  {c:50s} {len(cls[c]):5d}  {G[c]:+7.3f} {sd:8.3f} {z:+6.1f}  {share[c]:+11.2f} '
              f'[{lo:+.2f}…{hi:+.2f}]')
        out[c] = dict(n=len(cls[c]), G=G[c], sd=sd, z=z, share=share[c], ci=(lo, hi))
    return out


def pc_q(xs, p):
    if not xs:
        return float('nan')
    s = sorted(xs); i = p * (len(s) - 1); lo = int(i); hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


# ---------- 1b ----------

def _sub(pat, rep):
    r = re.compile(pat)
    return lambda w: r.sub(rep, w)


def _chain(*fs):
    def f(w):
        for g in fs:
            w = g(w)
        return w
    return f


# Pre-registered list (section 32): glyph pairs that look alike or are said to alternate in the literature.
MERGES = [
    ('k = t', _sub('k', 't')),
    ('p = f', _sub('f', 'p')),
    ('все стойки k t p f', _sub('[tpf]', 'k')),
    ('скамьи cth ckh cph cfh', _sub('c[kpf]h', 'cth')),
    ('ch = sh', _sub('sh', 'ch')),
    ('e = ee = eee', _sub('e+', 'e')),
    ('i = ii = iii', _sub('i+', 'i')),
    ('a = o', _sub('a', 'o')),
    ('q- = без q', _sub('^q', '')),
    ('y- = o- в начале', _sub('^y', 'o')),
    ('d- = без d в начале', _sub('^d(?=.)', '')),
    ('конечные l = r', _sub('l$', 'r')),
    ('конечные m = r', _sub('m$', 'r')),
    ('конечные n = r', _sub('n$', 'r')),
    ('конечные l = r = m = n', _sub('[lmn]$', 'r')),
    ('-dy = -y', _sub('dy$', 'y')),
    ('-ey = -y', _sub('e+y$', 'y')),
    ('r = s', _sub('s', 'r')),
    ('d = s', _sub('s', 'd')),
    ('o = y', _sub('y', 'o')),
    ('минимы: e-ряды и i-ряды', _chain(_sub('e+', 'e'), _sub('i+', 'i'))),
    ('петли: a = o, k = t, p = f', _chain(_sub('a', 'o'), _sub('k', 't'), _sub('f', 'p'))),
    ('все стойки и скамьи', _chain(_sub('c[kpf]h', 'cth'), _sub('[tpf]', 'k'))),
    ('все графические вместе', _chain(_sub('c[kpf]h', 'cth'), _sub('[tpf]', 'k'), _sub('sh', 'ch'),
                                      _sub('e+', 'e'), _sub('i+', 'i'), _sub('a', 'o'), _sub('[lmn]$', 'r'))),
]


class MergeLab:
    """Fast top-31 statistics after merging groups of types: per-type count vectors are summed, nothing recounted."""

    def __init__(self, T, min_type=2):
        self.T = T
        self.types = sorted((u for u, c in T.tot.items() if c >= min_type), key=lambda u: (-T.tot[u], u))
        self.rank = {u: i for i, u in enumerate(self.types)}
        self.vec = {}

    def v(self, u):
        if u not in self.vec:
            self.vec[u] = [[c[u] for c in s['cnt']] for s in self.T.strata]
        return self.vec[u]

    def g0_sd(self, ys_list):
        B0 = D0 = num = 0.0
        for s, ys in zip(self.T.strata, ys_list):
            C = sum(ys)
            if C < 2:
                continue
            N, ps = s['N'], s['ps']; fpc = (N - C) / (N - 1.0)
            B0 += sum((y - C * p) ** 2 - y * (1.0 - p) * fpc for y, p in zip(ys, ps))
            D0 += C * (C - 1) * s['sp2']; num += 2.0 * C * C * s['sp2']
        return (B0 / D0, math.sqrt(num) / D0) if D0 > 0 else (float('nan'), float('nan'))

    def stats(self, groups, k=31):
        """groups: list of lists of types merged into one unit each. Returns (n150, coverage, median sigma, n_flat)."""
        merged = set(t for g in groups for t in g)
        cand = [(self.T.tot[u], (u,)) for u in self.types[:400] if u not in merged]
        cand += [(sum(self.T.tot[t] for t in g), tuple(g)) for g in groups]
        cand.sort(key=lambda x: -x[0])
        n150 = sum(1 for c, _ in cand if c >= 150)
        top = cand[:k]
        tot = sum(self.T.tot.values())
        sig, flat = [], 0
        for c, g in top:
            ys = [list(map(sum, zip(*[self.v(t)[si] for t in g]))) for si in range(len(self.T.strata))]
            g0, sd = self.g0_sd(ys)
            sig.append(pc.sigma_of(g0)); flat += g0 < 2 * sd
        return n150, sum(c for c, _ in top) / tot, statistics.median(sig), flat

    def groups_of(self, f):
        by = defaultdict(list)
        for u in self.types:
            by[f(u)].append(u)
        return [g for g in by.values() if len(g) >= 2]


def merges(pages, n_shuf=100, seed=3203, label='', merge_list=None):
    """For every merge: the merged groups; G and the share of own variation of the pairs inside the groups among
    units with 50+ tokens (negative = the merged words push each other out page by page, as spellings of one flat
    word would; positive = they rise and fall together, and the merge cannot give a flat unit); z against shuffles
    within strata; after the merge: units 150+, coverage of the top 31, median sigma of the top 31, flat units
    (z < 2, Poisson null SD)."""
    merge_list = merge_list or MERGES
    T = pc.Text(pages)
    lab = MergeLab(T)
    base = lab.stats([])
    units = set(T.band(MIN_TOK))
    vec = {u: T.vec(u) for u in sorted(units)}
    g0 = {u: T.self_m(u, vec=vec[u])[0] / T.self_m(u, vec=vec[u])[1] for u in vec}
    plan = []
    for name, f in merge_list:
        groups = lab.groups_of(f)
        prs = [(u, v) for g in groups for a, u in enumerate(g) for v in g[a + 1:] if u in units and v in units]
        plan.append((name, groups, prs))
    obs = {}
    for name, _, prs in plan:
        B = D = V = 0.0
        for u, v in prs:
            b, d, _, _ = T.cross_m(vec[u], vec[v])
            B += b; D += d; V += d * math.sqrt(max(g0[u], 0.0) * max(g0[v], 0.0))
        obs[name] = (B, D, V)
    rng = random.Random(seed)
    null = defaultdict(list)
    for _ in range(n_shuf):
        Ts = pc.Text(pc.shuffled(T.pages, rng))
        vs = {}
        for name, _, prs in plan:
            if not prs:
                continue
            B = 0.0
            for u, v in prs:
                for x in (u, v):
                    if x not in vs:
                        vs[x] = Ts.vec(x)
                B += Ts.cross_m(vs[u], vs[v])[0]
            null[name].append(B / obs[name][1])
    print(f'\n-- {label}: слияние похожих знаков; до слияния: единиц 150+ {base[0]}, покрытие верхних 31 '
          f'{base[1]:.1%}, медиана σ верхних 31 {base[2]:.2f}, ровных {base[3]}')
    print(f"  {'слияние':32s} {'групп':>6s} {'пар 50+':>8s} {'G пар':>7s} {'z':>6s} {'доля':>6s}   "
          f"{'150+':>5s} {'покр.':>6s} {'σ':>5s} {'ровных':>6s}")
    out = []
    for name, groups, prs in plan:
        st = lab.stats(groups)
        B, D, V = obs[name]
        if prs:
            G = B / D; sd = statistics.pstdev(null[name]); z = (G - statistics.mean(null[name])) / sd
            sh = B / V if V > 0 else float('nan')
            gtxt = f'{len(prs):8d} {G:+7.3f} {z:+6.1f} {sh:+6.2f}'
        else:
            G = z = sh = float('nan'); gtxt = f'{0:8d} {"—":>7s} {"—":>6s} {"—":>6s}'
        print(f'  {name:32s} {len(groups):6d} {gtxt}   {st[0]:5d} {st[1]:6.1%} {st[2]:5.2f} {st[3]:6d}', flush=True)
        out.append((name, len(groups), len(prs), G, z, sh, st))
    return out


# ---------- texts ----------

def text(name):
    if name == 'voynich-shuffled':
        return pc.shuffled(pc.voynich_pages(), random.Random(99)), pc.glyphs
    if name in ('voynich', 'voynich-slh', 'voynich-inner'):
        key = 'slh' if name == 'voynich-slh' else 'sl'
        return pc.voynich_pages(key=key, inner=name == 'voynich-inner'), pc.glyphs
    if name == 'caesar':
        return pc.prose_pages(open('data/ref/latin.words', encoding='utf-8').read().split()[:35000]), list
    if name == 'boccaccio':
        ws = [w for l in un.chapters('data/verse/decameron.txt') if len(l) >= 5 for w in l]
        return pc.prose_pages(ws[:35000]), list
    if name == 'dante':
        ws = [w for l in un.chapters('data/verse/dante.txt', True) for w in l]
        return pc.prose_pages(ws[:35000]), list
    raise SystemExit(f'unknown text {name}')


LEMMA = {'общие 4 первых буквы (близко к одной лемме)': lambda a, b: len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4]
         and edit1_pos(a, b) is None}


def selftest_merges():
    """Known answer for 1b: Caesar with a page-level drifting spelling u -> v (logit of the share of v-spellings is
    an AR(1) over pages, rho 0.6, sd 1.5; every u of a token changes). The drift splits the flat function words
    (cum, ut, ...) into two bursty spellings; merging v = u must give the flat units back, unrelated merges must not."""
    lat = open('data/ref/latin.words', encoding='utf-8').read().split()[:35000]
    pages = pc.prose_pages(lat)
    rng = random.Random(5)
    x, out = 0.0, []
    for p in pages:
        x = 0.6 * x + math.sqrt(1 - 0.36) * rng.gauss(0, 1.5)
        pi = 1.0 / (1.0 + math.exp(-x))
        out.append(dict(p, toks=[t.replace('u', 'v') if 'u' in t and rng.random() < pi else t for t in p['toks']]))
    ml = [('v = u (заложено)', _sub('v', 'u')), ('e = i (не заложено)', _sub('e', 'i')),
          ('b = p (не заложено)', _sub('b', 'p')), ('o = a (не заложено)', _sub('o', 'a'))]
    merges(pages, label='Цезарь как есть', merge_list=ml)
    merges(out, label='Цезарь с дрейфом написания u/v по страницам', merge_list=ml)


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        selftest_merges()
        return
    opt = lambda k, d: type(d)(args[args.index(k) + 1]) if k in args else d
    names = opt('--text', 'voynich').split(',')
    for name in names:
        pages, split = text(name)
        extra = LEMMA if split is list else None
        comove(pages, split, extra, n_shuf=opt('--nshuf', 100), n_boot=opt('--nboot', 200), label=name)
        if '--merges' in args:
            merges(pages, n_shuf=opt('--nshuf', 100), label=name)


if __name__ == '__main__':
    main()
