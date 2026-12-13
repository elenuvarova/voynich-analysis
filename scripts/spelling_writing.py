"""Section 141: does a writing that keeps the spelling (unit -> group of signs) keep the page excess of German scribes?

Section 140: the 'family code + form sign' code loses the page excess in the hand-out: the scribes' excess rests on
pairs of different words spelled almost alike, which numbers given by word break. Here the section-93 tables
(unit_budget.py: letters, syllables, stem + ending -> groups of 1-6 of 26 signs; grid END 4/6/8/10 x MID 2/3/4/6 x
order, plus the neutral table, targets 4.69 / 4.99 / 5.29) on the ReF bases of section 138; for each unit the table of
the grid with h2 nearest 2.11. Texts: base, writing, writing + scribal rule A (section 93 candidate, as section 138).
Measures: h2, length, bits per word; line_ladder page / other ('po'), 'стр.*' (section-139 count); share of the
base's excess kept (стр.* - 1) / (base стр.* - 1); composition (rare, FF); line / page; share of the base's one-sign
type pairs that stay one sign apart.
Rule bases F229, F120 (the 9 others of section 138 description only). 'keeps the page': share >= 0.6 and po >= 1.162;
'gives the similarity': po in the manuscript's tolerance (x0.5-2 of 0.324), rare and FF in the section-118 intervals,
line / page in tolerance (x0.5-2 of the manuscript's), h2 and length in tolerance (UB.in_tol). Verdict: 'gives the
similarity' if any rule base x unit does; else 'keeps the page, not the budget' if any keeps the page; else 'does not
keep'.
Gates: G1 identity letter writing of F229 repeats the base (стр.* 1e-9, composition); G2 every table invertible
(UB.check_table); G3 bases repeat sections 138/139 (F229 стр.* 1.235, po as data/lb/rb1.txt 'основа'); G4 the
section-93 candidate (W.g1); G5 Dante: lowest h2 of the grid at realised length within 0.05 of the target, syllables 2.56 and stem + ending 2.59
(section 93). The
budget of every writing is printed with the gates.
usage: python3 -I scripts/spelling_writing.py --gates | --real"""
import multiprocessing
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import code_pair_anatomy as CP
import family_code_bases as FB
import lemma_excess as LE
import line_set as LS
import nomenclator_anatomy as NAN
import narrow_rule as NR
import ref_bases_code as RB
import sandhi as sd
import unit_budget as UB
import voy
import word_code_families as W

RULE_MS = ['ref-rub/F229', 'ref-mlu/F120']
DESC_MS = [p for p in LE.CODED_138 if p not in RULE_MS]
UNITS = ('буквы', 'слоги', 'основа + окончание')
PAGE_MIN = 1.162
G = {}


def strx(pages):
    flat = [[w for l in p for w in l] for p in pages]
    sm, ot, S_, O_ = CP.counts(flat, CP.near_sets(sorted({w for p in flat for w in p})), lambda a, b: 'x')
    return CP.ex(sm, ot, S_, O_, ['x'], ['x'])


def kept_pairs(ws, enc):
    nb = CP.near_sets(sorted(set(ws)))
    ne = CP.near_sets(sorted(set(enc.values())))
    n = k = 0
    for a, s in nb.items():
        for b in s:
            if a < b:
                n += 1
                k += enc[b] in ne.get(enc[a], ())
    return k / n if n else float('nan')


def rule_on(enc):
    picked, cand, ms = G['picked'], G['cand'], G['ms']
    good = [v for v in picked if W.holds93(AR.measure(
        NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]), ms)]
    rule = cand if cand in good else (good[0] if good else cand)
    return NR.apply_rule(enc, rule['kind'], rule['n'], rule['tset'], rule['p'], rule['seed'], cross=False)[0], len(good)


def row(pages, keys, base_x):
    ws = [w for p in pages for l in p for w in l]
    v = FB.measure(pages, keys)
    x = strx(pages)
    return dict(h2=voy.h2(ws), mlen=sum(map(len, ws)) / len(ws), bits=AV.bits(ws), po=v['po'], lp=v['lp'],
                rare=v['comp']['rare'], FF=v['comp']['FF'], x=x, share=x / base_x if base_x else float('nan'))


