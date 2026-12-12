"""Section 137: a two-part nomenclator - family code + form sign - where frequent families stay together on short
codes.

Section 136: the family code of section 129 gives German Wikipedia a page excess in tolerance (1.45-1.54) but loses
its frequent pairs (FF 0.59 -> 0.18-0.21): frequent short forms land on lengths 1-3, where each family needs its own
head sign, so the families are split; Latin fits no table. Here the form is a sign of its own:
  code     word = family code (k signs) + one form sign; 26 signs = h head signs (per family-code length) + m middle
           signs + f form signs. Family code of length k: head sign of length k, then k - 1 middle signs, last sign
           fastest. Forms of a family by count take the form signs in order; a family larger than f is cut into
           sub-families of f forms, each with its own family code. A one-word family takes the first form sign.
  lengths  word length k + 1 by the manuscript's quotas (section-128 DP over sub-families by total count); length 1
           is impossible, its quota (3.2 %) goes to length 2, so the length distance is known before the run (G3).
  grid     f 4/6/8/10 x m 2/3/4/6 x spare heads (unused / to the most populated length); h2 nearest 2.11.
Bases and families as section 136: in the rule Latin and German Wikipedia (F1 stem, F2 one-sign neighbours);
description: ReF (lemma families, F2) and Dante (F1, F2). Scribal rule on top and measures as section 136.
Gates: G1 the planted answer of section 129 with this code (page > 1.3, FF > rare; random one-word codes at least
0.3 less; shuffled 0.95-1.05); G2 invertible, all forms of a sub-family differ in the last sign only (1.00), word
length = family code + 1; G3 length distance printed for every base x families; G4 bases without code repeat
section 136 (4.262, 2.289, 1.054); G5 the section-93 candidate repeats; power: share of same-family pairs of
frequent words (both >= 20) that sit in one sub-family.
Rule (findings.md, section 137, before the run): as section 136.
usage: python3 -I scripts/stem_form_code.py --gates | --real"""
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
import family_code as FC
import family_code_bases as FB
import length_code as LC
import narrow_rule as NR
import nomenclator_anatomy as NAN
import numeral_systems as NS
import sandhi as sd
import unit_budget as UB
import voy
import word_code_families as W

FORMS = (4, 6, 8, 10)
MIDS = (2, 3, 4, 6)
SEED_PLANT = NR.SEED + 13701


# ---------- code ----------

def subfams(fams, c, f):
    out = []
    for fm in fams:
        fm = sorted(fm, key=lambda u: (-c[u], u))
        out += [fm[i:i + f] for i in range(0, len(fm), f)]
    out.sort(key=lambda g: (-sum(c[u] for u in g), g[0]))
    return out


def ref2(ref):
    r = {k: v for k, v in ref.items() if k != 1}
    r[2] = r.get(2, 0) + ref.get(1, 0)
    return r


def word_lengths(sub, c, ref):
    L = LC.lengths_quota([id(g) for g in sub], [sum(c[u] for u in g) for g in sub], ref2(ref))
    return {id(g): max(2, L[id(g)]) for g in sub}


def build(sub, wl, f, m, heads):
    H, pos = [], 0
    for h in heads:
        H.append(UB.ALPH[pos:pos + h])
        pos += h
    assert pos + m + f <= UB.K
    MID, FRM = UB.ALPH[UB.K - f - m:UB.K - f], UB.ALPH[UB.K - f:]
    codes = {}
    for k in range(1, LC.LMAX):
        gs = [g for g in sub if wl[id(g)] == k + 1]
        if not gs:
            continue
        pre = (''.join(t) for t in itertools.product(H[k - 1], *[MID] * (k - 1)))
        for g in gs:
            p = next(pre, None)
            if p is None:
                return None
            for i, u in enumerate(g):
                codes[u] = p + FRM[i]
    return codes


def settings(sub, wl, f):
    for m in MIDS:
        n = Counter(wl[id(g)] - 1 for g in sub)
        need = [math.ceil(n.get(k, 0) / m ** (k - 1)) for k in range(1, LC.LMAX)]
        spare = UB.K - f - m - sum(need)
        if spare < 0:
            continue
        big = max(range(len(need)), key=lambda i: (n.get(i + 1, 0), -i))
        yield dict(f=f, m=m, spare='не заняты', heads=list(need))
        if spare:
            h = list(need)
            h[big] += spare
            yield dict(f=f, m=m, spare='к самой большой длине', heads=h)


def stem_form_code(fams, c, ws, ref, target=2.11):
    best = None
    for f in FORMS:
        sub = subfams(fams, c, f)
        wl = word_lengths(sub, c, ref)
        for s in settings(sub, wl, f):
            codes = build(sub, wl, s['f'], s['m'], s['heads'])
            if codes is None:
                continue
            h = voy.h2([codes[w] for w in ws])
            key = (round(abs(h - target), 9), s['f'], s['m'], s['spare'])
            if best is None or key < best[0]:
                best = (key, s, codes, sub, wl)
    return None if best is None else best[1:]


