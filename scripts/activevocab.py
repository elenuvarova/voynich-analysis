"""Test 27. "Active vocabulary" on top of the generator of tests 21 and 23.
Instead of a page vocabulary (test 21) or copying recent words (test 23): an active set of S words drawn from the letter
chain. With probability c a word candidate is a member of the set (uniform), with probability eps it gets one edit (the
edits of test 23). Otherwise the candidate is a fresh chain word. Each member is replaced by a fresh chain word at rate
1/T per word, so a member lives T words on average. The set lives across pages of one section and language (book order
inside the half). Extra model: a second, slow set (S2 = 40, T2 = 1000 / 3000, share c2) on top of the fitted fast one.
Fit, checks and known-answer test as written in findings.md before the run.
usage: activevocab.py pages.json [--quick]"""
import os, sys, random, statistics, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import synth as sy, linerules as lr, burst as bu
from selfcopy2 import learn_ops, edit, Pool, measure, loss, pages_of, fmt, D

GRID = dict(c=(.05, .1, .2, .3), S=(5, 15, 40), T=(30, 100, 300, 1000), eps=(0., .5, .8))
SLOW = dict(c2=(.05, .1, .2), T2=(1000, 3000))
S2 = 40
SEEDS_FIT = 3
SEEDS_TEST = 10
KNOWN = (.2, 15, 100, .5)


class ActiveSet:
    def __init__(self, S, T, lang, pool, rng):
        self.ws = pool.take(lang, S, rng); self.rate = S / T; self.lang = lang
        self.next = rng.expovariate(self.rate); self.t = 0.

    def step(self, pool, rng):
        """One word has been written: replace members whose time has come."""
        self.t += 1
        while self.next <= self.t:
            self.ws[rng.randrange(len(self.ws))] = pool.take(self.lang, 1, rng)[0]
            self.next += rng.expovariate(self.rate)


def generate(shape, keys, M, pool, ops, c, S, T, eps, rng, slow=None):
    """slow = (c2, S2, T2) or None."""
    out = []; fast_sets = {}; slow_sets = {}
    for (lang, lines), key in zip(shape, keys):
        A = fast_sets.setdefault(key, ActiveSet(S, T, lang, pool, rng))
        B = slow_sets.setdefault(key, ActiveSet(slow[1], slow[2], lang, pool, rng)) if slow else None
        c2 = slow[0] if slow else 0.
        page = []
        for par, n in lines:
            line = []
            for i in range(n):
                prev = '^' if i == 0 else line[-1][-1]
                cands = []
                for _ in range(sy.K):
                    u = rng.random()
                    if u < c or (B and u < c + c2):
                        w = rng.choice(A.ws if u < c else B.ws)
                        if eps and rng.random() < eps: w = edit(w, ops, rng)
                    else:
                        w = pool.take(lang, 1, rng)[0]
                    cands.append(w)
                wt = M['W'].get(prev if not (i == 0 and par) else None)
                word = rng.choices(cands, [wt.get(x[0], .05) if wt else 1 for x in cands])[0]
                line.append(word); A.step(pool, rng)
                if B: B.step(pool, rng)
            if line and not par and line[0][:2] in ('ch', 'sh') and rng.random() < M['p_add']:
                line[0] = rng.choices(list(M['added']), list(M['added'].values()))[0] + line[0]
            if len(line) >= 2 and line[-1][-1] in 'rl' and rng.random() < M['p_m']:
                line[-1] = line[-1][:-1] + 'm'
            page.append(line)
        out.append(page)
    return out


