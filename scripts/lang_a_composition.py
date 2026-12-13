"""Section 147: the page excess and its composition on language A alone.

Section 146b (A17): the composition the codes of sections 126-145 were judged against (section 118: pairs with a rare
word 0.05-0.08, FF 0.67-0.79) is a property of language B. Language A alone (114 pages, 11 231 words, own frequencies)
has an exact page / other of 1.310 but rare 0.24 and FF 0.20, much like what the codes gave on German bases. So 'a
word code does not give the composition' has not been tested against language A.

Reference: language A of the manuscript (near_residual.manuscript, lang A), all measures with its own frequencies:
line_ladder page / other (po), exact ratio (oracle_handout.Objective, all partners), composition (rare, FF) with the
section-118 bootstrap over pages (nomenclator_anatomy.boot), line / page, h2, length.
Bases in A's shape: a base's lines (kept whole), read cyclically from a start line, are cut into 114 pages whose word
counts follow A's pages in order (a page takes lines until it has at least as many words as A's page). Two shifts:
start at line 0 and at the line where half the base's words are reached. Bases need at least 11 231 words.
Code book: A's own vocabulary (3225 types, A's frequencies, its voy.near graph) instead of the whole manuscript's.
Writings on every base x shift:
  'основа' - the base itself in A's shape;
  'квантили' - the section-143 quantile map into A's vocabulary;
  the 45 settings of section 145 (homophones, scribe looking at the word above and the last D words, miscopying);
  the section-143 oracle, both variants ('все полосы', 'без редких'), fitted on odd pages, measured on even pages.
Judged against A: page - po >= 1 + (A's po - 1) / 2 and exact >= 1 + (A's exact - 1) / 2; composition - rare and FF
inside A's bootstrap intervals; line - (lp - 1) within x0.5-2 of A's (A's lp - 1); budget - h2 within 0.15 of A's and
length within 0.30 of A's. Also printed beside: the same rows judged against the whole manuscript (section 118 intervals).
Rule bases F229, F120 (both shifts); the other bases of section 138 with >= 11 231 words, description only (gates).
Rule (fixed before the run; over rule bases x shifts x writings except 'основа'):
  'код даёт язык A' - some writing has page, composition, line and budget of A;
  else 'избыток и состав A, но не строка или бюджет' - page and composition of A, line or budget failing;
  else 'избыток без состава A' - page reached somewhere without A's composition;
  else 'нет избытка'.
Gates: G1 A re-cut into its own shape reproduces A (pages identical, measures equal); G2 shape control - language B's
lines re-cut into A's shape (both shifts) are outside A's composition intervals (A's composition is not made by the
cutting); G3 at m = 0 every token decodes and homophone sets are disjoint on A's code book (description bases);
G4 known answer on F229 in A's shape with words shuffled across pages: scribe not looking (h 0.3) exact within
1 +- 0.03, scribe b 0.9, D 100 exact >= 1.10; G5 the oracle's fit is not below the quantile map's.
usage: python3 -I scripts/lang_a_composition.py --gates | --real"""
import multiprocessing
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_pair_anatomy as CP
import family_code_bases as FB
import homophone_scribe as HS
import line_set as LS
import narrow_rule as NR
import near_residual as RD
import nomenclator_anatomy as NAN
import oracle_handout as OH
import spelling_writing as SW
import voy

RULE_MS = OH.RULE_MS
SEED = NR.SEED + 14700
SETTINGS = [HS.NONE] + HS.GRID
VARIANTS = OH.VARIANTS
REF = {}


# ---------- reference ----------

def lang_pages(lang):
    P, K = RD.manuscript()
    return [p for p, k in zip(P, K) if k[1] == lang]


def exact(pages):
    fl = OH.flat(pages)
    types = sorted({w for p in fl for w in p})
    return OH.State(OH.Objective(fl, ['x'] * len(fl), types), types, CP.near_sets(types)).r()


def ref_measures(pages):
    keys = [('-', 'x')] * len(pages)
    v = FB.measure(pages, keys)
    ws = [w for p in pages for l in p for w in l]
    return dict(po=v['po'], lp=v['lp'], rare=v['comp']['rare'], FF=v['comp']['FF'], C=v['C'], an=exact(pages),
                h2=voy.h2(ws), mlen=sum(map(len, ws)) / len(ws), words=len(ws), pages=len(pages))


