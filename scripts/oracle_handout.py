"""Section 143: is there any hand-out of word codes that gives the page excess out of sample?

Sections 126-140 tried hand-outs of word codes one at a time (frequency, alphabet, topics, random, first appearance,
families, family + form); section 140: the hand-out breaks the pairs of different words spelled almost alike. Here the
hand-out itself is optimised. An invertible word-level writing is a one-to-one map of the base's types to code words;
its page excess depends only on which pairs of base types land one sign apart. The code book is the manuscript's own
vocabulary (its types and their one-sign graph, voy.near). Quantile map: base type of frequency rank i of n ->
manuscript type of rank floor((i + 0.5) * M / n), M = 7041, so frequent words get frequent code words and h2 and length
stay near the manuscript's (measured, not assumed). An oracle then permutes the map inside frequency bands of the base
(F >= 20, M 3-19, R <= 2 occurrences) to raise the page excess.
Objective (analytic, no random partners): over all base type pairs (a, b) mapped one sign apart, s = same-page token
pairs, t = token pairs on different pages of the same language; ratio = (S / S_tot) / (T / T_tot). Hill-climbing over
swaps inside a band (SWEEPS sweeps, CANDS random candidates per type, fixed seeds).
On all pages the ceiling is unbounded: a pair of words that occur only on one page has t = 0, so a hand-out can be fitted
to any height in sample. The test is therefore out of sample: the table is fitted on odd pages (1, 3, 5, ...) and
measured on even pages (2, 4, ...), which is what a table drawn up before writing could do.
Variants: 'все полосы' (F, M, R permuted), 'без редких' (R stays on the quantile map). Modes: 'на всех' (fitted on all
pages, peeking) and 'вне выборки'. Every row is measured on the even pages with the section-141 measures
(spelling_writing.row) and judged with spelling_writing.judge.
Rule bases F229, F120 (the 9 others of section 138 and Dante, 29-line pages, description only; they run in the gates).
Rule: 'a hand-out exists' if out of sample, on a rule base, page / other >= 1.162 and the exact (analytic, all
partners) ratio on the even pages >= 1.162, rare and FF inside the section-118
intervals, h2 and length in tolerance; else 'excess out of sample, not the composition' if some row out of sample
reaches both thresholds in budget without the composition; else 'only with peeking' if 1.162 is reached when fitted on
all pages but not out of sample; else 'not even with peeking'.
Gates: G1 the analytic ratio - 1 of a base with its own spelling equals стр.* - 1 counted with every other page as a
partner (1e-9) on F229 and F120 (стр.* with 5 random partners printed beside); G2 the quantile map of F229 (no oracle): h2 and length in tolerance (UB.in_tol); G3 known
answer on the manuscript: its types permuted inside bands, the oracle fitted on odd pages returns on even pages at least
half of the identity's excess (page / other - 1), and on the manuscript shuffled across pages inside each language it
returns an exact ratio on the even pages within 1 +- 0.03 out of sample; G4 the oracle's fit is not below the quantile map's on every
description base, variant and mode (in --real also on the rule bases); G5 стр.* of F229 0.235 (section 139).
usage: python3 -I scripts/oracle_handout.py --gates | --real"""
import multiprocessing
import os
import random
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import code_pair_anatomy as CP
import family_code_bases as FB
import line_set as LS
import narrow_rule as NR
import near_residual as RD
import nomenclator_anatomy as NAN
import ref_bases_code as RB
import sandhi as sd
import spelling_writing as SW
import unit_budget as UB
import voy

RULE_MS = SW.RULE_MS
DESC_MS = SW.DESC_MS
DANTE = 'Данте'
BASES = RULE_MS + DESC_MS + [DANTE]
PAGE_MIN = 1.162
SWEEPS = 12
CANDS = 6
SEED = NR.SEED + 14300
VARIANTS = ('все полосы', 'без редких')
MODES = ('на всех', 'вне выборки')
BANDS = ('F', 'M', 'R')


def band(c):
    return 'F' if c >= 20 else 'M' if c >= 3 else 'R'


# ---------- texts ----------

def load_base(name):
    """-> pages (lines of words), keys (section, language) per page."""
    if name == DANTE:
        lines, n = [], 0
        for l in sd.flat(NR.load_dante()):
            if n >= sd.N:
                break
            lines.append(l)
            n += len(l)
        pages = sd.blocks(lines, 29)
        return pages, [('-', 'it')] * len(pages)
    pages, _ = RB.load(name)
    return pages, [('-', name)] * len(pages)


