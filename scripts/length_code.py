"""Section 128: a whole-word code with the manuscript's word lengths.

Section 135: the section-93 table gives h2 and mean length but not the length distribution (76 % of codes 5 signs,
sigma 0.98 against 1.79, TV 0.528 against TAU 0.030). Its lengths came out of a search that only asked for the mean.
Here the code length of every Dante word is set directly, then the signs are filled in with the section-93 structure.
  lengths  L1 quotas by frequency: words from most to least frequent fill length 1, 2, ... in turn; the cut points
              minimise the TV distance of token lengths to the manuscript's (exact DP; floor: Dante's top word is 4.9 %
              of tokens, the manuscript's length 1 3.2 %)
           L2 length by the manuscript's rank: the Dante word of frequency rank r gets the length of the manuscript
              word of rank r; ranks past the manuscript's vocabulary draw from the length distribution of the
              manuscript's hapaxes (seed SEED + 12801)
  table    positional, 26 signs: head signs per length, m middle signs, e end signs (unit_budget), lengths 1..10;
           grid e 4/6/8/10 x m 2/3/4/6 x order (end / head sign fastest) x spare heads (unused / to the length with
           most words); heads per length = the fewest that hold the words of that length; the feasible setting with
           h2 nearest 2.11 is taken (as section 93). Codes inside a length by frequency.
  arm 1  word shape (section 135 rule): h2, length, sigma, TV of lengths, signs
  arm 2  the 16 rule variants of section 85 (section 93 picked list) on the best table of each L: section-93 core
         (word_code_families.holds93) and TV after the rule
  arm 3  description, only for a candidate: composition of section 127 (frequency order and first appearance K = 0)
Gates: G1 the builder with the section-93 lengths and heads gives exactly word_code_families.freq_code, and its shape
repeats section 135 (sigma 0.98, TV 0.528, h2 2.11); G2 every code invertible, code length = assigned length;
G3 assigned lengths weighted by Dante tokens: L1 TV <= TAU, L2 TV printed (known before the run if > TAU);
G4 TAU as section 135 (numeral_systems.g3); G5 the section-93 candidate repeats (word_code_families.g1).
Rule (findings.md, section 128, before the run): an L 'gives the word shape' if its best table passes the section-135
shape rule; a 'candidate' if also some of the 16 rule variants holds the section-93 core with TV <= TAU after the
rule. 'Possible' if some L is a candidate; 'lengths at the cost of h2' if no L gives the shape only because of h2;
otherwise 'impossible'.
usage: python3 -I scripts/length_code.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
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
import nomenclator_anatomy as NAN
import nomenclator_order as NO
import numeral_systems as NS
import sandhi as sd
import unit_budget as UB
import voy
import word_code_families as W

LMAX = 10
ENDS = (4, 6, 8, 10)
MIDS = (2, 3, 4, 6)
SEED_TAIL = NR.SEED + 12801
ALPH = UB.ALPH


# ---------- lengths ----------

def lengths_quota(us, counts, ref, win=0.04):
    """Monotone in frequency: length l takes words cut[l-1]..cut[l]-1 (most frequent first); the cut points minimise
    the TV distance of token lengths to the manuscript's (exact DP over cuts within +-win of the cumulative quota)."""
    N = sum(counts)
    pre = [0]
    for c in counts:
        pre.append(pre[-1] + c)
    cq = [sum(ref.get(k, 0) for k in range(1, l + 1)) * N for l in range(1, LMAX + 1)]
    q = [ref.get(l, 0) * N for l in range(1, LMAX + 1)]
    n = len(counts)
    cand = []
    for l in range(LMAX - 1):
        lo, hi = cq[l] - win * N, cq[l] + win * N
        cand.append([j for j in range(n + 1) if lo <= pre[j] <= hi])
    cand.append([n])
    best = {0: (0.0, [])}
    for l in range(LMAX):
        nxt = {}
        for j in cand[l]:
            for i, (c, path) in best.items():
                if i <= j:
                    v = c + abs(pre[j] - pre[i] - q[l])
                    if j not in nxt or v < nxt[j][0]:
                        nxt[j] = (v, path + [j])
        best = nxt
    cuts = [0] + best[n][1]
    return {us[k]: l + 1 for l in range(LMAX) for k in range(cuts[l], cuts[l + 1])}


def lengths_rank(us, ms_ws):
    mus, mc = UB.unit_counts(ms_ws, 'слова')
    hap = [len(u) for u, n in zip(mus, mc) if n == 1]
    rng = random.Random(SEED_TAIL)
    out = {}
    for r, u in enumerate(us):
        out[u] = min(LMAX, len(mus[r])) if r < len(mus) else min(LMAX, rng.choice(hap))
    return out


