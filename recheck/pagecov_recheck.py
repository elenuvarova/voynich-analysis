"""Independent re-implementation of the page-covariance statistic described in
docs/findings.md section 32. Written from the task description WITHOUT reading
scripts/pagecov.py (or the other page-rate scripts). Pure Python.
Run from repo root: python3 -I recheck/pagecov_recheck.py
"""
import sys, re, random, statistics
sys.path.insert(0, 'scripts')
import voy

NSH = 200
rng = random.Random(12345)

# ---------- data ----------
def build_voy():
    P = voy.load('data/pages.json')
    L = voy.lines(P)
    meta = {p['page']: p['meta'] for p in P}
    order, toks, strat = [], {}, {}
    for l in L:
        pg = l['page']
        if pg not in toks:
            toks[pg] = []; order.append(pg); strat[pg] = (l['section'], l['lang'])
        toks[pg].extend(l['words'])
    groups = {}
    for pg in order:
        if len(toks[pg]) >= 50:
            groups.setdefault(strat[pg], []).append(pg)
    strata = []  # list of (key, [page names], [token lists])
    for k, pgs in groups.items():
        if len(pgs) >= 2:
            strata.append((k, pgs, [toks[p] for p in pgs]))
    return strata, meta

def build_caesar():
    w = open('data/ref/latin.words').read().split()[:35000]
    pages = [w[i:i+300] for i in range(0, len(w), 300)]
    if len(pages[-1]) < 150: pages.pop()
    return [(('C', 'L'), ['c%d' % i for i in range(len(pages))], pages)]

# ---------- statistic pieces ----------
class Stratum:
    def __init__(s, key, names, pages):
        s.key, s.names, s.pages = key, names, pages
        s.n = [len(p) for p in pages]; s.N = sum(s.n); s.T = len(pages)
        s.p = [x / s.N for x in s.n]
        s.sp2 = sum(x * x for x in s.p)
        s.Y = {}
        for t, pg in enumerate(pages):
            for w in pg:
                v = s.Y.get(w)
                if v is None: v = s.Y[w] = [0] * s.T
                v[t] += 1
        s.C = {u: sum(v) for u, v in s.Y.items()}

def B0D0_self(S, u):
    Y = S.Y[u]; C = S.C[u]; N = S.N
    B = 0.0
    for t in range(S.T):
        d = Y[t] - C * S.p[t]
        B += d * d - Y[t] * (1 - S.p[t]) * (N - C) / (N - 1)
    return B, C * (C - 1) * S.sp2

def B1D1_pairs(S, u, pairs):
    Y = S.Y[u]; C = S.C[u]; N = S.N; p = S.p
    d = [Y[t] - C * p[t] for t in range(S.T)]
    B = D = 0.0
    k = (N - C) / (N - 1)
    for i, j in pairs:
        B += d[i] * d[j] + C * p[i] * p[j] * k
        D += C * (C - 1) * p[i] * p[j]
    return B, D

def g0_self(strata, u):
    B = D = 0.0
    for S in strata:
        if S.C.get(u, 0) >= 2:
            b, d = B0D0_self(S, u); B += b; D += d
    return B / D if D else float('nan')

def g1_adj(strata, u):
    B = D = 0.0
    for S in strata:
        if S.C.get(u, 0) >= 2:
            b, d = B1D1_pairs(S, u, [(i, i + 1) for i in range(S.T - 1)]); B += b; D += d
    return B / D if D else float('nan')

def cross_BD(strata, u, v):
    B = D = 0.0
    for S in strata:
        Cu, Cv = S.C.get(u, 0), S.C.get(v, 0)
        if Cu == 0 or Cv == 0: continue
        Yu, Yv, N, p = S.Y[u], S.Y[v], S.N, S.p
        for t in range(S.T):
            B += (Yu[t] - Cu * p[t]) * (Yv[t] - Cv * p[t]) + (Yu[t] * Cv + Yv[t] * Cu) * (1 - p[t]) / (2 * (N - 1))
        D += Cu * Cv * S.sp2
    return B, D

def null_g0(strata, units, nsh):
    us = set(units)
    res = {u: [] for u in units}
    # pre-map
    for _ in range(nsh):
        Bs = {u: 0.0 for u in units}; Ds = {u: 0.0 for u in units}
        for S in strata:
            flat = [w if w in us else None for pg in S.pages for w in pg]
            rng.shuffle(flat)
            cnt = {}
            pos = 0
            Ys = {u: [0] * S.T for u in units}
            for t in range(S.T):
                for w in flat[pos:pos + S.n[t]]:
                    if w is not None: Ys[w][t] += 1
                pos += S.n[t]
            N = S.N
            for u in units:
                Y = Ys[u]; C = sum(Y)
                if C < 2: continue
                B = 0.0
                for t in range(S.T):
                    d = Y[t] - C * S.p[t]
                    B += d * d - Y[t] * (1 - S.p[t]) * (N - C) / (N - 1)
                Bs[u] += B; Ds[u] += C * (C - 1) * S.sp2
        for u in units:
            res[u].append(Bs[u] / Ds[u] if Ds[u] else 0.0)
    return res

def top_units(strata, k=31):
    c = {}
    for S in strata:
        for u, n in S.C.items(): c[u] = c.get(u, 0) + n
    return sorted(c, key=lambda u: (-c[u], u))[:k], c

def zreport(strata, label):
    units, c = top_units(strata)
    nul = null_g0(strata, units, NSH)
    nflat = 0
    print(label); print('unit count g0 z')
    for u in units:
        g = g0_self(strata, u)
        m = sum(nul[u]) / NSH
        sd = (sum((x - m) ** 2 for x in nul[u]) / (NSH - 1)) ** 0.5
        z = (g - m) / sd
        if z < 2: nflat += 1
        print('%-10s %6d %10.6f %8.2f' % (u, c[u], g, z))
    print('flat units (z<2): %d of %d' % (nflat, len(units)))
    return units

