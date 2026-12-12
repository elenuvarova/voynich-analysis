"""Section 119: a page-family model - every page has its own preferences among ready-made words one sign apart.

Section 118: the manuscript's page excess of one-sign pairs is carried by repeated words (pairs with a rare word
7-12 %), not by new variants as in the section-27 model (56-68 %). Hypothesis: a page does not make new words, it
prefers some members of each family of ready-made words. The model keeps the manuscript's own text and changes only
the choice among neighbours:
  redraw   every token of a repeated type w (count >= 3 in the half) is drawn again from {w} + its one-sign neighbours
           of count >= 3 (voy.near), with probability proportional to global count x m_p(v); rare tokens stay.
  null     m_p(v) = 1: the choice among neighbours is the same on every page (what is left is the real sequence of
           families and the frequency of each family on the page).
  model    m_p(v) ~ Gamma(alpha) / alpha, independent for every page and type: a page's own preferences. alpha is
           fitted on one half (grid 0.25-16, 5 seeds) to the real same page / other page ratio of that half, then
           the model is judged on the other half (10 seeds 300-309), as sections 96-98.
Measures: near_anatomy.count (page / other page, edge share, share with a rare word), recency_scale.count on
internal words (R at Delta = 1 and 21+ lines), h2 and the hapax share.
Gates: G1 the redraw keeps the number of tokens and every rare token, and h2 within 0.05 of the real half, for the
null and for alpha = 1; G2 known answer: a planted text where every page prefers members of global families (the
manuscript's half with tokens redrawn with alpha = 0.5, seed SEED + 11903) - the null run on it removes at least
two thirds of its page excess, and the fit on it returns alpha within one grid step of 0.5.
Rule (findings.md, section 119, before the run): the model 'explains the similarity of nearby words' if on both
test halves the page ratio, the edge share and the share with a rare word lie inside the manuscript's 95 % intervals
and both recency excesses R(1) - 1 and R(21+) - 1 are within x0.5-2 of the manuscript's.
usage: python3 -I scripts/page_families.py --gates | --real"""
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

GRID = (0.25, 0.5, 1, 2, 4, 8, 16)
FIT_SEEDS = range(100, 105)
TEST_SEEDS = range(300, 310)
SEED_PLANT = NR.SEED + 11903


def neigh(pages):
    c = Counter(w for p in pages for l in p for w in l)
    rep = [t for t, n in c.items() if n >= 3]
    nb = NA.neighbours(rep)
    return c, {t: [t] + sorted(u for u, _ in nb.get(t, ())) for t in rep}   # sorted: set order follows the hash seed


def redraw(pages, c, cand, alpha, seed):
    rng = random.Random(seed)
    out = []
    for p in pages:
        m = {}

        def mult(v):
            if alpha is None:
                return 1.0
            if v not in m:
                m[v] = rng.gammavariate(alpha, 1) / alpha
            return m[v]
        pg = []
        for l in p:
            nl = []
            for w in l:
                if w in cand and len(cand[w]) > 1:
                    vs = cand[w]
                    ws = [c[v] * mult(v) for v in vs]
                    nl.append(rng.choices(vs, ws)[0])
                else:
                    nl.append(w)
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


def gates():
    H0, name = halves()[0]
    P, K = H0['real'], H0['keys']
    c, cand = neigh(P)
    real = measure(P, K)
    ok = True
    print(HEAD)
    print(fmt(f'рукопись, {name}', real))
    for a in (None, 1):
        q = redraw(P, c, cand, a, 1)
        m = measure(q, K)
        rare_kept = all(x == y for p1, p2 in zip(P, q) for l1, l2 in zip(p1, p2) for x, y in zip(l1, l2)
                        if c[x] < 3)
        g = (m['n'] == real['n'] and rare_kept and abs(m['h2'] - real['h2']) <= 0.05)
        ok &= g
        print(f'  G1 {"ноль" if a is None else "α = 1"}: слов {m["n"]} (у рукописи {real["n"]}), редкие на месте '
              f'{rare_kept}, h2 {m["h2"]:.3f} (у рукописи {real["h2"]:.3f}) {"✓" if g else "✗"}')
    plant = redraw(P, c, cand, 0.5, SEED_PLANT)
    pm = measure(plant, K)
    nm = mean(run(plant, K, [(None, s) for s in FIT_SEEDS]))
    gone = (pm['ratio'] - nm['ratio']) / (pm['ratio'] - 1) if pm['ratio'] > 1 else float('nan')
    a, by = fit(plant, K, pm['ratio'])
    g2 = gone >= 2 / 3 and abs(GRID.index(a) - GRID.index(0.5)) <= 1
    ok &= g2
    print(fmt('G2 заложенный текст (α = 0,5)', pm))
    print(fmt('G2 ноль на нём', nm) + f'   убрал {gone:.0%} избытка (нужно ≥ 67 %)')
    print('   подбор на нём: ' + ', '.join(f'α {x}: {v:.3f}' for x, v in by.items()) + f' → α = {a} '
          f'{"✓" if g2 else "✗"}')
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
        a, by = fit(Hf['real'], Hf['keys'], measure(Hf['real'], Hf['keys'])['ratio'])
        print(f'\n  -- α подобран на «{fname}»: ' + ', '.join(f'{x}: {v:.3f}' for x, v in by.items()) + f' → α = {a}')
        P, K = H['real'], H['keys']
        ms = measure(P, K, ci=True)
        nul = mean(run(P, K, [(None, s) for s in TEST_SEEDS]))
        mod = mean(run(P, K, [(a, s) for s in TEST_SEEDS]))
        print(HEAD)
        print(fmt(f'рукопись, «{name}»', ms) + f'   [стр/др {ms["ci"]["ratio"][0]:.3f}–{ms["ci"]["ratio"][1]:.3f}; край '
              f'{ms["ci"]["edge"][0]:.2f}–{ms["ci"]["edge"][1]:.2f}; редк. {ms["ci"]["rare"][0]:.2f}–'
              f'{ms["ci"]["rare"][1]:.2f}]')
        print(fmt('ноль (выбор одинаков везде)', nul))
        print(fmt(f'модель семей, α = {a}', mod))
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
