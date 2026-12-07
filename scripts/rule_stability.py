"""Section 76. How stable is K of section 74? Intervals over resampled lines, the BIC penalty, shuffles, volume.

Section 74 gave the verdict 'the manuscript's rule is narrower' at the edge (largest manuscript K 44 against half the
median of the languages, 45). Here K gets an interval and the verdict is asked again with a rule on intervals.
  resampling  lines of a text are resampled 100 times: either a subsample of 80 % of the lines without replacement
              (order kept) or a bootstrap of all lines with replacement. Duplicated lines may inflate selection by BIC,
              so both are first tried on planted rules (--selftest) and the one that returns their size is used;
  penalty     the BIC stop of rule_size scaled by 0.5, 1 and 2 (one null per resample, three greedy searches);
  shuffles    200 shuffles for the null instead of 50 (whole texts);
  volume      K on the first 10, 20 and 30 thousand word pairs of each text (descriptive).
Subsamples of 80 % share 80 % of their lines, so their spread understates the spread of K between independent texts of
that size (for a mean the variance across subsamples is (1 - f)/f = 0.25 of it). The interval used by the rule is
therefore widened: median -/+ WIDEN x (median - 2.5 %, 97.5 % - median), WIDEN = sqrt(f / (1 - f)) = 2.
Method choice (--selftest; written in findings.md, section 76, before the real run), NSELF resamples each, on the
planted texts of rule_size.planted (Ramayana with sandhi, shuffled; p = 0.98) at the default penalty: a method passes
if (a) noise: every K <= 2 and mean <= 0.5; (b) 5 planted pairs: median K 4-7; (c) 29 planted pairs: median K 20-35.
If both pass, the subsample is used (no duplicated lines); if one passes, that one; if neither, no intervals.
usage: python3 -I scripts/rule_stability.py [--selftest] [--real]"""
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
import pagecov as pc
import rule_size as RS
import sandhi as sd

SEED = 7600
NRES = 100
NSELF = 20
FRAC = .8
PENS = (.5, 1.0, 2.0)
WIDEN = (FRAC / (1 - FRAC)) ** .5
PROCS = AP.PROCS
LANGS = ('«Рамаяна» с сандхи', 'Тора с огласовкой', 'валлийский, проза', 'ирландский, проза',
         'валлийские стихи XIV в.')
OTHERS = ('«Рамаяна» без сандхи', 'Тора без огласовки', 'Цезарь, строки по 9 слов', 'Данте',
          'немецкая проза 1400–1450')


def resample(el, method, seed):
    rng = random.Random(seed)
    if method == 'sub':
        idx = sorted(rng.sample(range(len(el)), int(FRAC * len(el))))
        return [el[i] for i in idx]
    return [el[rng.randrange(len(el))] for _ in el]


def _ks(args):
    el, method, seed, pens = args
    r = resample(el, method, seed) if method else el
    null = RS.null_q(r)
    return tuple(RS.rule_size(r, pen=p, null=null)[0] for p in pens)


def interval(el, method, n, seed, pens=PENS):
    with Pool(PROCS) as pool:
        return pool.map(_ks, [(el, method, seed + i, pens) for i in range(n)])


def q(xs, f):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(f * len(xs)))]


def summ(ks):
    """-> median, 2.5 %, 97.5 %, widened low, widened high."""
    m, lo, hi = statistics.median(ks), q(ks, .025), q(ks, .975)
    return m, lo, hi, m - WIDEN * (m - lo), m + WIDEN * (hi - m)


def head(el, n):
    """The first lines of el holding n word pairs (pairs inside lines)."""
    out, c = [], 0
    for l in el:
        if c >= n:
            break
        out.append(l)
        c += len(l) - 1
    return out, c


def planted_texts():
    with contextlib.redirect_stdout(io.StringIO()):
        S, _, _, _ = sd.ramayana()
    R = AP.edges(sd.flat(S))
    _, _, _, _, Ec, Sc = AP.alphabet(R)
    ends = [s for s, _ in Ec.most_common(5)]
    st = [s for s, _ in Sc.most_common(5)]
    rule_r = dict(zip(ends, st[1:] + st[:1]))
    rng = random.Random(AP.SEED + 13)
    rule_b = {e: rng.choice(sorted(Sc)) for e in sorted(Ec)}
    return [('шум: перемешанная «Рамаяна»', AP.shuffled(R, RS.SEED + 200), 'noise'),
            ('5 пар в «Рамаяне», p = 0.98', AP.plant(R, rule_r, RS.SEED + 12, p=.98), (4, 7)),
            (f'{len(rule_b)} пар в «Рамаяне», p = 0.98', AP.plant(R, rule_b, RS.SEED + 14, p=.98), (20, 35))]