def ms_types():
    c = Counter(w for ch in sd.manuscript() for l in ch for w in l)
    return [w for w, _ in sorted(c.items(), key=lambda x: (-x[1], x[0]))], c


def ranked(pages):
    c = Counter(w for p in pages for l in p for w in l)
    return [w for w, _ in sorted(c.items(), key=lambda x: (-x[1], x[0]))], c


def quantile_map(n, mt):
    """base rank i of n -> manuscript type of rank floor((i + 0.5) * M / n): one-to-one because M >= n."""
    M = len(mt)
    return [mt[int((i + 0.5) * M / n)] for i in range(n)]


def flat(pages):
    return [[w for l in p for w in l] for p in pages]


def subset(pages, keys, parity):
    idx = [i for i in range(len(pages)) if i % 2 == parity]
    return [pages[i] for i in idx], [keys[i] for i in idx]


def encode(pages, sigma_of):
    return [[[sigma_of[w] for w in l] for l in p] for p in pages]


# ---------- objective ----------

class Objective:
    """Same-page / other-page pair counts of base types (indices) on the given pages."""

    def __init__(self, fl, langs, types):
        idx = {t: i for i, t in enumerate(types)}
        self.vec = [dict() for _ in types]
        self.nl = [dict() for _ in types]
        for pi, p in enumerate(fl):
            for w, c in Counter(p).items():
                i = idx[w]
                self.vec[i][pi] = c
                self.nl[i][langs[pi]] = self.nl[i].get(langs[pi], 0) + c
        n_p = [len(p) for p in fl]
        self.S_tot = sum(n * (n - 1) / 2 for n in n_p)
        tot, sq = Counter(), Counter()
        for pi, n in enumerate(n_p):
            tot[langs[pi]] += n
            sq[langs[pi]] += n * n
        self.T_tot = sum((tot[L] ** 2 - sq[L]) / 2 for L in tot)

    def st(self, a, b):
        va, vb = self.vec[a], self.vec[b]
        if not va or not vb:
            return 0, 0
        if len(va) > len(vb):
            va, vb = vb, va
        s = 0
        for p, c in va.items():
            d = vb.get(p)
            if d:
                s += c * d
        na, nb = self.nl[a], self.nl[b]
        if len(na) > len(nb):
            na, nb = nb, na
        nn = 0
        for L, c in na.items():
            d = nb.get(L)
            if d:
                nn += c * d
        return s, nn - s

    def ratio(self, S, T):
        return (S / self.S_tot) / (T / self.T_tot) if T > 0 else float('inf')


class State:
    def __init__(self, obj, sigma, graph):
        self.obj, self.sigma, self.graph = obj, list(sigma), graph
        self.inv = {x: a for a, x in enumerate(self.sigma)}
        S = T = 0
        for x, a in self.inv.items():
            for y in graph.get(x, ()):
                if x < y and y in self.inv:
                    s, t = obj.st(a, self.inv[y])
                    S += s
                    T += t
        self.S, self.T = S, T

    def r(self):
        return self.obj.ratio(self.S, self.T)

    def _ns(self, x, a, skip):
        s_ = t_ = 0
        inv, st = self.inv, self.obj.st
        for z in self.graph.get(x, ()):
            c = inv.get(z)
            if c is None or c in skip:
                continue
            s, t = st(a, c)
            s_ += s
            t_ += t
        return s_, t_

    def delta(self, a, y):
        xa, b = self.sigma[a], self.inv[y]
        sk = (a, b)
        b1, b2 = self._ns(xa, a, sk), self._ns(y, b, sk)
        a1, a2 = self._ns(y, a, sk), self._ns(xa, b, sk)
        return self.S - b1[0] - b2[0] + a1[0] + a2[0], self.T - b1[1] - b2[1] + a1[1] + a2[1]

    def swap(self, a, y, S, T):
        xa, b = self.sigma[a], self.inv[y]
        self.sigma[a], self.sigma[b] = y, xa
        self.inv[y], self.inv[xa] = a, b
        self.S, self.T = S, T


