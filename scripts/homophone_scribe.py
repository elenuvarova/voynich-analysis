"""Section 145: a word code with homophones and a scribe who picks the homophone that looks like a word in view.

Sections 126-143 used one-to-one word codes: one base word, one code word, no choice left to the scribe. Every cipher
of Zhang & Sheng (arXiv 2610.34499, section 4.1) has a scribe who, with a probability (copy bias), picks among the
homophones of a word one within one glyph of a word he looks at, and their homophones of a word are one-glyph variants
of each other. Such a code puts spellings one sign apart on the same page whatever the text means. Question: does it
give, in the manuscript's budget, the page excess together with its composition (pairs of two frequent words, FF) and
the line step - which the one-to-one hand-out of section 143 did not?

Code book (deterministic). Base types ranked by frequency; the primary code word of each is the section-143 quantile
map into the manuscript's own vocabulary (rank i of n -> manuscript type of rank floor((i + 0.5) * 7041 / n)). A base
type of frequency f gets k = 1 + floor(h * f ** 0.5) homophones: the primary, then repeatedly the most frequent
manuscript type one sign (voy.near graph, code_pair_anatomy.near_sets) from any homophone already given to it and not
yet used by any word (frequent base words first). Homophone sets are disjoint, so every code word decodes to one base
word.
Scribe. Every token of a word with more than one homophone: with probability b he looks at the word above (same place,
previous line of the page) and the last D words written on the page, nearest first, and takes the first homophone equal
to or one sign from a word in view (voy.ed1); otherwise (or if none is near) he picks a homophone with weights equal to
the manuscript frequency of the code words. With probability m the chosen word is then miscopied into a random
manuscript type one sign away from it (then it no longer decodes).
Grid: h 0.1 / 0.3 / 1.0; b 0 (no look) / 0.5 / 0.9; D 10 / 100 (with b > 0); m 0 / 0.05 / 0.2 - 45 settings, plus 'без омофонов'
(h = 0: the quantile map of section 143 on all pages). All measures on all pages: spelling_writing.row (h2, length,
bits, page / other with 5 random partners, стр.* - 1, share, rare, FF, line / page) and the exact analytic ratio of
section 143 (all partners) on the code types; also the shares of distinct words and of hapaxes among types, the share of
tokens written by looking, and the share that decodes.
Rule bases F229, F120 (the 9 other bases of section 138 and Dante run in the gates, description only).
Rule (fixed before the run; on the rule bases, over all 45 settings):
  'писец с омофонами даёт сходство' - some setting has page / other >= 1.162 and the exact ratio >= 1.162, rare and FF
  inside the section-118 intervals, line / page within x0.5-2 of the manuscript's step, h2 and length in tolerance;
  else 'избыток и состав, но не строка или бюджет' - page (both thresholds) and composition, line or budget failing;
  else 'избыток без состава' - both thresholds reached somewhere without the composition;
  else 'нет избытка'.
Gates: G1 h = 0 writes exactly the section-143 quantile map (token for token) on F229 and F120; G2 with m = 0 every
token decodes to its base word (every base, every setting); G3 known answer on F229 with its words shuffled across
pages: b = 0 (h 0.3) gives an exact ratio within 1 +- 0.03, and b = 0.9 (h 0.3, D 100) gives at least 1.10 - the scribe
alone makes page excess; G4 homophone sets are disjoint and every extra homophone is one sign from an earlier homophone
of the same word; G5 стр.* - 1 of F229 0.235 (section 139).
Amendment before the run on the rule bases (13 Dec 2026): G3 first used D 10 and failed (exact 1.054): ten words
back is too short a view; it is judged on D 100. The dose h 1.0 is added, since h 0.3 gives homophones to 88-130 words.
Second amendment, same day, also before the rule bases: m 0.05 is added; the description table showed rare pairs
below the interval at m 0 (0.01) and FF falling at m 0.2, so a value between could meet both.
usage: python3 -I scripts/homophone_scribe.py --gates | --real"""
import multiprocessing
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_pair_anatomy as CP
import line_set as LS
import narrow_rule as NR
import oracle_handout as OH
import spelling_writing as SW
import voy

