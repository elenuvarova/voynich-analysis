"""Section 129: a nomenclator where the forms of one word get neighbouring codes.

Section 128: a whole-word code with lengths set by frequency quotas (L1) gives the word shape and the section-93
core. Section 127: by frequency it has no page excess, by first appearance the excess is carried by rare words.
Not tried: codes handed out so that the forms of one word are consecutive, one sign apart (nomenclators listing a
word's forms in a row). Dante has no lemmas in the repository, so families are made two ways (closed list):
  F1 stem   the word without its final run of vowels (a e i o u); a family = words with one stem of >= 3 signs
  F2 near   words one sign apart (voy.near) joined greedily, edges by descending min count of the pair (then
            alphabetically), a join only if the group stays <= 8 words
Lengths are set per family (families by total count, the section-128 DP cuts), so the forms of a family share a
code length; families that land on lengths 1-3 are split into single words (a block per family would use up the
head signs; pre-run amendment). Table: the section-128 grid (26 signs, positional, lengths 1..10, e x m x spare heads; the last sign
fastest only), the setting with h2 nearest 2.11. Inside a length: families by total count, forms by count; a family's forms take
consecutive codes inside one block of the fastest sign (a family that does not fit the rest of a block starts a new
block; a family larger than a block is cut into chunks). Scribal rule on top as section 128 (16 variants of
section 85; the section-93 candidate if it holds the core, else the first variant that does).
Measures: word shape (section 135 rule) and section-93 core; page / other page, rare and FF shares, line / page,
place, D, recency, junction across the line break (nomenclator_anatomy); Dante uncoded in the same cut.
Gates: G1 one-word families give exactly the L1 code of section 128; G2 invertible, one length per family,
consecutive forms of a family in one block differ in the last sign only (share in one block printed); G3 section 127 again (L1 code, first appearance, rule:
rare share 0.74); G4 planted answer: a synthetic text (130 pages; each page 15 topic families of 4 forms for 60 %
of its words) coded with its families gives page / other > 1.3 and FF > rare, one-word families handed out at random inside each
length (word_code_families.reassign) give at least 0.3 less, and the family-coded text shuffled over the whole text
gives 0.95-1.05 (pre-run amendment: random one-word codes alone give 1.09, short dense codes of frequent topic words);
G5 the section-93 candidate repeats.
Rule (findings.md, section 129, before the run): F1 or F2 'gives the manuscript's similarity' if with the rule the
word shape and core hold, page excess is x0.5-2 of the manuscript's, rare and FF shares are inside its 95 %
intervals, line / page excess x0.5-2. Verdict 'gives the similarity' if some F does; 'gives the page, not the
composition' if some F has the page in tolerance; otherwise 'does not give'.
usage: python3 -I scripts/family_code.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import itertools
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import length_code as LC
import line_ladder as LL
import narrow_rule as NR
import near_anatomy as NA
import nomenclator_anatomy as NAN
import nomenclator_order as NO
import numeral_systems as NS
import sandhi as sd
import unit_budget as UB
import voy
import word_code_families as W

MAXF = 8
SHORT = 3   # families whose length is <= SHORT are split into single words (pre-run amendment)
SEED_PLANT = NR.SEED + 12901


# ---------- families ----------

def fam_stem(us):
    by = defaultdict(list)
    for u in us:
        s = re.sub(r'[aeiou]+$', '', u)
        by[s if len(s) >= 3 else '#' + u].append(u)
    return list(by.values())


def fam_near(us, cnt):
    c = dict(zip(us, cnt))
    nb = NA.neighbours(c)
    edges = sorted({(min(a, b), max(a, b)) for a, l in nb.items() for b, _ in l},
                   key=lambda e: (-min(c[e[0]], c[e[1]]), e))
    par = {u: u for u in us}
    size = {u: 1 for u in us}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb and size[ra] + size[rb] <= MAXF:
            if (size[ra], ra) < (size[rb], rb):
                ra, rb = rb, ra
            par[rb] = ra
            size[ra] += size[rb]
    by = defaultdict(list)
    for u in us:
        by[find(u)].append(u)
    return list(by.values())


def order_fams(fams, c):
    """families sorted by total count, forms inside by count (ties as unit_counts order)."""
    rank = {}
    fs = [sorted(f, key=lambda u: (-c[u], u)) for f in fams]
    fs.sort(key=lambda f: (-sum(c[u] for u in f), f[0]))
    for f in fs:
        for u in f:
            rank[u] = len(rank)
    return fs


# ---------- table ----------

def chunks(f, e):
    return [f[i:i + e] for i in range(0, len(f), e)]


def blocks_needed(fs_l, e, l):
    if l == 1:
        return sum(map(len, fs_l))
    nb, fill = 0, e
    for f in fs_l:
        for ch in chunks(f, e):
            if fill + len(ch) > e:
                nb, fill = nb + 1, 0
            fill += len(ch)
    return nb


def build(fs, flen, e, m, order, heads):
    H, pos = [], 0
    for h in heads:
        H.append(UB.ALPH[pos:pos + h])
        pos += h
    assert pos + m + e <= UB.K
    MID, END = UB.ALPH[UB.K - e - m:UB.K - e], UB.ALPH[UB.K - e:]
    codes = {}
    for l in range(1, LC.LMAX + 1):
        fl = [f for f in fs if flen[id(f)] == l]
        if not fl:
            continue
        if l == 1:
            it = iter(H[0])
            for f in fl:
                for u in f:
                    codes[u] = next(it)
            continue
        places = [H[l - 1]] + [MID] * (l - 2)
        pre = (''.join(t) for t in itertools.product(*places))
        cur, fill = None, e
        for f in fl:
            for ch in chunks(f, e):
                if fill + len(ch) > e:
                    cur, fill = next(pre, None), 0
                    if cur is None:
                        return None
                for u in ch:
                    codes[u] = cur + END[fill]
                    fill += 1
    return codes


def settings(fs, flen):
    for e in LC.ENDS:
        for m in LC.MIDS:
            need, nw = [], []
            for l in range(1, LC.LMAX + 1):
                fl = [f for f in fs if flen[id(f)] == l]
                b = blocks_needed(fl, e, l)
                need.append(b if l == 1 else math.ceil(b / m ** (l - 2)))
                nw.append(sum(map(len, fl)))
            spare = UB.K - e - m - sum(need)
            if spare < 0:
                continue
            big = max(range(LC.LMAX), key=lambda i: (nw[i], -i))
            order = UB.ORDERS[0]   # the last sign fastest: forms of a family differ in the last sign
            yield dict(e=e, m=m, order=order, spare='не заняты', heads=list(need))
            if spare:
                h = list(need)
                h[big] += spare
                yield dict(e=e, m=m, order=order, spare='к самой большой длине', heads=h)


def family_code(fs, c, ws, ref, target=2.11):
    while True:   # split families that land on short lengths, recompute the quotas, until stable
        fs = sorted(fs, key=lambda f: (-sum(c[u] for u in f), f[0]))
        L = LC.lengths_quota([id(f) for f in fs], [sum(c[u] for u in f) for f in fs], ref)
        short = [f for f in fs if L[id(f)] <= SHORT and len(f) > 1]
        if not short:
            break
        sid = {id(f) for f in short}
        fs = [g for f in fs for g in ([[u] for u in f] if id(f) in sid else [f])]
    flen = {id(f): L[id(f)] for f in fs}
    best = None
    for s in settings(fs, flen):
        codes = build(fs, flen, s['e'], s['m'], s['order'], s['heads'])
        if codes is None:
            continue
        h = voy.h2([codes[w] for w in ws])
        key = (round(abs(h - target), 9), s['e'], s['m'], s['order'], s['spare'])
        if best is None or key < best[0]:
            best = (key, s, codes)
    return None if best is None else (best[1], best[2], flen, fs)


def check(fs, codes, flen):
    """-> share of consecutive forms of a family that sit in one block (they then differ in the last sign only)."""
    if len(set(codes.values())) != len(codes):
        raise SystemExit('G2 FAILED: not invertible')
    inb = n = 0
    for f in fs:
        if len({len(codes[u]) for u in f}) != 1 or len(codes[f[0]]) != flen[id(f)]:
            raise SystemExit('G2 FAILED: lengths in a family')
        for a, b in zip(f, f[1:]):
            if len(codes[a]) < 2:
                continue
            n += 1
            if codes[a][:-1] == codes[b][:-1]:
                inb += 1
                if codes[a][-1] == codes[b][-1]:
                    raise SystemExit('G2 FAILED: same code')
    return inb / n if n else 1.0


# ---------- gates ----------

def planted(rng):
    """3000 families of 4 forms, Zipf weights 1 / rank; each page: 15 topic families (drawn by weight) for 60 % of
    its words, the rest by weight from all families."""
    letters = 'bcdfghjklmnprst'
    stems = sorted({''.join(rng.choice(letters) for _ in range(rng.choice((3, 4, 5)))) for _ in range(4000)})
    rng.shuffle(stems)
    fams = [[b + x for x in 'aeio'] for b in stems[:3000]]
    wt = [1 / (r + 1) for r in range(len(fams))]
    pages = []
    for _ in range(130):
        topic = rng.choices(fams, wt, k=15)
        pg = []
        for _ in range(261):
            f = rng.choice(topic) if rng.random() < .6 else rng.choices(fams, wt)[0]
            pg.append(rng.choice(f))
        pages.append(pg)
    return pages, fams


def g4(ref):
    pages, fams = planted(random.Random(SEED_PLANT))
    ws = [w for p in pages for w in p]
    c = Counter(ws)
    fams = [[u for u in f if u in c] for f in fams]
    fams = [f for f in fams if f]
    out = {}
    for tag, fs in (('семьи', fams), ('по одному слову', [[u] for f in fams for u in f])):
        r = family_code(order_fams(fs, c), c, ws, ref)
        if r is None:
            print(f'G4 {tag}: таблица не вмещает')
            return False
        codes = r[1] if tag == 'семьи' else W.reassign(r[1], 'rand', SEED_PLANT + 1)
        cp = [[codes[w] for w in p] for p in pages]
        out[tag] = NAN.shares(NAN.count(cp, ['-'] * len(pages)))
        if tag == 'семьи':
            fl = [w for p in cp for w in p]
            random.Random(SEED_PLANT + 2).shuffle(fl)
            sh = [fl[i:i + len(p)] for i, p in zip(itertools.accumulate([0] + [len(p) for p in cp]), cp)]
            out['перемешано'] = NAN.shares(NAN.count(sh, ['-'] * len(sh)))
    a, b, z = out['семьи'], out['по одному слову'], out['перемешано']
    ok = a['ratio'] > 1.3 and a['FF'] > a['rare'] and a['ratio'] - b['ratio'] >= 0.3 and 0.95 <= z['ratio'] <= 1.05
    print(f'G4 заложенные семьи: с семьями страница / другая {a["ratio"]:.3f} (> 1,3), FF {a["FF"]:.2f} против '
          f'с редким {a["rare"]:.2f}; по одному слову, случайно {b["ratio"]:.3f} (меньше хотя бы на 0,3); '
          f'код с семьями, перемешанный по тексту, {z["ratio"]:.3f} (0,95–1,05) {"✓" if ok else "✗"}')
    return ok


def gates():
    dante = NR.load_dante()
    dws = AV.words(dante)
    us, cnt = UB.unit_counts(dws, 'слова')
    c = dict(zip(us, cnt))
    msw = NS.ms_words()
    ref = NS.lendist(msw)
    _, tau = NS.g3()
    single = order_fams([[u] for u in us], c)
    s1, codes1, fl1, _ = family_code(single, c, dws, ref)
    lens = LC.lengths_quota(us, cnt, ref)
    s0, codes0 = LC.best_table(lens, us, dws)
    ok1 = codes1 == codes0
    print(f'G1 семьи из одного слова дают код Д1 раздела 128: {"да" if ok1 else "нет"} '
          f'(e {s1["e"]}, m {s1["m"]}) {"✓" if ok1 else "✗"}')
    F = {'С1 основа': order_fams(fam_stem(us), c), 'С2 соседи на один знак': order_fams(fam_near(us, cnt), c)}
    T = {}
    ok2 = True
    for name, fs in F.items():
        r = family_code(fs, c, dws, ref)
        if r is None:
            print(f'G2 {name}: ни одна таблица сетки не вмещает семьи')
            T[name] = None
            continue
        share = check(r[3], r[1], r[2])
        F[name] = r[3]
        sizes = Counter(min(len(f), 9) for f in fs)
        print(f'G2 {name}: семей {len(fs)}, по размеру ' + ' '.join(f'{k}:{sizes[k]}' for k in sorted(sizes))
              + f'; соседние формы семьи в одном блоке (на один знак): {share:.2f}')
        T[name] = r
    print(f'G2 обратимость, одна длина на семью, формы в блоке отличаются последним знаком {"✓" if ok2 else "✗"}')
    ms = AR.measure(sd.manuscript())
    ok5, picked, cand = W.g1(dante, ms)
    pos = NO.first_pos(dante)
    v = NAN.code_measures(NAN.code_lines(dante, NO.order(codes0, pos, 0), cand))
    ok3 = f'{v["comp"]["rare"]:.2f}' == '0.74'
    print(f'G3 раздел 128 / 127: Д1 по появлению с правилом — с редким {v["comp"]["rare"]:.2f} (0,74) '
          f'{"✓" if ok3 else "✗"}')
    ok4 = g4(ref)
    print(f'G5 кандидат раздела 93 {"✓" if ok5 and cand is not None else "✗"}')
    ok = ok1 and ok2 and ok3 and ok4 and ok5 and cand is not None
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, dante, dws, msw, ref, tau, F, T, picked, cand, ms


# ---------- main ----------

def real():
    ok, dante, dws, msw, ref, tau, F, T, picked, cand, ms = gates()
    if not ok:
        sys.exit(1)
    m = NS.shape(msw, ref)
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    print('\n== Опоры')
    print(NAN.HEAD)
    print(NAN.fmt('рукопись', mm, ci))
    print(NAN.fmt('Данте без кода', NAN.code_measures([l for l in sd.flat(dante) if l])))
    ex_po, ex_lp = mm['po'] - 1, mm['lp'] - 1
    res = {}
    for name, fs in F.items():
        print(f'\n== {name}')
        if T[name] is None:
            print('  ни одна таблица сетки не вмещает семьи → формы слова нет')
            res[name] = dict(shape=['таблица'], core=False)
            continue
        s, codes, flen, fs = T[name]
        sh = NS.shape([codes[w] for w in dws], ref)
        miss = NS.shape_ok(sh, m, tau)
        print(f'  таблица e {s["e"]}, m {s["m"]}, {s["order"]}, лишние: {s["spare"]}, начальные знаки {s["heads"]}; '
              f'h2 {sh["h2"]:.3f}, длина {sh["mlen"]:.3f}, σ {sh["sd"]:.2f}, TV {sh["tv"]:.4f}, знаков {sh["signs"]}: '
              f'{", ".join(miss) or "форма слова как у рукописи"}')
        enc = W.encode(dante, codes)
        good = []
        for v in picked:
            out = NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]
            mc = AR.measure(out)
            if W.holds93(mc, ms) and NS.tv(NS.lendist(AV.words(out)), ref) <= tau:
                good.append(v)
        rule = cand if cand in good else (good[0] if good else cand)
        out = NR.apply_rule(enc, rule['kind'], rule['n'], rule['tset'], rule['p'], rule['seed'], cross=False)[0]
        print(AR.HEAD)
        print(AR.row('рукопись ZL3b, EVA', ms))
        print(AR.row(f'{rule["kind"]} n={rule["n"]} p={rule["p"]}', AR.measure(out), ms))
        print(f'  ядро раздела 93 с длинами в TAU у {len(good)} из {len(picked)} вариантов')
        print(NAN.HEAD)
        print(NAN.fmt('рукопись', mm, ci))
        rows = {}
        for tag, cd in (('без правила', None), ('с правилом', rule)):
            v = NAN.code_measures(NAN.code_lines(dante, codes, cd))
            rows[tag] = v
            print(NAN.fmt(f'{name[:2]}, {tag}', v))
        v = rows['с правилом']
        cc = v['comp']
        conds = {
            'форма и ядро': not miss and bool(good),
            'страница ×0,5–2': 0.5 <= (v['po'] - 1) / ex_po <= 2,
            'с редким в интервале': ci['rare'][0] <= cc['rare'] <= ci['rare'][1],
            'FF в интервале': ci['FF'][0] <= cc['FF'] <= ci['FF'][1],
            'строка ×0,5–2': 0.5 <= (v['lp'] - 1) / ex_lp <= 2,
        }
        print('  ' + '; '.join(f'{k} {"да" if x else "нет"}' for k, x in conds.items()))
        res[name] = conds
    full = [n for n, c in res.items() if all(c.get(k, False) for k in
            ('форма и ядро', 'страница ×0,5–2', 'с редким в интервале', 'FF в интервале', 'строка ×0,5–2'))]
    page = [n for n, c in res.items() if c.get('страница ×0,5–2')]
    v = 'даёт сходство' if full else 'даёт страницу, но не состав' if page else 'не даёт'
    print(f'\nИТОГ по правилу: номенклатор с семьями форм {v} (сходство: {full or "нет"}; страница: {page or "нет"})')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