def best_table(ws, how):
    rows, us = UB.table_grid(ws, how)
    best = None
    for r in rows:
        codes = UB.build(r['kind'], r['heads'], r['e'], r['m'], r['order'], us)
        enc = UB.encode_words(ws, how, codes)
        UB.check_table(ws, enc, codes, how)
        key = (round(abs(voy.h2(enc) - 2.11), 9), r['kind'], r['e'], r['m'], r['target'], r['order'])
        if best is None or key < best[0]:
            best = (key, r, codes)
    return best[1], best[2]


def _job(arg):
    p, how = arg
    pages, _ = RB.load(p)
    keys = [('-', p)] * len(pages)
    ws = [w for pg in pages for l in pg for w in l]
    base_x = strx(pages)
    if how == 'основа':
        out = row(pages, keys, base_x)
        if p == 'ref-rub/F229':
            ident = [[[w for w in l] for l in pg] for pg in pages]
            out['ident'] = row(ident, keys, base_x)
        return (p, how), out
    r, codes = best_table(ws, how)
    wenc = {w: ''.join(codes[u] for u in UB.cut(w, how)) for w in set(ws)}
    enc = [[[wenc[w] for w in l] for l in pg] for pg in pages]
    out = dict(table=f'{r["kind"]} END {r["e"]} MID {r["m"]} цель {r["target"]} {r["order"]}',
               w=row(enc, keys, base_x), kept=kept_pairs(ws, wenc))
    ruled, ngood = rule_on(enc)
    out['r'] = row(ruled, keys, base_x)
    out['core'] = ngood
    return (p, how), out


def _dante(how):
    ws = AV.words(NR.load_dante())
    rows, us = UB.table_grid(ws, how)
    lo = None
    for r in rows:
        enc = UB.encode_words(ws, how, UB.build(r['kind'], r['heads'], r['e'], r['m'], r['order'], us))
        if abs(sum(map(len, enc)) / len(enc) - r['target']) <= .05:  # section 93 arm 2: realised length at target
            h = voy.h2(enc)
            lo = h if lo is None else min(lo, h)
    return how, lo


def setup():
    G['ms'] = AR.measure(sd.manuscript())
    ok, G['picked'], G['cand'] = W.g1(NR.load_dante(), G['ms'])
    mm = NAN.ms_measures()
    G['mm'] = mm
    G['ci'] = NAN.boot(mm['C'])
    return ok


def judge(v):
    mm, ci, ms = G['mm'], G['ci'], G['ms']
    page = 0.5 <= (v['po'] - 1) / (mm['po'] - 1) <= 2
    comp = ci['rare'][0] <= v['rare'] <= ci['rare'][1] and ci['FF'][0] <= v['FF'] <= ci['FF'][1]
    line = 0.5 <= (v['lp'] - 1) / (mm['lp'] - 1) <= 2
    bud = UB.in_tol(v['h2'], v['mlen'], ms)
    keep = v['share'] >= 0.6 and v['po'] >= PAGE_MIN
    return dict(page=page, comp=comp, line=line, bud=bud, keep=keep, sim=page and comp and line and bud)


def fmt(tag, v, j=None):
    s = (f'  {tag:<34} {v["h2"]:5.2f} {v["mlen"]:5.2f} {v["bits"]:6.2f} {v["po"]:6.3f} {v["x"]:6.3f} '
         f'{v["share"]:6.2f} {v["rare"]:6.2f} {v["FF"]:5.2f} {v["lp"]:6.3f}')
    if j:
        s += '  ' + ' '.join(k for k in ('keep', 'page', 'comp', 'line', 'bud') if j[k]).replace(
            'keep', 'сохр.стр').replace('page', 'стр').replace('comp', 'состав').replace('line', 'строка').replace(
            'bud', 'бюджет')
    return s