RULE_MS = OH.RULE_MS
DESC_MS = OH.DESC_MS
DANTE = OH.DANTE
BASES = OH.BASES
PAGE_MIN = OH.PAGE_MIN
ALPHA = 0.5
SEED = NR.SEED + 14500
NONE = dict(h=0.0, b=0.0, D=0, m=0.0)
GRID = ([dict(h=h, b=0.0, D=0, m=m) for h in (0.1, 0.3, 1.0) for m in (0.0, 0.05, 0.2)] +
        [dict(h=h, b=b, D=D, m=m) for h in (0.1, 0.3, 1.0) for b in (0.5, 0.9) for D in (10, 100) for m in (0.0, 0.05, 0.2)])


def tag(s):
    if s['h'] == 0:
        return 'без омофонов'
    look = 'не смотрит' if s['b'] == 0 else f'b {s["b"]:.1f}, D {s["D"]}'
    return f'h {s["h"]:.1f}, {look}, m {s["m"]:.2f}'


# ---------- code book and scribe ----------

_MS = {}


def ms():
    if not _MS:
        mt, mc = OH.ms_types()
        _MS.update(mt=mt, mc=mc, graph=CP.near_sets(mt))
    return _MS['mt'], _MS['mc'], _MS['graph']


def build_book(types, counts, h):
    mt, mc, graph = ms()
    prim = OH.quantile_map(len(types), mt)
    used = set(prim)
    book = {}
    for t, p in zip(types, prim):
        k = 1 + int(h * counts[t] ** ALPHA)
        H = [p]
        while len(H) < k:
            cand = {y for x in H for y in graph.get(x, ()) if y not in used}
            if not cand:
                break
            y = min(cand, key=lambda y: (-mc[y], y))
            H.append(y)
            used.add(y)
        book[t] = H
    return book


def write(pages, book, s, rng):
    """-> coded pages, share of tokens written by looking, share of miscopied tokens."""
    _, mc, graph = ms()
    out, looked, mis, n = [], 0, 0, 0
    for p in pages:
        written, prev, pg = [], None, []
        for l in p:
            line = []
            for j, w in enumerate(l):
                H = book[w]
                c = None
                if len(H) > 1 and s['b'] > 0 and rng.random() < s['b']:
                    view = ([prev[j]] if prev is not None and j < len(prev) else []) + written[::-1][:s['D']]
                    for v in view:
                        hit = [x for x in H if x == v or voy.ed1(x, v)]
                        if hit:
                            c = hit[0]
                            looked += 1
                            break
                if c is None:
                    c = H[0] if len(H) == 1 else rng.choices(H, weights=[mc[x] for x in H])[0]
                if s['m'] > 0 and rng.random() < s['m']:
                    nb = sorted(graph.get(c, ()))
                    if nb:
                        c = nb[rng.randrange(len(nb))]
                        mis += 1
                line.append(c)
                written.append(c)
                n += 1
            prev = line
            pg.append(line)
        out.append(pg)
    return out, looked / n, mis / n


def exact(coded, keys):
    fl = OH.flat(coded)
    types = sorted({w for p in fl for w in p})
    obj = OH.Objective(fl, [k[1] for k in keys], types)
    return OH.State(obj, types, CP.near_sets(types)).r()


def lexicon(coded):
    c = Counter(w for p in coded for l in p for w in l)
    return len(c) / sum(c.values()), sum(v == 1 for v in c.values()) / len(c)


def decodes(pages, coded, book):
    inv = {x: t for t, H in book.items() for x in H}
    a = [w for p in pages for l in p for w in l]
    b = [w for p in coded for l in p for w in l]
    return sum(inv.get(y) == x for x, y in zip(a, b)) / len(a)


def one(pages, keys, types, counts, s, base_x, seed):
    book = build_book(types, counts, s['h'])
    coded, looked, mis = write(pages, book, s, random.Random(seed))
    v = SW.row(coded, keys, base_x)
    v['an'] = exact(coded, keys)
    v['distinct'], v['hapax'] = lexicon(coded)
    v.update(looked=looked, mis=mis, dec=decodes(pages, coded, book),
             homs=sum(len(H) for H in book.values()), multi=sum(len(H) > 1 for H in book.values()))
    return v, book, coded


