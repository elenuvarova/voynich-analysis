"""Section 82. The rule-size measure of section 74 with backward elimination.

Sections 78 and 80 showed that K of section 74 counts neither the size of a rule nor a bound on it. The cause found in
section 78: when a row (one end sign) goes almost only to a few starts, the greedy forward search takes the zero cells
of that row one by one, each with a large gain, before the few positive cells that describe the whole row. Once
selected, a cell never leaves the model.
Here the model and the null are those of section 74 (rule_size: null q(s|e) from 50 in-line shuffles, one weight w_s
per start, special cells free), but the search is stepwise:
  gain      the exact change in the log-likelihood of the whole row when a cell is made special or ordinary (w held
            fixed, then refitted), not the binomial gain of one cell;
  forward   add the cell with the largest gain while it is at least the BIC stop pen * 1/2 ln N;
  backward  then remove, one at a time, the special cell whose removal costs least, while that cost is below the stop;
  rounds    forward and backward alternate until a round changes nothing (at most 30 rounds; a set seen before ends
            the search).
K2 is the number of special cells at the end; K2+ counts those with more pairs than the model would give them as
ordinary cells.
Known answers (--selftest; gates written in findings.md, section 82, before the run):
  G1  the planted texts of section 74 (rule_size.planted) with its gates;
  G2  the rules of section 78 that create a new edge variant (rule_variants.plant_variant, kinds A, B, C, n 1-8,
      |T| 1-5) on the shuffled manuscript and shuffled Caesar, p = 0.6 and 1.0: median K2/R within 0.75-1.33 at each
      p and at least 70 % of points within 0.6-1.5;
  G3  the independent rules of section 80 (rule_size_calib.rule / plant: one or 2-4 starts per end, signs drawn
      uniformly, R 5-60, and 100 on the Ramayana), p = 0.98, 3 rules a point, on the shuffled manuscript and
      Ramayana: for every point mean K2 <= 1.3 R and mean cells outside the rule <= max(1, 0.15 R);
  G4  Airapetian's generator in glyphs, 34 857 words, p = 0.34 and 0.42, 5 seeds: every K2 within 12-18 (the exact
      description of that rule in this model is 15 cells, section 78).
Candidate 2 (section 82b) adds a whole-row swap; candidate 3 (82c, the default) also a whole-column swap.
--candidate1 and --candidate2 reproduce the known-answer runs of 82a and 82b.
usage: python3 -I scripts/rule_size2.py [--selftest [--candidate1 | --candidate2]] [--real]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/ is on the path: scripts/struct.py shadows it)
import contextlib
import io
import math
import os
import statistics
import sys
from collections import defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alphabet_pairs as AP
import pagecov as pc
import rule_size as RS
import rule_size_calib as C5
import rule_stability as ST
import rule_variants as RV
import sandhi as sd

SEED = 8200
PROCS = AP.PROCS
NRES = 100
ROUNDS = 30


def row_ll(ce, n, spec, qe, w, starts):
    """Log-likelihood of one row: special cells at their own frequency, the rest m * q * w / Z."""
    m = n - sum(ce[s] for s in spec)
    ll = sum(ce[s] * math.log(ce[s] / n) for s in spec if ce[s])
    if m > 0:
        Zt = sum(qe[s] * w[s] for s in starts if s not in spec)
        for s in starts:
            if s not in spec and ce[s]:
                ll += ce[s] * math.log(m * qe[s] * w[s] / Zt / n)
    return ll


def ordinary_expect(ce, n, spec, s, qe, w, starts):
    """Pairs the model would give cell s of the row if s were ordinary (the other special cells kept)."""
    rest = spec - {s}
    m = n - sum(ce[x] for x in rest)
    Zt = sum(qe[x] * w[x] for x in starts if x not in rest)
    return m * qe[s] * w[s] / Zt


def swap_row(ce, n, spec, qe, w, starts, stop):
    """Candidate 2 (section 82b): describe the row the other way round. Special cells below their ordinary
    expectation leave, every observed start not yet special enters, then cells whose removal costs less than the stop
    are pruned one at a time. -> the new set if its BIC score is better, else None."""
    keep = {s for s in spec if ce[s] > ordinary_expect(ce, n, spec, s, qe, w, starts)}
    new = keep | {s for s in starts if s not in spec and ce[s] > 0}
    if new == spec:
        return None
    while new:
        base = row_ll(ce, n, new, qe, w, starts)
        worst, wl = None, stop
        for s in sorted(new):
            loss = base - row_ll(ce, n, new - {s}, qe, w, starts)
            if loss < wl:
                worst, wl = s, loss
        if worst is None:
            break
        new = new - {worst}
    old = row_ll(ce, n, spec, qe, w, starts) - stop * len(spec)
    if new != spec and row_ll(ce, n, new, qe, w, starts) - stop * len(new) > old + 1e-9:
        return new
    return None


def total_ll(c, n, sp, q, w, starts):
    return sum(row_ll(c[e], n[e], sp[e], q[e], w, starts) for e in c)


def swap_col(c, n, sp, q, w, starts, stop, s):
    """Candidate 3 (section 82c): describe column s the other way round, scored on the whole table with the start
    weights refitted (a column concentrated on a few rows is carried by its weight w_s). -> (new sp, new w) or None."""
    rows = {e for e in c if s in sp[e]}
    keep = {e for e in rows if c[e][s] > ordinary_expect(c[e], n[e], sp[e], s, q[e], w, starts)}
    new = keep | {e for e in c if s not in sp[e] and c[e][s] > 0}
    if new == rows:
        return None
    sp2 = defaultdict(set, {e: set(v) for e, v in sp.items()})
    for e in c:
        sp2[e].discard(s)
        if e in new:
            sp2[e].add(s)
    w2 = RS.weights(c, q, starts, sp2, 15)
    while True:
        worst, wl = None, stop
        for e in sorted(e for e in c if s in sp2[e]):
            loss = (row_ll(c[e], n[e], sp2[e], q[e], w2, starts)
                    - row_ll(c[e], n[e], sp2[e] - {s}, q[e], w2, starts))
            if loss < wl:
                worst, wl = e, loss
        if worst is None:
            break
        sp2[worst].discard(s)
        w2 = RS.weights(c, q, starts, sp2, 5)
    k = lambda x: sum(map(len, x.values()))
    old = total_ll(c, n, sp, q, w, starts) - stop * k(sp)
    if total_ll(c, n, sp2, q, w2, starts) - stop * k(sp2) > old + 1e-9:
        return sp2, w2
    return None


def stepwise(el, pen=1.0, nsh=RS.NSHUF, null=None, kmax=400, cand=3):
    """-> (K2, sorted special cells, K2+). cand 1, 2, 3: sections 82a, 82b, 82c."""
    q, starts = null if null is not None else RS.null_q(el, nsh)
    c = RS.table(el)
    N = sum(sum(v.values()) for v in c.values())
    stop = pen * .5 * math.log(N)
    n = {e: sum(c[e].values()) for e in c}
    sp = defaultdict(set)
    w = RS.weights(c, q, starts, sp, 15)
    seen = set()
    for _ in range(ROUNDS):
        changed = False
        while sum(map(len, sp.values())) < kmax:                       # forward
            best, bg = None, stop
            for e in sorted(c):
                base = row_ll(c[e], n[e], sp[e], q[e], w, starts)
                for s in starts:
                    if s in sp[e]:
                        continue
                    g = row_ll(c[e], n[e], sp[e] | {s}, q[e], w, starts) - base
                    if g >= bg:
                        best, bg = (e, s), g
            if best is None:
                break
            sp[best[0]].add(best[1])
            w = RS.weights(c, q, starts, sp, 5)
            changed = True
        while True:                                                     # backward
            worst, wl = None, stop
            for e in sorted(sp):
                base = row_ll(c[e], n[e], sp[e], q[e], w, starts)
                for s in sorted(sp[e]):
                    loss = base - row_ll(c[e], n[e], sp[e] - {s}, q[e], w, starts)
                    if loss < wl:
                        worst, wl = (e, s), loss
            if worst is None:
                break
            sp[worst[0]].discard(worst[1])
            w = RS.weights(c, q, starts, sp, 5)
            changed = True
        if cand >= 2:                                                   # whole-row swap
            for e in sorted(c):
                new = swap_row(c[e], n[e], sp[e], q[e], w, starts, stop)
                if new is not None:
                    sp[e] = set(new)
                    changed = True
            w = RS.weights(c, q, starts, sp, 5)
        if cand >= 3:                                                   # whole-column swap
            for s_ in starts:
                r = swap_col(c, n, sp, q, w, starts, stop, s_)
                if r is not None:
                    sp, w = r
                    changed = True
        key = frozenset((e, s) for e in sp for s in sp[e])
        if not changed or key in seen:
            break
        seen.add(key)
    cells = sorted((e, s) for e in sp for s in sp[e])
    plus = 0
    for e, s in cells:
        m = n[e] - sum(c[e][x] for x in sp[e] if x != s)
        Zt = sum(q[e][x] * w[x] for x in starts if x not in sp[e] or x == s)
        plus += c[e][s] > m * q[e][s] * w[s] / Zt
    return len(cells), cells, plus


# ---------- known answers ----------

def _k(args):
    el, cand = args
    return stepwise(el, cand=cand)[0]


def _g2(args):
    el, kind, nn, t, p, seed, cand = args
    pl, R = RV.plant_variant(el, kind, nn, t, p, seed)
    return stepwise(pl, cand=cand)[0], R


def _g3(args):
    el, truth, cand = args
    k, cells, _ = stepwise(el, cand=cand)
    return k, len(set(cells) & truth), len(set(cells) - truth)


def _g4(args):
    n_words, p, seed, cand = args
    lines = RV.slot_text(n_words, p, seed)
    return stepwise(AP.edges(lines, pc.glyphs), cand=cand)[0]


def selftest(cand=3):
    """Each candidate after the first uses fresh seeds for G2 (p < 1), G3 and G4."""
    S0 = SEED + 100 * (cand - 1)
    swap = cand
    print(f'== кандидат {cand}: ' + {1: 'пошаговый отбор', 2: 'пошаговый отбор с заменой строки целиком',
                                    3: 'пошаговый отбор с заменой строки и столбца целиком'}[cand])
    ok = True
    print('== G1: заложенные правила раздела 74')
    tests = RS.planted()
    with Pool(PROCS) as pool:
        ks = pool.map(_k, [(el, swap) for _, _, els in tests for el in els])
    i = 0
    for name, (lo, hi), els in tests:
        kk = ks[i:i + len(els)]
        i += len(els)
        good = all(lo <= k <= hi for k in kk) and (len(kk) == 1 or sum(kk) / len(kk) <= .5)
        ok &= good
        print(f'  {name:<34} K2 = {kk}   порог {lo}–{hi}   {"да" if good else "НЕТ"}')
    g1 = ok

    print('== G2: правила раздела 78 (новый вариант знака), K2 / R')
    M, C, _ = RV.bases()
    bases = (('рукопись', AP.shuffled(M, RV.SEED + 2)), ('Цезарь', AP.shuffled(C, RV.SEED + 1)))
    grid = [(k, nn, t, p) for k in 'ABC' for nn in RV.NS for t in RV.TS for p in (.3, .6, 1.0)]
    jobs = [(el, *g, S0 + 10 * bi + j, swap) for bi, (_, el) in enumerate(bases) for j, g in enumerate(grid)]
    with Pool(PROCS) as pool:
        res = pool.map(_g2, jobs)
    g2 = True
    for p in (.3, .6, 1.0):
        r = [k / R for (k, R), (_, _, _, _, pp, _, _) in zip(res, jobs) if pp == p]
        med, within = statistics.median(r), sum(.6 <= x <= 1.5 for x in r) / len(r)
        good = .75 <= med <= 1.33 and within >= .7
        if p >= .6:
            g2 &= good
        print(f'  p = {p}: медиана {med:.2f} [{min(r):.2f}…{max(r):.2f}], в пределах 0,6–1,5: {100 * within:.0f} %'
              + ('   (для сведения)' if p < .6 else f'   {"да" if good else "НЕТ"}'))
    for kind in 'ABC':
        row = [f'p = {p}: {statistics.median([k / R for (k, R), j in zip(res, jobs) if j[1] == kind and j[4] == p]):.2f}'
               for p in (.3, .6, 1.0)]
        print(f'  ({kind}) медианы ' + '  '.join(row))
    ok &= g2

    print('== G3: независимые правила раздела 80, p = 0,98, 3 правила на точку')
    with contextlib.redirect_stdout(io.StringIO()):
        s, _, _, _ = sd.ramayana()
    raw = {'M': AP.edges(AP.manuscript()), 'R': AP.edges(sd.flat(s))}
    jobs, meta = [], []
    for bi, (name, el0) in enumerate(raw.items()):
        base = AP.shuffled(el0, S0 + 100 + bi)
        for kind in ('one', 'multi'):
            for r in (5, 10, 20, 40, 60, 100):
                if r > (1 if kind == 'one' else 4) * AP.alphabet(base)[0]:
                    continue
                for rep in range(3):
                    rs = S0 + 10000 * bi + 1000 * (kind == 'multi') + 10 * r + rep
                    ru = C5.rule(base, r, kind, rs)
                    for p in (.98, .3):
                        jobs.append((C5.plant(base, ru, rs + 100000, p), C5.cells(ru), swap))
                        meta.append((name, kind, r, p))
    with Pool(PROCS) as pool:
        res = pool.map(_g3, jobs)
    g3 = True
    for key in sorted(set(meta), key=lambda m: (m[0], m[1], m[3], m[2])):
        rr = [x for x, m in zip(res, meta) if m == key]
        K = statistics.mean(x[0] for x in rr)
        H = statistics.mean(x[1] for x in rr)
        O = statistics.mean(x[2] for x in rr)
        name, kind, r, p = key
        good = K <= 1.3 * r and O <= max(1, .15 * r)
        if p > .9:
            g3 &= good
        print(f'  {name} {kind:<5} p = {p:<4} R = {r:>3}: K2 = {K:6.2f}  из правила {H:6.2f}  вне {O:5.2f}'
              + ('   (для сведения)' if p < .9 else f'   {"да" if good else "НЕТ"}'))
    ok &= g3

    print('== G4: генератор Airapetian, глифы, 34 857 слов (точное описание — 15 клеток)')
    jobs = [(34857, p, RV.SEED + 900 + 50 * (cand - 1) + sd_, swap) for p in (.34, .42) for sd_ in range(5)]
    with Pool(PROCS) as pool:
        res = pool.map(_g4, jobs)
    g4 = all(12 <= k <= 18 for k in res)
    print(f'  p = 0,34: K2 = {res[:5]};  p = 0,42: K2 = {res[5:]}   {"да" if g4 else "НЕТ"}')
    ok &= g4
    print(f'G1 {"PASS" if g1 else "FAIL"}  G2 {"PASS" if g2 else "FAIL"}  G3 {"PASS" if g3 else "FAIL"}  '
          f'G4 {"PASS" if g4 else "FAIL"}')
    print('SELFTEST', 'PASS' if ok else 'FAIL')
    return ok


# ---------- real texts ----------

def _ks(args):
    el, seed = args
    r = ST.resample(el, 'sub', seed) if seed is not None else el
    k, _, plus = stepwise(r, cand=3)
    return k, plus


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest(1 if '--candidate1' in args else 2 if '--candidate2' in args else 3) else 1)
    if '--real' not in args:
        print(__doc__)
        return
    texts = ST.all_texts()
    print(f'== K2 на всём тексте и по {NRES} подвыборкам 80 % строк: медиана [2,5…97,5 %] ⟨расширенный интервал раздела 76⟩')
    res = {}
    for i, (name, el) in enumerate(texts):
        with Pool(PROCS) as pool:
            full = pool.map(_ks, [(el, None)])[0]
            rs = pool.map(_ks, [(el, SEED + 1000 * (i + 1) + j) for j in range(NRES)])
        m, lo, hi, wl, wh = ST.summ([k for k, _ in rs])
        mp = statistics.median(p for _, p in rs)
        res[name] = (m, wl, wh)
        print(f'  {name:<34} весь текст K2 = {full[0]:>4} (K2+ {full[1]:>3})   подвыборки {m:>5g} [{lo:>3}…{hi:>3}] '
              f'⟨{wl:g}…{wh:g}⟩   K2+ медиана {mp:g}')
    print('== правило (findings.md, раздел 82): по расширенным интервалам')
    ms = [n for n, _ in texts[:4]]
    small = texts[9][0]
    U = max(res[n][2] for n in ms)
    L = min(res[n][1] for n in ST.LANGS[:4])
    vs_lo, sm_hi = res[ST.LANGS[4]][1], res[small][2]
    a, b = U < L, vs_lo > sm_hi
    print(f'  верх рукописи {U:g} < низ четырёх языков {L:g}? {"да" if a else "нет"};  валлийские стихи: '
          f'низ {vs_lo:g} > верх рукописи их объёма {sm_hi:g}? {"да" if b else "нет"}')
    v = '«уже»' if a and b else '«уже, чем у прозы и сандхи, но не чем у стихов»' if a else '«не различается»'
    print(f'  ВЕРДИКТ: {v}')
    print('\n  (K2 — число особых клеток «конец → начало» после прямого отбора и обратного исключения; K2+ — из них '
          'клетки, где пар больше, чем дала бы модель без особой клетки)')


if __name__ == '__main__':
    main()
