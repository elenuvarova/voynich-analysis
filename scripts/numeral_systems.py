"""Section 135: numeral systems for the number of a word. Does a known way of writing numbers, without a table found
by search, give the manuscript's word shape, and with the scribal rule of section 93 on top, its junction?

Dante (verse = line, section 93 text, 34 857 words, 7025 types); every word is replaced by its number = its place
by frequency (1 = most frequent; ties as unit_budget.unit_counts), written in a numeral system. Systems (the list is
closed before the run):
  roman+     Roman, additive (iiii), as section 15 (numerals.roman, ADD)
  roman-     Roman, subtractive (iv, ix), numerals.roman, SUB
  alpha      alphabetic, as Greek and Hebrew: 9 signs for units, 9 for tens, 9 for hundreds, thousands = a mark
             before the units sign of the thousands; digits written from the highest, zero digits not written
  cister     Cistercian: own 9 signs for each of four places, zero places not written (a word of up to 4 signs)
  dec        decimal with zero (10 digits), no leading zeros
  base b     positional, base b = 2..8, the same b digits in every place, no leading zeros
  own b      positional, base b = 2..8, own b signs for every place (zero included), no leading zeros
  astro      astronomical tables: n - 1 = sign x 1800 + degree x 60 + minute; sign one of 12 own signs, degree and
             minute in decimal digits, minute always two digits when a higher field is written; zero leading fields
             not written
Also for description: the same with numbers by alphabetical order of the words.
Measures: h2, mean length, sigma of length, TV distance between length distributions (share of words of each length,
manuscript paragraph text), number of signs with share > 0.1 %, signs locked to a place (voy.locked), neighbours one
sign apart (word_code_families.fam). Then the scribal rule candidate of section 93 on top (word_code_families.apply)
with the section-85/93 measures (a13_residual.measure; junction and line break by a13_verbose.holds).
Rule (findings.md, section 135, before the run): a system 'gives the word shape' if h2 within 0.15 and length within
0.3 (section 85), sigma within 0.3, length TV distance <= TAU (gate G3), and 9-36 signs; a 'candidate' if with the
rule on top it also holds the section-93 core (word_code_families.holds93) and the length TV distance stays <= TAU.
Gates: G1 the section-15 row again (Latin, number by frequency, subtractive: h2 1.91, length 6.10, sigma 3.29);
G2 every system is injective on 1..9999 (cister) / 1..20 000 (others) and its codes decode back; G3 TAU = 2 x the
TV distance between the two halves of the manuscript (alternate pages), and TAU must be below half the distance
between the manuscript and Dante uncoded; G4 the section-93 table and candidate again (word_code_families.g1).
usage: python3 -I scripts/numeral_systems.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import statistics
import string
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import narrow_rule as NR
import numerals as NU
import sandhi as sd
import unit_budget as UB
import voy
import word_code_families as W

SIGNS = string.ascii_lowercase + string.ascii_uppercase + string.digits + 'αβγδεζηθικλμνξπρστυφχψω'


# ---------- numeral systems: n >= 1 -> string ----------

def roman_add(n):
    return NU.roman(n, NU.ADD)


def roman_sub(n):
    return NU.roman(n, NU.SUB)


def digits(n, b):
    out = []
    while n:
        out.append(n % b); n //= b
    return out[::-1] or [0]


def alpha(n):
    U, T, H = SIGNS[0:9], SIGNS[9:18], SIGNS[18:27]
    th, r = divmod(n, 1000)
    s = ('M' + U[th - 1]) if th else ''
    h, r = divmod(r, 100)
    t, u = divmod(r, 10)
    return s + (H[h - 1] if h else '') + (T[t - 1] if t else '') + (U[u - 1] if u else '')


def cister(n):
    assert n <= 9999
    ds = [n // 1000, n // 100 % 10, n // 10 % 10, n % 10]
    return ''.join(SIGNS[9 * j + d - 1] for j, d in enumerate(ds) if d)


def dec(n):
    return ''.join(SIGNS[d] for d in digits(n, 10))


def base(b):
    return lambda n: ''.join(SIGNS[d] for d in digits(n, b))


def own(b):
    def f(n):
        ds = digits(n, b)
        k = len(ds)
        return ''.join(SIGNS[(k - 1 - j) * b + d] for j, d in enumerate(ds))   # place j from the right
    return f


def astro(n):
    n -= 1
    sg, r = divmod(n, 1800)
    dg, mn = divmod(r, 60)
    if sg:
        return 'ABCDEFGHIJKL'[sg] + str(dg) + f'{mn:02d}'
    if dg:
        return str(dg) + f'{mn:02d}'
    return str(mn)


SYSTEMS = [('римская, сложительная', roman_add, 20000), ('римская, вычитательная', roman_sub, 20000),
           ('буквенная (греческая, еврейская)', alpha, 9999), ('цистерцианская', cister, 9999),
           ('десятичная с нулём', dec, 20000)]
SYSTEMS += [(f'позиционная, основание {b}', base(b), 20000) for b in range(2, 9)]
SYSTEMS += [(f'своя цифра у разряда, основание {b}', own(b), 20000) for b in range(2, 9)]
SYSTEMS += [('астрономическая: знак, градус, минута', astro, 21600)]


# ---------- measures ----------

def lendist(ws):
    c = Counter(len(w) for w in ws)
    return {k: v / len(ws) for k, v in c.items()}


def tv(a, b):
    return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)) / 2


def shape(ws, ref):
    ls = [len(w) for w in ws]
    sg = Counter(c for w in ws for c in w)
    n = sum(sg.values())
    return dict(h2=voy.h2(ws), mlen=statistics.mean(ls), sd=statistics.pstdev(ls), tv=tv(lendist(ws), ref),
                signs=sum(v / n > 0.001 for v in sg.values()), locked=voy.locked(ws))


def shape_ok(s, m, tau):
    out = []
    if abs(s['h2'] - m['h2']) > AR.TOL['h2']: out.append('h2')
    if abs(s['mlen'] - m['mlen']) > AR.TOL['mlen']: out.append('длина')
    if abs(s['sd'] - m['sd']) > 0.3: out.append('σ')
    if s['tv'] > tau: out.append('распределение длин')
    if not 9 <= s['signs'] <= 36: out.append('знаков')
    return out


def ranks(ws, how):
    us, _ = UB.unit_counts(ws, 'слова')
    if how == 'alph':
        us = sorted(us)
    return {w: i + 1 for i, w in enumerate(us)}


def ms_words():
    return AV.words(sd.manuscript())


# ---------- gates ----------

def g1():
    V = voy.words(voy.load('data/pages.json'))
    lat = open('data/ref/latin.words').read().split()
    freq = {w: i + 1 for i, (w, _) in enumerate(Counter(lat).most_common())}
    f = voy.fingerprint([NU.roman(freq[w], NU.SUB) for w in lat[:len(V)]])
    got = f'{f["h2"]:.2f} {f["mean"]:.2f} {f["sd"]:.2f}'
    ok = got == '1.91 6.10 3.29'
    print(f'G1 строка раздела 15 (латынь, номер по частоте, iv/ix): {got} (нужно 1.91 6.10 3.29) {"✓" if ok else "✗"}')
    return ok


def g2():
    ok = True
    for name, f, top in SYSTEMS:
        cs = [f(n) for n in range(1, top + 1)]
        good = len(set(cs)) == len(cs) and all(cs)
        ok &= good
        if not good:
            print(f'G2 ✗ {name}: не обратима на 1…{top}')
    print(f'G2 все {len(SYSTEMS)} записей обратимы на своём отрезке: {"✓" if ok else "✗"}')
    return ok


def g3():
    import line_or_distance as LOD
    L, halves = LOD.halves_of(voy.load('data/pages.json'))
    h = [[w for l in L if l['page'] in set(hv) for w in l['words']] for hv in halves]
    d_half = tv(lendist(h[0]), lendist(h[1]))
    tau = 2 * d_half
    d_dante = tv(lendist(ms_words()), lendist(AV.words(NR.load_dante())))
    ok = tau < d_dante / 2
    print(f'G3 TAU = 2 × {d_half:.4f} = {tau:.4f}; рукопись против Данте без кода {d_dante:.4f}; '
          f'TAU меньше половины: {"✓" if ok else "✗"}')
    return ok, tau


def gates(full):
    ok = g1() & g2()
    ok3, tau = g3()
    ok &= ok3
    cand = None
    if full:
        dante = NR.load_dante()
        ms = AR.measure(sd.manuscript())
        ok4, _, cand = W.g1(dante, ms)
        ok &= ok4 and cand is not None
    print('ВОРОТА', 'пройдены' if ok else 'НЕ ПРОЙДЕНЫ')
    return ok, tau, cand


# ---------- main ----------

def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        ok, _, _ = gates(full=False)
        sys.exit(0 if ok else 1)
    ok, tau, cand = gates(full=True)
    if not ok:
        sys.exit(1)
    if '--gates' in args:
        return
    dante = NR.load_dante()
    dws = AV.words(dante)
    msw = ms_words()
    ref = lendist(msw)
    m = shape(msw, ref)
    ms = AR.measure(sd.manuscript())
    head = (f'  {"запись":<40} {"h2":>5} {"длина":>6} {"σ":>5} {"TV длин":>8} {"знаков":>6} {"привяз.":>8}  '
            'вне допуска')
    print(f'\n== Плечо 1. Форма слова (номер по частоте); TAU = {tau:.4f}')
    print(head)
    print(f'  {"рукопись (абзацы, EVA)":<40} {m["h2"]:5.2f} {m["mlen"]:6.2f} {m["sd"]:5.2f} {m["tv"]:8.4f} '
          f'{m["signs"]:6d} {m["locked"]:>8}')
    R = ranks(dws, 'freq')
    passed, codes_of = [], {}
    rows = [('Данте без кода', {w: w for w in R}), ('таблица раздела 93', W.freq_code(dws))]
    rows += [(name, {w: f(n) for w, n in R.items()}) for name, f, _ in SYSTEMS]
    for name, codes in rows:
        s = shape([codes[w] for w in dws], ref)
        miss = shape_ok(s, m, tau)
        codes_of[name] = codes
        if not miss and name != 'Данте без кода':
            passed.append(name)
        print(f'  {name:<40} {s["h2"]:5.2f} {s["mlen"]:6.2f} {s["sd"]:5.2f} {s["tv"]:8.4f} {s["signs"]:6d} '
              f'{s["locked"] or "—":>8}  {", ".join(miss) or "форма слова как у рукописи"}')
    print('\n  длины слов, доля в % (1…12): рукопись ' + ' '.join(f'{100 * ref.get(k, 0):.1f}' for k in range(1, 13)))
    for name in ('таблица раздела 93', 'буквенная (греческая, еврейская)', 'цистерцианская', 'десятичная с нулём'):
        d = lendist([codes_of[name][w] for w in dws])
        print(f'  {name:<40} ' + ' '.join(f'{100 * d.get(k, 0):.1f}' for k in range(1, 13)))

    print('\n== Для описания: номер по алфавиту')
    Ra = ranks(dws, 'alph')
    for name, f, _ in SYSTEMS:
        s = shape([f(Ra[w]) for w in dws], ref)
        print(f'  {name:<40} {s["h2"]:5.2f} {s["mlen"]:6.2f} {s["sd"]:5.2f} {s["tv"]:8.4f} {s["signs"]:6d}')

    print(f'\n== Плечо 2. Правило-кандидат раздела 93 поверх каждой записи (стык, перенос, h2, длина, словарь)')
    print(AR.HEAD)
    print(AR.row('рукопись ZL3b, EVA', ms))
    cands = []
    for name, codes in rows[1:]:
        out = W.apply(W.encode(dante, codes), cand)
        mc = AR.measure(out)
        ows = AV.words(out)
        tvo = tv(lendist(ows), ref)
        ok = W.holds93(mc, ms) and tvo <= tau and not shape_ok(shape(ows, ref), m, tau)
        if ok and name != 'таблица раздела 93':
            cands.append(name)
        print(AR.row(name[:30], mc, ms) + f'  TV {tvo:.4f}' + ('  ← кандидат' if ok else ''))
    print('\n  соседи на один знак (раздел 94) у записей, давших форму слова:')
    print(W.NB_HEAD)
    fm = W.fam(sd.manuscript())
    print(W.nb_row('рукопись', fm))
    for name in ['таблица раздела 93'] + passed:
        print(W.nb_row(name[:30], W.fam(W.encode(dante, codes_of[name])), fm))
    print(f'\nПО ПРАВИЛУ: форму слова дают {len([p for p in passed if p != "таблица раздела 93"])} систем'
          f' ({", ".join(p for p in passed if p != "таблица раздела 93") or "ни одна"}); '
          f'кандидатов {len(cands)} ({", ".join(cands) or "нет"})')


if __name__ == '__main__':
    main()
