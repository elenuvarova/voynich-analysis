"""Section 101: is the class repulsion of adjacent words (section 100: K(1) 0.922 [0.90-0.94]) the junction - the last
sign of a word setting the first sign of the next (section 11)?

Internal words only, only pairs of two words of >= 3 signs, classes as alternation.cls (Q = qo-, C = ch-/sh-, X), all
as section 100.
  K(d)    among pairs that are not one sign apart (voy.near), the share of same-class pairs at d over that share at
          d = 3-6 (section 100)
  Kj(d)   the same pairs, observed same-class pairs over the number expected if the class of the right word depends on
          the left word only through its last sign: sum over last signs e and classes c of n(e, left c) n(e, right c)
          / n(e), counted at the same d; divided by the same ratio at d = 3-6 (leaving out one-sign pairs removes
          same-class pairs more often, at every d, as for K)
  Wc(d)   one-sign pairs at d, standardised by the ordered class pair, rates from d = 3-6 (section 100)
  Wj(d)   the same with cells by (last sign of the left word, first sign of the right word): the junction cell
  arm 1  the manuscript: all, language A, language B; 95 % intervals by resampling pages (500, SEED + 10120)
  arm 2  the section-27 model (its junction = weights of the next first sign given the last sign) with and without the
         junction, both halves, 10 seeds (200-209); K(1), Kj(1), W(1), Wc(1), Wj(1)
Rule (manuscript, all): the junction explains the repulsion if Kj(1) has its interval containing 1; the repulsion is
beyond the junction if the interval is below 1; the junction predicts more repulsion than there is if it is above 1.
Gates: G1 K(1) and Wc(1) as section 100 (0.922, 1.136); G2 known answers (seed SEED + 10131; word = class prefix + 2
signs + an end sign; each class ends in its own sign with probability .6, otherwise any): (a) the class of the next word
set by the last sign of the word before: K(1) < 0.9, Kj(1) 0.95-1.05; (b) the class of the next word set by the class
of the word before: K(1) < 0.9, Kj(1) < 0.95; (c) neither: K(1), Kj(1) 0.95-1.05; G3 the section-27 generator is that
of section 97.
usage: python3 -I scripts/skip_junction.py data/pages.json --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_or_distance as LOD
import line_set as LS
import narrow_rule as NR
import voy
from alternation import cls
from skip_one import g3

N_BOOT = 500
SEED_BOOT = NR.SEED + 10120
SEED_PLANT = NR.SEED + 10131
SEEDS_TEST = 10
KEYS = ['K1', 'K2', 'Kj1', 'Kj2', 'W1', 'W2', 'Wc1', 'Wc2', 'Wj1', 'Wj2']


def bucket(d):
    return '1' if d == 1 else '2' if d == 2 else '3'


def count_page(p):
    a = defaultdict(lambda: [0, 0])
    for l in p:
        inn = l[1:-1]
        n = len(inn)
        for d in range(1, 7):
            b = bucket(d)
            for i in range(n - d):
                x, y = inn[i], inn[i + d]
                if len(x) < 3 or len(y) < 3:
                    continue
                near = voy.near(x, y)
                cx, cy = cls(x), cls(y)
                for k in (('n', b), ('c', b, cx, cy), ('j', b, x[-1], y[0])):
                    a[k][0] += near
                    a[k][1] += 1
                if not near:
                    a[('m', b)][0] += cx == cy
                    a[('m', b)][1] += 1
                    a[('e', b, x[-1], cx, cy)][1] += 1
    return dict(a)


def count(pages):
    return [count_page(p) for p in pages]


def total(acc, weights=None):
    t = defaultdict(lambda: [0, 0])
    items = enumerate(acc) if weights is None else ((i, acc[i]) for i in weights)
    for i, a in items:
        w = 1 if weights is None else weights[i]
        for k, (h, m) in a.items():
            t[k][0] += w * h
            t[k][1] += w * m
    return t


def ratios_t(t):
    def r(k):
        h, m = t.get(k, (0, 0))
        return h / m if m else float('nan')
    out = {}
    base, kb = r(('n', '3')), r(('m', '3'))
    kj = {b: kj_raw(t, b) for b in ('1', '2', '3')}
    for b in ('1', '2'):
        out['Kj' + b] = kj[b] / kj['3']
        out['W' + b] = r(('n', b)) / base
        out['K' + b] = r(('m', b)) / kb
        for tag in ('c', 'j'):
            obs = exp = 0.
            for k, (h, m) in t.items():
                if k[0] == tag and k[1] == b:
                    h3, m3 = t.get((tag, '3') + k[2:], (0, 0))
                    if m3:                                  # a cell never seen at d = 3-6 has no rate: left out
                        obs += h
                        exp += m * h3 / m3
            out['W' + tag + b] = obs / exp if exp else float('nan')
    return out


def kj_raw(t, b):
    """Observed same-class pairs (not one sign apart) at bucket b over the number expected from the last sign."""
    ne, nl, nr = Counter(), Counter(), Counter()
    same = 0
    for k, (h, m) in t.items():
        if k[0] == 'e' and k[1] == b:
            _, _, e, cx, cy = k
            ne[e] += m
            nl[e, cx] += m
            nr[e, cy] += m
            if cx == cy:
                same += m
    exp = sum(nl[e, c] * nr[e, c] / ne[e] for e in ne for c in 'QCX')
    return same / exp if exp else float('nan')


def ratios(acc):
    return ratios_t(total(acc))


def _boot(args):
    acc, seed = args
    rng = random.Random(seed)
    n = len(acc)
    ds = []
    for _ in range(N_BOOT):
        w = Counter(rng.randrange(n) for _ in range(n))
        ds.append(ratios_t(total(acc, w)))
    lo, hi = int(.025 * N_BOOT), int(.975 * N_BOOT) - 1
    return {k: (sorted(d[k] for d in ds)[lo], sorted(d[k] for d in ds)[hi]) for k in KEYS}


def boots(accs):
    with multiprocessing.get_context('fork').Pool(min(LS.WORKERS, len(accs))) as p:
        return p.map(_boot, [(a, SEED_BOOT) for a in accs])


# ---------- model ----------

_H = None


def _job(args):
    seed, junction = args
    H = _H
    pages = LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(seed),
                         junction=junction)
    return ratios(count(pages))


def pmap(H, jobs):
    global _H
    _H = H
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as p:
        return p.map(_job, jobs)


# ---------- gates ----------

def planted(rng, kind):
    pref = {'Q': 'qo', 'C': 'ch', 'X': 'o'}
    own = {'Q': 'y', 'C': 'l', 'X': 'n'}
    ends = 'ylnr'
    nxt = {'y': 'C', 'l': 'Q', 'n': None, 'r': None}     # (a): the last sign sets the next class
    other = {'Q': 'C', 'C': 'Q', 'X': None}               # (b): the class sets the next class

    def word(c):
        e = own[c] if rng.random() < .6 else rng.choice(ends)
        return pref[c] + ''.join(rng.choice('bdfg') for _ in range(2)) + e
    pages = []
    for _ in range(200):
        pg = []
        for _ in range(20):
            ws = []
            for j in range(9):
                c = rng.choice('QCX')
                if j and rng.random() < .7:
                    if kind == 'end' and nxt[ws[-1][-1]]:
                        c = nxt[ws[-1][-1]]
                    elif kind == 'class' and other[cls(ws[-1])]:
                        c = other[cls(ws[-1])]
                ws.append(word(c))
            pg.append(ws)
        pages.append(pg)
    return pages


def g2():
    r = {k: ratios(count(planted(random.Random(SEED_PLANT + i), k))) for i, k in enumerate(('end', 'class', 'none'))}
    a, b, z = r['end'], r['class'], r['none']
    ok_a = a['K1'] < 0.9 and 0.95 <= a['Kj1'] <= 1.05
    ok_b = b['K1'] < 0.9 and b['Kj1'] < 0.95
    ok_z = 0.95 <= z['K1'] <= 1.05 and 0.95 <= z['Kj1'] <= 1.05
    f = lambda d: ' '.join(f'{k} {d[k]:.2f}' for k in KEYS)  # noqa: E731
    print(f'G2a last sign sets the next class: {f(a)} (K1 < 0.9, Kj1 0.95-1.05): ' + ('passed' if ok_a else 'FAILED'))
    print(f'G2b class sets the next class: {f(b)} (K1 < 0.9, Kj1 < 0.95): ' + ('passed' if ok_b else 'FAILED'))
    print(f'G2c neither: {f(z)} (K1, Kj1 0.95-1.05): ' + ('passed' if ok_z else 'FAILED'))
    return ok_a and ok_b and ok_z


def g1(pages):
    r = ratios(count(pages))
    got = (f'{r["K1"]:.3f}', f'{r["Wc1"]:.3f}')
    ok = got == ('0.922', '1.136')
    print(f'G1 K(1), Wc(1) as section 100: {got} (need 0.922, 1.136): ' + ('passed' if ok else 'FAILED'))
    return ok


def gates(P, full=True):
    ok = g2()
    if full:
        pages, _ = LOD.ms_whole()
        ok &= g1(pages)
        ok &= g3(P)
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arms ----------

NAMES = {'K1': 'K d=1 (тот же класс)', 'K2': 'K d=2', 'Kj1': 'Kj d=1 (к ожиданию по стыку)', 'Kj2': 'Kj d=2',
         'W1': 'W d=1', 'W2': 'W d=2', 'Wc1': 'Wc d=1 (по классам)', 'Wc2': 'Wc d=2 (по классам)',
         'Wj1': 'Wj d=1 (по клетке стыка)', 'Wj2': 'Wj d=2 (по клетке стыка)'}
MKEYS = ['K1', 'Kj1', 'W1', 'Wc1', 'Wj1']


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
    pages, keys = LOD.ms_whole()
    sets = {'все': lambda k: True, 'язык A': lambda k: k[1] == 'A', 'язык B': lambda k: k[1] == 'B'}
    accs = {t: count([p for p, k in zip(pages, keys) if f(k)]) for t, f in sets.items()}
    bs = dict(zip(accs, boots(list(accs.values()))))
    print('\n== Плечо 1. Рукопись (внутренние слова строки, пары двух слов от трёх знаков)')
    print(f'  {"мера":<32} ' + ' '.join(f'{t:>22}' for t in sets))
    for k in KEYS:
        print(f'  {NAMES[k]:<32} ' + ' '.join(
            f'{ratios(accs[t])[k]:6.3f} [{bs[t][k][0]:.3f}–{bs[t][k][1]:.3f}]'.rjust(22) for t in sets))
    t = total(accs['все'])
    for b, name in (('1', 'd = 1'), ('2', 'd = 2'), ('3', 'd = 3–6')):
        ne, nl, nr, same = Counter(), Counter(), Counter(), 0
        for k, (h, m) in t.items():
            if k[0] == 'e' and k[1] == b:
                ne[k[2]] += m; nl[k[2], k[3]] += m; nr[k[2], k[4]] += m; same += m * (k[3] == k[4])
        tot = sum(ne.values())
        exp = sum(nl[e, c] * nr[e, c] / ne[e] for e in ne for c in 'QCX')
        ind = sum(sum(nl[e, c] for e in ne) * sum(nr[e, c] for e in ne) for c in 'QCX') / tot
        print(f'  {name}: пар без «±1» {tot}; одного класса {same} ({same / tot:.3f}), ожидание по стыку {exp:.0f} '
              f'({exp / tot:.3f}), при независимости {ind:.0f} ({ind / tot:.3f})')
    print('  последний знак левого слова → класс правого (d = 1, пары без «±1»; доли Q / C / X справа):')
    ne, nr = Counter(), Counter()
    for k, (h, m) in t.items():
        if k[0] == 'e' and k[1] == '1':
            ne[k[2]] += m; nr[k[2], k[4]] += m
    for e, n in ne.most_common(7):
        print(f'    -{e} ({n}): ' + ' / '.join(f'{nr[e, c] / n:.2f}' for c in 'QCX'))

    print('\n== Плечо 2. Модель раздела 27 со стыком и без (10 зёрен)')
    L, halves = LOD.halves_of(P)
    for fi, ti in ((0, 1), (1, 0)):
        H = LOD.test_setup(L, halves, fi, ti)
        ms = ratios(count(H['real']))
        print(f'  -- {LS.NAMES[fi]} -> {LS.NAMES[ti]}')
        print('             ' + ' '.join(f'{k:>6}' for k in MKEYS))
        print('  рукопись   ' + ' '.join(f'{ms[k]:6.3f}' for k in MKEYS))
        for junction, name in ((True, 'со стыком '), (False, 'без стыка ')):
            vs = pmap(H, [(200 + s, junction) for s in range(SEEDS_TEST)])
            v = {k: statistics.mean(x[k] for x in vs) for k in MKEYS}
            sd = statistics.stdev(x['K1'] for x in vs)
            print(f'  {name} ' + ' '.join(f'{v[k]:6.3f}' for k in MKEYS) + f'   (SD K1 между зёрнами {sd:.3f})')


if __name__ == '__main__':
    main()
