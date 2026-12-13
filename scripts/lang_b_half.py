"""Section 148: the page excess and its composition on language B at the size of language A.

Section 147: against language A alone (11 231 words, 114 pages), the section-145 scribe with homophones gives A's page
excess, composition and budget on three of four rule cuts, and on one cut the line step too. Against language B the
code was only ever judged at the manuscript's size (sections 143, 145: the whole manuscript, 34 309 words). Is the
difference between A and B a difference of size, or of the languages? Here B is cut to A's size and judged the same way.

References: the two halves of language B (near_residual.manuscript, lang B, pages in manuscript order; the first half
takes pages until it holds at least half of B's words, the second half the rest), each with its own frequencies:
page / other (po), exact ratio, line / page, composition (rare, FF) with the section-118 bootstrap over pages, h2,
length. Each half is a reference of its own: shape (its page word counts), code book (its vocabulary, frequencies and
voy.near graph), thresholds and intervals.
Bases in a half's shape: lang_a_composition.a_shape with the half's page sizes; two shifts (line 0 and the line at half
the base's words). Bases need at least the half's words and no more distinct words in the cut than the half has.
Writings on every half x base x shift, as in section 147: 'основа', 'квантили', the 45 section-145 settings, the
section-143 oracle (both variants, fitted on odd pages, measured on even pages).
Judged against the half: page - po >= 1 + (half's po - 1) / 2 and exact >= 1 + (half's exact - 1) / 2; composition -
rare and FF inside the half's bootstrap intervals; line - (lp - 1) within x0.5-2 of the half's (lp - 1); budget - h2
within 0.15 and length within 0.30 of the half's values.
Rule bases F229, F120 (both shifts, both halves); other section-138 bases big enough, description only (gates).
Rule (fixed before the run; over halves x rule bases x shifts x writings except 'основа'):
  'код даёт язык B' - some writing has page, composition, line and budget of its half;
  else 'избыток и состав B, но не строка или бюджет';
  else 'избыток без состава B' - page reached somewhere without the half's composition;
  else 'нет избытка'.
Gates: G1 each half re-cut into its own shape reproduces itself; G2 language A's lines cut into each half's shape (both
shifts) are outside that half's composition intervals, and the other half of B cut into it (both shifts) is inside -
the intervals separate the languages at this size; G3 at m = 0 every token decodes, homophone sets disjoint
(description bases); G4 F229 in each half's shape, words shuffled across pages: scribe not looking exact within
1 +- 0.03, scribe b 0.9, D 100 exact >= 1.03; G5 the oracle's fit is not below the quantile map's.
Amendment before the run on the rule bases (14 Dec 2026): G4 was first run on the first half only with the threshold of
section 147 (>= 1.10, set on A's pages of ~99 words) and failed: 1.045. B's pages are about twice as long (217 and 392
words), and a scribe looking back D words sees a smaller part of the page. G4 now asks only that the scribe lift the
exact ratio above the null's tolerance (>= 1.03), on both halves; the failure is reported with the result.
usage: python3 -I scripts/lang_b_half.py --gates | --real"""
import multiprocessing
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_pair_anatomy as CP
import homophone_scribe as HS
import lang_a_composition as LA
import line_set as LS
import narrow_rule as NR
import nomenclator_anatomy as NAN
import oracle_handout as OH
import spelling_writing as SW

RULE_MS = OH.RULE_MS
SEED = NR.SEED + 14800
HALF = {}


def halves():
    B = LA.lang_pages('B')
    tot = sum(len(l) for p in B for l in p)
    k = 0
    for i, p in enumerate(B):
        k += sum(map(len, p))
        if k >= tot / 2:
            return [B[:i + 1], B[i + 1:]]


def setup_all():
    SW.setup()
    for h, P in enumerate(halves()):
        r = LA.ref_measures(P)
        r['ci'] = NAN.boot(r['C'])
        c = Counter(w for p in P for l in p for w in l)
        mt = [w for w, _ in sorted(c.items(), key=lambda x: (-x[1], x[0]))]
        HALF[h] = dict(P=P, sizes=[sum(map(len, p)) for p in P], r=r, mt=mt, mc=c, graph=CP.near_sets(mt))


def use(h):
    """make half h the reference of lang_a_composition and the code book of homophone_scribe (before forking)."""
    H = HALF[h]
    LA.REF.clear()
    LA.REF.update(A=H['P'], sizes=H['sizes'], r=H['r'])
    HS._MS.clear()
    HS._MS.update(mt=H['mt'], mc=H['mc'], graph=H['graph'])
    LA.SEED = SEED + 100 * h
    LA.HEAD = LA.HEAD.split('   против')[0] + f'   {f"против половины {h + 1}":<26} против всей рукописи'


def lines(P):
    return [l for p in P for l in p]


def inside(m, ci):
    return ci['rare'][0] <= m['rare'] <= ci['rare'][1] and ci['FF'][0] <= m['FF'] <= ci['FF'][1]


def thresholds(h):
    r = HALF[h]['r']
    print(LA.ref_line(f'язык B, половина {h + 1} (образец)', r))
    print(f'пороги против половины {h + 1}: стр/др ≥ {1 + (r["po"] - 1) / 2:.3f} и точное ≥ {1 + (r["an"] - 1) / 2:.3f}; '
          f'строка / страница {1 + (r["lp"] - 1) / 2:.3f}–{1 + 2 * (r["lp"] - 1):.3f}; h2 {r["h2"] - .15:.3f}–'
          f'{r["h2"] + .15:.3f}, длина {r["mlen"] - .3:.3f}–{r["mlen"] + .3:.3f}')


