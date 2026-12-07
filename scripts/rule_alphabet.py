"""Section 75. Does the gap in rule size (section 74) survive when every text has the manuscript's edge alphabet?

Section 74: the junction rule of the manuscript touches K = 38-44 end -> start cells, the five languages that write
the junction 58-113. But their grids 'last sign x first sign' are about twice the manuscript's (23 x 22 in EVA):
written junction signs add edge signs. Here every language grid larger than 23 x 22 is brought down to it by random
merges of rare signs (alphabet_pairs.merge_map: the rarest class goes into a uniformly chosen other class, ends and
starts separately) and K of section 74 (rule_size.rule_size) is counted on each reduction; NRED reductions, median and
2.5-97.5 %.
  control   the manuscript in glyphs (27 x 28; K 44 unreduced) reduced to 23 x 22 should return about 44;
  pairs     the Ramayana with sandhi reduced to the grid of the Ramayana without sandhi (22 x 36; K 41), the pointed
            Torah to the grid of the unpointed one (22 x 22; K 53): does the marked text stay above the unmarked one;
  reference German prose (30 x 27, no written junction; K 48) reduced to 23 x 22: what reduction alone does to a text
            without a junction rule (not part of the decision rule).
Known answers (--selftest; gates in findings.md, section 75, written before the real run), NSELF reductions each:
  (a) the shuffled Ramayana with sandhi, a new shuffle and a new merge map each time, reduced to 23 x 22:
      every K <= 2, mean K <= 0.5;
  (b) 5 pairs planted into the shuffled Ramayana (the rule of rule_size.planted), p = 0.98 and 0.3, reduced:
      median K 4-7;
  (c) 29 pairs planted into the shuffled Ramayana (rule_size.planted), p = 0.98 and 0.3, reduced: median of K / R'
      >= 0.8, where R' is the number of distinct reduced cells the rule maps to under that merge map (exact; cells whose
      end sign no longer occurs in the planted text are left out).
usage: python3 -I scripts/rule_alphabet.py [--selftest] [--real]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/ is on the path: scripts/struct.py shadows it)
import contextlib
import io
import os
import random
import statistics
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alphabet_pairs as AP
import junction_table as JT  # noqa: F401  (imported by rule_size; kept for the planted rule of the manuscript)
import pagecov as pc
import rule_size as RS
import sandhi as sd

SEED = 7500
NRED = 200
NSELF = 20
TARGET = AP.TARGET          # (23, 22): distinct last signs x distinct first signs of the manuscript, ZL3b, EVA
PROCS = AP.PROCS


def reduce_maps(el, target, seed):
    """As alphabet_pairs.reduce, but also returns the merge maps (ends, starts)."""
    _, _, _, _, E, S = AP.alphabet(el)
    rng = random.Random(seed)
    me = AP.merge_map(E, target[0], rng)
    ms = AP.merge_map(S, target[1], rng)
    return [[('S' + ms[a], 'E' + me[b]) for a, b in l] for l in el], me, ms


def _k_reduced(args):
    el, target, seed, rule = args
    red, me, ms = reduce_maps(el, target, seed)
    k = RS.rule_size(red)[0]
    cells = len({(me[e], ms[s]) for e, s in rule.items() if e in me and s in ms}) if rule else None  # signs present
    return k, cells


def ks_reduced(el, target, n, seed, rule=None):
    with Pool(PROCS) as pool:
        return pool.map(_k_reduced, [(el, target, seed + i, rule) for i in range(n)])


def _k_noise(args):
    el, target, seed = args
    red, _, _ = reduce_maps(AP.shuffled(el, seed), target, seed + 1)
    return RS.rule_size(red)[0]


def q(xs, f):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(f * len(xs)))]


def ramayana_and_rules():
    with contextlib.redirect_stdout(io.StringIO()):
        S, _, _, _ = sd.ramayana()
    R = AP.edges(sd.flat(S))
    _, _, _, _, Ec, Sc = AP.alphabet(R)
    ends = [s for s, _ in Ec.most_common(5)]
    st = [s for s, _ in Sc.most_common(5)]
    rule_r = dict(zip(ends, st[1:] + st[:1]))                   # as rule_size.planted
    rng = random.Random(AP.SEED + 13)
    rule_b = {e: rng.choice(sorted(Sc)) for e in sorted(Ec)}     # as rule_size.planted
    return R, rule_r, rule_b


def selftest():
    ok = True
    R, rule_r, rule_b = ramayana_and_rules()
    E, S, _, _, _, _ = AP.alphabet(R)
    print(f'== «Рамаяна» с сандхи, {E} x {S}, сводится к {TARGET[0]} x {TARGET[1]}; {NSELF} сведений на строку')
    with Pool(PROCS) as pool:
        ks = pool.map(_k_noise, [(R, TARGET, SEED + 100 + 2 * i) for i in range(NSELF)])
    good = max(ks) <= 2 and sum(ks) / len(ks) <= .5
    ok &= good
    print(f'  (а) шум: перемешано и сведено          K = {ks}  среднее {sum(ks) / len(ks):.2f}'
          f'   порог: каждое ≤ 2, среднее ≤ 0,5   {"да" if good else "НЕТ"}')
    for p in (.98, .3):
        P = AP.plant(R, rule_r, RS.SEED + 12, p=p)
        rs = ks_reduced(P, TARGET, NSELF, SEED + 300 + int(100 * p), rule_r)
        k = [a for a, _ in rs]
        cells = [b for _, b in rs]
        m = statistics.median(k)
        good = 4 <= m <= 7
        ok &= good
        print(f'  (б) 5 пар, p = {p:<4}  до сведения K = {RS.rule_size(P)[0]:>2};  после: медиана {m:g} '
              f'[{min(k)}…{max(k)}], клеток правила после сведения R\' {min(cells)}…{max(cells)}'
              f'   порог: медиана 4–7   {"да" if good else "НЕТ"}')
    for p in (.98, .3):
        P = AP.plant(R, rule_b, RS.SEED + 14, p=p)
        rs = ks_reduced(P, TARGET, NSELF, SEED + 500 + int(100 * p), rule_b)
        ratio = [a / b for a, b in rs]
        m = statistics.median(ratio)
        good = m >= .8
        ok &= good
        print(f'  (в) {len(rule_b)} пар, p = {p:<4} до сведения K = {RS.rule_size(P)[0]:>2};  после: K '
              f'{statistics.median([a for a, _ in rs]):g} [{min(a for a, _ in rs)}…{max(a for a, _ in rs)}], '
              f'R\' {statistics.median([b for _, b in rs]):g} [{min(b for _, b in rs)}…{max(b for _, b in rs)}], '
              f'K / R\' медиана {m:.2f} [{min(ratio):.2f}…{max(ratio):.2f}]   порог: медиана ≥ 0,80   '
              f'{"да" if good else "НЕТ"}')
    print('SELFTEST', 'PASS' if ok else 'FAIL')
    return ok


def row(name, el, target, seed):
    E, S, _, _, _, _ = AP.alphabet(el)
    k0 = RS.rule_size(el)[0]
    ks = [k for k, _ in ks_reduced(el, target, NRED, seed)]
    m, lo, hi = statistics.median(ks), q(ks, .025), q(ks, .975)
    print(f'  {name:<34} {E:>3} x {S:<3} K = {k0:>4}   → {target[0]} x {target[1]}: K медиана {m:>5g} '
          f'[{lo}…{hi}]  мин–макс {min(ks)}–{max(ks)}')
    return k0, m, lo, hi


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__)
        return
    T = dict(AP.texts())
    print(f'  текст                              конец x начало  K до   сведение ({NRED} карт слияний): медиана K '
          '[2,5…97,5 %]')
    print('== контроль: рукопись')
    row('рукопись ZL3b, глифы', AP.edges(AP.manuscript(), pc.glyphs), TARGET, SEED + 1000)
    print(f'== языки со знаками стыка → {TARGET[0]} x {TARGET[1]}')
    for i, name in enumerate(('«Рамаяна» с сандхи', 'Тора с огласовкой', 'валлийский, проза', 'ирландский, проза',
                              'валлийские стихи XIV в.')):
        row(name, T[name], TARGET, SEED + 2000 + 1000 * i)
    print('== пары «со знаками → сетка того же текста без знаков»')
    for i, (a, b) in enumerate((('«Рамаяна» с сандхи', '«Рамаяна» без сандхи'),
                                ('Тора с огласовкой', 'Тора без огласовки'))):
        E, S, _, _, _, _ = AP.alphabet(T[b])
        k1 = RS.rule_size(T[b])[0]
        print(f'  {b:<34} {E:>3} x {S:<3} K = {k1:>4}   (без сведения)')
        row(f'{a} → сетка без знаков', T[a], (E, S), SEED + 8000 + 1000 * i)
    print('== для сравнения: текст без записанного стыка')
    row('немецкая проза 1400–1450', T['немецкая проза 1400–1450'], TARGET, SEED + 9000)
    print('\n  (K — число особых клеток «конец → начало» по мере раздела 74; сведение — случайные слияния редких знаков '
          'края слова до заданной сетки, концы и начала отдельно; медиана и 2,5…97,5 % по картам слияний)')


if __name__ == '__main__':
    main()