# ---------- table ----------

def build(lens, us, e, m, order, heads):
    """lens: word -> length; us: words by frequency; heads[l-1] head signs for length l."""
    H, pos = [], 0
    for h in heads:
        H.append(ALPH[pos:pos + h])
        pos += h
    assert pos + m + e <= UB.K
    MID, END = ALPH[UB.K - e - m:UB.K - e], ALPH[UB.K - e:]
    codes = {}
    for l in range(1, LMAX + 1):
        ws = [u for u in us if lens[u] == l]
        if not ws:
            continue
        places = [H[0]] if l == 1 else [H[l - 1]] + [MID] * (l - 2) + [END]
        if order == UB.ORDERS[0]:
            gen = (''.join(t) for t in itertools.product(*places))
        else:
            gen = (''.join(reversed(t)) for t in itertools.product(*reversed(places)))
        got = list(itertools.islice(gen, len(ws)))
        if len(got) < len(ws):
            return None
        codes.update(zip(ws, got))
    return {u: codes[u] for u in us}


def need_heads(lens, e, m):
    n = Counter(lens.values())
    out = []
    for l in range(1, LMAX + 1):
        cap = 1 if l == 1 else m ** (l - 2) * e
        out.append(math.ceil(n.get(l, 0) / cap))
    return out, n


def settings(lens):
    for e in ENDS:
        for m in MIDS:
            need, n = need_heads(lens, e, m)
            spare = UB.K - e - m - sum(need)
            if spare < 0:
                continue
            big = max(range(LMAX), key=lambda i: (n.get(i + 1, 0), -i))
            for order in UB.ORDERS:
                yield dict(e=e, m=m, order=order, spare='не заняты', heads=list(need))
                if spare:
                    heads = list(need)
                    heads[big] += spare
                    yield dict(e=e, m=m, order=order, spare='к самой большой длине', heads=heads)


def best_table(lens, us, dws, target=2.11):
    best = None
    for s in settings(lens):
        codes = build(lens, us, s['e'], s['m'], s['order'], s['heads'])
        if codes is None:
            continue
        h = voy.h2([codes[w] for w in dws])
        key = (round(abs(h - target), 9), s['e'], s['m'], s['order'], s['spare'])
        if best is None or key < best[0]:
            best = (key, s, codes)
    return None if best is None else (best[1], best[2])


# ---------- gates ----------

def g1(dws, us, ref):
    base = W.freq_code(dws)
    lens = {u: len(c) for u, c in base.items()}
    t = W.TABLE
    heads = t['heads'] + [0] * (LMAX - len(t['heads']))
    codes = build(lens, us, t['e'], t['m'], t['order'], heads)
    same = codes == base
    s = NS.shape([codes[w] for w in dws], ref)
    got = f'{s["sd"]:.2f} {s["tv"]:.3f} {s["h2"]:.2f}'
    ok = same and got == '0.98 0.528 2.11'
    print(f'G1 построитель с длинами и начальными знаками раздела 93 даёт freq_code: {"да" if same else "нет"}; '
          f'σ, TV, h2 {got} (0.98 0.528 2.11) {"✓" if ok else "✗"}')
    return ok


def check(codes, lens, tag):
    if len(set(codes.values())) != len(codes) or any(len(codes[u]) != lens[u] for u in codes):
        raise SystemExit(f'G2 FAILED {tag}')


def gates():
    dante = NR.load_dante()
    dws = AV.words(dante)
    us, cnt = UB.unit_counts(dws, 'слова')
    msw = NS.ms_words()
    ref = NS.lendist(msw)
    ok = g1(dws, us, ref)
    L = {'Д1 квоты по частоте': lengths_quota(us, cnt, ref), 'Д2 длина по рангу рукописи': lengths_rank(us, msw)}
    ok4, tau = NS.g3()
    tables = {}
    for name, lens in L.items():
        d = NS.tv(NS.lendist([lens[w] * 'x' for w in dws]), ref)
        bt = best_table(lens, us, dws)
        if bt is not None:
            check(bt[1], lens, name)
        tables[name] = bt
        n = Counter(lens.values())
        print(f'G3 {name}: TV назначенных длин {d:.4f} (TAU {tau:.4f}); разных слов по длинам '
              + ' '.join(f'{l}:{n.get(l, 0)}' for l in range(1, LMAX + 1))
              + ('' if bt else '; ни одна таблица сетки не вмещает'))
        if name.startswith('Д1'):
            ok &= d <= tau
    print('G2 все построения обратимы, длина кода = назначенной ✓')
    ok &= ok4
    ms = AR.measure(sd.manuscript())
    ok5, picked, cand = W.g1(dante, ms)
    ok &= ok5 and cand is not None
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, dante, dws, us, msw, ref, tau, L, tables, picked, cand, ms