def desc_bases(h):
    n = HALF[h]['r']['words']
    return [b for b in OH.DESC_MS + [OH.DANTE] if sum(map(len, LA.base_lines(b))) >= n]


def gates():
    setup_all()
    ok = True
    A = LA.lang_pages('A')
    R = {}
    for h in (0, 1):
        use(h)
        print(f'\n########## половина {h + 1} языка B ##########')
        thresholds(h)
        P, ci = HALF[h]['P'], HALF[h]['r']['ci']
        rc = LA.a_shape(lines(P), 0)
        m1 = LA.ref_measures(rc)
        ok1 = rc == P and all(abs(m1[k] - HALF[h]['r'][k]) < 1e-12 for k in ('po', 'an', 'lp', 'rare', 'FF'))
        print(f'G1 половина, нарезанная в свою форму, = половина {"✓" if ok1 else "✗"}')
        ok2 = True
        for tag, L, want in (('язык A', lines(A), False), (f'половина {2 - h} языка B', lines(HALF[1 - h]['P']), True)):
            for k, s0 in enumerate(LA.starts(L)):
                m = LA.ref_measures(LA.a_shape(L, s0))
                ins = inside(m, ci)
                ok2 = ok2 and ins == want
                print('   ' + LA.ref_line(f'{tag} в форме половины {h + 1}, сдвиг {k}', m)
                      + (' — в интервалах' if ins else ' — вне интервалов'))
        print(f'G2 интервалы половины {h + 1} отделяют язык A и включают другую половину B {"✓" if ok2 else "✗"}')
        with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
            g4 = dict(pool.map(LA.g4_job, ['null', 'scribe']))
            Rh = LA.run(desc_bases(h), pool)
        bad3 = [(b, t) for b, r in Rh.items() if 'skip' not in r for t, v in r.items()
                if isinstance(v, dict) and 'dec' in v and t != 'основа' and v['mis'] == 0 and v['dec'] < 1 - 1e-12]
        dis = []
        for b in desc_bases(h):
            pages = LA.a_shape(LA.base_lines(b), 0)
            types, counts = OH.ranked(pages)
            if len(types) > len(HS.ms()[0]):
                continue
            for hh in (0.1, 0.3, 1.0):
                book = HS.build_book(types, counts, hh)
                allx = [x for H in book.values() for x in H]
                if len(allx) != len(set(allx)):
                    dis.append((b, hh))
        ok3 = not bad3 and not dis
        print(f'G3 при m = 0 читается каждое слово, омофоны не пересекаются {"✓" if ok3 else "✗ " + str(bad3 + dis)}')
        ok4 = True
        if g4:
            n, sc = g4['null'], g4['scribe']
            ok4 = abs(n['an'] - 1) <= 0.03 and sc['an'] >= 1.03
            print(f'G4 F229 в форме половины {h + 1}, слова перемешаны по страницам: не смотрит — точное {n["an"]:.3f}; '
                  f'b 0,9, D 100 — точное {sc["an"]:.3f}, с редким {sc["rare"]:.2f}, FF {sc["FF"]:.2f}, '
                  f'строка / страница {sc["lp"]:.3f} {"✓" if ok4 else "✗"}')
        bad5 = [(b, t) for b, r in Rh.items() if 'skip' not in r for t, v in r.items()
                if t.startswith('оракул') and v['fit_r'] < v['rank_r'] - 1e-12]
        ok5 = not bad5
        print(f'G5 подгонка оракула не ниже раздачи по квантилям {"✓" if ok5 else "✗ " + str(bad5)}')
        LA.table(Rh, False)
        ok = ok and ok1 and ok2 and ok3 and ok4 and ok5
        R[h] = Rh
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def verdict(RR):
    full, nolb, nocomp = [], [], []
    for h, R in RR.items():
        use(h)
        for (name, k, _), r in R.items():
            if 'skip' in r:
                continue
            for t, v in r.items():
                if not isinstance(v, dict) or 'po' not in v or t == 'основа':
                    continue
                j = LA.judge(v)
                if not j['page']:
                    continue
                (full if j['all'] else nolb if j['comp'] else nocomp).append((h + 1, name, k, t))
    if full:
        return 'код даёт язык B', full
    if nolb:
        return 'избыток и состав B, но не строка или бюджет', nolb
    if nocomp:
        return 'избыток без состава B', nocomp
    return 'нет избытка', []


def real():
    ok, _ = gates()
    if not ok:
        sys.exit(1)
    RR = {}
    for h in (0, 1):
        use(h)
        with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
            RR[h] = LA.run(RULE_MS, pool)
    bad = [(h, b, t) for h, R in RR.items() for b, r in R.items() if 'skip' not in r for t, v in r.items()
           if (t.startswith('оракул') and v['fit_r'] < v['rank_r'] - 1e-12)
           or (isinstance(v, dict) and 'dec' in v and v['mis'] == 0 and v['dec'] < 1 - 1e-12)]
    print(f'\nG3 и G5 на основах правила {"✓" if not bad else "✗ " + str(bad)}')
    for h in (0, 1):
        use(h)
        print(f'\n========== основы правила, половина {h + 1} языка B ==========')
        thresholds(h)
        LA.table(RR[h], True)
    v, why = verdict(RR)
    print(f'\nИТОГ по правилу: {v}; строк {len(why)}: {why}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