def _job(arg):
    name, bi = arg
    pages, keys = OH.load_base(name)
    types, counts = OH.ranked(pages)
    out = dict(types=len(types), words=sum(counts.values()), pages=len(pages))
    if len(types) > len(ms()[0]):
        out['skip'] = f'разных слов {len(types)} > {len(ms()[0])} у рукописи'
        return name, out
    base_x = SW.strx(pages)
    out['base'] = SW.row(pages, keys, base_x)
    out['base']['an'] = exact(pages, keys)
    out['base']['distinct'], out['base']['hapax'] = lexicon(pages)
    for si, s in enumerate([NONE] + GRID):
        v, _, _ = one(pages, keys, types, counts, s, base_x, SEED + 100 * bi + si)
        out[tag(s)] = v
    return name, out


# ---------- gates ----------

def g1_job(name):
    pages, keys = OH.load_base(name)
    types, counts = OH.ranked(pages)
    q = dict(zip(types, OH.quantile_map(len(types), ms()[0])))
    _, _, coded = one(pages, keys, types, counts, NONE, SW.strx(pages), SEED)
    return name, coded == OH.encode(pages, q)


def shuffled(name):
    pages, keys = OH.load_base(name)
    ws = [w for p in pages for l in p for w in l]
    random.Random(SEED + 7).shuffle(ws)
    out, j = [], 0
    for p in pages:
        pg = []
        for l in p:
            pg.append(ws[j:j + len(l)])
            j += len(l)
        out.append(pg)
    return out, keys


def g3_job(kind):
    pages, keys = shuffled('ref-rub/F229')
    types, counts = OH.ranked(pages)
    s = dict(h=0.3, b=0.0, D=0, m=0.0) if kind == 'null' else dict(h=0.3, b=0.9, D=100, m=0.0)
    v, _, _ = one(pages, keys, types, counts, s, SW.strx(pages), SEED + 11)
    return kind, v


def g4_check(name):
    pages, _ = OH.load_base(name)
    types, counts = OH.ranked(pages)
    bad = 0
    for h in (0.1, 0.3, 1.0):
        book = build_book(types, counts, h)
        allx = [x for H in book.values() for x in H]
        bad += len(allx) != len(set(allx))
        for H in book.values():
            for i in range(1, len(H)):
                bad += not any(voy.ed1(H[i], H[k]) for k in range(i))
    return name, bad


HEAD = (f'  {"запись":<30} {"h2":>5} {"длина":>5} {"бит":>6} {"стр/др":>6} {"стр*-1":>6} {"доля":>6} {"с ред.":>6} '
        f'{"FF":>5} {"стр/стр":>6}')


def fmt(t, v):
    j = SW.judge(v)
    return (SW.fmt(t, v, j) + f'   точное {v["an"]:.3f}; разных {v["distinct"]:.3f}, гапаксов {v["hapax"]:.3f}'
            + (f'; глядя {v["looked"]:.2f}, ошибок {v["mis"]:.2f}, читается {v["dec"]:.3f}' if 'looked' in v else ''))


def table(R):
    mm = SW.G['mm']
    print(f'\nрукопись: стр/др {mm["po"]:.3f}, строка / страница {mm["lp"]:.3f}, с редким и FF — интервалы раздела 118: '
          f'{SW.G["ci"]["rare"][0]:.2f}–{SW.G["ci"]["rare"][1]:.2f} и {SW.G["ci"]["FF"][0]:.2f}–'
          f'{SW.G["ci"]["FF"][1]:.2f}; разных 0,202, гапаксов 0,681')
    for b in [x for x in BASES if x in R]:
        r = R[b]
        role = 'правило' if b in RULE_MS else 'описание'
        if 'skip' in r:
            print(f'\n{b} ({role}): не судится — {r["skip"]}')
            continue
        print(f'\n{b} ({role}; слов {r["words"]}, страниц {r["pages"]}, разных {r["types"]})')
        print(HEAD)
        print(fmt('основа', r['base']))
        for s in [NONE] + GRID:
            v = r[tag(s)]
            print(fmt(tag(s), v) + (f'; омофонов {v["homs"]}, слов с омофонами {v["multi"]}' if s['h'] else ''))