def selftest():
    texts = planted_texts()
    passed = {}
    for method, label in (('sub', f'подвыборка {int(100 * FRAC)} % строк без возвращения'),
                          ('boot', 'бутстреп строк с возвращением')):
        print(f'== {label}, {NSELF} раз, штраф ×1')
        ok = True
        for i, (name, el, gate) in enumerate(texts):
            ks = [k[0] for k in interval(el, method, NSELF, SEED + 100 * i + (0 if method == 'sub' else 50), (1.0,))]
            if gate == 'noise':
                good = max(ks) <= 2 and sum(ks) / len(ks) <= .5
                desc = f'каждое ≤ 2, среднее ≤ 0,5 (среднее {sum(ks) / len(ks):.2f})'
            else:
                m = statistics.median(ks)
                good = gate[0] <= m <= gate[1]
                desc = f'медиана {gate[0]}–{gate[1]} (медиана {m:g})'
            ok &= good
            print(f'  {name:<30} K = {sorted(ks)}   {desc}   {"да" if good else "НЕТ"}')
        passed[method] = ok
        print(f'  метод {"проходит" if ok else "НЕ проходит"}')
    print('== штраф BIC на целых заложенных текстах (для сведения, не порог)')
    for name, el, _ in texts:
        null = RS.null_q(el)
        print(f'  {name:<30} ' + '   '.join(f'×{p:g}: K = {RS.rule_size(el, pen=p, null=null)[0]}' for p in PENS))
    choice = 'sub' if passed['sub'] else ('boot' if passed['boot'] else None)
    print('CHOICE', choice or 'none')
    print('SELFTEST', 'PASS' if choice else 'FAIL')
    return choice


def all_texts():
    out = []
    for tag, path in (('ZL3b', 'data/pages.json'), ('RF1b', 'data/pages_rf.json')):
        ms = AP.manuscript(path)
        out.append((f'рукопись {tag}, EVA', AP.edges(ms)))
        out.append((f'рукопись {tag}, глифы', AP.edges(ms, pc.glyphs)))
    T = dict(AP.texts())
    out += [(n, T[n]) for n in LANGS]
    with contextlib.redirect_stdout(io.StringIO()):
        CY, _ = sd.welsh_verse()
    ncy = sum(len(w) for ch in CY for w in ch)
    small = sd.flat(sd.cut([[l] for l in AP.manuscript()], ncy))
    out.append((f'рукопись ZL3b, EVA, {ncy} слов', AP.edges(small)))
    out += [(n, T[n]) for n in OTHERS]
    return out


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__)
        return
    method = 'sub'   # chosen by --selftest (findings.md, section 76); change only together with that record
    texts = all_texts()
    print(f'== интервалы: подвыборка {int(100 * FRAC)} % строк, {NRES} раз; K медиана [2,5…97,5 %] при штрафе BIC '
          + ' / '.join(f'×{p:g}' for p in PENS))
    res = {}
    for i, (name, el) in enumerate(texts):
        rs = interval(el, method, NRES, SEED + 1000 * (i + 1))
        cols = []
        for j, p in enumerate(PENS):
            m, lo, hi, wl, wh = summ([r[j] for r in rs])
            res[(name, p)] = (m, wl, wh)
            cols.append(f'×{p:g}: {m:>5g} [{lo:>3}…{hi:>3}] ⟨{wl:g}…{wh:g}⟩')
        null = RS.null_q(el)
        full = [RS.rule_size(el, pen=p, null=null)[0] for p in PENS]
        print(f'  {name:<34} весь текст K = {"/".join(map(str, full)):<11}  ' + '   '.join(cols))
    print('== правило (findings.md, раздел 76): по расширенным интервалам ⟨…⟩')
    ms = [n for n, _ in texts[:4]]
    small = texts[9][0]
    verdicts = {}
    for p in PENS:
        U = max(res[(n, p)][2] for n in ms)
        L = min(res[(n, p)][1] for n in LANGS[:4])
        vs_lo, sm_hi = res[(LANGS[4], p)][1], res[(small, p)][2]
        ok = U < L and vs_lo > sm_hi
        verdicts[p] = ok
        print(f'  штраф ×{p:g}: верх рукописи {U:g} < низ четырёх языков {L:g}? {"да" if U < L else "нет"};  '
              f'валлийские стихи: низ {vs_lo:g} > верх рукописи их объёма {sm_hi:g}? {"да" if vs_lo > sm_hi else "нет"}'
              f'   → {"разделяются" if ok else "не разделяются"}')
    v = ('«уже»' if all(verdicts.values()) else
         '«уже только при обычном штрафе»' if verdicts[1.0] else '«не различается»')
    print(f'  ВЕРДИКТ: {v}')
    print('== 200 перемешиваний для нуля вместо 50 (весь текст, штраф ×1)')
    for name, el in texts:
        k50, k200 = RS.rule_size(el)[0], RS.rule_size(el, nsh=200)[0]
        print(f'  {name:<34} K(50) = {k50:>4}   K(200) = {k200:>4}   разница {k200 - k50:+d}')
    print('== объём: K на первых 10, 20 и 30 тыс. пар слов (штраф ×1)')
    for name, el in texts:
        cells = []
        for n in (10000, 20000, 30000):
            h, c = head(el, n)
            cells.append(f'{n // 1000} тыс.: {RS.rule_size(h)[0]:>4}' + ('' if c >= n else f' (весь текст, {c})'))
        print(f'  {name:<34} ' + '   '.join(cells))
    print('\n  (K — число особых клеток «конец → начало» по мере раздела 74; штраф — множитель порога BIC ½ ln N; '
          'интервалы — по подвыборкам строк, поэтому относятся к 80 % объёма)')


if __name__ == '__main__':
    main()
