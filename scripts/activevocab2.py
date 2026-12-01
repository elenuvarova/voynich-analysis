"""Test 28. Two additions on top of the active vocabulary of test 27 (its parameters fixed as fitted on the same half).
(a) Page weights of frequent words: each of the N most frequent chain words gets a page factor g = exp(x), x follows an
    AR(1) process from page to page inside a section+language run: x' = rho x + sqrt(1 - rho^2) sigma z. Fresh words are
    drawn by rejection with acceptance g(w) / max g (g = 1 for the other words).
(b) Neighbour edit inside a line: with probability q (separately for languages A and B) a word that is not the first of its
    line is replaced by one edit of the previous word.
Fit (b) on the near-pair profile, distinct share and repeats; then (a) on the page spread of words seen 50-149 times; check
on the other half. Pre-registered in findings.md (section 28).
usage: activevocab2.py pages.json [--quick] [--signal]"""
import os, sys, math, random, statistics, itertools
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import synth as sy, linerules as lr
from selfcopy2 import learn_ops, edit, Pool, measure, loss, pages_of, D
from activevocab import ActiveSet, spread, mean_of, header, report, checks

AV = {'чётные': (.3, 5, 300, .5), 'нечётные': (.3, 5, 100, .5)}   # test 27, fitted on that half
GRID_Q = (0., .005, .01, .02, .04)
GRID_W = dict(sigma=(.3, .6, 1.), rho=(0., .5, .9), N=(50, 200))
SEEDS_FIT = 3
SEEDS_TEST = 10
KNOWN = dict(qA=.02, qB=.005, sigma=.6, rho=.5, N=200)


class Weights:
    def __init__(self, top, sigma, rho, rng):
        self.top = top; self.sigma = sigma; self.rho = rho
        self.x = {w: rng.gauss(0, sigma) for w in top} if sigma else {}
        self.set_g()

    def set_g(self):
        self.g = {w: math.exp(x) for w, x in self.x.items()}; self.G = max([1.] + list(self.g.values()))

    def next_page(self, rng):
        if not self.sigma: return
        a = math.sqrt(1 - self.rho ** 2)
        self.x = {w: self.rho * x + a * self.sigma * rng.gauss(0, 1) for w, x in self.x.items()}; self.set_g()

    def draw(self, pool, lang, rng):
        while True:
            w = pool.take(lang, 1, rng)[0]
            if rng.random() * self.G < self.g.get(w, 1.): return w


def generate(shape, keys, M, pool, ops, av, q, wpar, tops, rng):
    c, S, T, eps = av; sigma, rho, N = wpar
    out = []; sets = {}; wts = {}
    for (lang, lines), key in zip(shape, keys):
        A = sets.setdefault(key, ActiveSet(S, T, lang, pool, rng))
        if key not in wts: wts[key] = Weights(tops[lang][:N], sigma, rho, rng)
        else: wts[key].next_page(rng)
        Wt = wts[key]; page = []
        for par, n in lines:
            line = []
            for i in range(n):
                prev = '^' if i == 0 else line[-1][-1]
                cands = []
                for _ in range(sy.K):
                    if rng.random() < c:
                        w = rng.choice(A.ws)
                        if eps and rng.random() < eps: w = edit(w, ops, rng)
                    else:
                        w = Wt.draw(pool, lang, rng)
                    cands.append(w)
                wt = M['W'].get(prev if not (i == 0 and par) else None)
                word = rng.choices(cands, [wt.get(x[0], .05) if wt else 1 for x in cands])[0]
                if i > 0 and rng.random() < q[lang]:
                    e = edit(line[-1], ops, rng)
                    if e != line[-1]: word = e
                line.append(word); A.step(pool, rng)
            if line and not par and line[0][:2] in ('ch', 'sh') and rng.random() < M['p_add']:
                line[0] = rng.choices(list(M['added']), list(M['added'].values()))[0] + line[0]
            if len(line) >= 2 and line[-1][-1] in 'rl' and rng.random() < M['p_m']:
                line[-1] = line[-1][:-1] + 'm'
            page.append(line)
        out.append(page)
    return out


def fit_q(shape, keys, target, M, pool, ops, av, tops, label):
    rows = []
    for qA, qB in itertools.product(GRID_Q, GRID_Q):
        ms = [measure(generate(shape, keys, M, pool, ops, av, dict(A=qA, B=qB), (0, 0, 0), tops, random.Random(100 + s)), keys)
              for s in range(SEEDS_FIT)]
        g = mean_of(ms); rows.append((loss(g, target), (qA, qB), g))
    rows.sort(key=lambda x: x[0])
    print(f"  {label}: лучшие (qA, qB)")
    for l, p, g in rows[:5]:
        print(f"    qA={p[0]:.2f} qB={p[1]:.2f}  потеря {l:6.1f}  разных {g['ttr']:.1%} повт. {g['reps']:.1f}  ±1: " + ' '.join(f"{g[('±1', d)]:.2f}" for d in D))
    return rows


def fit_w(shape, keys, tsp, M, pool, ops, av, q, tops, label):
    rows = []
    for sigma, rho, N in itertools.product(GRID_W['sigma'], GRID_W['rho'], GRID_W['N']):
        sp = [spread(generate(shape, keys, M, pool, ops, av, q, (sigma, rho, N), tops, random.Random(100 + s)), keys) for s in range(SEEDS_FIT)]
        rows.append((abs(statistics.mean(sp) - tsp), (sigma, rho, N), statistics.mean(sp)))
    rows.sort(key=lambda x: x[0])
    print(f"  {label}: цель разброса {tsp:.3f}; лучшие (σ, ρ, N)")
    for d, p, s in rows[:6]:
        print(f"    σ={p[0]:.1f} ρ={p[1]:.1f} N={p[2]:3d}  разброс {s:.3f}")
    return rows