def climb(state, bands, movable, rng, sweeps=SWEEPS, cands=CANDS):
    """Swaps inside a band; pools are the band's current images."""
    pools = defaultdict(list)
    for a, x in enumerate(state.sigma):
        pools[bands[a]].append(x)
    order = sorted(movable)
    cur = state.r()
    for _ in range(sweeps):
        rng.shuffle(order)
        moved = 0
        for a in order:
            pool = pools[bands[a]]
            if len(pool) < 2:
                continue
            best = None
            for _ in range(cands):
                y = pool[rng.randrange(len(pool))]
                if y == state.sigma[a]:
                    continue
                S, T = state.delta(a, y)
                r = state.obj.ratio(S, T)
                if r > cur + 1e-12 and (best is None or r > best[0]):
                    best = (r, y, S, T)
            if best:
                state.swap(a, best[1], best[2], best[3])
                cur = best[0]
                moved += 1
        if not moved:
            break
    return cur


# ---------- one base ----------

def fit(pages, keys, types, counts, sigma0, graph, parity, variant, seed):
    """parity None: fit on all pages; 0 / 1: fit on that parity. -> sigma (list), in-sample ratio, rank-map ratio."""
    fp, fk = (pages, keys) if parity is None else subset(pages, keys, parity)
    obj = Objective(flat(fp), [k[1] for k in fk], types)
    st = State(obj, sigma0, graph)
    r0 = st.r()
    bands = [band(counts[t]) for t in types]
    movable = [a for a in range(len(types)) if obj.vec[a] and (variant == 'все полосы' or bands[a] != 'R')]
    r = climb(st, bands, movable, random.Random(seed))
    return st.sigma, r, r0, obj, bands


def measure_even(pages, keys, sigma_of, base_x_even, types=None, graph=None):
    ep, ek = subset(pages, keys, 1)
    v = SW.row(encode(ep, sigma_of), ek, base_x_even)
    if types is not None:
        ev = Objective(flat(ep), [k[1] for k in ek], types)
        v['an'] = State(ev, [sigma_of[t] for t in types], graph).r()
    return v


def _job(arg):
    name, bi = arg
    t0 = time.time()
    pages, keys = load_base(name)
    types, counts = ranked(pages)
    mt, _ = ms_types()
    out = dict(types=len(types), words=sum(counts.values()), pages=len(pages))
    if len(types) > len(mt):
        out['skip'] = f'разных слов {len(types)} > {len(mt)} у рукописи'
        return name, out
    sigma0 = quantile_map(len(types), mt)
    graph = CP.near_sets(sigma0)
    ep, ek = subset(pages, keys, 1)
    base_x_even = SW.strx(ep)
    out['base_even'] = SW.row(ep, ek, base_x_even)
    out['base_all_x'] = SW.strx(pages)
    rank_of = dict(zip(types, sigma0))
    out['rank'] = measure_even(pages, keys, rank_of, base_x_even, types, graph)
    rank_ws = [rank_of[w] for p in pages for l in p for w in l]
    out['rank_all'] = dict(h2=voy.h2(rank_ws), mlen=sum(map(len, rank_ws)) / len(rank_ws))
    own = Objective(flat(pages), [k[1] for k in keys], types)
    out['ident_an'] = State(own, types, CP.near_sets(types)).r()
    for vi, variant in enumerate(VARIANTS):
        for mi, mode in enumerate(MODES):
            sig, r, r0, obj, bands = fit(pages, keys, types, counts, sigma0, graph, None if mode == 'на всех' else 0,
                                         variant, SEED + 100 * bi + 10 * vi + mi)
            so = dict(zip(types, sig))
            row = measure_even(pages, keys, so, base_x_even, types, graph)
            row.update(fit_r=r, rank_r=r0)
            out[(variant, mode)] = row
    out['sec'] = time.time() - t0
    return name, out


# ---------- gates ----------

def g3_job(kind):
    """Known answer on the manuscript (both languages): 'perm' - its types permuted inside bands; 'shuf' - its words
    shuffled across pages inside each language. Oracle fitted on odd pages, measured on even pages (page / other)."""
    P, K = RD.manuscript()
    if kind == 'shuf':
        rng = random.Random(SEED + 7)
        by = defaultdict(list)
        for i, k in enumerate(K):
            by[k[1]].append(i)
        newP = [None] * len(P)
        for L, idx in sorted(by.items()):
            ws = [w for i in idx for l in P[i] for w in l]
            rng.shuffle(ws)
            j = 0
            for i in idx:
                pg = []
                for l in P[i]:
                    pg.append(ws[j:j + len(l)])
                    j += len(l)
                newP[i] = pg
        P = newP
    types, counts = ranked(P)
    bands = [band(counts[t]) for t in types]
    rng = random.Random(SEED + 8)
    sigma0 = list(types)
    for b in BANDS:
        idx = [a for a in range(len(types)) if bands[a] == b]
        vals = [sigma0[a] for a in idx]
        rng.shuffle(vals)
        for a, v in zip(idx, vals):
            sigma0[a] = v
    graph = CP.near_sets(types)
    ep, ek = subset(P, K, 1)
    ident = FB.measure(ep, ek)['po']
    start = FB.measure(encode(ep, dict(zip(types, sigma0))), ek)['po']
    sig, r, r0, _, _ = fit(P, K, types, counts, sigma0, graph, 0, 'все полосы', SEED + 9)
    got = FB.measure(encode(ep, dict(zip(types, sig))), ek)['po']
    ev = Objective(flat(ep), [k[1] for k in ek], types)
    return kind, dict(ident=ident, start=start, got=got, fit_r=r, start_r=r0, an=State(ev, sig, graph).r(),
                      an_ident=State(ev, types, graph).r())


