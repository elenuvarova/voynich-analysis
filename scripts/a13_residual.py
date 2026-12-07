"""Section 85: A13 after the rule-width measure K was dropped. What still separates the Dante variants from the manuscript?

A13 (section 77a, scripts/narrow_rule.py) found 16 short scribal rules on Dante (verse, line = verse) that give the
junction strength (W: 0.15-0.21 bits), the break at the line (R: across / within <= 15 %) and an almost unchanged
vocabulary (H: |delta hapax share| <= 2 points). They were stopped only by K <= 44, and K is no longer a measure
(sections 78, 80, 82). Here the same 90 Dante variants are rebuilt with the same seeds (narrow_rule.apply_rule, seed
SEED + 1000 + grid index), selected by W + R + H without computing K, and set against the manuscript on what A13 did not
ask for:
  h2 (voy.h2), hapax share among types, number of types, mean word length (signs), and two line-edge measures:
  start: D(P(first sign | first word of a line) || P(first sign | other words)), bits, minus the mean of the same
         under words shuffled inside their lines (50 shuffles) -- does the line start have its own forms?
  end:   the same with the last sign and the last word of a line.
Tolerances (findings.md, section 85, before the run): h2 0.15 bits, hapax 5 points, types 10 %, length 0.3 signs (as
section 56); edge measures within a factor of 2 of the manuscript.
usage: python3 -I scripts/a13_residual.py [--selftest]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import math
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naibbe as NB
import narrow_rule as NR
import sandhi as sd
import voy

EDGE_PERM = 50
EDGE_SEED = 8501
TOL = dict(h2=0.15, hapax=0.05, types=0.10, mlen=0.30)


def kl(p, q, keys):
    """D(p || q) in bits, add-0.5 smoothing over keys."""
    np_, nq = sum(p.values()), sum(q.values())
    k = len(keys)
    out = 0.
    for s in keys:
        a = (p[s] + .5) / (np_ + .5 * k)
        b = (q[s] + .5) / (nq + .5 * k)
        out += a * math.log2(a / b)
    return out


def edge_div(lines, side):
    """side 'start': first sign of the first word vs first sign of the other words; 'end': last sign / last word."""
    edge, other = Counter(), Counter()
    for l in lines:
        if len(l) < 2:
            continue
        if side == 'start':
            edge[l[0][0]] += 1
            for w in l[1:]: other[w[0]] += 1
        else:
            edge[l[-1][-1]] += 1
            for w in l[:-1]: other[w[-1]] += 1
    return kl(edge, other, set(edge) | set(other))


def edge_excess(lines, side, seed=EDGE_SEED, n=EDGE_PERM):
    obs = edge_div(lines, side)
    rng = random.Random(seed)
    null = []
    for _ in range(n):
        sh = []
        for l in lines:
            l = list(l); rng.shuffle(l); sh.append(l)
        null.append(edge_div(sh, side))
    return obs - sum(null) / n


def measure(chs):
    ls = [l for l in sd.flat(chs) if l]
    ws = [w for l in ls for w in l]
    within = NB.junction(ls)
    acr, sig, _ = sd.across(chs)
    c = Counter(ws)
    return dict(within=within, across=acr, ratio=acr / within if within > 0 else float('nan'),
                hapax=sum(v == 1 for v in c.values()) / len(c), types=len(c), h2=voy.h2(ws),
                mlen=sum(map(len, ws)) / len(ws), start=edge_excess(ls, 'start'), end=edge_excess(ls, 'end'),
                n=len(ws))


def misses(m, ms):
    out = []
    if abs(m['h2'] - ms['h2']) > TOL['h2']: out.append('h2')
    if abs(m['hapax'] - ms['hapax']) > TOL['hapax']: out.append('гапаксы')
    if abs(m['types'] / ms['types'] - 1) > TOL['types']: out.append('разных слов')
    if abs(m['mlen'] - ms['mlen']) > TOL['mlen']: out.append('длина')
    for k, name in (('start', 'начало строки'), ('end', 'конец строки')):
        r = m[k] / ms[k] if ms[k] > 0 else float('nan')
        if not (0.5 <= r <= 2): out.append(name)
    return out


def row(tag, m, ms=None):
    s = (f'  {tag:<26} {m["within"]:6.3f} {100 * m["ratio"]:5.1f}% {m["h2"]:5.2f} {100 * m["hapax"]:5.1f}% '
         f'{m["types"]:6d} {m["mlen"]:5.2f} {m["start"]:+7.3f} {m["end"]:+7.3f}')
    if ms is not None:
        s += '  ' + (', '.join(misses(m, ms)) or '—')
    return s


HEAD = (f'  {"текст":<26} {"стык":>6} {"перен":>6} {"h2":>5} {"гап.":>6} {"разных":>6} {"длина":>5} '
        f'{"начало":>7} {"конец":>7}  не как у рукописи')


def selftest():
    dante = NR.load_dante()
    ls = [l for l in sd.flat(dante) if l]
    rng = random.Random(8502)
    shuf = []
    for l in ls:
        l = list(l); rng.shuffle(l); shuf.append(l)
    planted = [['Z' + l[0]] + l[1:] for l in shuf]
    planted_end = [l[:-1] + [l[-1] + 'Z'] for l in shuf]
    a, b = edge_excess(shuf, 'start'), edge_excess(shuf, 'end')
    c, d = edge_excess(planted, 'start'), edge_excess(planted_end, 'end')
    print(f'SELFTEST Dante shuffled inside lines: start {a:+.4f}, end {b:+.4f} (need |x| <= 0.01); '
          f'planted Z at every line start {c:+.3f}, at every line end {d:+.3f} (need >= 0.5)')
    ok = abs(a) <= .01 and abs(b) <= .01 and c >= .5 and d >= .5
    print('SELFTEST', 'passed' if ok else 'FAILED')
    return ok


def main():
    if not selftest():
        sys.exit(1)
    if '--selftest' in sys.argv:
        return
    ms = measure(sd.manuscript())
    bases = NR.load_bases()
    names = [n for n, _ in bases]
    dante = dict(bases)['Данте']
    base = measure(dante)
    print(HEAD)
    print(row('рукопись ZL3b, EVA', ms))
    print(row('Данте без правила', base, ms))
    # the grid index of narrow_rule.main: bases x kinds x n x tset x p, in that order
    idx, picked, allv = 0, [], []
    for name in names:
        for kind in NR.KINDS:
            for n in NR.NS:
                for tset in NR.TSETS:
                    for p in NR.PROBS:
                        if name == 'Данте':
                            out, meta = NR.apply_rule(dante, kind, n, tset, p, NR.SEED + 1000 + idx, cross=False)
                            m = measure(out)
                            m['tag'] = f'({kind}) n={n} {tset:<4} p={p}'
                            w = .15 <= m['within'] <= .21
                            r = m['ratio'] <= .15
                            h = abs(m['hapax'] - base['hapax']) <= .02
                            allv.append(m)
                            if w and r and h:
                                picked.append(m)
                        idx += 1
    print(f'\n-- варианты Данте, прошедшие W + R + H без K: {len(picked)} из {len(allv)} (у A13: 16)')
    print(HEAD)
    for m in picked:
        print(row(m['tag'], m, ms))
    print('\n-- по мерам: сколько из отобранных вариантов не как у рукописи')
    cnt = Counter(x for m in picked for x in misses(m, ms))
    for k in ('h2', 'гапаксы', 'разных слов', 'длина', 'начало строки', 'конец строки'):
        v = cnt[k]
        verdict = 'остаётся' if v >= 12 else 'закрыто правилом' if v <= 4 else 'частично'
        print(f'   {k:<14} {v:2d} из {len(picked)} — {verdict}')
    for k in ('h2', 'hapax', 'types', 'mlen', 'start', 'end'):
        xs = [m[k] for m in picked]
        print(f'   диапазон {k}: {min(xs):.3f}…{max(xs):.3f} (рукопись {ms[k]:.3f}, Данте {base[k]:.3f})')
    print('\n-- все 90 вариантов Данте: диапазоны (для справки)')
    for k in ('h2', 'hapax', 'mlen', 'start', 'end'):
        xs = [m[k] for m in allv]
        print(f'   {k}: {min(xs):.3f}…{max(xs):.3f}')


if __name__ == '__main__':
    main()