def check(sub, codes, wl):
    if len(set(codes.values())) != len(codes):
        raise SystemExit('G2 FAILED: not invertible')
    for g in sub:
        if len({codes[u][:-1] for u in g}) != 1 or any(len(codes[u]) != wl[id(g)] for u in g):
            raise SystemExit('G2 FAILED: sub-family')
    return 1.0


def power(fams, sub, c):
    where = {u: i for i, g in enumerate(sub) for u in g}
    n = k = 0
    for fm in fams:
        fr = [u for u in fm if c[u] >= 20]
        for a, b in itertools.combinations(fr, 2):
            n += 1
            k += where[a] == where[b]
    return k / n if n else float('nan'), n


# ---------- gates ----------

def g1(ref):
    pages, fams = FC.planted(random.Random(FC.SEED_PLANT))
    ws = [w for p in pages for w in p]
    c = Counter(ws)
    fams = [[u for u in f if u in c] for f in fams]
    fams = [f for f in fams if f]
    out = {}
    for tag, fs in (('семьи', fams), ('по одному слову', [[u] for f in fams for u in f])):
        r = stem_form_code(fs, c, ws, ref)
        if r is None:
            print(f'G1 {tag}: таблица не вмещает')
            return False
        codes = r[1] if tag == 'семьи' else W.reassign(r[1], 'rand', SEED_PLANT)
        cp = [[codes[w] for w in p] for p in pages]
        out[tag] = NAN.shares(NAN.count(cp, ['-'] * len(cp)))
        if tag == 'семьи':
            fl = [w for p in cp for w in p]
            random.Random(SEED_PLANT + 1).shuffle(fl)
            sh = [fl[i:i + 261] for i in range(0, len(fl), 261)]
            out['перемешано'] = NAN.shares(NAN.count(sh, ['-'] * len(sh)))
    a, b, z = out['семьи'], out['по одному слову'], out['перемешано']
    ok = a['ratio'] > 1.3 and a['FF'] > a['rare'] and a['ratio'] - b['ratio'] >= 0.3 and 0.95 <= z['ratio'] <= 1.05
    print(f'G1 заложенные семьи: «семья + форма» {a["ratio"]:.3f} (> 1,3), FF {a["FF"]:.2f} против с редким '
          f'{a["rare"]:.2f}; одиночные случайно {b["ratio"]:.3f} (меньше на 0,3+); перемешано {z["ratio"]:.3f} '
          f'(0,95–1,05) {"✓" if ok else "✗"}')
    return ok


def bases():
    dante = NR.load_dante()
    dl = [l for l in sd.flat(dante) if l]
    dp = NAN.pages_of(dl)
    rp, rk, lem = FB.ref_base()
    B = {}
    for name in ('Latin', 'German'):
        pg, ks = FB.wiki_base(name)
        B[f'О{2 if name == "Latin" else 3} {name} Wiki'] = (pg, ks, {'С1 основа': ('suf', FB.ENDS[name]),
                                                                       'С2 соседи': ('near', None)}, True)
    B['О1 ReF'] = (rp, rk, {'С-Л лемма': ('lem', lem), 'С2 соседи': ('near', None)}, False)
    B['Данте'] = (dp, [('-', '-')] * len(dp), {'С1 основа': ('stem', None), 'С2 соседи': ('near', None)}, False)
    return B


def families(how, us, cnt):
    kind, arg = how
    if kind == 'suf':
        return FB.fam_suffix(us, arg)
    if kind == 'lem':
        return FB.fam_lemma(us, arg)
    if kind == 'stem':
        return FC.fam_stem(us)
    return FC.fam_near(us, cnt)