def all_partners(fl, nb):
    """стр.* - 1 with every other page as a partner (single-language text): equals the analytic ratio - 1."""
    cnt = [Counter(p) for p in fl]
    S_ = O_ = same = other = 0
    for pi, c in enumerate(cnt):
        n = len(fl[pi])
        S_ += n * (n - 1) / 2
        for a, ca in c.items():
            for b in nb.get(a, ()):
                if a < b and b in c:
                    same += ca * c[b]
        for q in range(len(fl)):
            if q != pi:
                O_ += n * len(fl[q])
                cq = cnt[q]
                for a, ca in c.items():
                    for b in nb.get(a, ()):
                        if b in cq:
                            other += ca * cq[b]
    return (same / S_) / (other / O_) - 1


def g1_job(name):
    pages, keys = load_base(name)
    types, _ = ranked(pages)
    fl = flat(pages)
    own = Objective(fl, [k[1] for k in keys], types)
    nb = CP.near_sets(types)
    return name, (State(own, types, nb).r() - 1, all_partners(fl, nb), SW.strx(pages))


def setup():
    SW.G['ms'] = AR.measure(sd.manuscript())
    mm = NAN.ms_measures()
    SW.G['mm'] = mm
    SW.G['ci'] = NAN.boot(mm['C'])


HEAD = (f'  {"текст":<34} {"h2":>5} {"длина":>5} {"бит":>6} {"стр/др":>6} {"стр*-1":>6} {"доля":>6} {"с ред.":>6} '
        f'{"FF":>5} {"стр/стр":>6}')


def gates():
    setup()
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        g1 = dict(pool.map(g1_job, RULE_MS))
        g3 = dict(pool.map(g3_job, ['perm', 'shuf']))
        R = dict(pool.map(_job, [(b, BASES.index(b)) for b in DESC_MS + [DANTE]]))
    ok1 = all(abs(a - x) <= 1e-9 for a, x, _ in g1.values())
    print('G1 аналитическое отношение − 1 основы со своим написанием = стр.* − 1 со всеми страницами-партнёрами '
          '(до 1e−9); рядом стр.* − 1 с 5 случайными партнёрами (раздел 139): ' + '; '.join(
              f'{p} {a:.5f} = {x:.5f} (5 партнёров {y:.3f})' for p, (a, x, y) in g1.items()) + f' {"✓" if ok1 else "✗"}')
    rk = quantile_only('ref-rub/F229')
    ok2 = UB.in_tol(rk['h2'], rk['mlen'], SW.G['ms'])
    print(f'G2 раздача по рангу F229, все страницы: h2 {rk["h2"]:.3f}, длина {rk["mlen"]:.3f} (рукопись '
          f'{SW.G["ms"]["h2"]:.3f}, {SW.G["ms"]["mlen"]:.3f}) {"✓" if ok2 else "✗"}')
    p, s = g3['perm'], g3['shuf']
    ok3 = (p['got'] - 1) >= 0.5 * (p['ident'] - 1) and abs(s['an'] - 1) <= 0.03
    print(f'G3 рукопись, типы перемешаны в полосах: чётные страницы, стр/др тождество {p["ident"]:.3f}, начало '
          f'{p["start"]:.3f}, оракул (нечётные) {p["got"]:.3f} (≥ половины избытка тождества; точное отношение: тождество '
          f'{p["an_ident"]:.3f}, оракул {p["an"]:.3f}); перемешанная по страницам: стр/др начало {s["start"]:.3f}, оракул '
          f'{s["got"]:.3f}; точное отношение оракула на чётных {s["an"]:.3f} (|·−1| ≤ 0,03) {"✓" if ok3 else "✗"}')
    bad4 = []
    for b in R:
        r = R[b]
        if 'skip' in r:
            continue
        for k in [(v, m) for v in VARIANTS for m in MODES]:
            if r[k]['fit_r'] < r[k]['rank_r'] - 1e-12:
                bad4.append((b, k))
    ok4 = not bad4
    print(f'G4 подгонка оракула не ниже раздачи по рангу (аналитически, на страницах подгонки) у всех основ и '
          f'вариантов {"✓" if ok4 else "✗ " + str(bad4)}')
    x229 = SW.strx(load_base('ref-rub/F229')[0])
    ok5 = f'{x229:.3f}' == '0.235'
    print(f'G5 стр.* − 1 основы F229 {x229:.3f} (раздел 139: 0,235) {"✓" if ok5 else "✗"}')
    table(R)
    ok = ok1 and ok2 and ok3 and ok4 and ok5
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def fmt(tag, v, j=None):
    return SW.fmt(tag, v, j)


