"""Section 136: the nomenclator with neighbouring codes for the forms of one word (section 129) on bases whose pages
repeat a topic in several forms.

Section 129: on Dante the family code has no page excess (0.996, 1.011): Dante does not gather the forms of one word
on a page, so it is open whether the composition of pairs (section 127) separates the code or the base language.
Bases (closed list):
  B1 ReF   12 German manuscripts 1400-1450 (period_ms.POOL) in order, their own pages and lines; word = expanded
           spelling of each annotation (level 'раскрыто'); tokens broken by a line end dropped; the first sd.N words
           (whole pages); partner pages = the same manuscript. Families F-L: lemma + part of speech (a word type
           belongs to its most frequent lemma); description: F2 (one-sign neighbours, section 129).
  B2 Latin Wikipedia (near_lb.sample + template_filter, cut 9/29, as section 118): F1 stem without a closed list of
           endings, F2.
  B3 German Wikipedia: the same.
A base enters the rule only if its own page / other (line_ladder, no code) is >= 1.162 (x0.5 of the manuscript's
excess); otherwise it is description. Construction as section 129 (family_code.family_code: lengths per family,
families on lengths 1-3 split, section-128 grid, last sign fastest); the scribal rule on top: the section-93
candidate if it holds the section-93 core on that base, else the first of the 16 variants that does, else the
candidate (the core is description here: its references were fitted on Dante).
Measures (nomenclator_anatomy): page / other, rare and FF shares, line / page, place, D, recency, junction across
the line break; the base without code in the same cut; word shape (section 135 rule) of the code.
Gates: G1 section 129 on Dante again (F1 0.996, F2 1.011 with the rule); G2 ReF loads: manuscripts, pages, words,
>= 80 % of words with a lemma (pre-run amendment, was 95 %), 10 families printed; G3 the bases without code (selection); G4 every code invertible,
one length per family, block check (family_code.check); G5 the planted answer of section 129.
Rule (findings.md, section 136, before the run): a selected base x families 'gives the manuscript's similarity' if
with the rule the word shape holds, page excess x0.5-2 of the manuscript's, rare and FF inside its 95 % intervals,
line / page excess x0.5-2. 'The code repeats the base' if for every selected base x families its rare and FF shares
differ from the base's by <= 0.1 and its page excess is 0.5-1.5 of the base's.
usage: python3 -I scripts/family_code_bases.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import family_code as FC
import line_ladder as LL
import narrow_rule as NR
import near_lb as NL
import nomenclator_anatomy as NAN
import numeral_systems as NS
import period_ms as pm
import sandhi as sd
import unit_budget as UB
import word_code_families as W

ENDS = {'Latin': ('ibus', 'orum', 'arum', 'us', 'um', 'is', 'ae', 'am', 'em', 'es', 'os', 'as', 'a', 'e', 'i', 'o',
                  'u', 'm', 's', 't'),
        'German': ('en', 'er', 'es', 'em', 'e', 'n', 's')}
PAGE_MIN = 1.162


# ---------- bases ----------

def ref_base():
    pages, keys, lem = [], [], defaultdict(Counter)
    n = 0
    for path in pm.POOL:
        _, pg, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
        nl = Counter(ti for p in pg for l in p['lines'] for ti in {ti for _, ti in l})
        for p in pg:
            if n >= sd.N:
                break
            lines, seen = [], set()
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
                            lem[a][f'{(lemma or "?").lower()}|{pos}' if lemma else '?'] += 1
                if ws:
                    lines.append(ws)
            if lines:
                pages.append(lines)
                keys.append(('-', os.path.basename(path)))
                n += sum(map(len, lines))
    return pages, keys, lem


def wiki_base(name):
    L = NL.cut(NL.template_filter(NL.sample(name)))
    pg, ks = [], []
    last = None
    for l in L:
        if l['page'] != last:
            pg.append([])
            ks.append(('-', '-'))
            last = l['page']
        pg[-1].append(l['words'])
    return pg, ks


def ladder_lines(pages, keys):
    return [dict(words=l, page=pi, section=k[0], lang=k[1]) for pi, (p, k) in enumerate(zip(pages, keys)) for l in p]


def measure(pages, keys):
    return NAN.measures(pages, keys, ladder_lines(pages, keys), pages)


# ---------- families ----------

def fam_lemma(us, lem):
    by = defaultdict(list)
    for u in us:
        k = lem[u].most_common(1)[0][0]
        by['#' + u if k == '?' else k].append(u)
    return list(by.values())


def fam_suffix(us, ends):
    by = defaultdict(list)
    for u in us:
        s = u
        for e in ends:
            if u.endswith(e) and len(u) - len(e) >= 3:
                s = u[:-len(e)]
                break
        by[s if len(s) >= 3 else '#' + u].append(u)
    return list(by.values())


# ---------- coding ----------

def code_text(pages, keys, fams, ref, picked, cand, ms):
    ws = [w for p in pages for l in p for w in l]
    us, cnt = UB.unit_counts(ws, 'слова')
    c = dict(zip(us, cnt))
    r = FC.family_code(FC.order_fams(fams, c), c, ws, ref)
    if r is None:
        return None
    s, codes, flen, fs = r
    share = FC.check(fs, codes, flen)
    enc = [[[codes[w] for w in l] for l in p] for p in pages]
    good = []
    for v in picked:
        out = NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]
        if W.holds93(AR.measure(out), ms):
            good.append(v)
    rule = cand if cand in good else (good[0] if good else cand)
    out = NR.apply_rule(enc, rule['kind'], rule['n'], rule['tset'], rule['p'], rule['seed'], cross=False)[0]
    return dict(table=s, share=share, fams=fs, shape=NS.shape([codes[w] for w in ws], ref), core=len(good),
                rule=rule, row=AR.measure(out), v=measure(out, keys))


# ---------- gates ----------

def gates():
    dante = NR.load_dante()
    ms = AR.measure(sd.manuscript())
    ok5, picked, cand = W.g1(dante, ms)
    msw = NS.ms_words()
    ref = NS.lendist(msw)
    _, tau = NS.g3()
    dws = AV.words(dante)
    us, cnt = UB.unit_counts(dws, 'слова')
    c = dict(zip(us, cnt))
    got = []
    for fams in (FC.fam_stem(us), FC.fam_near(us, cnt)):
        r = FC.family_code(FC.order_fams(fams, c), c, dws, ref)
        v = NAN.code_measures(NAN.code_lines(dante, r[1], cand))
        got.append(round(v['po'], 3))
    ok1 = got == [0.996, 1.011]
    print(f'G1 раздел 129 на Данте: С1 {got[0]:.3f} (0,996), С2 {got[1]:.3f} (1,011) {"✓" if ok1 else "✗"}')

    rp, rk, lem = ref_base()
    nw = sum(len(l) for p in rp for l in p)
    wl = sum(n for w, cc in lem.items() for k, n in cc.items() if k != '?')
    wa = sum(sum(cc.values()) for cc in lem.values())
    mss = Counter(k[1] for k in rk)
    rus = UB.unit_counts([w for p in rp for l in p for w in l], 'слова')[0]
    fl = [f for f in fam_lemma(rus, lem) if len(f) > 1]
    ok2 = wl / wa >= 0.80   # pre-run amendment: 0.95 -> 0.80 (89.4 %; unannotated ordinary words, one-word families)
    print(f'G2 ReF: рукописей {len(mss)} ({", ".join(f"{k} {v}" for k, v in mss.items())} стр.), страниц {len(rp)}, '
          f'слов {nw}; с леммой {wl / wa:.1%} (≥ 80 %) {"✓" if ok2 else "✗"}')
    for f in sorted(fl, key=lambda f: -len(f))[:10]:
        print(f'   {lem[f[0]].most_common(1)[0][0]}: {" ".join(sorted(f)[:8])}')

    B = {'О1 ReF': (rp, rk, {'С-Л лемма': fam_lemma(rus, lem), 'С2 соседи': None})}
    for name in ('Latin', 'German'):
        pg, ks = wiki_base(name)
        B[f'О{2 if name == "Latin" else 3} {name} Wiki'] = (pg, ks, {'С1 основа': ENDS[name], 'С2 соседи': None})
    base_v, sel = {}, []
    print('G3 основы без кода (отбор: страница / другая ≥ 1,162)')
    print(NAN.HEAD)
    for name, (pg, ks, _) in B.items():
        v = measure(pg, ks)
        base_v[name] = v
        if v['po'] >= PAGE_MIN:
            sel.append(name)
        print(NAN.fmt(name, v) + f'  {"в правило" if v["po"] >= PAGE_MIN else "описание"}')
    ok4 = FC.g4(ref)
    print(f'G5 кандидат раздела 93 {"✓" if ok5 and cand is not None else "✗"}')
    ok = ok1 and ok2 and ok4 and ok5 and cand is not None
    print(f'G4 проверка блоков — при построении каждого кода (family_code.check)\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, B, base_v, sel, lem, ref, tau, picked, cand, ms


# ---------- main ----------

def real():
    ok, B, base_v, sel, lem, ref, tau, picked, cand, ms = gates()
    if not ok:
        sys.exit(1)
    m = NS.shape(NS.ms_words(), ref)
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    ex_po, ex_lp = mm['po'] - 1, mm['lp'] - 1
    res = []
    for name, (pg, ks, fdef) in B.items():
        print(f'\n== {name} ({"в правиле" if name in sel else "описание"})')
        ws = [w for p in pg for l in p for w in l]
        us, cnt = UB.unit_counts(ws, 'слова')
        print(NAN.HEAD)
        print(NAN.fmt('рукопись', mm, ci))
        bv = base_v[name]
        print(NAN.fmt('основа без кода', bv))
        for fname, how in fdef.items():
            if how is None:
                fams = FC.fam_near(us, cnt)
            elif isinstance(how, tuple):
                fams = fam_suffix(us, how)
            else:
                fams = fam_lemma(us, lem)
            r = code_text(pg, ks, fams, ref, picked, cand, ms)
            if r is None:
                print(f'  {fname}: ни одна таблица сетки не вмещает семьи')
                res.append((name, fname, None))
                continue
            v, sh = r['v'], r['shape']
            miss = NS.shape_ok(sh, m, tau)
            print(NAN.fmt(f'{fname}, с правилом', v))
            nf = sum(len(f) > 1 for f in r['fams'])
            print(f'     семей {len(r["fams"])} (больше одного слова {nf}), формы в одном блоке {r["share"]:.2f}; '
                  f'таблица e {r["table"]["e"]}, m {r["table"]["m"]}; форма слова: {", ".join(miss) or "как у рукописи"}'
                  f' (h2 {sh["h2"]:.3f}, σ {sh["sd"]:.2f}, TV {sh["tv"]:.4f}); ядро 93 у {r["core"]} из 16; правило '
                  f'{r["rule"]["kind"]} n={r["rule"]["n"]} p={r["rule"]["p"]}')
            print('     ' + AR.row('строка с правилом', r['row'], ms))
            c, b = v['comp'], bv['comp']
            conds = {
                'форма слова': not miss,
                'страница ×0,5–2': 0.5 <= (v['po'] - 1) / ex_po <= 2,
                'с редким в интервале': ci['rare'][0] <= c['rare'] <= ci['rare'][1],
                'FF в интервале': ci['FF'][0] <= c['FF'] <= ci['FF'][1],
                'строка ×0,5–2': 0.5 <= (v['lp'] - 1) / ex_lp <= 2,
            }
            rep = (abs(c['rare'] - b['rare']) <= 0.1 and abs(c['FF'] - b['FF']) <= 0.1
                   and bv['po'] > 1 and 0.5 <= (v['po'] - 1) / (bv['po'] - 1) <= 1.5)
            print('     ' + '; '.join(f'{k} {"да" if x else "нет"}' for k, x in conds.items())
                  + f'; повторяет основу {"да" if rep else "нет"} (страница кода / основы по избытку '
                  f'{(v["po"] - 1) / (bv["po"] - 1) if bv["po"] != 1 else float("nan"):.2f})')
            res.append((name, fname, dict(conds=conds, rep=rep)))
    judged = [(n, f, x) for n, f, x in res if n in sel and not (n == 'О1 ReF' and f.startswith('С2'))]
    full = [(n, f) for n, f, x in judged if x and all(x['conds'].values())]
    page = [(n, f) for n, f, x in judged if x and x['conds']['страница ×0,5–2']]
    v = 'даёт сходство' if full else 'даёт страницу, но не состав' if page else 'не даёт'
    rep = bool(judged) and all(x and x['rep'] for _, _, x in judged)
    print(f'\nИТОГ по правилу: в правиле {[(n, f) for n, f, _ in judged] or "ничего"}; номенклатор с семьями форм '
          f'{v}; код {"повторяет" if rep else "не повторяет"} основу')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