def setup():
    SW.setup()
    A = lang_pages('A')
    r = ref_measures(A)
    r['ci'] = NAN.boot(r['C'])
    REF.update(A=A, sizes=[sum(map(len, p)) for p in A], r=r)
    c = Counter(w for p in A for l in p for w in l)
    mt = [w for w, _ in sorted(c.items(), key=lambda x: (-x[1], x[0]))]
    HS._MS.update(mt=mt, mc=c, graph=CP.near_sets(mt))


def a_shape(lines, start):
    """lines of a text -> 114 pages with A's word counts, reading lines cyclically from line index start."""
    pages, i, n = [], start, len(lines)
    for size in REF['sizes']:
        pg, k = [], 0
        while k < size:
            pg.append(lines[i % n])
            k += len(lines[i % n])
            i += 1
        pages.append(pg)
    return pages


def starts(lines):
    tot = sum(map(len, lines))
    k = 0
    for i, l in enumerate(lines):
        if k >= tot / 2:
            return [0, i]
        k += len(l)
    return [0]


def base_lines(name):
    pages, _ = OH.load_base(name)
    return [l for p in pages for l in p if l]


# ---------- judging ----------

def judge(v, against='A'):
    if against == 'A':
        r = REF['r']
        ci = r['ci']
        page = v['po'] >= 1 + (r['po'] - 1) / 2 and v['an'] >= 1 + (r['an'] - 1) / 2
        line = 0.5 <= (v['lp'] - 1) / (r['lp'] - 1) <= 2
        bud = abs(v['h2'] - r['h2']) <= 0.15 and abs(v['mlen'] - r['mlen']) <= 0.30
    else:
        mm, ci = SW.G['mm'], SW.G['ci']
        page = v['po'] >= SW.PAGE_MIN and v['an'] >= SW.PAGE_MIN
        line = 0.5 <= (v['lp'] - 1) / (mm['lp'] - 1) <= 2
        bud = SW.judge(v)['bud']
    comp = ci['rare'][0] <= v['rare'] <= ci['rare'][1] and ci['FF'][0] <= v['FF'] <= ci['FF'][1]
    return dict(page=page, comp=comp, line=line, bud=bud, all=page and comp and line and bud)


def marks(j):
    return ' '.join(n for k, n in (('page', 'стр'), ('comp', 'состав'), ('line', 'строка'), ('bud', 'бюджет')) if j[k])


# ---------- jobs ----------

def row(pages, base_x):
    keys = [('-', 'x')] * len(pages)
    v = SW.row(pages, keys, base_x)
    v['an'] = exact(pages)
    return v


def grid_job(arg):
    name, si, start = arg
    pages = a_shape(base_lines(name), start)
    keys = [('-', 'x')] * len(pages)
    types, counts = OH.ranked(pages)
    out = dict(types=len(types), words=sum(counts.values()))
    if len(types) > len(HS.ms()[0]):
        out['skip'] = f'разных слов {len(types)} > {len(HS.ms()[0])} у языка A'
        return (name, si), out
    base_x = SW.strx(pages)
    out['основа'] = row(pages, base_x)
    for k, s in enumerate(SETTINGS):
        v, book, coded = HS.one(pages, keys, types, counts, s, base_x, SEED + 1000 * si + k)
        out['квантили' if s['h'] == 0 else HS.tag(s)] = v
    return (name, si), out


def oracle_job(arg):
    name, si, start, variant = arg
    pages = a_shape(base_lines(name), start)
    keys = [('-', 'x')] * len(pages)
    types, counts = OH.ranked(pages)
    mt = HS.ms()[0]
    if len(types) > len(mt):
        return (name, si, variant), None
    sigma0 = OH.quantile_map(len(types), mt)
    graph = CP.near_sets(sigma0)
    ep, _ = OH.subset(pages, keys, 1)
    bx = SW.strx(ep)
    sig, r, r0, _, _ = OH.fit(pages, keys, types, counts, sigma0, graph, 0, variant,
                              SEED + 500 + 10 * si + VARIANTS.index(variant))
    so = dict(zip(types, sig))
    v = OH.measure_even(pages, keys, so, bx, types, graph)
    v.update(fit_r=r, rank_r=r0)
    return (name, si, variant), v


