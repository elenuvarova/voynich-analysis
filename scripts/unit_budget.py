"""Section 93: the bit budget for writing units larger than the letter (syllable, stem + ending, whole word).

Section 92 closed letter-by-letter writing: a word costs h2 x (length + 1) bits (voy.h2 counts the word boundary as a
sign), the section-85 tolerances allow at most 14.22, and an invertible letter -> group table only adds bits. The same
argument works for any unit: if every unit is written as a group of signs, each sign is predicted from the previous
sign, which carries no more than the previous unit and the earlier signs of the current one, so bits per word cannot
fall below the unit floor  H(unit | previous unit) x (units per word + 1), the word boundary counted as a unit.
  arm 1  floors: letters, syllables (voy.syl), stem + ending (all syllables but the last + the last, as units.cut),
         whole words, for Dante, Caesar, German prose, Decameron; letters and words for the six coded bases of
         section 92 (voy.syl needs Latin vowels).
  arm 2  real tables on Dante for syllables, stem + ending and words: an output alphabet of 26 signs, codes of 1-6
         signs, the most frequent units get the shortest codes. Positional table: separate head signs for every code
         length, middle signs, end signs (as abbrevcombo.build_positional, extended); neutral table (control): head
         signs fix the length, other places use all 26 signs. Grid: end signs 4/6/8/10 x middle signs 2/3/4/6
         (positional), two orders of handing out codes (end sign fastest / head sign fastest), target mean length
         4.69 / 4.99 / 5.29 (the manuscript's length and the edges of its tolerance); for every setting the split of
         heads over lengths that comes nearest the target. The grid is searched for the most favourable table.
  arm 3  (only for units where some table puts h2 and length in tolerance) the table nearest h2 = 2.11, then each of
         the 16 rule variants of section 85 on top of it (table -> rule, the rule acting on written signs, seeds of
         section 85), with the section-85 measures.
Gates: G1 the letter floor equals bits per word of section 92 and the 16 variants of section 85 come out again;
G2 every cut is lossless and every table invertible, distinct words and hapaxes unchanged; G3 the floor on a known
answer (synthetic text of two-letter units, seed SEED + 9301): random invertible unit codes never go below it,
a merging code does; G4 for every (unit, table, target) some setting comes within 0.05 of the target length;
G5 the line-edge measures (a13_residual selftest). The run stops if a table lands below its unit floor by > 0.05.
usage: python3 -I scripts/unit_budget.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import itertools
import math
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import narrow_rule as NR
import sandhi as sd
import voy

K = 26
ALPH = 'abcdefghijklmnopqrstuvwxyz'
UNITS = ('буквы', 'слоги', 'основа + окончание', 'слова')
TABLE_UNITS = UNITS[1:]
TARGETS = (4.69, 4.99, 5.29)
ENDS = (4, 6, 8, 10)
MIDS = (2, 3, 4, 6)
ORDERS = ('конец быстрее', 'начало быстрее')
LMAX = 6
STOP = 0.05
CORE = ('h2', 'гапаксы', 'разных слов', 'длина')


# ---------- units and floors ----------

def cut(w, how):
    if how == 'буквы':
        return list(w)
    if how == 'слова':
        return [w]
    s = voy.syl(w)
    if how == 'слоги':
        return s
    return [''.join(s[:-1]), s[-1]] if len(s) > 1 else [w]


def floor(ws, how):
    """-> (floor in bits per word, distinct units, units per word). Same form as bits(): h2 over the unit sequence
    with '#' between words, times sequence length per word."""
    seq = []
    for w in ws:
        seq += ['#'] + cut(w, how)
    c2 = Counter(zip(seq, seq[1:]))
    pr = Counter(a for a, _ in zip(seq, seq[1:]))
    n = len(seq) - 1
    H = -sum(v / n * math.log2(v / pr[a]) for (a, b), v in c2.items())
    return H * len(seq) / len(ws), len(set(seq)) - 1, (len(seq) - len(ws)) / len(ws)


# ---------- tables over units ----------

def compositions(total, parts):
    for c in itertools.combinations(range(total + parts - 1), parts - 1):
        prev, out = -1, []
        for x in c:
            out.append(x - prev - 1)
            prev = x
        out.append(total + parts - 2 - prev)
        yield out


def caps(kind, heads, e, m):
    if kind == 'позиц.':
        return [heads[0]] + [heads[l - 1] * m ** (l - 2) * e for l in range(2, LMAX + 1)]
    return [heads[0]] + [heads[l - 1] * K ** (l - 1) for l in range(2, LMAX + 1)]


def mean_len(cap, pref, n_units, n_words):
    tot, done, cum = 0, 0, 0
    for l, c in enumerate(cap, 1):
        cum += c
        hi = min(n_units, cum)
        if hi > done:
            tot += l * (pref[hi] - pref[done])
            done = hi
        if done >= n_units:
            return tot / n_words
    return None


def best_split(kind, e, m, counts, n_words, targets):
    """For every target: the split of head signs over code lengths whose mean length per word comes nearest it."""
    pref = [0]
    for c in counts:
        pref.append(pref[-1] + c)
    H = K - e - m if kind == 'позиц.' else K
    best = {t: None for t in targets}
    for heads in compositions(H, LMAX):
        if kind == 'позиц.' and heads[0] == H:
            continue
        ml = mean_len(caps(kind, heads, e, m), pref, len(counts), n_words)
        if ml is None:
            continue
        top = max(l for l, h in enumerate(heads, 1) if h)
        for t in targets:
            key = (round(abs(ml - t), 9), top, heads)
            if best[t] is None or key < best[t][0]:
                best[t] = (key, heads, ml)
    return {t: (None if b is None else (b[1], b[2])) for t, b in best.items()}


def build(kind, heads, e, m, order, units_sorted):
    """-> {unit: code}. Positional: head classes per length, middle class, end class; neutral: heads fix the length."""
    pos = 0
    H = []
    for h in heads:
        H.append(ALPH[pos:pos + h])
        pos += h
    if kind == 'позиц.':
        MID, END = ALPH[pos:pos + m], ALPH[pos + m:pos + m + e]
        assert pos + m + e == K
    else:
        MID = END = ALPH
        assert pos == K
    cap = caps(kind, heads, e, m)
    codes = {}
    it = iter(units_sorted)
    for l in range(1, LMAX + 1):
        if l == 1:
            places = [H[0]]
        else:
            places = [H[l - 1]] + [MID] * (l - 2) + [END]
        if order == 'конец быстрее':
            gen = (''.join(t) for t in itertools.product(*places))
        else:
            gen = (''.join(reversed(t)) for t in itertools.product(*reversed(places)))
        for code in itertools.islice(gen, cap[l - 1]):
            u = next(it, None)
            if u is None:
                return codes
            codes[u] = code
    if next(it, None) is not None:
        raise ValueError('capacity too small')
    return codes


def encode_words(ws, how, codes):
    return [''.join(codes[u] for u in cut(w, how)) for w in ws]


def decode(word, dec):
    out, cur = [], ''
    for c in word:
        cur += c
        if cur in dec:
            out.append(dec[cur]); cur = ''
    return None if cur else ''.join(out)


def check_table(ws, enc_ws, codes, tag):
    dec = {v: k for k, v in codes.items()}
    if len(dec) != len(codes):
        raise SystemExit(f'G2 FAILED {tag}: duplicate codes')
    bad = sum(decode(e, dec) != w for e, w in zip(enc_ws, ws))
    if bad or AV.vocab(ws) != AV.vocab(enc_ws):
        raise SystemExit(f'G2 FAILED {tag}: {bad} words do not decode, vocab {AV.vocab(ws)} -> {AV.vocab(enc_ws)}')


def unit_counts(ws, how):
    c = Counter(u for w in ws for u in cut(w, how))
    us = sorted(c, key=lambda u: (-c[u], u))
    return us, [c[u] for u in us]


def table_grid(ws, how):
    """Every setting of arm 2 for one unit -> list of rows (no measuring yet)."""
    us, cnt = unit_counts(ws, how)
    rows = []
    settings = [('позиц.', e, m) for e in ENDS for m in MIDS] + [('нейтр.', 0, 0)]
    for kind, e, m in settings:
        splits = best_split(kind, e, m, cnt, len(ws), TARGETS)
        for t in TARGETS:
            r = splits[t]
            if r is None:
                continue
            heads, ml = r
            for order in ORDERS:
                rows.append(dict(unit=how, kind=kind, e=e, m=m, target=t, heads=heads, est=ml, order=order))
    return rows, us


# ---------- gates ----------

def g3():
    chs, alph = AV.synthetic(NR.SEED + 9301)
    ws = AV.words(chs)
    pairs = lambda w: [w[i:i + 2] for i in range(0, len(w), 2)]  # noqa: E731
    seq = []
    for w in ws:
        seq += ['#'] + pairs(w)
    c2 = Counter(zip(seq, seq[1:])); pr = Counter(a for a, _ in zip(seq, seq[1:])); n = len(seq) - 1
    fl = -sum(v / n * math.log2(v / pr[a]) for (a, b), v in c2.items()) * len(seq) / len(ws)
    inv = sorted({u for w in ws for u in pairs(w)})
    rng = random.Random(NR.SEED + 9302)
    ds, bad = [], 0
    for _ in range(100):
        codes = {}
        for u in inv:
            while True:
                c = ''.join(rng.choice(ALPH) for _ in range(rng.choice((2, 3, 4))))
                if all(not c.startswith(x) and not x.startswith(c) for x in codes.values()):
                    codes[u] = c
                    break
        dec = {v: k for k, v in codes.items()}
        enc = [''.join(codes[u] for u in pairs(w)) for w in ws]
        bad += sum(decode(e, dec) != w for e, w in zip(enc, ws))
        ds.append(AV.bits(enc) - fl)
    merged = [''.join('a' if c < alph[len(alph) // 2] else 'b' for c in w) for w in ws]
    dm = AV.bits(merged) - fl
    print(f'G3 synthetic text, two-letter units ({len(inv)} distinct): floor {fl:.3f}; 100 random invertible unit codes '
          f'(2-4 signs): bits - floor from {min(ds):+.3f} to {max(ds):+.3f}, decoding errors {bad} (need min >= '
          f'-{STOP}, 0 errors); the alphabet merged into two signs {dm:+.3f} (need < -{STOP})')
    return min(ds) >= -STOP and bad == 0 and dm < -STOP


def g1_floor():
    ok = True
    rows = []
    for name, _, load in AV.LATIN:
        ws = AV.words(load())
        f, _, _ = floor(ws, 'буквы')
        ok &= abs(f - AV.bits(ws)) <= 1e-9
        ok &= all(''.join(cut(w, h)) == w for w in ws for h in UNITS)
        rows.append(f'{name} {f:.3f}')
    ms = AV.words(sd.manuscript())
    ok &= abs(floor(ms, 'буквы')[0] - AV.bits(ms)) <= 1e-9
    print('G1 letter floor = bits per word of section 92 (' + ', '.join(rows) + '); G2 every cut lossless: '
          + ('passed' if ok else 'FAILED'))
    return ok


def g4(dante_ws):
    ok = True
    for how in TABLE_UNITS:
        rows, us = table_grid(dante_ws, how)
        for kind in ('позиц.', 'нейтр.'):
            for t in TARGETS:
                errs = [abs(r['est'] - t) for r in rows if r['kind'] == kind and r['target'] == t]
                good = bool(errs) and min(errs) <= 0.05
                ok &= good
                if not good:
                    print(f'   G4: {how} {kind} {t}: nearest {min(errs) if errs else None}')
    print('G4 some setting within 0.05 of every target length: ' + ('passed' if ok else 'FAILED'))
    return ok


def gates(full=True):
    ok = AR.selftest()
    print('G5 line-edge measures (a13_residual selftest): ' + ('passed' if ok else 'FAILED'))
    ok &= g3()
    print('G3 floor on a known answer: ' + ('passed' if ok else 'FAILED'))
    picked = None
    if full:
        ok &= g1_floor()
        dante = NR.load_dante()
        ok &= g4(AV.words(dante))
        ms, base = AR.measure(sd.manuscript()), AR.measure(dante)
        ok1, picked = AV.g1(ms, base, dante)
        ok &= ok1
    print('GATES', 'passed' if ok else 'FAILED')
    return ok, picked


# ---------- arms ----------

def arm1(ceil):
    print(f'\n== Плечо 1. Нижняя граница бит на слово: H(единица | предыдущая) × (единиц на слово + 1); потолок {ceil:.2f}')
    print(f'  {"основа":<22} ' + ' '.join(f'{u:>26}' for u in UNITS))
    for name, _, load in AV.LATIN:
        ws = AV.words(load())
        cells = []
        for how in UNITS:
            f, t, upw = floor(ws, how)
            cells.append(f'{f:6.2f} ({t:5d} видов, {upw:4.2f}/сл.)' + ('*' if f > ceil else ' '))
        print(f'  {name:<22} ' + ' '.join(f'{c:>26}' for c in cells))
    for name, chs in AV.other_bases():
        ws = AV.words(chs)
        cells = []
        for how in UNITS:
            if how in ('слоги', 'основа + окончание'):
                cells.append('—')
                continue
            f, t, upw = floor(ws, how)
            cells.append(f'{f:6.2f} ({t:5d} видов, {upw:4.2f}/сл.)' + ('*' if f > ceil else ' '))
        print(f'  {name:<22} ' + ' '.join(f'{c:>26}' for c in cells))
    ms = AV.words(sd.manuscript())
    print(f'  {"рукопись ZL3b, EVA":<22} ' + ' '.join(
        f'{floor(ms, h)[0]:6.2f}' if h in ('буквы', 'слова') else '—' for h in UNITS))
    print('  (* — граница выше потолка: единица закрыта по счёту)')


def in_tol(h2, ml, ms):
    return abs(h2 - ms['h2']) <= AR.TOL['h2'] and abs(ml - ms['mlen']) <= AR.TOL['mlen']


def arm2(dante, ms):
    ws = AV.words(dante)
    print(f'\n== Плечо 2. Таблицы на Данте (26 знаков, коды 1–{LMAX} знаков); допуск: h2 {ms["h2"]:.2f} ± 0,15, длина '
          f'{ms["mlen"]:.2f} ± 0,3')
    best = {}
    for how in TABLE_UNITS:
        fl = floor(ws, how)[0]
        rows, us = table_grid(ws, how)
        for r in rows:
            codes = build(r['kind'], r['heads'], r['e'], r['m'], r['order'], us)
            enc = encode_words(ws, how, codes)
            check_table(ws, enc, codes, f'{how} {r["kind"]}')
            b = AV.bits(enc)
            if b < fl - STOP:
                raise SystemExit(f'STOP: {how} {r} lands {fl - b:.3f} below the unit floor')
            r.update(bits=b, h2=voy.h2(enc), mlen=sum(map(len, enc)) / len(enc), floor=fl)
            r['pass'] = in_tol(r['h2'], r['mlen'], ms)
        print(f'\n  -- {how}: граница {fl:.2f}; настроек {len(rows)}, h2 и длина в допуске у '
              f'{sum(r["pass"] for r in rows)}')
        print(f'  {"таблица":<8} {"цель":>5} {"длина":>6} {"h2":>5} {"бит":>6} {"над границей":>12}  лучшая настройка (h2 ближе всего к рукописи)')
        for kind in ('позиц.', 'нейтр.'):
            for t in TARGETS:
                rs = [r for r in rows if r['kind'] == kind and r['target'] == t and abs(r['mlen'] - t) <= .05]
                if not rs:
                    print(f'  {kind:<8} {t:5.2f}  нет настройки в пределах 0,05 от цели')
                    continue
                r = min(rs, key=lambda r: (abs(r['h2'] - ms['h2']), r['bits']))
                lo = min(x['h2'] for x in rs)
                print(f'  {kind:<8} {t:5.2f} {r["mlen"]:6.2f} {r["h2"]:5.2f} {r["bits"]:6.2f} {r["bits"] - fl:+12.2f}  '
                      f'END {r["e"]}, MID {r["m"]}, начала {r["heads"]}, {r["order"]}; h2 по всем настройкам от {lo:.2f}'
                      + ('  ← в допуске' if r['pass'] else ''))
        passing = [r for r in rows if r['pass']]
        if passing:
            at = [r for r in passing if r['target'] == 4.99] or passing
            best[how] = min(at, key=lambda r: (abs(r['h2'] - ms['h2']), r['bits']))
    return best


def arm3(dante, ms, picked, best):
    print('\n== Плечо 3. Таблица → правило: 16 вариантов раздела 85 поверх таблицы, h2 которой ближе всего к рукописи')
    if not best:
        print('  ни у одной единицы нет таблицы с h2 и длиной в допуске — плечо не считается (по правилу)')
        return
    ws = AV.words(dante)
    for how, r in best.items():
        us, _ = unit_counts(ws, how)
        codes = build(r['kind'], r['heads'], r['e'], r['m'], r['order'], us)
        enc = [[[''.join(codes[u] for u in cut(w, how)) for w in l] for l in ch] for ch in dante]
        m0 = AR.measure(enc)
        print(f'\n  -- {how}: {r["kind"]} END {r["e"]}, MID {r["m"]}, начала {r["heads"]}, {r["order"]}, цель {r["target"]}')
        print(AR.HEAD)
        print(AR.row('рукопись ZL3b, EVA', ms))
        print(AR.row('таблица без правила', m0, ms))
        n_cand, n_wr = 0, 0
        cnt = Counter()
        for v in picked:
            out, _ = NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)
            m = AR.measure(out)
            miss = AR.misses(m, ms)
            wr = AV.holds(m)
            cand = wr and not set(miss) & set(CORE)
            n_wr += wr
            n_cand += cand
            cnt.update(miss)
            print(AR.row(v['tag'], m, ms) + ('' if wr else '  [стык/перенос вне A13]') + ('  ← кандидат' if cand else ''))
        print(f'  стык и перенос в допуске A13 у {n_wr} из {len(picked)}; кандидатов (стык, перенос, h2, длина, '
              f'гапаксы, разных слов) {n_cand} из {len(picked)}')
        print('  вне допуска: ' + ', '.join(f'{k} {cnt[k]}' for k in
                                           ('h2', 'длина', 'гапаксы', 'разных слов', 'начало строки', 'конец строки')))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        ok, _ = gates(full=False)
        sys.exit(0 if ok else 1)
    ok, picked = gates(full=True)
    if not ok:
        sys.exit(1)
    if '--gates' in args:
        return
    ms_chs = sd.manuscript()
    ms = AR.measure(ms_chs)
    msw = AV.words(ms_chs)
    ceil = (voy.h2(msw) + AR.TOL['h2']) * (sum(map(len, msw)) / len(msw) + AR.TOL['mlen'] + 1)
    dante = NR.load_dante()
    arm1(ceil)
    best = arm2(dante, ms)
    arm3(dante, ms, picked, best)


if __name__ == '__main__':
    main()
