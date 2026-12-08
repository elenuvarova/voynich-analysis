"""Section 100: is the "A x A'" excess one word apart inside a line (section 99: W(d = 2) 1.145, W(d = 1) 1.037, the
excess in pairs with a long word between them) the alternation of qo- and ch-/sh- words (sections 81, 84)?

In an alternating run words one apart are of the same class and adjacent words of different classes, and one-sign
pairs are likelier inside a class. Then the excess at d = 2 (and the missing excess at d = 1) would be class make-up,
not similarity of the words themselves. Internal words only, only pairs of two words of >= 3 signs (as section 99).
Classes as alternation.cls: Q = qo-, C = ch-/sh-, X = other.
  W(d)    one-sign pairs (voy.near) at d over pairs at d = 3-6 (section 99)
  Wc(d)   class-standardised: one-sign pairs at d over the number expected from the class pairs at d, with the one-sign
          rate of each ordered class pair (9 cells) at d = 3-6
  Wf(d)   the same with cells by the first sign of each word (a finer make-up: is the excess pairs with the same start?)
  K(d)    class alternation without similarity: among pairs that are NOT one sign apart, the share of same-class pairs
          at d over that share at d = 3-6 (alternation gives K(1) < 1 and K(2) > 1)
  arm    the manuscript: all, language A, language B, herbal (H), bathing (B), star recipes (S); 95 % intervals by
         resampling pages (500, SEED + 10020)
Rule: class make-up explains the excess if Wc(2) has its interval containing 1 and K(2) has its interval above 1. It does
not, if Wc(2) has its interval above 1. Otherwise undecided.
Gates: G1 W(1), W(2) as section 99 (1.037, 1.145); G2 known answers (seed SEED + 10031; words = class prefix + 2-3 signs
over 4 letters, so one-sign pairs inside a class are common): (a) alternating classes, words drawn independently: W(2) >
1.2, Wc(2) 0.9-1.1, K(2) > 1.2; (b) random classes, a word copies the word two back with one edit (not the prefix) with
probability .3, never a chain: W(2) > 1.2, Wc(2) > 1.2, K(2) 0.9-1.1; (c) neither: W, Wc, K at d = 1, 2 all 0.9-1.1;
G3 words shuffled inside each line (internal words, 20 shuffles, SEED + 10041): the mean of W, Wc, Wf, K at d = 1, 2
within 0.95-1.05 (the measures carry no bias from line length).
usage: python3 -I scripts/skip_class.py data/pages.json --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_or_distance as LOD
import line_set as LS
import narrow_rule as NR
import voy
from alternation import cls

N_BOOT = 500
SEED_BOOT = NR.SEED + 10020
SEED_PLANT = NR.SEED + 10031
SEED_SHUF = NR.SEED + 10041
N_SHUF = 20
KEYS = ['W1', 'W2', 'Wc1', 'Wc2', 'Wf1', 'Wf2', 'K1', 'K2']


def bucket(d):
    return '1' if d == 1 else '2' if d == 2 else '3'


def count_page(p):
    """Counts of one page: key -> [hits, pairs]."""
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
                for k in (('n', b), ('c', b, cx, cy), ('f', b, x[0], y[0])):
                    a[k][0] += near
                    a[k][1] += 1
                if not near:
                    a[('m', b)][0] += cx == cy
                    a[('m', b)][1] += 1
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
    base = r(('n', '3'))
    kb = r(('m', '3'))
    for b in ('1', '2'):
        out['W' + b] = r(('n', b)) / base
        out['K' + b] = r(('m', b)) / kb
        for tag in ('c', 'f'):
            obs = exp = 0.
            for k, (h, m) in t.items():
                if k[0] == tag and k[1] == b:
                    h3, m3 = t.get((tag, '3') + k[2:], (0, 0))
                    if m3:                                  # a cell never seen at d = 3-6 has no rate: left out
                        obs += h
                        exp += m * h3 / m3
            out['W' + tag + b] = obs / exp if exp else float('nan')
    return out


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


# ---------- gates ----------

def planted(rng, kind):
    letters = 'bdfg'
    pref = {'Q': 'qo', 'C': 'ch', 'X': 'o'}
    vocab = {c: sorted({pref[c] + ''.join(rng.choice(letters) for _ in range(rng.choice((2, 3)))) for _ in range(400)})
             for c in pref}

    def mutate(w, c):
        k = len(pref[c])
        i = rng.randrange(k, len(w))
        return w[:i] + rng.choice([x for x in letters if x != w[i]]) + w[i + 1:]
    pages = []
    for _ in range(200):
        pg = []
        for _ in range(20):
            cs, ws, copied = [], [], []
            for j in range(9):
                if kind == 'alt' and cs and cs[-1] in 'QC' and rng.random() < .7:
                    c = 'C' if cs[-1] == 'Q' else 'Q'
                else:
                    c = rng.choice('QCX')
                if kind == 'copy' and j >= 2 and not copied[j - 2] and rng.random() < .3:
                    c = cs[j - 2]
                    ws.append(mutate(ws[j - 2], c))
                    copied.append(True)
                else:
                    ws.append(rng.choice(vocab[c]))
                    copied.append(False)
                cs.append(c)
            pg.append(ws)
        pages.append(pg)
    return pages


def g2():
    r = {k: ratios(count(planted(random.Random(SEED_PLANT + i), k))) for i, k in enumerate(('alt', 'copy', 'none'))}
    a, c, z = r['alt'], r['copy'], r['none']
    ok_a = a['W2'] > 1.2 and 0.9 <= a['Wc2'] <= 1.1 and a['K2'] > 1.2
    ok_c = c['W2'] > 1.2 and c['Wc2'] > 1.2 and 0.9 <= c['K2'] <= 1.1
    ok_z = all(0.9 <= z[k] <= 1.1 for k in ('W1', 'W2', 'Wc1', 'Wc2', 'K1', 'K2'))
    f = lambda d: ' '.join(f'{k} {d[k]:.2f}' for k in KEYS)  # noqa: E731
    print(f'G2a alternation: {f(a)} (W2 > 1.2, Wc2 0.9-1.1, K2 > 1.2): ' + ('passed' if ok_a else 'FAILED'))
    print(f'G2b copy two back: {f(c)} (W2 > 1.2, Wc2 > 1.2, K2 0.9-1.1): ' + ('passed' if ok_c else 'FAILED'))
    print(f'G2c neither: {f(z)} (W, Wc, K at d = 1, 2 all 0.9-1.1): ' + ('passed' if ok_z else 'FAILED'))
    return ok_a and ok_c and ok_z


def g1(pages):
    r = ratios(count(pages))
    got = (f'{r["W1"]:.3f}', f'{r["W2"]:.3f}')
    ok = got == ('1.037', '1.145')
    print(f'G1 W(1), W(2) as section 99: {got} (need 1.037, 1.145): ' + ('passed' if ok else 'FAILED'))
    return ok


def _shuf(args):
    pages, seed = args
    rng = random.Random(seed)
    out = []
    for p in pages:
        q = []
        for l in p:
            inn = l[1:-1]
            rng.shuffle(inn)
            q.append(l[:1] + inn + l[-1:])
        out.append(q)
    return ratios(count(out))


def g3(pages):
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as p:
        rs = p.map(_shuf, [(pages, SEED_SHUF + s) for s in range(N_SHUF)])
    m = {k: sum(r[k] for r in rs) / N_SHUF for k in KEYS}
    ok = all(0.95 <= m[k] <= 1.05 for k in KEYS)
    print('G3 shuffled inside lines (mean of 20): ' + ' '.join(f'{k} {m[k]:.3f}' for k in KEYS)
          + ' (all 0.95-1.05): ' + ('passed' if ok else 'FAILED'))
    return ok


def gates(full=True):
    ok = g2()
    if full:
        pages, _ = LOD.ms_whole()
        ok &= g1(pages)
        ok &= g3(pages)
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arm ----------

NAMES = {'W1': 'W d=1', 'W2': 'W d=2', 'Wc1': 'Wc d=1 (по классам)', 'Wc2': 'Wc d=2 (по классам)',
         'Wf1': 'Wf d=1 (по первому знаку)', 'Wf2': 'Wf d=2 (по первому знаку)',
         'K1': 'K d=1 (тот же класс, без «±1»)', 'K2': 'K d=2 (тот же класс, без «±1»)'}


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith('--'):
        print(__doc__)
        return
    voy.load(args[0])
    if '--selftest' in args:
        sys.exit(0 if gates(full=False) else 1)
    if not gates(full=True):
        sys.exit(1)
    if '--gates' in args:
        return
    pages, keys = LOD.ms_whole()
    sets = {'все': lambda k: True, 'язык A': lambda k: k[1] == 'A', 'язык B': lambda k: k[1] == 'B',
            'гербарий': lambda k: k[0] == 'H', 'купальни': lambda k: k[0] == 'B', 'звёзды': lambda k: k[0] == 'S'}
    accs = {t: count([p for p, k in zip(pages, keys) if f(k)]) for t, f in sets.items()}
    bs = dict(zip(accs, boots(list(accs.values()))))
    print('\n== Рукопись (внутренние слова строки, пары двух слов от трёх знаков)')
    for part in (('все', 'язык A', 'язык B'), ('гербарий', 'купальни', 'звёзды')):
        print(f'  {"мера":<32} ' + ' '.join(f'{t:>22}' for t in part))
        for k in KEYS:
            print(f'  {NAMES[k]:<32} ' + ' '.join(
                f'{ratios(accs[t])[k]:6.3f} [{bs[t][k][0]:.2f}–{bs[t][k][1]:.2f}]'.rjust(22) for t in part))
        print()
    t = total(accs['все'])
    print('  доля пар одного класса (все пары / без «±1»):')
    for b, name in (('1', 'd = 1'), ('2', 'd = 2'), ('3', 'd = 3–6')):
        same = sum(m for k, (h, m) in t.items() if k[0] == 'c' and k[1] == b and k[2] == k[3])
        allp = t[('n', b)][1]
        print(f'    {name}: {same / allp:.3f} / {t[("m", b)][0] / t[("m", b)][1]:.3f} ({allp} пар)')
    print('  доля «±1» внутри одного класса и между классами (d = 3–6): '
          + ', '.join(f'{c}{c}: {t[("c", "3", c, c)][0] / t[("c", "3", c, c)][1]:.3f}' for c in 'QCX')
          + f'; разные: {sum(h for k, (h, m) in t.items() if k[0] == "c" and k[1] == "3" and k[2] != k[3]) / sum(m for k, (h, m) in t.items() if k[0] == "c" and k[1] == "3" and k[2] != k[3]):.3f}')
    for b in ('1', '2'):
        hits = Counter()
        for k, (h, m) in t.items():
            if k[0] == 'c' and k[1] == b:
                hits['одного класса' if k[2] == k[3] else 'разных классов'] += h
        n = sum(hits.values())
        print(f'  пар «±1» при d = {b}: {n}, из них ' + ', '.join(f'{k} {v} ({v / n:.0%})' for k, v in hits.items()))


if __name__ == '__main__':
    main()
