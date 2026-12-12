"""Section 120: a family model where a page writes several forms of one family together.

Section 119 (gates failed): giving a page its own preferences among one-sign neighbours lowers the page excess; the
null that keeps which families are on which page holds about 57 % of it; the rest is the opposite of preference -
a manuscript page writes several forms of one family together. Here, as in 119, the manuscript's half is kept and
only the choice of form is redrawn: every token of a repeated type w (count >= 3) is drawn again from {w} + its
one-sign neighbours of count >= 3, with weight
    c(v) ** gamma  x  (1 + beta  if v is not yet on the page but one of its one-sign neighbours is),
going through the page in reading order. gamma is fitted on the fitting half so that the null (beta = 0) keeps the
real h2 (section 119: weights c(v) drop h2 by 0.056); beta (grid 0-16, 5 seeds) is fitted on the fitting half to its
real same page / other page ratio; both are judged on the other half (10 seeds 300-309).
Gates: G1 with the fitted gamma the null keeps the token count, every rare token and h2 within 0.03 of the real
half, on both halves; G2 known answer: a text redrawn with beta = 4 (seed SEED + 12003) - the fit returns beta within
one grid step of 4, and the null on it gives a lower page ratio than the text itself.
Rule (findings.md, section 120, before the run): the model 'explains the similarity of nearby words' if on both test
halves the page ratio, the edge share and the share with a rare word lie inside the manuscript's 95 % intervals and
both recency excesses R(1) - 1 and R(21+) - 1 are within x0.5-2 of the manuscript's.
usage: python3 -I scripts/page_families2.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_or_distance as LOD
import line_set as LS
import narrow_rule as NR
import near_anatomy as NA
import recency_scale as RS
import voy

NB = {}
GRID = (0, 0.5, 1, 2, 4, 8, 16)
GAMMAS = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5)
FIT_SEEDS = range(100, 105)
TEST_SEEDS = range(300, 310)
SEED_PLANT = NR.SEED + 12003
GAMMA = 1.0


def neigh(pages):
    c = Counter(w for p in pages for l in p for w in l)
    global NB
    rep = [t for t, n in c.items() if n >= 3]
    nb = NA.neighbours(rep)
    NB = {t: sorted(u for u, _ in nb.get(t, ())) for t in rep}   # sorted: set order follows the hash seed
    return c, {t: [t] + NB[t] for t in rep}


def redraw(pages, c, cand, beta, seed, gamma=None):
    gamma = GAMMA if gamma is None else gamma
    rng = random.Random(seed)
    out = []
    for p in pages:
        seen = set()
        pg = []
        for l in p:
            nl = []
            for w in l:
                if w in cand and len(cand[w]) > 1:
                    vs = cand[w]
                    ws = [c[v] ** gamma * (1 + beta if beta and v not in seen and
                                           any(u in seen for u in NB[v]) else 1) for v in vs]
                    w = rng.choices(vs, ws)[0]
                nl.append(w)
                seen.add(w)
            pg.append(nl)
        out.append(pg)
    return out


def flat(pages):
    return [[w for l in p for w in l] for p in pages]


def measure(pages, keys, ci=False):
    C = NA.count(flat(pages), [k[1] for k in keys])
    s = NA.shares(C)
    r = RS.ratios(RS.count(pages, keys))
    ws = [w for p in pages for l in p for w in l]
    cc = Counter(ws)
    out = dict(ratio=s['ratio'], edge=s['edge'], rare=s['rare'], R1=r[('R', 0)], R21=r[('R', 5)], h2=voy.h2(ws),
               hapax=sum(v == 1 for v in cc.values()) / len(cc), n=len(ws))
    if ci:
        out['ci'] = NA.boot(C)
    return out


_J = None


def _job(a):
    alpha, seed = a
    P, K, c, cand = _J
    return measure(redraw(P, c, cand, alpha, seed), K)


def run(P, K, jobs):
    global _J
    c, cand = neigh(P)
    _J = (P, K, c, cand)
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        return pool.map(_job, jobs)


def mean(rs):
    return {k: statistics.mean(r[k] for r in rs) for k in ('ratio', 'edge', 'rare', 'R1', 'R21', 'h2', 'hapax')}


def fit(P, K, target):
    rs = run(P, K, [(a, s) for a in GRID for s in FIT_SEEDS])
    k = len(FIT_SEEDS)
    by = {a: mean(rs[i * k:(i + 1) * k])['ratio'] for i, a in enumerate(GRID)}
    best = min(GRID, key=lambda a: abs(by[a] - target))
    return best, by


def halves():
    P = voy.load('data/pages.json')
    L, hv = LOD.halves_of(P)
    return [(LOD.test_setup(L, hv, fi, ti), LS.NAMES[ti]) for fi, ti in ((1, 0), (0, 1))]   # real pages of half 0, 1


def fmt(tag, m):
    return (f'  {tag:<32} {m["ratio"]:6.3f} {m["edge"]:6.2f} {m["rare"]:6.2f} {m["R1"]:6.2f} {m["R21"]:6.2f} '
            f'{m["h2"]:6.3f} {m["hapax"]:6.3f}')


HEAD = f'  {"":<32} {"стр/др":>6} {"край":>6} {"редк.":>6} {"R(1)":>6} {"R(21+)":>6} {"h2":>6} {"гапакс":>6}'


def fit_gamma(P, K):
    global GAMMA
    c, cand = neigh(P)
    h = measure(P, K)['h2']
    best = min(GAMMAS, key=lambda g: abs(statistics.mean(voy.h2([w for p in redraw(P, c, cand, 0, s, g)
                                                                    for l in p for w in l]) for s in (1, 2)) - h))
    GAMMA = best
    return best


def gates():
    ok = True
    hs = halves()
    print(HEAD)
    for i, (H, name) in enumerate(hs):
        Hf, fname = hs[1 - i]
        g = fit_gamma(Hf['real'], Hf['keys'])
        P, K = H['real'], H['keys']
        c, cand = neigh(P)
        real = measure(P, K)
        q = redraw(P, c, cand, 0, 1)
        m = measure(q, K)
        kept = all(x == y for p1, p2 in zip(P, q) for l1, l2 in zip(p1, p2) for x, y in zip(l1, l2) if c[x] < 3)
        g1 = m['n'] == real['n'] and kept and abs(m['h2'] - real['h2']) <= 0.03
        ok &= g1
        print(f'  G1 «{name}»: γ = {g} (подобран на «{fname}»), слов {m["n"]}, редкие на месте {kept}, h2 нуля '
              f'{m["h2"]:.3f} против {real["h2"]:.3f} {"✓" if g1 else "✗"}')
    H, name = hs[0]
    fit_gamma(hs[1][0]['real'], hs[1][0]['keys'])
    P, K = H['real'], H['keys']
    c, cand = neigh(P)
    plant = redraw(P, c, cand, 4, SEED_PLANT)
    pm = measure(plant, K)
    nm = mean(run(plant, K, [(0, s) for s in FIT_SEEDS]))
    b, by = fit(plant, K, pm['ratio'])
    g2 = abs(GRID.index(b) - GRID.index(4)) <= 1 and nm['ratio'] < pm['ratio']
    ok &= g2
    print(f'  G2 заложенный текст (β = 4): стр/др {pm["ratio"]:.3f}; ноль на нём {nm["ratio"]:.3f}; подбор: '
          + ', '.join(f'β {x}: {v:.3f}' for x, v in by.items()) + f' → β = {b} {"✓" if g2 else "✗"}')
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


def real_run():
    if not gates():
        sys.exit(1)
    hs = halves()
    print('\n== Подбор α на одной половине, проверка на другой')
    verdict = []
    for i, (H, name) in enumerate(hs):
        Hf, fname = hs[1 - i]
        fit_gamma(Hf['real'], Hf['keys'])
        a, by = fit(Hf['real'], Hf['keys'], measure(Hf['real'], Hf['keys'])['ratio'])
        print(f'\n  -- γ = {GAMMA}, β подобран на «{fname}»: ' + ', '.join(f'{x}: {v:.3f}' for x, v in by.items()) + f' → β = {a}')
        P, K = H['real'], H['keys']
        ms = measure(P, K, ci=True)
        nul = mean(run(P, K, [(0, s) for s in TEST_SEEDS]))
        mod = mean(run(P, K, [(a, s) for s in TEST_SEEDS]))
        print(HEAD)
        print(fmt(f'рукопись, «{name}»', ms) + f'   [стр/др {ms["ci"]["ratio"][0]:.3f}–{ms["ci"]["ratio"][1]:.3f}; край '
              f'{ms["ci"]["edge"][0]:.2f}–{ms["ci"]["edge"][1]:.2f}; редк. {ms["ci"]["rare"][0]:.2f}–'
              f'{ms["ci"]["rare"][1]:.2f}]')
        print(fmt('ноль (выбор одинаков везде)', nul))
        print(fmt(f'модель, β = {a}', mod))
        ci = ms['ci']
        checks = dict(ratio=ci['ratio'][0] <= mod['ratio'] <= ci['ratio'][1],
                      edge=ci['edge'][0] <= mod['edge'] <= ci['edge'][1],
                      rare=ci['rare'][0] <= mod['rare'] <= ci['rare'][1])
        for k in ('R1', 'R21'):
            e, em = mod[k] - 1, ms[k] - 1
            checks[k] = em > 0 and 0.5 <= e / em <= 2
        print('     ' + ', '.join(f'{k} {"✓" if v else "✗"}' for k, v in checks.items()))
        verdict.append(all(checks.values()))
    print(f'\nИТОГ по правилу: модель семей {"объясняет" if all(verdict) else "не объясняет"} сходство близких слов '
          f'({sum(verdict)} из 2 половин)')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates() else 1)
    elif '--real' in sys.argv:
        real_run()
    else:
        print(__doc__)