def run(names, pool):
    jobs, ojobs = [], []
    for bi, name in enumerate(names):
        st = starts(base_lines(name))
        for k, s0 in enumerate(st):
            si = 10 * OH.BASES.index(name) + k
            jobs.append((name, si, s0))
            ojobs += [(name, si, s0, v) for v in VARIANTS]
    G = dict(pool.map(grid_job, jobs))
    O = dict(pool.map(oracle_job, ojobs))
    R = {}
    for (name, si, s0) in jobs:
        r = G[(name, si)]
        if 'skip' not in r:
            for v in VARIANTS:
                r[f'оракул, {v}'] = O[(name, si, v)]
        R[(name, si - 10 * OH.BASES.index(name), s0)] = r
    return R


# ---------- printing ----------

HEAD = (f'  {"запись":<30} {"h2":>5} {"длина":>5} {"стр/др":>6} {"точное":>6} {"с ред.":>6} {"FF":>5} {"стр/стр":>6}'
        f'   {"против A":<26} против всей рукописи')


def fmt(t, v):
    return (f'  {t:<30} {v["h2"]:5.2f} {v["mlen"]:5.2f} {v["po"]:6.3f} {v["an"]:6.3f} {v["rare"]:6.2f} {v["FF"]:5.2f} '
            f'{v["lp"]:6.3f}   {marks(judge(v)):<26} {marks(judge(v, "all"))}')


def ref_line(tag, r):
    ci = r.get('ci')
    s = (f'{tag}: страниц {r["pages"]}, слов {r["words"]}; стр/др {r["po"]:.3f}, точное {r["an"]:.3f}, '
         f'строка / страница {r["lp"]:.3f}, с редким {r["rare"]:.3f}')
    s += f' [{ci["rare"][0]:.3f}–{ci["rare"][1]:.3f}]' if ci else ''
    s += f', FF {r["FF"]:.3f}' + (f' [{ci["FF"][0]:.3f}–{ci["FF"][1]:.3f}]' if ci else '')
    return s + f', h2 {r["h2"]:.3f}, длина {r["mlen"]:.3f}'


def table(R, rule):
    for (name, k, s0), r in R.items():
        role = 'правило' if rule else 'описание'
        if 'skip' in r:
            print(f'\n{name}, сдвиг {k} ({role}): не судится — {r["skip"]}')
            continue
        print(f'\n{name}, сдвиг {k} с строки {s0} ({role}; слов {r["words"]}, разных {r["types"]})')
        print(HEAD)
        for t, v in r.items():
            if isinstance(v, dict) and 'po' in v:
                print(fmt(t, v))


def thresholds():
    r = REF['r']
    print(ref_line('язык A (образец)', r))
    print(f'пороги против A: стр/др ≥ {1 + (r["po"] - 1) / 2:.3f} и точное ≥ {1 + (r["an"] - 1) / 2:.3f}; '
          f'строка / страница {1 + (r["lp"] - 1) / 2:.3f}–{1 + 2 * (r["lp"] - 1):.3f}; h2 {r["h2"] - .15:.3f}–'
          f'{r["h2"] + .15:.3f}, длина {r["mlen"] - .3:.3f}–{r["mlen"] + .3:.3f}')
    mm, ci = SW.G['mm'], SW.G['ci']
    print(f'против всей рукописи: стр/др и точное ≥ {SW.PAGE_MIN}; с редким {ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}, '
          f'FF {ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}; строка / страница {mm["lp"]:.3f} (×0,5–2)')


def desc_bases():
    return [b for b in OH.DESC_MS + [OH.DANTE] if sum(map(len, base_lines(b))) >= REF['r']['words']]


def g4_job(kind):
    pages = a_shape(base_lines('ref-rub/F229'), 0)
    ws = [w for p in pages for l in p for w in l]
    random.Random(SEED + 7).shuffle(ws)
    sh, j = [], 0
    for p in pages:
        pg = []
        for l in p:
            pg.append(ws[j:j + len(l)])
            j += len(l)
        sh.append(pg)
    keys = [('-', 'x')] * len(sh)
    types, counts = OH.ranked(sh)
    s = dict(h=0.3, b=0.0, D=0, m=0.0) if kind == 'null' else dict(h=0.3, b=0.9, D=100, m=0.0)
    v, _, _ = HS.one(sh, keys, types, counts, s, SW.strx(sh), SEED + 11)
    return kind, v


