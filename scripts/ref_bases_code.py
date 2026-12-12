"""Section 138: the 'family code + form sign' nomenclator (section 137) on the ReF manuscripts whose pages repeat
frequent forms most.

Section 137: on two ReF manuscripts (F112, F091) with lemma families the code gives the manuscript's composition
(rare 0.08, FF 0.78) but a small page excess (1.097 < 1.162). Here every ReF file is a candidate base.
  base     one manuscript: pages with >= 50 words (period_ms.load), word = expanded spelling of each annotation,
           tokens broken by a line end dropped, up to sd.N words in whole pages from its first page; families =
           lemma + part of speech (words without lemma: one-word families); partner pages = the same manuscript.
  select   (fixed in the gates, before any code number) >= 8000 words, >= 80 % with a lemma, page / other without
           code >= 1.162 and <= 9000 distinct words; the 6 with the highest page excess go into the rule; the next 6
           candidates by page excess that are not selected are the description set (guard against selection).
  code     stem_form_code (section 137 grid: f 4/6/8/10 x m 2/3/4/6) and grid W (f 2/3/4/6/8/10 x m 2..8), each its
           own row and verdict; scribal rule on top and measures as section 136.
Gates: G1 section 137 on ReF-136 (page 1.097, rare 0.08, FF 0.78); G2 loading: files, with >= 8000 words, lemma
share; G3 bases without code, selection; G4 which selected bases fit each grid; G5 power (frequent forms of one
lemma in one sub-family); G6 the planted answer of section 137.
Rule (findings.md, section 138, before the run): a selected base x grid 'gives the similarity' if with the rule
page excess x0.5-2 of the manuscript's, rare and FF inside its 95 % intervals, line / page excess x0.5-2 (word
shape judged apart). Per grid: 'gives the similarity' / 'page, not composition' / 'composition, not page' / 'does
not give'. Guard: if some base gives the similarity, the composition must hold on at least half of the description
set, otherwise 'rests on the selection'.
usage: python3 -I scripts/ref_bases_code.py --gates | --real"""
import multiprocessing
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import family_code_bases as FB
import line_set as LS
import narrow_rule as NR
import nomenclator_anatomy as NAN
import numeral_systems as NS
import period_ms as pm
import sandhi as sd
import stem_form_code as S
import unit_budget as UB
import word_code_families as W

MIN_WORDS = 8000
MIN_LEMMA = 0.80
PAGE_MIN = 1.162
MAX_TYPES = 9000
N_SEL = 6
GRIDS = {'сетка 137': ((4, 6, 8, 10), (2, 3, 4, 6)), 'сетка Ш': ((2, 3, 4, 6, 8, 10), tuple(range(2, 9)))}


def files():
    out = []
    for d in ('ref-mlu', 'ref-rub', 'ref-up'):
        for f in sorted(os.listdir(os.path.join(pm.REF, d))):
            if f.endswith('.xml'):
                out.append(f'{d}/{f[:-4]}')
    return out


def load(path):
    _, pg, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    nl = Counter(ti for p in pg for l in p['lines'] for ti in {ti for _, ti in l})
    pages, lem, n = [], defaultdict(Counter), 0
    for p in pg:
        if n >= sd.N:
            break
        lines, seen, pl = [], set(), defaultdict(Counter)
        for l in p['lines']:
            ws = []
            for _, ti in l:
                if ti in seen or nl[ti] != 1:
                    continue
                seen.add(ti)
                for asc, lemma, pos, _ in annos[ti]:
                    a = pm.clean(asc)
                    if re.search(r'[^\W\d_]', a):
                        ws.append(a)
                        pl[a][f'{lemma.lower()}|{pos}' if lemma else '?'] += 1
            if ws:
                lines.append(ws)
        if sum(map(len, lines)) >= 50:
            pages.append(lines)
            n += sum(map(len, lines))
            for a, c in pl.items():
                lem[a].update(c)
    return pages, lem


def _base(path):
    try:
        pages, lem = load(path)
    except Exception as e:  # noqa: BLE001  (a file the loader cannot read is reported, not judged)
        return path, None, str(e)[:60]
    nw = sum(len(l) for p in pages for l in p)
    wa = sum(sum(c.values()) for c in lem.values())
    wl = sum(n for c in lem.values() for k, n in c.items() if k != '?')
    types = len({w for p in pages for l in p for w in l})
    info = dict(words=nw, pages=len(pages), lemma=wl / wa if wa else 0, types=types)
    if nw < MIN_WORDS or info['lemma'] < MIN_LEMMA or len(pages) < 10:
        return path, info, None
    keys = [('-', path)] * len(pages)
    info['v'] = FB.measure(pages, keys)
    return path, info, None