def peak(real, vals):
    """Extra check 7: near pairs peak at d=1: generator d=1 exceeds its own d=10 by at least half of what the manuscript does."""
    g1 = statistics.mean(v[('±1', 1)] for v in vals); g10 = statistics.mean(v[('±1', 10)] for v in vals)
    ok = (g1 - g10) >= .5 * (real[('±1', 1)] - real[('±1', 10)]) and g1 > g10
    print(f"    7 пик вплотную: d1−d10 у генератора {g1 - g10:+.2f}, у рукописи {real[('±1', 1)] - real[('±1', 10)]:+.2f} — {'да' if ok else 'нет'}")


if __name__ == '__main__':
    rng = random.Random(28)
    P = voy.load(sys.argv[1])
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    halves = [[p for i, p in enumerate(pages) if i % 2 == 0], [p for i, p in enumerate(pages) if i % 2 == 1]]
    names = ['чётные', 'нечётные']
    if '--quick' in sys.argv:
        GRID_Q = (0., .02); GRID_W.update(sigma=(.6,), rho=(.5,), N=(200,)); SEEDS_TEST = 3
    chosen = {}
    for fi, ti in ((0, 1), (1, 0)):
        Lf = [l for l in L if l['page'] in set(halves[fi])]; Lt = [l for l in L if l['page'] in set(halves[ti])]
        M = sy.fit(Lf, lr.derive(Lf))
        real_f, keys_f = pages_of(Lf, halves[fi]); real_t, keys_t = pages_of(Lt, halves[ti])
        sh_f = sy.shape_of(Lf); sh_t = sy.shape_of(Lt); ops = learn_ops(real_f)
        pool = Pool(M['chain'], 150000, random.Random(7))
        tops = {lang: [w for w, _ in Counter(ws).most_common(200)] for lang, ws in pool.ws.items()}
        av = AV[names[fi]]
        target = measure(real_f, keys_f); tsp = spread(real_f, keys_f)

        if '--signal' in sys.argv:
            # before the pre-registration: does the known point give a signal at all?
            print(f"==== сигнал в точке самопроверки {KNOWN} (на «{names[fi]}», 5 зёрен), против добавок = 0")
            for nm, q, w in [('без добавок', dict(A=0, B=0), (0, 0, 0)),
                             ('известная точка', dict(A=KNOWN['qA'], B=KNOWN['qB']), (KNOWN['sigma'], KNOWN['rho'], KNOWN['N']))]:
                gs = [generate(sh_f, keys_f, M, pool, ops, av, q, w, tops, random.Random(300 + s)) for s in range(5)]
                ms = [measure(g, keys_f) for g in gs]; sp = [spread(g, keys_f) for g in gs]
                print(f"  {nm:18s} ±1: " + ' '.join(f"{statistics.mean(m[('±1', d)] for m in ms):.2f}" for d in D)
                      + f"   разброс {statistics.mean(sp):.3f}±{statistics.pstdev(sp):.3f}")
            print(f"  рукопись           ±1: " + ' '.join(f"{target[('±1', d)]:.2f}" for d in D) + f"   разброс {tsp:.3f}")
            sys.exit()

        print(f"\n==== подбор на «{names[fi]}» (активный словарь {av}), проверка на «{names[ti]}»", flush=True)
        rq = fit_q(sh_f, keys_f, target, M, pool, ops, av, tops, 'правка соседа')
        q = dict(A=rq[0][1][0], B=rq[0][1][1])
        rw = fit_w(sh_f, keys_f, tsp, M, pool, ops, av, q, tops, 'вес частых слов')
        w = rw[0][1]; chosen[names[fi]] = (q, w)
        print(f"  выбрано: q={q}, (σ, ρ, N)={w}", flush=True)

        print(f"\n  проверка на «{names[ti]}» ({len(real_t)} стр.; {SEEDS_TEST} зёрен)"); header()
        av_t = av
        real = report('Войнич', measure(real_t, keys_t, True, rng))[0]
        for nm, qq, ww in [('тест 27 (без добавок)', dict(A=0, B=0), (0, 0, 0)), ('+ правка соседа', q, (0, 0, 0)),
                           ('+ вес частых слов', dict(A=0, B=0), w), ('+ обе добавки', q, w)]:
            vals = [measure(generate(sh_t, keys_t, M, pool, ops, av_t, qq, ww, tops, random.Random(200 + s)), keys_t, True, rng)
                    for s in range(SEEDS_TEST)]
            report(nm, vals); checks(real, vals); peak(real, vals)
        sys.stdout.flush()

        if fi == 0:
            print(f"\n  самопроверка: известная точка {KNOWN}")
            kq = dict(A=KNOWN['qA'], B=KNOWN['qB']); kw = (KNOWN['sigma'], KNOWN['rho'], KNOWN['N'])
            fake = generate(sh_f, keys_f, M, pool, ops, av, kq, kw, tops, random.Random(999))
            r1 = fit_q(sh_f, keys_f, measure(fake, keys_f), M, pool, ops, av, tops, 'правка соседа на генераторе')
            r2 = fit_w(sh_f, keys_f, spread(fake, keys_f), M, pool, ops, av, dict(A=r1[0][1][0], B=r1[0][1][1]), tops, 'вес на генераторе')
            print(f"  возвращено: q={r1[0][1]}, (σ, ρ, N)={r2[0][1]}", flush=True)
    print(f"\nвыбрано на двух половинах: {chosen}")