def gates():
    setup()
    thresholds()
    A = REF['A']
    rc = a_shape([l for p in A for l in p], 0)
    ok1 = rc == A
    m1 = ref_measures(rc)
    ok1 = ok1 and all(abs(m1[k] - REF['r'][k]) < 1e-12 for k in ('po', 'an', 'lp', 'rare', 'FF'))
    print(f'G1 язык A, нарезанный в свою форму, = язык A (страницы и меры) {"✓" if ok1 else "✗"}')
    Bl = [l for p in lang_pages('B') for l in p]
    ok2 = True
    ci = REF['r']['ci']
    for k, s0 in enumerate(starts(Bl)):
        m = ref_measures(a_shape(Bl, s0))
        inside = ci['rare'][0] <= m['rare'] <= ci['rare'][1] and ci['FF'][0] <= m['FF'] <= ci['FF'][1]
        ok2 = ok2 and not inside
        print('   ' + ref_line(f'язык B в форме A, сдвиг {k}', m) + (' — в интервалах A' if inside else ' — вне интервалов A'))
    print(f'G2 нарезка в форму A не делает состав A из языка B {"✓" if ok2 else "✗"}')
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        g4 = dict(pool.map(g4_job, ['null', 'scribe']))
        R = run(desc_bases(), pool)
    bad3 = [(b, t) for b, r in R.items() if 'skip' not in r for t, v in r.items()
            if isinstance(v, dict) and 'dec' in v and t != 'основа' and v['mis'] == 0 and v['dec'] < 1 - 1e-12]
    dis = []
    for b in desc_bases():
        pages = a_shape(base_lines(b), 0)
        types, counts = OH.ranked(pages)
        if len(types) > len(HS.ms()[0]):
            continue
        for h in (0.1, 0.3, 1.0):
            book = HS.build_book(types, counts, h)
            allx = [x for H in book.values() for x in H]
            if len(allx) != len(set(allx)):
                dis.append((b, h))
    ok3 = not bad3 and not dis
    print(f'G3 при m = 0 читается каждое слово, омофоны не пересекаются (основы описания) '
          f'{"✓" if ok3 else "✗ " + str(bad3 + dis)}')
    n, sc = g4['null'], g4['scribe']
    ok4 = abs(n['an'] - 1) <= 0.03 and sc['an'] >= 1.10
    print(f'G4 F229 в форме A, слова перемешаны по страницам: не смотрит — точное {n["an"]:.3f}; b 0,9, D 100 — '
          f'точное {sc["an"]:.3f}, с редким {sc["rare"]:.2f}, FF {sc["FF"]:.2f}, строка / страница {sc["lp"]:.3f} '
          f'{"✓" if ok4 else "✗"}')
    bad5 = [(b, t) for b, r in R.items() if 'skip' not in r for t, v in r.items()
            if t.startswith('оракул') and v['fit_r'] < v['rank_r'] - 1e-12]
    ok5 = not bad5
    print(f'G5 подгонка оракула не ниже раздачи по квантилям {"✓" if ok5 else "✗ " + str(bad5)}')
    table(R, False)
    ok = ok1 and ok2 and ok3 and ok4 and ok5
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def verdict(R):
    full, nolb, nocomp = [], [], []
    for (name, k, _), r in R.items():
        if 'skip' in r:
            continue
        for t, v in r.items():
            if not isinstance(v, dict) or 'po' not in v or t == 'основа':
                continue
            j = judge(v)
            if not j['page']:
                continue
            if j['all']:
                full.append((name, k, t))
            elif j['comp']:
                nolb.append((name, k, t))
            else:
                nocomp.append((name, k, t))
    if full:
        return 'код даёт язык A', full
    if nolb:
        return 'избыток и состав A, но не строка или бюджет', nolb
    if nocomp:
        return 'избыток без состава A', nocomp
    return 'нет избытка', []


def real():
    ok, _ = gates()
    if not ok:
        sys.exit(1)
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        RR = run(RULE_MS, pool)
    bad = [(b, t) for b, r in RR.items() if 'skip' not in r for t, v in r.items()
           if (t.startswith('оракул') and v['fit_r'] < v['rank_r'] - 1e-12)
           or (isinstance(v, dict) and 'dec' in v and v['mis'] == 0 and v['dec'] < 1 - 1e-12)]
    print(f'\nG3 и G5 на основах правила {"✓" if not bad else "✗ " + str(bad)}')
    print('\n========== основы правила ==========')
    table(RR, True)
    v, why = verdict(RR)
    print(f'\nИТОГ по правилу: {v}; строк {len(why)}: {why}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
