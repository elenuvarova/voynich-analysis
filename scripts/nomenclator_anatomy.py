"""Section 127: the composition of the page excess under the nomenclator that hands codes out by first appearance.

Section 126: the section-93 whole-word code on Dante, codes handed out in order of first appearance (the K most
frequent words keep their frequency code), gives the page excess (K = 0 1.406, K = 36 1.166; manuscript 1.324).
Section 118: the manuscript's excess is carried by repeated words (pairs with a rare word 0.07-0.12, pairs of two
frequent words 0.60-0.70). Does the code's excess have that composition? Neighbouring tabs: section 135 (the table
gives codes of fixed length, so where a pair differs and substitution / insertion are fixed by the table, not by the
order: description only) and section 133 (the line is the unit; the junction is cut at the line break), so the
texts are judged with the section-93 scribal rule on top (section 126 had no rule).
  texts   manuscript: true pages, languages A and B (near_residual.manuscript); Dante in the section-93 code, order of
          first appearance, K = 0 and 36 (nomenclator_order), 29-line pages, each without and with the candidate rule
          (word_code_families.g1, apply). Description: K = all, and K = 0 on the same table with the first sign
          fastest (unit_budget.ORDERS[1]).
  A rule  shares of the page excess by the frequency of the pair's words (section 118): with a rare word (<= 2) and
          two frequent words (>= 20); manuscript intervals by resampling pages (300, SEED + 12701).
  B desc  place of the difference (first / last / inside) and the share of insertions (one sign added / dropped)
  C rule  line / page (line_ladder, section 95) within x0.5-2 of the manuscript's excess
  D desc  D of section 97 (internal words), recency profile of section 98 (R at Delta = 1 and 21+, half-fade bin),
          the share of the junction that crosses the line break (section 133), h2, length
Gates: G1 the local count equals near_anatomy.count in every cell on the manuscript, page / other 1.311; G2 section
126 again (line_ladder page: K = 0 1.406, K = 36 1.166, +-0.002); G3 section-118 known answers through the local
count: planted edits rare share >= 0.5, planted inflection < 0.5; G4 planted families of substitutions only give an
insertion share <= 0.1, of insertions only >= 0.9; G5 the candidate rule on the frequency code repeats section 93
(inside word_code_families.g1).
Rule (findings.md, section 127, before the run): with the rule on top, an order K 'has the manuscript's composition'
if its page excess is still x0.5-2 of the manuscript's, its rare and FF shares are inside the manuscript's 95 %
intervals, and its line / page excess is x0.5-2 of the manuscript's. The nomenclator 'matches in composition' if
some K does; otherwise 'does not match', with the failed conditions for each K.
usage: python3 -I scripts/nomenclator_anatomy.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import line_edges_world as LEW
import line_ladder as LL
import line_or_distance as LOD
import narrow_rule as NR
import near_anatomy as NA
import near_residual as RD
import nomenclator_order as NO
import recency_scale as RS
import sandhi as sd
import unit_budget as UB
import voy
import word_code_families as W

SEED_BOOT = NR.SEED + 12701
SEED_PLANT = NR.SEED + 12702
N_BOOT = 300
KS = (0, 36)


# ---------- count with the substitution / insertion cell ----------

def kind(a, b):
    return 'замена' if len(a) == len(b) else 'вставка'


def count(pages, langs):
    """near_anatomy.count with one more cell ('k', substitution / insertion)."""
    ws = [w for p in pages for w in p]
    freq = Counter(ws)
    nb = NA.neighbours(freq)
    cnt = [Counter(p) for p in pages]
    rng = random.Random(NA.SEED_OTHER)
    by = defaultdict(list)
    for i, g in enumerate(langs):
        by[g].append(i)
    fc = lambda a, b: ''.join(sorted(NA.fclass(freq[a]) + NA.fclass(freq[b]), key='RMF'.index))  # noqa: E731
    out = []
    for pi, c in enumerate(cnt):
        acc = defaultdict(lambda: [0, 0])
        n = len(pages[pi])
        tot_s = n * (n - 1) / 2
        for a, ca in c.items():
            for b, pl in nb.get(a, ()):
                if a < b and b in c:
                    k = ca * c[b]
                    acc[('p', pl)][0] += k
                    acc[('f', fc(a, b))][0] += k
                    acc[('k', kind(a, b))][0] += k
        cand = [q for q in by[langs[pi]] if q != pi]
        tot_o = 0
        for _ in range(NA.PARTNERS):
            q = cand[rng.randrange(len(cand))]
            cq = cnt[q]
            tot_o += n * len(pages[q])
            for a, ca in c.items():
                for b, pl in nb.get(a, ()):
                    if b in cq:
                        k = ca * cq[b]
                        acc[('p', pl)][1] += k
                        acc[('f', fc(a, b))][1] += k
                        acc[('k', kind(a, b))][1] += k
        out.append((dict(acc), tot_s, tot_o))
    return out


def shares(C, idx=None):
    s = NA.shares(C, idx)
    idx = range(len(C)) if idx is None else idx
    S = sum(C[i][1] for i in idx)
    O = sum(C[i][2] for i in idx)
    ex = {}
    for k in ('замена', 'вставка', 'FF'):
        key = ('f', k) if k == 'FF' else ('k', k)
        sm = sum(C[i][0][key][0] for i in idx if key in C[i][0])
        ot = sum(C[i][0][key][1] for i in idx if key in C[i][0])
        ex[k] = sm / S - ot / O
    tot = ex['замена'] + ex['вставка']
    s['ins'] = ex['вставка'] / tot if tot > 0 else float('nan')
    s['FF'] = ex['FF'] / tot if tot > 0 else float('nan')
    return s


def boot(C):
    rng = random.Random(SEED_BOOT)
    n = len(C)
    ds = [shares(C, [rng.randrange(n) for _ in range(n)]) for _ in range(N_BOOT)]
    ci = {}
    for k in ('rare', 'FF', 'edge', 'ins', 'ratio'):
        xs = sorted(d[k] for d in ds)
        ci[k] = (xs[int(.025 * N_BOOT)], xs[int(.975 * N_BOOT) - 1])
    return ci


# ---------- texts ----------

def code_lines(dante, codes, cand=None):
    enc = W.encode(dante, codes)
    if cand is not None:
        enc = W.apply(enc, cand)
    return [l for l in sd.flat(enc) if l]


def pages_of(lines):
    return [lines[i:i + LL.PER_PAGE] for i in range(0, len(lines), LL.PER_PAGE)]


def measures(lines_pages, keys, ladder_lines, junction_pages):
    """lines_pages: pages of lines (words), keys (section, lang) per page."""
    flat = [[w for l in p for w in l] for p in lines_pages]
    C = count(flat, [k[1] for k in keys])
    v = dict(C=C, comp=shares(C))
    s = LL.summary(LL.ladder(ladder_lines))
    v.update(po=s['po'], po_ci=s['po_ci'], lp=s['lp'])
    v['D'], v['D_ci'] = LOD.d_measure(lines_pages, True)
    r = RS.ratios(RS.count(lines_pages, keys))
    v['R1'], v['R21'], v['fade'] = r[('R', 0)], r[('R', len(RS.BINS) - 1)], RS.half_fade(r)
    inl, acr = LEW.score_pairs(junction_pages)
    mi, ma = LEW.join_score(inl, acr)
    v['join'] = ma / mi
    ws = [w for p in flat for w in p]
    v['h2'], v['len'] = voy.h2(ws), sum(map(len, ws)) / len(ws)
    return v


def code_measures(lines):
    P = pages_of(lines)
    return measures(P, [('-', '-')] * len(P), LL.blocks(lines), P)


def ms_measures():
    P, K = RD.manuscript()
    return measures(P, K, LL.manuscript_lines(), sd.manuscript())


# ---------- gates ----------

def plant_families(rng, how):
    letters = 'bcdfghjklmnprst'
    fams = []
    for _ in range(1500):
        b = ''.join(rng.choice(letters) for _ in range(rng.choice((4, 5, 6))))
        i = rng.randrange(len(b))
        x = rng.choice([c for c in 'aeiou'])
        v = b[:i] + x + b[i + 1:] if how == 'замена' else b[:i] + x + b[i:]
        fams.append((b, v))
    pages = []
    for _ in range(130):
        topic = rng.sample(fams, 15)
        pg = []
        for _ in range(261):
            if rng.random() < .6:
                pg.append(rng.choice(rng.choice(topic)))
            else:
                pg.append(rng.choice(rng.choice(fams)))
        pages.append(pg)
    return pages


def gates():
    P, K = RD.manuscript()
    flat = [[w for l in p for w in l] for p in P]
    langs = [k[1] for k in K]
    C0 = NA.count(flat, langs)
    C1 = count(flat, langs)
    same = all({k: v for k, v in a1.items() if k[0] != 'k'} == {k: v for k, v in a0.items()} and t0 == t1 and o0 == o1
               for (a0, t0, o0), (a1, t1, o1) in zip(C0, C1))
    r = shares(C1)['ratio']
    g1 = same and len(C0) == len(C1) and abs(r - 1.311) <= 0.0005
    print(f'G1 локальный счёт = near_anatomy.count во всех ячейках: {"да" if same else "нет"}; '
          f'рукопись страница / другая {r:.3f} (1,311) {"✓" if g1 else "✗"}')
    dante, base, pos, cs = NO.setup()
    po = {k: LL.summary(LL.ladder(LL.blocks(code_lines(dante, cs[k]))))['po'] for k in KS}
    g2 = abs(po[0] - 1.406) <= 0.002 and abs(po[36] - 1.166) <= 0.002
    print(f'G2 раздел 126 без правила: K = 0 {po[0]:.3f} (1,406), K = 36 {po[36]:.3f} (1,166) {"✓" if g2 else "✗"}')
    rng = random.Random(NA.SEED_PLANT)
    ed = [[w for l in p for w in l] for p in RS.stream_pages(rng, 120)]
    s_ed = shares(count(ed, ['-'] * len(ed)))
    inf = NA.plant_inflection(rng)
    s_in = shares(count(inf, ['-'] * len(inf)))
    g3 = s_ed['rare'] >= 0.5 and s_in['rare'] < 0.5
    print(f'G3 раздел 118 через новый счёт: заложенные правки — с редким {s_ed["rare"]:.2f} (≥ 0,5), '
          f'заложенное словоизменение — {s_in["rare"]:.2f} (< 0,5) {"✓" if g3 else "✗"}')
    rng = random.Random(SEED_PLANT)
    s_sub = shares(count(*(lambda p: (p, ['-'] * len(p)))(plant_families(rng, 'замена'))))
    s_ins = shares(count(*(lambda p: (p, ['-'] * len(p)))(plant_families(rng, 'вставка'))))
    g4 = s_sub['ins'] <= 0.1 and s_ins['ins'] >= 0.9
    print(f'G4 доля вставок: семьи только с заменой {s_sub["ins"]:.2f} (≤ 0,1), только со вставкой '
          f'{s_ins["ins"]:.2f} (≥ 0,9) {"✓" if g4 else "✗"}')
    ms_chs = sd.manuscript()
    ok5, _, cand = W.g1(dante, AR.measure(ms_chs))
    g5 = ok5 and cand is not None
    print(f'G5 правило-кандидат на частотном коде повторяет раздел 93 {"✓" if g5 else "✗"}')
    ok = g1 and g2 and g3 and g4 and g5
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, dante, base, pos, cs, cand


# ---------- main ----------

def fmt(tag, v, ci=None):
    c = v['comp']
    rare = f'{c["rare"]:.2f}' + (f' [{ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}]' if ci else '')
    ff = f'{c["FF"]:.2f}' + (f' [{ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}]' if ci else '')
    return (f'  {tag:<34} {v["po"]:6.3f} [{v["po_ci"][0]:.3f}–{v["po_ci"][1]:.3f}] {c["ratio"]:6.3f}  '
            f'{rare:>17} {ff:>17}  {c[("p", 0)]:5.2f} {c[("p", 1)]:5.2f} {c[("p", 2)]:5.2f} {c["ins"]:6.2f}  '
            f'{v["lp"]:6.3f} {v["D"]:5.2f} [{v["D_ci"][0]:.2f}–{v["D_ci"][1]:.2f}] {v["R1"]:5.2f} {v["R21"]:5.2f} '
            f'{RS.BIN_NAMES[v["fade"]] if v["fade"] is not None and v["fade"] < len(RS.BINS) else "—":>5} '
            f'{v["join"]:5.2f} {v["h2"]:6.3f} {v["len"]:6.3f}')


HEAD = (f'  {"текст":<34} {"стр./другая [95 %]":>21} {"стр.*":>6}  {"с редким":>17} {"FF":>17}  {"перв.":>5} '
        f'{"посл.":>5} {"внутр":>5} {"вставк":>6}  {"стр./с.":>6} {"D внутр. [95 %]":>16} {"R(1)":>5} {"R21+":>5} '
        f'{"½":>5} {"стык":>5} {"h2":>6} {"длина":>6}')


def real():
    ok, dante, base, pos, cs, cand = gates()
    if not ok:
        sys.exit(1)
    m = ms_measures()
    ci = boot(m['C'])
    print('\n(стр./другая — line_ladder, как раздел 126; стр.* — та же мера по счёту раздела 118; доли — от избытка '
          'стр.*; R — давность раздела 98, ½ — ступень полуспада; стык — доля стыка через перенос, раздел 133)')
    print(HEAD)
    print(fmt('рукопись', m, ci))
    rows = []
    t = W.TABLE
    us, _ = UB.unit_counts(AV.words(dante), 'слова')
    fast_first = NO.order(UB.build(t['kind'], t['heads'], t['e'], t['m'], UB.ORDERS[1], us), pos, 0)
    W.g5_check(base, NO.order(base, pos, 0), 'K = 0')
    texts = []
    for K in KS:
        texts.append((f'K = {K}, без правила', cs[K], None, K))
        texts.append((f'K = {K}, с правилом писца', cs[K], cand, K))
    texts.append(('K = все, с правилом (описание)', cs[None], cand, None))
    texts.append(('K = 0, начало быстрее, с правилом', fast_first, cand, 'fast'))
    for tag, codes, cd, K in texts:
        v = code_measures(code_lines(dante, codes, cd))
        print(fmt(tag, v))
        rows.append((tag, v, cd, K))
    ex_po = m['po'] - 1
    ex_lp = m['lp'] - 1
    print(f'\nПравило (с правилом писца; рукопись: избыток страницы {ex_po:.3f}, строки {ex_lp:.3f}; '
          f'с редким [{ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}], FF [{ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}])')
    match = False
    for tag, v, cd, K in rows:
        if cd is None or K not in KS:
            continue
        c = v['comp']
        conds = {
            'страница ×0,5–2': 0.5 <= (v['po'] - 1) / ex_po <= 2,
            'с редким в интервале': ci['rare'][0] <= c['rare'] <= ci['rare'][1],
            'FF в интервале': ci['FF'][0] <= c['FF'] <= ci['FF'][1],
            'строка ×0,5–2': 0.5 <= (v['lp'] - 1) / ex_lp <= 2,
        }
        good = all(conds.values())
        match |= good
        print(f'  K = {K}: ' + '; '.join(f'{k} {"да" if x else "нет"}' for k, x in conds.items())
              + f' → {"состав рукописи" if good else "не тот состав"}')
    print(f'\nИТОГ по правилу: номенклатор по появлению {"совпадает" if match else "не совпадает"} по составу')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