def grid_code(fams, c, ws, ref, grid):
    fo, mi = GRIDS[grid]
    old = S.FORMS, S.MIDS
    S.FORMS, S.MIDS = fo, mi
    try:
        return S.stem_form_code(fams, c, ws, ref)
    finally:
        S.FORMS, S.MIDS = old


def code_rows(pages, keys, lem, ref, grid, picked, cand, ms):
    ws = [w for p in pages for l in p for w in l]
    us, cnt = UB.unit_counts(ws, 'слова')
    c = dict(zip(us, cnt))
    fams = FB.fam_lemma(us, lem)
    r = grid_code(fams, c, ws, ref, grid)
    if r is None:
        return None
    s, codes, sub, wl = r
    S.check(sub, codes, wl)
    pw, npairs = S.power(fams, sub, c)
    enc = [[[codes[w] for w in l] for l in p] for p in pages]
    good = [v for v in picked if W.holds93(AR.measure(
        NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]), ms)]
    rule = cand if cand in good else (good[0] if good else cand)
    out = NR.apply_rule(enc, rule['kind'], rule['n'], rule['tset'], rule['p'], rule['seed'], cross=False)[0]
    return dict(table=s, power=pw, npairs=npairs, core=len(good), rule=rule, row=AR.measure(out),
                shape=NS.shape([codes[w] for w in ws], ref), v=FB.measure(out, keys))


def gates():
    ms = AR.measure(sd.manuscript())
    ok5, picked, cand = W.g1(NR.load_dante(), ms)
    ref = NS.lendist(NS.ms_words())
    _, tau = NS.g3()
    rp, rk, lem = FB.ref_base()
    r = code_rows(rp, rk, lem, ref, 'сетка 137', picked, cand, ms)
    got = (f'{r["v"]["po"]:.3f}', f'{r["v"]["comp"]["rare"]:.2f}', f'{r["v"]["comp"]["FF"]:.2f}')
    ok1 = got == ('1.097', '0.08', '0.78')
    print(f'G1 раздел 137 на ReF-136: страница {got[0]} (1,097), с редким {got[1]} (0,08), FF {got[2]} (0,78) '
          f'{"✓" if ok1 else "✗"}')
    fs = files()
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        B = pool.map(_base, fs)
    bad = [(p, e) for p, i, e in B if e]
    big = [(p, i) for p, i, e in B if i and i['words'] >= MIN_WORDS]
    cands = [(p, i) for p, i, _ in B if i and 'v' in i]
    print(f'G2 файлов {len(fs)}, не прочитано {len(bad)}, с ≥ {MIN_WORDS} слов {len(big)}, из них с леммой ≥ 80 % и '
          f'≥ 10 страниц {len(cands)}' + (f'; не прочитаны: {bad[:5]}' if bad else ''))
    cands.sort(key=lambda x: (-x[1]['v']['po'], x[0]))
    print('G3 основы без кода (по убыванию «страница / другая»)')
    print(f'  {"рукопись":<16} {"слов":>6} {"стр.":>5} {"разных":>7} {"лемма":>6} {"стр./другая":>12} {"с редким":>9} '
          f'{"FF":>6} {"стр./с.":>7}')
    sel, desc = [], []
    for p, i in cands:
        v = i['v']
        ok = v['po'] >= PAGE_MIN and i['types'] <= MAX_TYPES
        if ok and len(sel) < N_SEL:
            sel.append(p)
            tag = 'в правило'
        elif len(desc) < N_SEL:
            desc.append(p)
            tag = 'описание'
        else:
            tag = ''
        print(f'  {p:<16} {i["words"]:6d} {i["pages"]:5d} {i["types"]:7d} {i["lemma"]:6.1%} {v["po"]:12.3f} '
              f'{v["comp"]["rare"]:9.2f} {v["comp"]["FF"]:6.2f} {v["lp"]:7.3f}  {tag}')
    print(f'  отобрано в правило {len(sel)}: {sel}; описание (защита от отбора) {len(desc)}: {desc}')
    fit = {}
    for p in sel + desc:
        pages, lem_p = load(p)
        ws = [w for pg in pages for l in pg for w in l]
        us, cnt = UB.unit_counts(ws, 'слова')
        c = dict(zip(us, cnt))
        fams = FB.fam_lemma(us, lem_p)
        for g in GRIDS:
            rr = grid_code(fams, c, ws, ref, g)
            fit[(p, g)] = rr is not None
            if rr is not None:
                pw, npairs = S.power(fams, rr[2], c)
                sh = NS.shape([rr[1][w] for w in ws], ref)
                print(f'G4/G5 {p:<16} {g}: вмещается (f {rr[0]["f"]}, m {rr[0]["m"]}); TV длин {sh["tv"]:.4f}; '
                      f'частые формы одной леммы в одной подсемье {pw:.2f} из {npairs}')
            else:
                print(f'G4    {p:<16} {g}: не вмещается')
    ok6 = S.g1(ref)
    print(f'G6 заложенный ответ раздела 137 {"✓" if ok6 else "✗"}; кандидат раздела 93 {"✓" if ok5 else "✗"}')
    ok = ok1 and ok5 and ok6 and cand is not None
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, {p: i for p, i, _ in B}, sel, desc, fit, ref, tau, picked, cand, ms