# ---------- glyphs / classes ----------
GL = re.compile(r'cth|ckh|cph|cfh|ch|sh|.')
def glyphs(w): return GL.findall(w)

def edit1(a, b):
    """return position class if Levenshtein distance exactly 1, else None"""
    if a == b: return None
    la, lb = len(a), len(b)
    if abs(la - lb) > 1: return None
    if la == lb:
        diff = [i for i in range(la) if a[i] != b[i]]
        if len(diff) != 1: return None
        pos, ln = diff[0], la
    else:
        s, l = (a, b) if la < lb else (b, a)
        pos = None
        for i in range(len(s)):
            if s[i] != l[i]: pos = i; break
        if pos is None: pos = len(s)
        else:
            if s[pos:] != l[pos + 1:]: return None
        ln = len(l)
    if pos == 0: return 'edit-start'
    if pos == ln - 1: return 'edit-end'
    return 'edit-inside'

def pair_class(a, b):
    e = edit1(a, b)
    if e: return e
    f2 = len(a) >= 2 and len(b) >= 2 and a[:2] == b[:2]
    l2 = len(a) >= 2 and len(b) >= 2 and a[-2:] == b[-2:]
    if f2 and not l2: return 'first2'
    if l2 and not f2: return 'last2'
    if f2 and l2: return 'both2'
    f1, l1 = a[0] == b[0], a[-1] == b[-1]
    if f1 != l1: return 'one-edge'
    return 'none'

FOL = re.compile(r'^f(\d+)([rv])$')

def main():
    vs, meta = build_voy()
    strata = [Stratum(*x) for x in vs]
    print('Voynich strata: %d, pages: %d, tokens: %d' % (len(strata), sum(S.T for S in strata), sum(S.N for S in strata)))
    for S in strata: print('  ', S.key, S.T, S.N)
    print('\n=== TASK 1 ===')
    units = zreport(strata, 'Voynich self g0, null %d shuffles' % NSH)
    g1s = [g1_adj(strata, u) for u in units]
    print('median g1 (adjacent pairs) over 31 units: %.6f' % statistics.median(g1s))

    print('\n=== TASK 2 ===')
    for u, v in [('qokedy', 'qotedy'), ('chedy', 'shedy'), ('daiin', 'aiin'), ('ol', 'or'), ('chol', 'chor'), ('qokaiin', 'okaiin')]:
        B, D = cross_BD(strata, u, v)
        print('%s / %s  g0_uv = %.6f' % (u, v, B / D if D else float('nan')))

    print('\n=== TASK 3 ===')
    _, tot = top_units(strata, 1)
    U = sorted(u for u in tot if tot[u] >= 50)
    print('units with >=50 tokens:', len(U))
    cls = {}
    G = {u: glyphs(u) for u in U}
    for i in range(len(U)):
        for j in range(i + 1, len(U)):
            B, D = cross_BD(strata, U[i], U[j])
            c = pair_class(G[U[i]], G[U[j]])
            r = cls.setdefault(c, [0, 0.0, 0.0]); r[0] += 1; r[1] += B; r[2] += D
    for c in ['edit-start', 'edit-inside', 'edit-end', 'first2', 'last2', 'both2', 'one-edge', 'none']:
        r = cls.get(c)
        if r: print('%-12s pairs=%6d  G=%.4f' % (c, r[0], r[1] / r[2] if r[2] else float('nan')))

    print('\n=== TASK 4 ===')
    names = ['leaf', 'opening', 'sheet', 'quire', 'other']
    # per stratum class pair lists
    cp = []
    for S in strata:
        d = {c: [] for c in names}
        info = []
        for nm in S.names:
            m = FOL.match(nm)
            info.append((int(m.group(1)), m.group(2)) if m else None)
        for i in range(S.T):
            for j in range(i + 1, S.T):
                a, b = info[i], info[j]
                if a is None or b is None: continue
                if a[0] == b[0]: c = 'leaf'
                elif (a[1] == 'v' and b[1] == 'r' and b[0] == a[0] + 1) or (b[1] == 'v' and a[1] == 'r' and a[0] == b[0] + 1): c = 'opening'
                else:
                    ma, mb = meta[S.names[i]], meta[S.names[j]]
                    if ma.get('Q') == mb.get('Q') and ma.get('B') == mb.get('B'): c = 'sheet'
                    elif ma.get('Q') == mb.get('Q'): c = 'quire'
                    else: c = 'other'
                d[c].append((i, j))
        cp.append(d)
    res = {c: [] for c in names}
    for u in units:
        for c in names:
            B = D = 0.0
            for S, d in zip(strata, cp):
                if S.C.get(u, 0) >= 2 and d[c]:
                    b, dd = B1D1_pairs(S, u, d[c]); B += b; D += dd
            res[c].append(B / D if D else float('nan'))
    for c in names:
        npairs = sum(len(d[c]) for d in cp)
        vals = [x for x in res[c] if x == x]
        print('%-8s pairs=%6d  median g1 = %.3f  (n words with value %d)' % (c, npairs, statistics.median(vals), len(vals)))

    print('\n=== TASK 5 ===')
    cs = [Stratum(*x) for x in build_caesar()]
    print('Caesar pages: %d, tokens: %d' % (cs[0].T, cs[0].N))
    zreport(cs, 'Caesar self g0, null %d shuffles' % NSH)

main()