def spread(pages, keys):
    sp = bu.spread([(k, [w for l in p for w in l if w is not None]) for k, p in zip(keys, pages)])
    mid = sorted(o / e for w, (c, o, e) in sp.items() if 50 <= c <= 149 and e < .9 * len(pages))
    return mid[len(mid) // 2] if mid else float('nan')


def mean_of(ms):
    return {k: statistics.mean(m[k] for m in ms) for k in ms[0]}


def fit(shape, keys, target, M, pool, ops, label):
    rows = []
    for c, S, T, eps in itertools.product(GRID['c'], GRID['S'], GRID['T'], GRID['eps']):
        ms = [measure(generate(shape, keys, M, pool, ops, c, S, T, eps, random.Random(100 + s)), keys) for s in range(SEEDS_FIT)]
        g = mean_of(ms); rows.append((loss(g, target), (c, S, T, eps), g))
    rows.sort(key=lambda x: x[0])
    print(f"  {label}: лучшие точки (c, S, T, ε) и потери")
    for l, p, g in rows[:8]:
        print(f"    c={p[0]:.2f} S={p[1]:2d} T={p[2]:4d} ε={p[3]:.1f}  потеря {l:7.1f}   разных {g['ttr']:.1%} повт. {g['reps']:.1f}  ±1: "
              + ' '.join(f"{g[('±1', d)]:.2f}" for d in D))
    return rows


def fit_slow(shape, keys, target_spread, M, pool, ops, fast):
    rows = []
    for c2, T2 in itertools.product(SLOW['c2'], SLOW['T2']):
        sp = []; ms = []
        for s in range(SEEDS_FIT):
            g = generate(shape, keys, M, pool, ops, *fast, random.Random(100 + s), slow=(c2, S2, T2))
            sp.append(spread(g, keys)); ms.append(measure(g, keys))
        rows.append((abs(statistics.mean(sp) - target_spread), (c2, S2, T2), statistics.mean(sp), mean_of(ms)))
    rows.sort(key=lambda x: x[0])
    print(f"  медленный набор поверх быстрого {fast}: цель разброса {target_spread:.2f}")
    for d, p, s, g in rows:
        print(f"    c2={p[0]:.2f} T2={p[2]:4d}  разброс {s:.3f}  потеря по ±1 {loss(g, TARGET):6.1f}  разных {g['ttr']:.1%} повт. {g['reps']:.1f}")
    return rows


COLS = [('ttr', 'разных', True), ('reps', 'повт.', False), ('hapax', 'гапаксов', True), ('edge', 'стык', False)] \
    + [(('±1', d), f'±1 d={d}', False) for d in (1, 2, 10, 30)] + [(('=', d), f'= d={d}', False) for d in (1, 2, 10)] \
    + [('spread', 'разброс', False)]


def header():
    print(f"  {'текст':40s}" + ''.join(f"{h:>13s}" for _, h, _ in COLS))


def report(name, vals):
    v = vals if isinstance(vals, list) else [vals]
    print(f"  {name:40s}" + ''.join(f"{fmt(v, k, p):>13s}" for k, _, p in COLS))
    return v


def checks(real, vals, fitted_other=None, fitted_here=None):
    """The six checks written before the run (5 and 6 are reported separately)."""
    def ok(k):
        xs = [v[k] for v in vals]; m = statistics.mean(xs); s = statistics.pstdev(xs)
        return abs(m - real[k]) <= max(2 * s, .05), m
    r = {}
    a, m1 = ok(('±1', 1)); b, m10 = ok(('±1', 10)); m30 = statistics.mean(v[('±1', 30)] for v in vals)
    r['1 профиль ±1'] = a and b and .95 <= m30 <= 1.12
    e1, me1 = ok(('=', 1)); me2 = statistics.mean(v[('=', 2)] for v in vals)
    r['2 профиль ='] = e1 and me2 >= me1
    r['3 гапаксы'] = abs(statistics.mean(v['hapax'] for v in vals) - real['hapax']) <= .015
    r['4 разброс'] = statistics.mean(v['spread'] for v in vals) <= .93
    print('    проверки: ' + '; '.join(f"{k} — {'да' if x else 'нет'}" for k, x in r.items()))
    return r


if __name__ == '__main__':
    rng = random.Random(27)
    P = voy.load(sys.argv[1])
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    halves = [[p for i, p in enumerate(pages) if i % 2 == 0], [p for i, p in enumerate(pages) if i % 2 == 1]]
    names = ['чётные', 'нечётные']
    if '--quick' in sys.argv:
        GRID.update(c=(.1, .3), S=(15,), T=(30, 300), eps=(0., .5)); SLOW.update(c2=(.1,), T2=(1000,)); SEEDS_TEST = 3
    chosen = {}
    if '--posthoc' in sys.argv:
        # Written AFTER the main run. (a) known-answer test at the point the manuscript selects (0.3, 5, 100, 0.5),
        # not at the pre-registered (0.2, 15, 100, 0.5) whose profile is nearly flat; (b) the main fit landed on the
        # grid edge (c = 0.3, S = 5): widen the grid past it, fit on even pages, check on odd.
        Lf = [l for l in L if l['page'] in set(halves[0])]; Lt = [l for l in L if l['page'] in set(halves[1])]
        M = sy.fit(Lf, lr.derive(Lf))
        real_f, keys_f = pages_of(Lf, halves[0]); real_t, keys_t = pages_of(Lt, halves[1])
        sh_f = sy.shape_of(Lf); sh_t = sy.shape_of(Lt); ops = learn_ops(real_f)
        pool = Pool(M['chain'], 150000, random.Random(7))
        TARGET = measure(real_f, keys_f)
        print("==== (а) самопроверка в точке, которую выбирает рукопись: (0.3, 5, 100, 0.5)")
        fake = generate(sh_f, keys_f, M, pool, ops, .3, 5, 100, .5, random.Random(999))
        r2 = fit(sh_f, keys_f, measure(fake, keys_f), M, pool, ops, 'подбор на генераторе')
        print(f"  возвращено: {r2[0][1]}", flush=True)
        print("\n==== (б) сетка за краем: c 0.3/0.4/0.5, S 2/3/5, T 30/100/300, ε 0.5/0.8; подбор на чётных")
        GRID.update(c=(.3, .4, .5), S=(2, 3, 5), T=(30, 100, 300), eps=(.5, .8))
        rows = fit(sh_f, keys_f, TARGET, M, pool, ops, 'подбор')
        best = rows[0][1]
        print(f"\n  проверка на «нечётные», {SEEDS_TEST} зёрен"); header()
        real = report('Войнич', measure(real_t, keys_t, True, rng))[0]
        vals = [measure(generate(sh_t, keys_t, M, pool, ops, *best, random.Random(200 + s)), keys_t, True, rng) for s in range(SEEDS_TEST)]
        report(f'активный словарь {best}', vals); checks(real, vals)
        sys.exit()

    for fi, ti in ((0, 1), (1, 0)):
        Lf = [l for l in L if l['page'] in set(halves[fi])]; Lt = [l for l in L if l['page'] in set(halves[ti])]
        signs = lr.derive(Lf); M = sy.fit(Lf, signs)
        real_f, keys_f = pages_of(Lf, halves[fi]); real_t, keys_t = pages_of(Lt, halves[ti])
        sh_f = sy.shape_of(Lf); sh_t = sy.shape_of(Lt)
        assert len(sh_f) == len(keys_f) and len(sh_t) == len(keys_t)
        ops = learn_ops(real_f)
        pool = Pool(M['chain'], 150000, random.Random(7))
        print(f"\n==== подбор на страницах «{names[fi]}», проверка на «{names[ti]}»", flush=True)
        TARGET = target = measure(real_f, keys_f)
        tsp = spread(real_f, keys_f)
        print(f"  цель: разных {target['ttr']:.1%}, повт. {target['reps']:.1f}, разброс {tsp:.2f}, ±1: " + ' '.join(f"{target[('±1', d)]:.2f}" for d in D))
        rows = fit(sh_f, keys_f, target, M, pool, ops, 'подбор')
        best = rows[0][1]; chosen[names[fi]] = best
        noedit = min((r for r in rows if r[1][3] == 0), key=lambda x: x[0])[1]
        print(f"  выбрано: c={best[0]} S={best[1]} T={best[2]} ε={best[3]};  лучшее без правок: {noedit}", flush=True)
        slow = fit_slow(sh_f, keys_f, tsp, M, pool, ops, best)[0][1]

        print(f"\n  проверка на «{names[ti]}» ({len(real_t)} стр.; генераторы — среднее±разброс по {SEEDS_TEST} зёрнам)")
        header()
        real = report('Войнич', measure(real_t, keys_t, True, rng))[0]
        for name, p, sl in [('активный словарь (выбранный)', best, None), ('активный словарь без правок', noedit, None),
                            (f'+ медленный набор c2={slow[0]} T2={slow[2]}', best, slow)]:
            vals = [measure(generate(sh_t, keys_t, M, pool, ops, *p, random.Random(200 + s), slow=sl), keys_t, True, rng)
                    for s in range(SEEDS_TEST)]
            report(name, vals); checks(real, vals)
        sys.stdout.flush()

        if fi == 0:
            print(f"\n  самопроверка: подбор на тексте генератора с известными параметрами (c, S, T, ε) = {KNOWN}")
            fake = generate(sh_f, keys_f, M, pool, ops, *KNOWN, random.Random(999))
            r2 = fit(sh_f, keys_f, measure(fake, keys_f), M, pool, ops, 'подбор на генераторе')
            print(f"  возвращено: {r2[0][1]}", flush=True)

    print(f"\nвыбрано на двух половинах: {chosen}")
