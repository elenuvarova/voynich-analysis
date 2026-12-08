"""Section 97: where the line step of the section-27 generator comes from, and whether the manuscript's line step is a
property of the line or of the distance between words.

Section 96: the section-27 generator gives both lower steps of section 95 (line over page, page over other pages) with
h2, length, hapaxes and junction. Its active set is renewed gradually (S = 5 words, each lives about T = 100-300
words), so words of one line share the set more often than words ten lines apart: the line step may be recency.
  measure D  distance-matched line ratio: for word pairs at reading distance d = 1..7 inside a page, one-sign pairs
             (voy.near) in the same line against pairs across a line break at the same d; pooled over the d that have
             pairs across a break, as sum(inside near) / sum(inside pairs x across rate at that d). All words, and internal words only (first
             and last word of every line left out, as in section 22). 95 % intervals by resampling pages (500, SEED + 9720).
  steps      line / page and page / other page of the language, as section 96 (line_set.steps).
  arm 1  the manuscript (whole and both halves): D (all, internal) and the steps.
  arm 2  the section-27 model on both halves (chain and parameters of the fitting half, page shapes of the test half,
         10 seeds 200-209, as section 96), whole and with one part switched off: line rules (start prefix, end -m),
         junction weights (candidate chosen uniformly), the active set (c = 0), and the set renewed whole at every
         page instead of word by word (no recency inside a page). Measures: steps, D, h2, hapaxes, junction.
Rule: the model's line step comes from the set's recency if switching the set off leaves less than half of the line
excess and the page-renewed set gives line / page <= 1.05 on both halves. The manuscript's line step is the line,
not the distance, if the 95 % interval of D (internal words) lies above 1; it is the distance if D is within
0.9-1.1 and its interval contains 1.
Gates: G1 the full model generates the same text as line_set.generate (every seed of both halves) and the section-96
rows come out again; G2 known answer (seed SEED + 9731): a stream with recency only (each word, with probability .5,
one edit of a word 1-5 back, otherwise from a fixed vocabulary), cut into lines of 8 and pages of 29 lines, gives
D 0.9-1.1 (all words and internal words) while line / page > 1.1; planted line families give D > 1.5; G3 the steps on the whole manuscript as
section 96 (1.184, 1.315).
usage: python3 -I scripts/line_or_distance.py data/pages.json --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import activevocab2 as A2
import line_set as LS
import narrow_rule as NR
import synth as sy
import voy
from activevocab import ActiveSet
from selfcopy2 import edit, pages_of

DMAX = 7
N_BOOT = 500
SEED_BOOT = NR.SEED + 9720
SEED_PLANT = NR.SEED + 9731
SEEDS_TEST = 10
VARIANTS = [('модель раздела 27', dict()),
            ('без правил строки', dict(rules=False)),
            ('без весов стыка', dict(junction=False)),
            ('без набора (c = 0)', dict(set_mode='none')),
            ('набор целиком на каждой странице', dict(set_mode='page'))]


# ---------- generator with switches ----------

class PageSet:
    """The active set drawn anew at every page and never renewed inside it."""
    def __init__(self, S, lang, pool, rng):
        self.S, self.lang = S, lang
        self.ws = pool.take(lang, S, rng)

    def new_page(self, pool, rng):
        self.ws = pool.take(self.lang, self.S, rng)

    def step(self, pool, rng):
        pass


def generate(shape, keys, M, pool, ops, av, rng, rules=True, junction=True, set_mode='renew'):
    """line_set.generate without the line set and the section-28 additions, with parts that can be switched off.
    With all parts on, the same random draws in the same order as line_set.generate (gate G1)."""
    c, S, T, eps = av
    if set_mode == 'none':
        c = 0.
    out, sets, wts = [], {}, {}
    for (lang, lines), key in zip(shape, keys):
        if set_mode == 'page':
            if key not in sets:
                sets[key] = PageSet(S, lang, pool, rng)
            else:
                sets[key].new_page(pool, rng)
            A = sets[key]
        else:
            A = sets.setdefault(key, ActiveSet(S, T, lang, pool, rng))
        if key not in wts:
            wts[key] = A2.Weights([], 0, 0, rng)
        Wt = wts[key]
        page = []
        for par, n in lines:
            line = []
            for i in range(n):
                prev = '^' if i == 0 else line[-1][-1]
                cands = []
                for _ in range(sy.K):
                    rng.random()                      # the line set's draw in line_set.generate (c_l = 0)
                    if rng.random() < c:
                        w = rng.choice(A.ws)
                        if eps and rng.random() < eps:
                            w = edit(w, ops, rng)
                    else:
                        w = Wt.draw(pool, lang, rng)
                    cands.append(w)
                wt = M['W'].get(prev if not (i == 0 and par) else None) if junction else None
                word = rng.choices(cands, [wt.get(x[0], .05) if wt else 1 for x in cands])[0]
                if i > 0:
                    rng.random()                      # the neighbour-edit draw in line_set.generate (q = 0)
                line.append(word)
                A.step(pool, rng)
            if rules and line and not par and line[0][:2] in ('ch', 'sh') and rng.random() < M['p_add']:
                line[0] = rng.choices(list(M['added']), list(M['added'].values()))[0] + line[0]
            if rules and len(line) >= 2 and line[-1][-1] in 'rl' and rng.random() < M['p_m']:
                line[-1] = line[-1][:-1] + 'm'
            page.append(line)
        out.append(page)
    return out


# ---------- measure D ----------

def dist_counts(pages, internal):
    """-> per page: {d: [inside near, inside pairs, across near, across pairs]}."""
    out = []
    for p in pages:
        seq = []
        for li, l in enumerate(p):
            for wi, w in enumerate(l):
                if internal and (wi == 0 or wi == len(l) - 1):
                    seq.append(None)
                else:
                    seq.append((li, w))
        c = {d: [0, 0, 0, 0] for d in range(1, DMAX + 1)}
        for d in range(1, DMAX + 1):
            for a, b in zip(seq, seq[d:]):
                if a is None or b is None:
                    continue
                k = 0 if a[0] == b[0] else 2
                c[d][k + 1] += 1
                c[d][k] += voy.near(a[1], b[1])
        out.append(c)
    return out


def d_ratio(cs):
    tot = {d: [sum(c[d][k] for c in cs) for k in range(4)] for d in range(1, DMAX + 1)}
    use = [t for t in tot.values() if t[3] and t[2]]   # only distances that have pairs across a line break
    num = sum(t[0] for t in use)
    den = sum(t[1] * t[2] / t[3] for t in use)
    return num / den if den else float('nan')


def d_measure(pages, internal):
    cs = dist_counts(pages, internal)
    rng = random.Random(SEED_BOOT)
    xs = sorted(d_ratio([cs[rng.randrange(len(cs))] for _ in cs]) for _ in range(N_BOOT))
    return d_ratio(cs), (xs[int(.025 * N_BOOT)], xs[int(.975 * N_BOOT) - 1])


def measure(pages, keys, ci=False):
    lp, po = LS.steps(pages, keys)
    v = dict(lp=lp, po=po, **LS.others(pages))
    for tag, internal in (('D', False), ('Di', True)):
        if ci:
            v[tag], v[tag + '_ci'] = d_measure(pages, internal)
        else:
            v[tag] = d_ratio(dist_counts(pages, internal))
    return v


# ---------- parallel generation ----------

_H = None


def _job(a):
    kw, seed = a
    return measure(generate(_H['shape'], _H['keys'], _H['M'], _H['pool'], _H['ops'], _H['av'], random.Random(seed),
                            **kw), _H['keys'])


def pmap(H, jobs):
    global _H
    _H = H
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as p:
        return p.map(_job, jobs)


def halves_of(P):
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    return L, [[p for i, p in enumerate(pages) if i % 2 == 0], [p for i, p in enumerate(pages) if i % 2 == 1]]


def test_setup(L, halves, fi, ti):
    Hf = LS.setup(L, halves, fi)
    Lt = [l for l in L if l['page'] in set(halves[ti])]
    real_t, keys_t = pages_of(Lt, halves[ti])
    return dict(Hf, real=real_t, keys=keys_t, shape=sy.shape_of(Lt))


# ---------- gates ----------

def g1(L, halves):
    ok = True
    for fi, ti in ((0, 1), (1, 0)):
        H = test_setup(L, halves, fi, ti)
        for s in range(SEEDS_TEST):
            a = generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(200 + s))
            b = LS.gen(H, LS.Q0, LS.W0, (0., 1, .5), 200 + s)
            ok &= a == b
        vs = pmap(H, [(dict(), 200 + s) for s in range(SEEDS_TEST)])
        v = {k: statistics.mean(x[k] for x in vs) for k in ('lp', 'po', 'h2')}
        want = {0: ('1.086', '1.393', '2.23'), 1: ('1.186', '1.257', '2.24')}[fi]
        got = (f'{v["lp"]:.3f}', f'{v["po"]:.3f}', f'{v["h2"]:.2f}')
        ok &= got == want
        print(f'   G1 {LS.NAMES[fi]} -> {LS.NAMES[ti]}: {got} (section 96: {want})')
    print('G1 the full model = line_set.generate on every seed, section-96 rows again: ' + ('passed' if ok else 'FAILED'))
    return ok


def g2():
    rng = random.Random(SEED_PLANT)
    letters = 'bcdfghjklm'
    vocab = sorted({''.join(rng.choice(letters) for _ in range(rng.choice((4, 5, 6)))) for _ in range(6000)})
    ops = [('sub', i) for i in range(6)]

    def mutate(w):
        i = rng.randrange(len(w))
        return w[:i] + rng.choice(letters) + w[i + 1:]
    stream = []
    for _ in range(70 * 29 * 8):
        if stream and rng.random() < .5:
            stream.append(mutate(stream[-rng.randint(1, min(5, len(stream)))]))
        else:
            stream.append(rng.choice(vocab))
    lines = [stream[i:i + 8] for i in range(0, len(stream), 8)]
    pages = [lines[i:i + 29] for i in range(0, len(lines), 29)]
    keys = [('-', '-')] * len(pages)
    d0 = d_ratio(dist_counts(pages, False))
    d0i = d_ratio(dist_counts(pages, True))
    lp0 = LS.steps(pages, keys)[0]
    fam = []
    for p in range(70):
        pg = []
        for _ in range(29):
            own = rng.sample(vocab, 2)
            pg.append([mutate(rng.choice(own)) if rng.random() < .5 else rng.choice(vocab) for _ in range(8)])
        fam.append(pg)
    d1 = d_ratio(dist_counts(fam, False))
    ok = 0.9 <= d0 <= 1.1 and 0.9 <= d0i <= 1.1 and lp0 > 1.1 and d1 > 1.5
    print(f'G2 known answer: recency-only stream D {d0:.3f}, internal words {d0i:.3f} (both 0.9-1.1) while line / page '
          f'{lp0:.3f} (> 1.1); planted line '
          f'families D {d1:.3f} (> 1.5): ' + ('passed' if ok else 'FAILED'))
    return ok


def g3():
    ok = LS.g1(None)
    print('G3 steps on the whole manuscript as section 96: ' + ('passed' if ok else 'FAILED'))
    return ok


def gates(P, full=True):
    ok = g2()
    if full:
        ok &= g3()
        L, halves = halves_of(P)
        ok &= g1(L, halves)
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arms ----------

def ms_whole():
    import line_ladder as LL
    L = LL.manuscript_lines()
    pages, keys, last = [], [], None
    for l in L:
        if l['page'] != last:
            pages.append([]); keys.append((l['section'], l['lang'])); last = l['page']
        pages[-1].append(l['words'])
    return pages, keys


def tol(v, ms):
    out = []
    for k, name in (('lp', 'строка'), ('po', 'страница')):
        ex, exm = v[k] - 1, ms[k] - 1
        if exm <= 0 or not 0.5 <= ex / exm <= 2:
            out.append(name)
    if abs(v['h2'] - ms['h2']) > AR.TOL['h2']: out.append('h2')
    if abs(v['hapax'] - ms['hapax']) > AR.TOL['hapax']: out.append('гапаксы')
    if v['junction'] < .5 * ms['junction']: out.append('стык')
    return out


HEAD = (f'  {"текст":<34} {"строка/стр.":>11} {"стр./другая":>11} {"D все":>6} {"D внутр.":>8} {"h2":>5} {"гап.":>6} '
        f'{"стык":>6}  вне допуска')


def row(tag, v, ms=None):
    s = (f'  {tag:<34} {v["lp"]:11.3f} {v["po"]:11.3f} {v["D"]:6.3f} {v["Di"]:8.3f} {v["h2"]:5.2f} '
         f'{100 * v["hapax"]:5.1f}% {v["junction"]:6.3f}')
    if ms is not None:
        s += '  ' + (', '.join(tol(v, ms)) or '—')
    return s


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith('--'):
        print(__doc__)
        return
    P = voy.load(args[0])
    if '--selftest' in args:
        sys.exit(0 if gates(P, full=False) else 1)
    if not gates(P, full=True):
        sys.exit(1)
    if '--gates' in args:
        return
    L, halves = halves_of(P)

    print('\n== Плечо 1. Рукопись: строка или расстояние')
    pages, keys = ms_whole()
    v = measure(pages, keys, ci=True)
    print(f'  вся рукопись: строка / страница {v["lp"]:.3f}, страница / другая {v["po"]:.3f}; '
          f'D (все слова) {v["D"]:.3f} [{v["D_ci"][0]:.3f}–{v["D_ci"][1]:.3f}], '
          f'D (внутренние слова) {v["Di"]:.3f} [{v["Di_ci"][0]:.3f}–{v["Di_ci"][1]:.3f}]')
    cs = dist_counts(pages, True)
    print('  внутренние слова по расстоянию: d, пар «±1» в строке / пар, через перенос / пар, отношение')
    for d in range(1, DMAX + 1):
        t = [sum(c[d][k] for c in cs) for k in range(4)]
        r = (t[0] / t[1]) / (t[2] / t[3]) if t[1] and t[3] and t[2] else float('nan')
        print(f'    d={d}: {t[0]:5d} / {t[1]:6d}   {t[2]:5d} / {t[3]:6d}   {r:.3f}')

    print('\n== Плечо 2. Модель раздела 27 с выключенными частями')
    for fi, ti in ((0, 1), (1, 0)):
        H = test_setup(L, halves, fi, ti)
        ms = measure(H['real'], H['keys'], ci=True)
        print(f'\n  -- параметры и цепочка с «{LS.NAMES[fi]}», проверка на «{LS.NAMES[ti]}» ({SEEDS_TEST} зёрен)')
        print(HEAD)
        print(row('рукопись', ms) + f'   D внутр. [{ms["Di_ci"][0]:.3f}–{ms["Di_ci"][1]:.3f}]')
        for tag, kw in VARIANTS:
            vs = pmap(H, [(kw, 200 + s) for s in range(SEEDS_TEST)])
            v = {k: statistics.mean(x[k] for x in vs) for k in vs[0]}
            sd = statistics.pstdev(x['lp'] for x in vs)
            print(row(tag, v, ms) + f'   (строка ±{sd:.3f})')


if __name__ == '__main__':
    main()