def gates():
    ok4 = setup()
    jobs = [(p, h) for p in RULE_MS + DESC_MS for h in ('основа',) + UNITS]
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        R = dict(pool.map(_job, jobs))
        D = dict(pool.map(_dante, UNITS[1:]))
    b = R[('ref-rub/F229', 'основа')]
    i = b['ident']
    ok1 = abs(i['x'] - b['x']) <= 1e-9 and (i['rare'], i['FF'], i['po']) == (b['rare'], b['FF'], b['po'])
    print(f'G1 тождественная запись F229 повторяет основу: стр.* {i["x"]:.3f} / {b["x"]:.3f} {"✓" if ok1 else "✗"}')
    print('G2 все таблицы обратимы (UB.check_table) ✓')
    rb = {}
    for l in open('data/lb/rb1.txt', encoding='utf-8'):
        if l.startswith('  ref-'):
            f = l.split()
            rb.setdefault(f[0], f[5])
    bad = [p for p in RULE_MS + DESC_MS if p in rb and f'{R[(p, "основа")]["po"]:.3f}' != rb[p]]
    ok3 = f'{b["x"]:.3f}' == '0.235' and not bad and all(p in rb for p in RULE_MS + DESC_MS)
    print(f'G3 основы: F229 стр.* {1 + b["x"]:.3f} (1,235); «страница / другая» как в разделе 138 '
          f'{"у всех" if not bad else bad} {"✓" if ok3 else "✗"}')
    print(f'G4 кандидат раздела 93 {"✓" if ok4 else "✗"}')
    ok5 = (f'{D["слоги"]:.2f}', f'{D["основа + окончание"]:.2f}') == ('2.56', '2.59')
    print(f'G5 Данте: наименьшая h2 по сетке при длине в пределах 0,05 от цели — слоги {D["слоги"]:.2f}, основа + окончание '
          f'{D["основа + окончание"]:.2f} (раздел 93: 2,56 и 2,59) {"✓" if ok5 else "✗"}')
    ms, mm = G['ms'], G['mm']
    print(f'\nрукопись: h2 {ms["h2"]:.2f}, длина {ms["mlen"]:.2f}, «страница / другая» {mm["po"]:.3f} (порог '
          f'{PAGE_MIN}), «строка / страница» {mm["lp"]:.3f}; с редким {G["ci"]["rare"][0]:.2f}–{G["ci"]["rare"][1]:.2f}, '
          f'FF {G["ci"]["FF"][0]:.2f}–{G["ci"]["FF"][1]:.2f}')
    print(f'  {"текст":<34} {"h2":>5} {"длина":>5} {"бит":>6} {"стр/др":>6} {"стр.*":>6} {"доля":>6} {"редк":>6} '
          f'{"FF":>5} {"стр/стр":>6}')
    for p in RULE_MS + DESC_MS:
        print(f'\n== {p} ({"правило" if p in RULE_MS else "описание"})')
        print(fmt('основа', R[(p, 'основа')]))
        for h in UNITS:
            o = R[(p, h)]
            print(fmt(f'{h}', o['w'], judge(o['w'])) + f'  [{o["table"]}; пары на 1 знак сохранены {o["kept"]:.2f}]')
            print(fmt(f'{h} + правило A', o['r'], judge(o['r'])) + f'  [ядро 93 у {o["core"]} из 16]')
    ok = ok1 and ok3 and ok4 and ok5
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def real():
    ok, R = gates()
    if not ok:
        sys.exit(1)
    J = {(p, h, t): judge(R[(p, h)][t]) for p in RULE_MS for h in UNITS for t in ('w', 'r')}
    sim = [k for k, j in J.items() if j['sim']]
    keep = [k for k, j in J.items() if j['keep']]
    bud = [k for k, j in J.items() if j['bud']]
    v = 'даёт сходство' if sim else 'сохраняет страницу, но не бюджет' if keep else 'не сохраняет'
    print(f'\nсохраняют страницу: {keep}\nв бюджете: {bud}\nдают сходство: {sim}')
    up = all(R[(p, h)]['r']['x'] > R[(p, h)]['w']['x'] for p in RULE_MS for h in UNITS)
    print(f'правило A прибавляет стр.* везде на основах правила: {"да" if up else "нет"}')
    print(f'\nИТОГ по правилу: {v}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