def gates():
    OH.setup()
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        g1 = dict(pool.map(g1_job, RULE_MS))
        g3 = dict(pool.map(g3_job, ['null', 'scribe']))
        g4 = dict(pool.map(g4_check, BASES))
        R = dict(pool.map(_job, [(b, BASES.index(b)) for b in DESC_MS + [DANTE]]))
    ok1 = all(g1.values())
    print(f'G1 без омофонов = раздача по квантилям раздела 143, слово в слово: '
          + ', '.join(f'{k} {"да" if v else "нет"}' for k, v in g1.items()) + f' {"✓" if ok1 else "✗"}')
    bad2 = [(b, tag(s)) for b in R if 'skip' not in R[b] for s in [NONE] + GRID
            if s['m'] == 0 and R[b][tag(s)]['dec'] < 1 - 1e-12]
    ok2 = not bad2
    print(f'G2 при m = 0 читается каждое слово (все основы описания, все настройки) {"✓" if ok2 else "✗ " + str(bad2)}')
    n, sc = g3['null'], g3['scribe']
    ok3 = abs(n['an'] - 1) <= 0.03 and sc['an'] >= 1.10
    print(f'G3 F229, слова перемешаны по страницам: не смотрит — точное {n["an"]:.3f}, стр/др {n["po"]:.3f} '
          f'(|·−1| ≤ 0,03); b 0,9, D 100 — точное {sc["an"]:.3f}, стр/др {sc["po"]:.3f}, с редким {sc["rare"]:.2f}, '
          f'FF {sc["FF"]:.2f}, строка / страница {sc["lp"]:.3f} (≥ 1,10) {"✓" if ok3 else "✗"}')
    ok4 = not any(g4.values())
    print(f'G4 наборы омофонов не пересекаются, каждый добавочный — на один знак от прежнего того же слова '
          f'{"✓" if ok4 else "✗ " + str(g4)}')
    x229 = SW.strx(OH.load_base('ref-rub/F229')[0])
    ok5 = f'{x229:.3f}' == '0.235'
    print(f'G5 стр.* − 1 основы F229 {x229:.3f} (раздел 139: 0,235) {"✓" if ok5 else "✗"}')
    table(R)
    ok = ok1 and ok2 and ok3 and ok4 and ok5
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def verdict(R):
    full, nolb, nocomp = [], [], []
    for b in RULE_MS:
        r = R[b]
        if 'skip' in r:
            continue
        for s in GRID:
            v = r[tag(s)]
            j = SW.judge(v)
            if not (v['po'] >= PAGE_MIN and v['an'] >= PAGE_MIN):
                continue
            if j['comp'] and j['line'] and j['bud']:
                full.append((b, tag(s)))
            elif j['comp']:
                nolb.append((b, tag(s)))
            else:
                nocomp.append((b, tag(s)))
    if full:
        return 'писец с омофонами даёт сходство', full
    if nolb:
        return 'избыток и состав, но не строка или бюджет', nolb
    if nocomp:
        return 'избыток без состава', nocomp
    return 'нет избытка', []


def real():
    ok, _ = gates()
    if not ok:
        sys.exit(1)
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        RR = dict(pool.map(_job, [(b, BASES.index(b)) for b in RULE_MS]))
    bad = [(b, tag(s)) for b in RR for s in [NONE] + GRID if s['m'] == 0 and RR[b][tag(s)]['dec'] < 1 - 1e-12]
    print(f'\nG2 на основах правила {"✓" if not bad else "✗ " + str(bad)}')
    print('\n========== основы правила ==========')
    table(RR)
    v, why = verdict(RR)
    print(f'\nИТОГ по правилу: {v}; {why}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
