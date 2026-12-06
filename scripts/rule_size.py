"""Section 74. How many end -> start pairs does the junction rule touch? A measure that recovers planted rules.

Section 73 showed that K80 (pairs carrying 80 % of the positive junction) does not count the pairs of a rule: a rule
planted on 29 pairs shows as 13, a text with no junction as 46. Here the size of the rule is the number of special
cells in a model chosen by BIC:
  null      q(s|e): the distribution of first signs after last sign e in 50 shuffles of the words inside each line
            (the null of junction_table, so the structure of the line is kept);
  model     P(s|e) = theta_es for special cells (e, s); elsewhere m_e * q(s|e) * w_s / Z_e, where w_s is one weight per
            first sign fitted by maximum likelihood (it absorbs the shift of start frequencies that any rule causes in
            the other cells), m_e the mass left after the special cells of e, Z_e the normaliser;
  K         cells are added greedily, each time the one with the largest gain in log-likelihood (with w held fixed,
            then refitted); the search stops when the best gain is below 1/2 ln N nats (BIC, one parameter a cell).
Known answers (--selftest; gates in findings.md, section 74, written before the real run):
  shuffled manuscript and shuffled Ramayana, 20 shuffles each: every K <= 2 and mean K <= 0.5;
  5 pairs planted (junction_table.PLANT in the manuscript; 5 frequent ends in the Ramayana), p = 0.98 and 0.3: K 4-7;
  29 pairs planted in the Ramayana (every end sign to its own start), p = 0.98 and 0.3: K 20-35.
The measure was chosen on these planted texts only, after three failed candidates (section 74 lists them).
usage: python3 -I scripts/rule_size.py [--selftest] [--real]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/ is on the path: scripts/struct.py shadows it)
import contextlib
import io
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alphabet_pairs as AP
import junction_table as JT
import pagecov as pc
import sandhi as sd

SEED = 7400
NSHUF = 50


def table(el):
    c = defaultdict(Counter)
    for l in el:
        for x, y in zip(l, l[1:]):
            c[x[1]][y[0]] += 1
    return c


def null_q(el, nsh=NSHUF, seed=SEED):
    acc = defaultdict(Counter)
    for i in range(nsh):
        t = table(AP.shuffled(el, seed + i))
        for e in t:
            for s, v in t[e].items():
                acc[e][s] += v
    starts = sorted({w[0] for l in el for w in l})
    q = {}
    for e in acc:
        tot = sum(acc[e].values()) + .01 * len(starts)
        q[e] = {s: (acc[e][s] + .01) / tot for s in starts}
    return q, starts


def weights(c, q, starts, sp, iters):
    w = {s: 1.0 for s in starts}
    N = {e: sum(c[e].values()) for e in c}
    for _ in range(iters):
        num, den = Counter(), Counter()
        for e in c:
            Zt = sum(q[e][s] * w[s] for s in starts if s not in sp[e])
            m = N[e] - sum(c[e][s] for s in sp[e])
            for s in starts:
                if s in sp[e]:
                    continue
                num[s] += c[e][s]
                den[s] += m * q[e][s] / Zt
        w = {s: (num[s] + .01) / (den[s] + .01) for s in starts}
    return w


def rule_size(el, kmax=400, pen=1.0, nsh=NSHUF, null=None):
    """-> (K, cells in the order chosen). pen scales the BIC stop (section 76); null = a precomputed null_q(el)."""
    q, starts = null if null is not None else null_q(el, nsh)
    c = table(el)
    N = sum(sum(v.values()) for v in c.values())
    stop = pen * .5 * math.log(N)
    sp = defaultdict(set)
    w = weights(c, q, starts, sp, 15)
    order = []
    while len(order) < kmax:
        best, bg = None, 0.0
        for e in sorted(c):
            n = sum(c[e].values())
            spec = sp[e]
            m = n - sum(c[e][s] for s in spec)
            Zt = sum(q[e][s] * w[s] for s in starts if s not in spec)
            for s in starts:
                if s in spec:
                    continue
                o = c[e][s]
                x = m * q[e][s] * w[s] / Zt
                if x <= 0 or x >= n:
                    continue
                g = (o * math.log(o / x) if o else 0) + ((n - o) * math.log((n - o) / (n - x)) if n - o else 0)
                if g > bg:
                    best, bg = (e, s), g
        if best is None or bg < stop:
            break
        sp[best[0]].add(best[1])
        order.append((best, bg, c[best[0]][best[1]]))
        w = weights(c, q, starts, sp, 5)
    return len(order), order


def planted():
    M = AP.edges(AP.manuscript())
    with contextlib.redirect_stdout(io.StringIO()):
        S, _, _, _ = sd.ramayana()
    R = AP.edges(sd.flat(S))
    _, _, _, _, Ec, Sc = AP.alphabet(R)
    rule_m = {e: s[0] for e, s in JT.PLANT.items()}
    ends = [s for s, _ in Ec.most_common(5)]
    st = [s for s, _ in Sc.most_common(5)]
    rule_r = dict(zip(ends, st[1:] + st[:1]))
    rng = random.Random(AP.SEED + 13)
    rule_b = {e: rng.choice(sorted(Sc)) for e in sorted(Ec)}
    out = [('шум: перемешанная рукопись', (0, 2), [AP.shuffled(M, SEED + 100 + i) for i in range(20)]),
           ('шум: перемешанная «Рамаяна»', (0, 2), [AP.shuffled(R, SEED + 200 + i) for i in range(20)])]
    for p in (.98, .3):
        out += [(f'5 пар в рукописи, p = {p}', (4, 7), [AP.plant(M, rule_m, SEED + 10, p=p)]),
                (f'5 пар в «Рамаяне», p = {p}', (4, 7), [AP.plant(R, rule_r, SEED + 12, p=p)]),
                (f'{len(rule_b)} пар в «Рамаяне», p = {p}', (20, 35), [AP.plant(R, rule_b, SEED + 14, p=p)])]
    return out


def selftest():
    ok = True
    for name, (lo, hi), els in planted():
        ks = [rule_size(el)[0] for el in els]
        good = all(lo <= k <= hi for k in ks) and (len(ks) == 1 or sum(ks) / len(ks) <= .5)
        ok &= good
        mean = f'  среднее {sum(ks) / len(ks):.2f} (порог 0,5)' if len(ks) > 1 else ''
        print(f'  {name:<34} K = {ks}   порог {lo}–{hi}{mean}   {"да" if good else "НЕТ"}')
    print('SELFTEST', 'PASS' if ok else 'FAIL')
    return ok


def show(name, el, top=8):
    E, S, _, _, _, _ = AP.alphabet(el)
    n = sum(len(l) - 1 for l in el)
    k, order = rule_size(el)
    cells = ', '.join(f'{a}→{b} ({c})' for (a, b), _, c in order[:top])
    print(f'  {name:<38} {n:>6} {E:>3} x {S:<3} K = {k:>4}   первые: {cells}')
    return k


def readable(code_map):
    inv = {v: k for k, v in code_map.items()}
    return lambda el: [[(inv.get(a, a), inv.get(b, b)) for a, b in l] for l in el]


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__)
        return
    print('  текст                                    пар    конец x начало   K (клеток правила)')
    print('== рукопись')
    K = {}
    for tag, path in (('ZL3b', 'data/pages.json'), ('RF1b', 'data/pages_rf.json')):
        ms = AP.manuscript(path)
        K[f'{tag} EVA'] = show(f'рукопись {tag}, EVA', AP.edges(ms))
        K[f'{tag} glyph'] = show(f'рукопись {tag}, глифы', AP.edges(ms, pc.glyphs))
    print('== языки (раздел 64)')
    for name, el in AP.texts():
        K[name] = show(name, el)
    with contextlib.redirect_stdout(io.StringIO()):
        CY, _ = sd.welsh_verse()
    ncy = sum(len(w) for ch in CY for w in ch)
    small = [l for l in sd.flat(sd.cut([[l] for l in AP.manuscript()], ncy))]
    K['ZL3b EVA, объём валлийских стихов'] = show(f'рукопись ZL3b, EVA, {ncy} слов', AP.edges(small))
    print('\n  (K — число клеток «конец → начало», которые модель с нулём по перемешиванию внутри строк и общим весом '
          'каждого начала выделяет по BIC; в скобках — сколько раз пара встретилась)')


if __name__ == '__main__':
    main()