def quantile_only(name):
    pages, _ = load_base(name)
    types, _ = ranked(pages)
    m = dict(zip(types, quantile_map(len(types), ms_types()[0])))
    ws = [m[w] for p in pages for l in p for w in l]
    return dict(h2=voy.h2(ws), mlen=sum(map(len, ws)) / len(ws))


def table(R):
    mm = SW.G['mm']
    print(f'\nрукопись: стр/др {mm["po"]:.3f}, с редким и FF — интервалы раздела 118: {SW.G["ci"]["rare"][0]:.2f}–'
          f'{SW.G["ci"]["rare"][1]:.2f} и {SW.G["ci"]["FF"][0]:.2f}–{SW.G["ci"]["FF"][1]:.2f}')
    print('все строки ниже — на чётных страницах основы; «доля» — (стр.* − 1) / (стр.* − 1 основы на тех же страницах)')
    for b in [x for x in BASES if x in R]:
        r = R[b]
        role = 'правило' if b in RULE_MS else 'описание'
        if 'skip' in r:
            print(f'\n{b} ({role}): не судится — {r["skip"]}')
            continue
        print(f'\n{b} ({role}; слов {r["words"]}, страниц {r["pages"]}, разных {r["types"]}; '
              f'аналитическое отношение со своим написанием {r["ident_an"]:.3f}; {r["sec"]:.0f} с)')
        print(HEAD)
        print(fmt('основа', r['base_even'], SW.judge(r['base_even'])))
        print(fmt('раздача по квантилям', r['rank'], SW.judge(r['rank'])))
        for variant in VARIANTS:
            for mode in MODES:
                v = r[(variant, mode)]
                extra = f'   точное на чётных {v["an"]:.3f}; подгонка {v["fit_r"]:.3f} (по квантилям {v["rank_r"]:.3f})'
                print(fmt(f'оракул, {variant}, {mode}', v, SW.judge(v)) + extra)


def verdict(R):
    exists, nocomp, peek = [], [], []
    for b in RULE_MS:
        r = R[b]
        if 'skip' in r:
            continue
        for variant in VARIANTS:
            v = r[(variant, 'вне выборки')]
            j = SW.judge(v)
            out_ok = v['po'] >= PAGE_MIN and v['an'] >= PAGE_MIN
            if out_ok and j['comp'] and j['bud']:
                exists.append((b, variant))
            elif out_ok and j['bud']:
                nocomp.append((b, variant))
            if r[(variant, 'на всех')]['po'] >= PAGE_MIN and not out_ok:
                peek.append((b, variant))
    if exists:
        return 'раздача существует', exists
    if nocomp:
        return 'избыток вне выборки, но не состав', nocomp
    if peek:
        return 'только с подглядыванием', peek
    return 'нет и с подглядыванием', []


def real():
    ok, R = gates()
    if not ok:
        sys.exit(1)
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        RR = dict(pool.map(_job, [(b, BASES.index(b)) for b in RULE_MS]))
    bad = [(b, k) for b in RR for k in [(v, m) for v in VARIANTS for m in MODES]
           if 'skip' not in RR[b] and RR[b][k]['fit_r'] < RR[b][k]['rank_r'] - 1e-12]
    print(f'\nG4 на основах правила {"✓" if not bad else "✗ " + str(bad)}')
    print('\n========== основы правила ==========')
    table(RR)
    v, why = verdict(RR)
    print(f'\nИТОГ по правилу: {v}; {why}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
