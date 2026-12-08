"""Section 96: a line set on top of the active vocabulary of section 27 - can one generator give both lower steps of
section 95 (line over page x1.19, page over other pages of the language x1.32) and keep h2, length, hapaxes, junction?

Base: the generator of sections 21, 23, 27 (letter chain per language, junction weights, line rules) with the active
set of section 27 as fitted on the same half (c, S, T, eps). New part, the line set: at the start of every line S_l
seed words are drawn from the letter chain; each word candidate is, with probability c_l, a seed (with probability
eps_l one edit of section 23), otherwise as in section 27. Reference: section 28 with both additions (neighbour edit q,
page weights of frequent words) at its fitted points.
  fit    on one half of the pages (even / odd, as sections 23-28), only on the line step: |line / page - manuscript|,
         grid c_l 0 / .05 / .1 / .2 / .3, S_l 1 / 2 / 4, eps_l .5 / .8 / 1, 3 seeds per point (seeds 100-102)
  test   on the other half (chain and parameters from the fitting half, page shapes from the test half, as section 28),
         10 seeds (200-209): the line step (fitted), and what was not fitted: page / other page of
         the language, h2, mean length, hapax share, junction (naibbe.junction), adjacent +-1 per 1000 words
  then the halves swap.
  steps  as section 95 (line_ladder): one-sign pairs inside a line / with 5 random lines of the same page (line step);
         same page / 5 random lines of other pages of the same language (page step); own seeds SEED + 9601, + 9602.
Rule: the line set gives the line step if on both test halves the line excess is within x0.5-2 of the manuscript's;
the model keeps the rest if on both halves the page excess is within x0.5-2, h2 within 0.15, length within 0.3,
hapaxes within 5 pp, junction at least half the manuscript's.
Gates: G1 the steps on the whole manuscript come out as section 95 (1.19, 1.32 within 0.02: own seeds); G2 known
answer: a text of the model at c_l = .2, S_l = 2, eps_l = .8 (seed 999) is fitted back to c_l and S_l within one grid
step, and the line step at that point exceeds c_l = 0 by more than 0.1 (signal); G3 a global shuffle of a generated
text gives both steps 0.85-1.15.
usage: python3 -I scripts/line_set.py pages.json --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import itertools
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import activevocab2 as A2
import linerules as lr
import naibbe as NB
import narrow_rule as NR
import synth as sy
import voy
from activevocab import ActiveSet
from selfcopy2 import learn_ops, edit, Pool, pages_of

AV = A2.AV                                                        # section 27, fitted on that half
S28 = {'чётные': (dict(A=.02, B=0.), (1.0, .9, 50)),             # section 28, fitted on that half
       'нечётные': (dict(A=.01, B=0.), (.6, .5, 200))}
GRID = dict(c=(0., .05, .1, .2, .3), S=(1, 2, 4), eps=(.5, .8, 1.))
SEEDS_FIT = 3
SEEDS_TEST = 10
KNOWN = (.2, 2, .8)
PARTNERS = 5
SEED_LINE = NR.SEED + 9601
SEED_PAGE = NR.SEED + 9602
NAMES = ['чётные', 'нечётные']


# ---------- generator ----------

def generate(shape, keys, M, pool, ops, av, q, wpar, tops, line_set, rng):
    """activevocab2.generate with a line set (c_l, S_l, eps_l) as one more source of word candidates."""
    c, S, T, eps = av
    sigma, rho, N = wpar
    cl, Sl, el = line_set
    out, sets, wts = [], {}, {}
    for (lang, lines), key in zip(shape, keys):
        A = sets.setdefault(key, ActiveSet(S, T, lang, pool, rng))
        if key not in wts:
            wts[key] = A2.Weights(tops[lang][:N], sigma, rho, rng)
        else:
            wts[key].next_page(rng)
        Wt = wts[key]
        page = []
        for par, n in lines:
            seeds = pool.take(lang, Sl, rng) if cl else []
            line = []
            for i in range(n):
                prev = '^' if i == 0 else line[-1][-1]
                cands = []
                for _ in range(sy.K):
                    u = rng.random()
                    if u < cl:
                        w = rng.choice(seeds)
                        if rng.random() < el:
                            w = edit(w, ops, rng)
                    elif rng.random() < c:
                        w = rng.choice(A.ws)
                        if eps and rng.random() < eps:
                            w = edit(w, ops, rng)
                    else:
                        w = Wt.draw(pool, lang, rng)
                    cands.append(w)
                wt = M['W'].get(prev if not (i == 0 and par) else None)
                word = rng.choices(cands, [wt.get(x[0], .05) if wt else 1 for x in cands])[0]
                if i > 0 and rng.random() < q[lang]:
                    e = edit(line[-1], ops, rng)
                    if e != line[-1]:
                        word = e
                line.append(word)
                A.step(pool, rng)
            if line and not par and line[0][:2] in ('ch', 'sh') and rng.random() < M['p_add']:
                line[0] = rng.choices(list(M['added']), list(M['added'].values()))[0] + line[0]
            if len(line) >= 2 and line[-1][-1] in 'rl' and rng.random() < M['p_m']:
                line[-1] = line[-1][:-1] + 'm'
            page.append(line)
        out.append(page)
    return out


# ---------- steps ----------

def steps(pages, keys):
    """-> (line / same page, same page / other page of the same language)."""
    L = [(pi, k[1], l) for pi, (p, k) in enumerate(zip(pages, keys)) for l in p if l]
    by_page, by_lang = defaultdict(list), defaultdict(list)
    for i, (p, g, _) in enumerate(L):
        by_page[p].append(i)
        by_lang[g].append(i)
    cnt = Counter()
    for _, _, l in L:
        for a, b in itertools.combinations(l, 2):
            cnt['lp'] += 1
            cnt['ln'] += voy.near(a, b)
    for tag, seed in (('p', SEED_LINE), ('o', SEED_PAGE)):
        rng = random.Random(seed)
        for i, (p, g, l) in enumerate(L):
            pool = by_page[p] if tag == 'p' else by_lang[g]
            for _ in range(PARTNERS):
                for _ in range(200):
                    j = pool[rng.randrange(len(pool))]
                    if (j != i) if tag == 'p' else (L[j][0] != p):
                        break
                else:
                    continue
                for a in l:
                    for b in L[j][2]:
                        cnt[tag + 'p'] += 1
                        cnt[tag + 'n'] += voy.near(a, b)
    r = {k: cnt[k + 'n'] / cnt[k + 'p'] for k in ('l', 'p', 'o')}
    return r['l'] / r['p'], r['p'] / r['o']


def others(pages):
    ls = [l for p in pages for l in p if l]
    ws = [w for l in ls for w in l]
    c = Counter(ws)
    return dict(h2=voy.h2(ws), mlen=sum(map(len, ws)) / len(ws), hapax=sum(v == 1 for v in c.values()) / len(c),
                junction=NB.junction(ls), adj=voy.nears(ws))


def measure(pages, keys):
    lp, po = steps(pages, keys)
    return dict(lp=lp, po=po, **others(pages))


# ---------- setup per half ----------

def setup(L, halves, fi):
    Lf = [l for l in L if l['page'] in set(halves[fi])]
    M = sy.fit(Lf, lr.derive(Lf))
    real, keys = pages_of(Lf, halves[fi])
    shape = sy.shape_of(Lf)
    ops = learn_ops(real)
    pool = Pool(M['chain'], 150000, random.Random(7))
    tops = {lang: [w for w, _ in Counter(ws).most_common(200)] for lang, ws in pool.ws.items()}
    return dict(M=M, real=real, keys=keys, shape=shape, ops=ops, pool=pool, tops=tops, av=AV[NAMES[fi]])


def gen(H, q, w, ls, seed, av=None):
    return generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], av or H['av'], q, w, H['tops'], ls,
                    random.Random(seed))


Q0, W0 = dict(A=0., B=0.), (0, 0, 0)
WORKERS = 12
_H = None


def _steps_job(a):
    q, w, ls, seed = a
    return steps(gen(_H, q, w, ls, seed), _H['keys'])


def _measure_job(a):
    q, w, ls, seed = a
    return measure(gen(_H, q, w, ls, seed), _H['keys'])


def pmap(H, fn, jobs):
    """Jobs in parallel (fork, every job has its own seed, so the output does not depend on the order)."""
    global _H
    _H = H
    with multiprocessing.get_context('fork').Pool(WORKERS) as p:
        return p.map(fn, jobs)


def fit(H, target_lp, label):
    pts = [p for p in itertools.product(GRID['c'], GRID['S'], GRID['eps']) if p[0] > 0 or p[1:] == (1, .5)]
    res = pmap(H, _steps_job, [(Q0, W0, p, 100 + s) for p in pts for s in range(SEEDS_FIT)])
    rows = []
    for k, p in enumerate(pts):
        lp = statistics.mean(r[0] for r in res[k * SEEDS_FIT:(k + 1) * SEEDS_FIT])
        rows.append((abs(lp - target_lp), p, lp))
    rows.sort()
    print(f'  {label}: цель «строка / страница» {target_lp:.3f}; лучшие (c_l, S_l, eps_l)')
    for d, p, v in rows[:5]:
        print(f'    c_l={p[0]:.2f} S_l={p[1]} eps_l={p[2]:.1f}  строка / страница {v:.3f}')
    return rows[0][1]


def step_ok(a, b, grid):
    return abs(grid.index(a) - grid.index(b)) <= 1


# ---------- gates ----------

def g1(P):
    import line_ladder as LL
    L = LL.manuscript_lines()
    pages, keys, last = [], [], None
    for l in L:
        if l['page'] != last:
            pages.append([]); keys.append((l['section'], l['lang'])); last = l['page']
        pages[-1].append(l['words'])
    lp, po = steps(pages, keys)
    ok = abs(lp - 1.19) <= .02 and abs(po - 1.32) <= .02
    print(f'G1 steps on the whole manuscript (own seeds): line / page {lp:.3f}, page / other {po:.3f} (need 1.19, 1.32 '
          f'within 0.02): ' + ('passed' if ok else 'FAILED'))
    return ok


def g2_g3(H):
    res = pmap(H, _steps_job, [(Q0, W0, p, 300 + s) for p in ((0., 1, .5), KNOWN) for s in range(SEEDS_FIT)])
    k0 = statistics.mean(r[0] for r in res[:SEEDS_FIT])
    k1 = statistics.mean(r[0] for r in res[SEEDS_FIT:])
    fake = gen(H, Q0, W0, KNOWN, 999)
    flat = [w for p in fake for l in p for w in l]
    random.Random(998).shuffle(flat)
    it = iter(flat)
    sh = [[[next(it) for _ in l] for l in p] for p in fake]
    s_lp, s_po = steps(sh, H['keys'])
    ok3 = 0.85 <= s_lp <= 1.15 and 0.85 <= s_po <= 1.15
    print(f'G3 global shuffle of a generated text: line / page {s_lp:.3f}, page / other {s_po:.3f} (0.85-1.15): '
          + ('passed' if ok3 else 'FAILED'))
    sig = k1 - k0 > .1
    print(f'G2 signal: line / page at the known point {k1:.3f}, without the line set {k0:.3f} (need difference > 0.1): '
          + ('passed' if sig else 'FAILED'))
    got = fit(H, steps(fake, H['keys'])[0], 'самопроверка, подбор на тексте генератора')
    ok2 = sig and step_ok(got[0], KNOWN[0], GRID['c']) and step_ok(got[1], KNOWN[1], GRID['S'])
    print(f'G2 known answer {KNOWN}: fitted back {got} (c_l and S_l within one grid step): '
          + ('passed' if ok2 else 'FAILED'))
    return ok2 and ok3


def gates(P, L, halves, full=True):
    H = setup(L, halves, 0)
    ok = True
    if full:
        ok &= g1(P)
    ok &= g2_g3(H)
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arms ----------

def tol(v, ms):
    out = []
    for k, name in (('lp', 'строка'), ('po', 'страница')):
        ex, exm = v[k] - 1, ms[k] - 1
        if exm <= 0 or not 0.5 <= ex / exm <= 2:
            out.append(name)
    if abs(v['h2'] - ms['h2']) > AR.TOL['h2']: out.append('h2')
    if abs(v['mlen'] - ms['mlen']) > AR.TOL['mlen']: out.append('длина')
    if abs(v['hapax'] - ms['hapax']) > AR.TOL['hapax']: out.append('гапаксы')
    if v['junction'] < .5 * ms['junction']: out.append('стык')
    return out


HEAD = (f'  {"текст":<34} {"строка/стр.":>11} {"стр./другая":>11} {"h2":>5} {"длина":>5} {"гап.":>6} {"стык":>6} '
        f'{"±1 вплотную":>11}  вне допуска')


def row(tag, v, ms=None, sd=None):
    s = (f'  {tag:<34} {v["lp"]:11.3f} {v["po"]:11.3f} {v["h2"]:5.2f} {v["mlen"]:5.2f} {100 * v["hapax"]:5.1f}% '
         f'{v["junction"]:6.3f} {v["adj"]:11.1f}')
    if ms is not None:
        s += '  ' + (', '.join(tol(v, ms)) or '—')
    if sd:
        s += f'   (разброс зёрен: строка ±{sd[0]:.3f}, страница ±{sd[1]:.3f})'
    return s


def mean_of(vs):
    return {k: statistics.mean(v[k] for v in vs) for k in vs[0]}


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith('--'):
        print(__doc__)
        return
    P = voy.load(args[0])
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    halves = [[p for i, p in enumerate(pages) if i % 2 == 0], [p for i, p in enumerate(pages) if i % 2 == 1]]
    if '--selftest' in args:
        sys.exit(0 if gates(P, L, halves, full=False) else 1)
    if not gates(P, L, halves, full=True):
        sys.exit(1)
    if '--gates' in args:
        return
    chosen = {}
    verdict = {}
    for fi, ti in ((0, 1), (1, 0)):
        Hf = setup(L, halves, fi)
        Lt = [l for l in L if l['page'] in set(halves[ti])]
        real_t, keys_t = pages_of(Lt, halves[ti])
        Ht = dict(Hf, real=real_t, keys=keys_t, shape=sy.shape_of(Lt))   # generator trained on the fitting half
        mf = measure(Hf['real'], Hf['keys'])
        print(f'\n==== подбор на «{NAMES[fi]}» (активный словарь раздела 27: {Hf["av"]}), проверка на «{NAMES[ti]}»')
        ls = fit(Hf, mf['lp'], 'набор строки')
        chosen[NAMES[fi]] = ls
        ms = measure(Ht['real'], Ht['keys'])
        print(f'\n  проверка на «{NAMES[ti]}» ({len(Ht["real"])} стр.; {SEEDS_TEST} зёрен; цепочка и параметры — с '
              f'«{NAMES[fi]}», форма страниц — с «{NAMES[ti]}», как в разделе 28)')
        print(HEAD)
        print(row('рукопись', ms))
        q28, w28 = S28[NAMES[fi]]
        for tag, q, w, lset in (('раздел 27', Q0, W0, (0., 1, .5)), ('раздел 28 (обе добавки)', q28, w28, (0., 1, .5)),
                                ('раздел 27 + набор строки', Q0, W0, ls)):
            vs = pmap(Ht, _measure_job, [(q, w, lset, 200 + s) for s in range(SEEDS_TEST)])
            v = mean_of(vs)
            sd = (statistics.pstdev(x['lp'] for x in vs), statistics.pstdev(x['po'] for x in vs))
            print(row(tag, v, ms, sd))
            verdict.setdefault(tag, []).append(tol(v, ms))
    print(f'\nвыбрано на двух половинах: {chosen}')
    for tag, ms_ in verdict.items():
        print(f'  {tag}: вне допуска — ' + '; '.join(', '.join(m) or 'ничего' for m in ms_))


if __name__ == '__main__':
    main()