def gates():
    msw = NS.ms_words()
    ref = NS.lendist(msw)
    _, tau = NS.g3()
    ok1 = g1(ref)
    B = bases()
    want = {'О2 Latin Wiki': 4.262, 'О3 German Wiki': 2.289, 'О1 ReF': 1.054}
    base_v, built = {}, {}
    ok4 = True
    print('G2–G4, мощность: основы, коды «семья + форма» (без правила)')
    print(NAN.HEAD)
    for name, (pg, ks, fdef, _) in B.items():
        v = FB.measure(pg, ks)
        base_v[name] = v
        if name in want:
            ok4 &= f'{v["po"]:.3f}' == f'{want[name]:.3f}'
        print(NAN.fmt(f'{name} без кода', v))
        ws = [w for p in pg for l in p for w in l]
        us, cnt = UB.unit_counts(ws, 'слова')
        c = dict(zip(us, cnt))
        for fname, how in fdef.items():
            fams = families(how, us, cnt)
            r = stem_form_code(fams, c, ws, ref)
            if r is None:
                print(f'     {fname}: ни одна таблица сетки не вмещает')
                built[(name, fname)] = None
                continue
            s, codes, sub, wl = r
            check(sub, codes, wl)
            sh = NS.shape([codes[w] for w in ws], ref)
            pw, npairs = power(fams, sub, c)
            print(f'     {fname}: f {s["f"]}, m {s["m"]}, лишние {s["spare"]}, начальные {s["heads"]}; подсемей '
                  f'{len(sub)}; TV длин {sh["tv"]:.4f} (TAU {tau:.4f}); частые пары одной семьи в одной подсемье '
                  f'{pw:.2f} из {npairs}')
            built[(name, fname)] = (s, codes, sub, wl, fams)
    print(f'G2 обратимость, формы подсемьи отличаются последним знаком, длина = код семьи + 1 ✓')
    print(f'G4 основы без кода как в разделе 136 {"✓" if ok4 else "✗"}')
    ms = AR.measure(sd.manuscript())
    ok5, picked, cand = W.g1(NR.load_dante(), ms)
    print(f'G5 кандидат раздела 93 {"✓" if ok5 and cand is not None else "✗"}')
    ok = ok1 and ok4 and ok5 and cand is not None
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, B, base_v, built, ref, tau, picked, cand, ms


# ---------- main ----------

def real():
    ok, B, base_v, built, ref, tau, picked, cand, ms = gates()
    if not ok:
        sys.exit(1)
    m = NS.shape(NS.ms_words(), ref)
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    ex_po, ex_lp = mm['po'] - 1, mm['lp'] - 1
    res = []
    for name, (pg, ks, fdef, judged) in B.items():
        print(f'\n== {name} ({"в правиле" if judged else "описание"})')
        print(NAN.HEAD)
        print(NAN.fmt('рукопись', mm, ci))
        bv = base_v[name]
        print(NAN.fmt('основа без кода', bv))
        ws = [w for p in pg for l in p for w in l]
        for fname in fdef:
            b = built[(name, fname)]
            if b is None:
                print(f'  {fname}: ни одна таблица сетки не вмещает')
                res.append((name, fname, judged, None))
                continue
            s, codes, sub, wl, fams = b
            enc = [[[codes[w] for w in l] for l in p] for p in pg]
            good = [v for v in picked if W.holds93(AR.measure(
                NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]), ms)]
            rule = cand if cand in good else (good[0] if good else cand)
            out = NR.apply_rule(enc, rule['kind'], rule['n'], rule['tset'], rule['p'], rule['seed'], cross=False)[0]
            v = FB.measure(out, ks)
            sh = NS.shape([codes[w] for w in ws], ref)
            miss = NS.shape_ok(sh, m, tau)
            print(NAN.fmt(f'{fname}, с правилом', v))
            print(f'     форма слова: {", ".join(miss) or "как у рукописи"} (h2 {sh["h2"]:.3f}, длина {sh["mlen"]:.3f}, '
                  f'σ {sh["sd"]:.2f}, TV {sh["tv"]:.4f}); ядро 93 у {len(good)} из 16; правило {rule["kind"]} '
                  f'n={rule["n"]} p={rule["p"]}')
            print('     ' + AR.row('строка с правилом', AR.measure(out), ms))
            cc, bb = v['comp'], bv['comp']
            conds = {
                'форма слова': not miss,
                'страница ×0,5–2': 0.5 <= (v['po'] - 1) / ex_po <= 2,
                'с редким в интервале': ci['rare'][0] <= cc['rare'] <= ci['rare'][1],
                'FF в интервале': ci['FF'][0] <= cc['FF'] <= ci['FF'][1],
                'строка ×0,5–2': 0.5 <= (v['lp'] - 1) / ex_lp <= 2,
            }
            q = (v['po'] - 1) / (bv['po'] - 1) if bv['po'] != 1 else float('nan')
            rep = abs(cc['rare'] - bb['rare']) <= 0.1 and abs(cc['FF'] - bb['FF']) <= 0.1 and 0.5 <= q <= 1.5
            print('     ' + '; '.join(f'{k} {"да" if x else "нет"}' for k, x in conds.items())
                  + f'; повторяет основу {"да" if rep else "нет"} (избыток страницы кода / основы {q:.2f})')
            res.append((name, fname, judged, dict(conds=conds, rep=rep)))
    J = [(n, f, x) for n, f, j, x in res if j]
    full = [(n, f) for n, f, x in J if x and all(x['conds'].values())]
    page = [(n, f) for n, f, x in J if x and x['conds']['страница ×0,5–2']]
    verdict = 'даёт сходство' if full else 'даёт страницу, но не состав' if page else 'не даёт'
    rep = bool(J) and all(x and x['rep'] for _, _, x in J)
    print(f'\nИТОГ по правилу: номенклатор «семья + форма» {verdict}; код {"повторяет" if rep else "не повторяет"} '
          f'основу (в правиле: {[(n, f) for n, f, _ in J]})')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