def real():
    ok, B, sel, desc, fit, ref, tau, picked, cand, ms = gates()
    if not ok:
        sys.exit(1)
    if not sel:
        print('\nИТОГ по правилу: основы нет (ни одна рукопись ReF не прошла отбор); код не считается')
        return
    m = NS.shape(NS.ms_words(), ref)
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    ex_po, ex_lp = mm['po'] - 1, mm['lp'] - 1
    res = defaultdict(list)
    for p in sel + desc:
        role = 'в правиле' if p in sel else 'описание'
        pages, lem = load(p)
        keys = [('-', p)] * len(pages)
        bv = B[p]['v']
        print(f'\n== {p} ({role})')
        print(NAN.HEAD)
        print(NAN.fmt('рукопись', mm, ci))
        print(NAN.fmt('основа без кода', bv))
        for g in GRIDS:
            r = code_rows(pages, keys, lem, ref, g, picked, cand, ms) if fit[(p, g)] else None
            if r is None:
                print(f'  {g}: не вмещается')
                res[g].append((p, role, None))
                continue
            v = r['v']
            cc, bb = v['comp'], bv['comp']
            miss = NS.shape_ok(r['shape'], m, tau)
            print(NAN.fmt(f'{g}, с правилом', v))
            print(f'     f {r["table"]["f"]}, m {r["table"]["m"]}; форма слова: {", ".join(miss) or "как у рукописи"} '
                  f'(h2 {r["shape"]["h2"]:.3f}, TV {r["shape"]["tv"]:.4f}); ядро 93 у {r["core"]} из 16; '
                  f'мощность {r["power"]:.2f}')
            print('     ' + AR.row('строка с правилом', r['row'], ms))
            page = 0.5 <= (v['po'] - 1) / ex_po <= 2
            comp = ci['rare'][0] <= cc['rare'] <= ci['rare'][1] and ci['FF'][0] <= cc['FF'] <= ci['FF'][1]
            line = 0.5 <= (v['lp'] - 1) / ex_lp <= 2
            q = (v['po'] - 1) / (bv['po'] - 1) if bv['po'] != 1 else float('nan')
            rep = abs(cc['rare'] - bb['rare']) <= 0.1 and abs(cc['FF'] - bb['FF']) <= 0.1 and 0.5 <= q <= 1.5
            print(f'     страница ×0,5–2 {"да" if page else "нет"}; состав в интервалах {"да" if comp else "нет"}; '
                  f'строка ×0,5–2 {"да" if line else "нет"}; повторяет основу {"да" if rep else "нет"} '
                  f'(избыток кода / основы {q:.2f})')
            res[g].append((p, role, dict(page=page, comp=comp, line=line, rep=rep)))
    print()
    for g in GRIDS:
        J = [x for p, role, x in res[g] if role == 'в правиле' and x]
        D = [x for p, role, x in res[g] if role == 'описание' and x]
        full = any(x['page'] and x['comp'] and x['line'] for x in J)
        pg = any(x['page'] for x in J)
        cp = any(x['comp'] for x in J)
        v = ('даёт сходство' if full else 'даёт страницу, но не состав' if pg and not cp
             else 'даёт состав, но не страницу' if cp and not pg else 'даёт страницу и состав порознь' if pg and cp
             else 'не даёт')
        guard = ''
        if full:
            guard = ('; защита от отбора: состав держится у ' + f'{sum(x["comp"] for x in D)} из {len(D)} описаний'
                     + (' → держится на отборе' if sum(x['comp'] for x in D) * 2 < len(D) else ''))
        rep = bool(J) and all(x['rep'] for x in J)
        print(f'ИТОГ по правилу, {g}: {v}{guard}; код {"повторяет" if rep else "не повторяет"} основу '
              f'(судимых {len(J)} из {len(sel)})')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