# ---------- main ----------

def real():
    ok, dante, dws, us, msw, ref, tau, L, tables, picked, cand, ms = gates()
    if not ok:
        sys.exit(1)
    m = NS.shape(msw, ref)
    print(f'\n== Плечо 1. Форма слова (правило раздела 135); TAU = {tau:.4f}')
    print(f'  {"построение":<30} {"таблица":<44} {"h2":>5} {"длина":>6} {"σ":>5} {"TV":>7} {"знаков":>6}  вне допуска')
    print(f'  {"рукопись":<30} {"":<44} {m["h2"]:5.3f} {m["mlen"]:6.3f} {m["sd"]:5.2f} {0:7.4f} {m["signs"]:6d}')
    shape_of = {}
    for name in L:
        bt = tables[name]
        if bt is None:
            print(f'  {name:<30} ни одна таблица сетки не вмещает слова')
            shape_of[name] = None
            continue
        s, codes = bt
        sh = NS.shape([codes[w] for w in dws], ref)
        miss = NS.shape_ok(sh, m, tau)
        shape_of[name] = miss
        tag = f'e {s["e"]}, m {s["m"]}, {s["order"]}, лишние: {s["spare"]}'
        print(f'  {name:<30} {tag:<44} {sh["h2"]:5.3f} {sh["mlen"]:6.3f} {sh["sd"]:5.2f} {sh["tv"]:7.4f} '
              f'{sh["signs"]:6d}  {", ".join(miss) or "форма слова как у рукописи"}')
        print(f'  {"":<30} начальные знаки по длинам {s["heads"]}; длины, %: '
              + ' '.join(f'{100 * NS.lendist([codes[w] for w in dws]).get(k, 0):.1f}' for k in range(1, 11)))
    print('  рукопись, длины, %: ' + ' '.join(f'{100 * ref.get(k, 0):.1f}' for k in range(1, 11)))

    print('\n== Плечо 2. 16 вариантов правила раздела 85 поверх лучшей таблицы')
    print(AR.HEAD)
    print(AR.row('рукопись ZL3b, EVA', ms))
    cands = {}
    for name in L:
        if tables[name] is None:
            continue
        enc = W.encode(dante, tables[name][1])
        good = []
        for v in picked:
            out = NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]
            mc = AR.measure(out)
            tvo = NS.tv(NS.lendist(AV.words(out)), ref)
            hold = W.holds93(mc, ms) and tvo <= tau
            if hold:
                good.append(v)
            if v is cand or hold:
                print(AR.row(f'{name[:3]} {v["kind"]} n={v["n"]} p={v["p"]}'[:30], mc, ms) + f'  TV {tvo:.4f}'
                      + ('  ← ядро 93 и длины' if hold else ''))
        print(f'  {name}: ядро раздела 93 с длинами в TAU у {len(good)} из {len(picked)} вариантов')
        if good and not shape_of[name]:
            cands[name] = good[0] if cand not in good else cand

    if cands:
        print('\n== Плечо 3 (описание). Состав пар раздела 127 у кандидатов')
        mm = NAN.ms_measures()
        ci = NAN.boot(mm['C'])
        print(NAN.HEAD)
        print(NAN.fmt('рукопись', mm, ci))
        pos = NO.first_pos(dante)
        for name, v in cands.items():
            codes = tables[name][1]
            for tag, cd in (('по частоте', codes), ('по появлению, K = 0', NO.order(codes, pos, 0))):
                check(cd, {u: len(c) for u, c in codes.items()}, tag)
                print(NAN.fmt(f'{name[:2]}, {tag}', NAN.code_measures(NAN.code_lines(dante, cd, v))))

    no_h2 = [n for n, x in shape_of.items() if x == ['h2']]
    verdict = ('возможен' if cands else 'длины ценой h2' if no_h2 and not any(x == [] for x in shape_of.values())
               else 'невозможен')
    print(f'\nИТОГ по правилу: форму слова дают {[n for n, x in shape_of.items() if x == []] or "ни одно"}; '
          f'кандидаты {list(cands) or "нет"} → код целых слов с длинами рукописи {verdict}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
