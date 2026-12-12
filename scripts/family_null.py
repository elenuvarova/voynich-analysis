"""Section 123: is the page excess of one-sign pairs the concentration of families on pages?

Section 122: a manuscript page keeps to its own forms (M 0.84); the 'rest' of sections 119-120 was most likely made
by their null, which moved tokens between overlapping neighbourhoods. Here families do not overlap:
  family   every repeated type (count >= 3) climbs to its most frequent one-sign neighbour (voy.near, count >= 3)
           while that is more frequent than itself; the type it stops at is the family's head. Rare types are left
           alone. The families are disjoint.
  null     inside every family, the tokens of the whole text are shuffled over the family's places (seed 300-309):
           every page keeps how many tokens of each family it has and where they stand; the form at each place is
           drawn as the text draws it overall (the exact global form frequencies are kept).
  measure  same page / other page of one-sign pairs (near_anatomy.count, 5 partner pages of the same language),
           95 % interval by pages for the manuscript; M of section 122 for description.
Whole manuscript, true pages.
Gates: G1 the null applied to a text that is itself a null draw (seed 1) gives the same page ratio within 0.02;
G2 the section-119 text with page preferences (alpha = 0.5) has a page ratio at least 0.03 below the null applied
to it (the null mixes forms back); G3 the manuscript shuffled across the whole text gives a page ratio 0.95-1.05.
Rule (findings.md, section 123, before the run): families on pages 'explain' the page excess if the null's ratio
(mean of 10 seeds) lies inside the manuscript's 95 % interval; 'more than explain' if above it, 'do not explain' if
below it.
usage: python3 -I scripts/family_null.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_set as LS
import narrow_rule as NR
import near_anatomy as NA
import near_mix as MX
import near_residual as RD
import page_families as P1

SEED_SHUF = NR.SEED + 12301


def families(pages):
    c = Counter(w for p in pages for l in p for w in l)
    rep = sorted(t for t, n in c.items() if n >= 3)
    nb = NA.neighbours(rep)
    up = {}
    for t in rep:
        best = max([u for u, _ in nb.get(t, ())] + [t], key=lambda u: (c[u], u))
        up[t] = best if c[best] > c[t] else t
    head = {}
    for t in rep:
        h = t
        while up[h] != h:
            h = up[h]
        head[t] = h
    return head


def null(pages, head, seed):
    rng = random.Random(seed)
    places = defaultdict(list)
    for pi, p in enumerate(pages):
        for li, l in enumerate(p):
            for wi, w in enumerate(l):
                if w in head:
                    places[head[w]].append((pi, li, wi))
    out = [[list(l) for l in p] for p in pages]
    for h in sorted(places):
        ps = places[h]
        forms = [pages[a][b][c] for a, b, c in ps]
        rng.shuffle(forms)
        for (a, b, c), f in zip(ps, forms):
            out[a][b][c] = f
    return out


def ratio(pages, keys, ci=False):
    C = NA.count(MX.flat(pages), [k[1] for k in keys])
    s = NA.shares(C)
    return (s['ratio'], NA.boot(C)['ratio']) if ci else s['ratio']


_J = None


def _job(seed):
    P, K, head = _J
    q = null(P, head, seed)
    return ratio(q, K), MX.M(MX.per_page(MX.flat(q)))


def null_mean(P, K, seeds=range(300, 310)):
    global _J
    _J = (P, K, families(P))
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        rs = pool.map(_job, list(seeds))
    return statistics.mean(r[0] for r in rs), statistics.pstdev(r[0] for r in rs), statistics.mean(r[1] for r in rs)


def gates():
    P, K = RD.manuscript()
    head = families(P)
    q = null(P, head, 1)
    r1 = ratio(q, K)
    n1, _, _ = null_mean(q, K, range(310, 315))
    g1 = abs(n1 - r1) <= 0.02
    print(f'G1 ноль на тексте-нуле: {n1:.3f} против {r1:.3f} (разница ≤ 0,02) {"✓" if g1 else "✗"}')
    c, cand = P1.neigh(P)
    pref = P1.redraw(P, c, cand, 0.5, 1)
    rp = ratio(pref, K)
    n2, _, _ = null_mean(pref, K, range(310, 315))
    g2 = n2 >= rp + 0.03
    print(f'G2 текст с предпочтениями (α = 0,5): {rp:.3f}, ноль на нём {n2:.3f} (выше хотя бы на 0,03) '
          f'{"✓" if g2 else "✗"}')
    ws = [w for p in P for l in p for w in l]
    random.Random(SEED_SHUF).shuffle(ws)
    it = iter(ws)
    sh = [[[next(it) for _ in l] for l in p] for p in P]
    r3 = ratio(sh, K)
    g3 = 0.95 <= r3 <= 1.05
    print(f'G3 рукопись, перемешанная по всему тексту: {r3:.3f} (0,95–1,05) {"✓" if g3 else "✗"}')
    fam = Counter(head.values())
    print(f'   семей {len(fam)}, из них с двумя и больше формами {sum(v > 1 for v in fam.values())}; '
          f'повторяющихся типов {len(head)}')
    ok = g1 and g2 and g3
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, P, K


def real():
    ok, P, K = gates()
    if not ok:
        sys.exit(1)
    r, ci = ratio(P, K, ci=True)
    m = MX.M(MX.per_page(MX.flat(P)))
    n, sd, nm = null_mean(P, K)
    print(f'\nрукопись: страница / другая {r:.3f} [{ci[0]:.3f}–{ci[1]:.3f}], M {m:.3f}')
    print(f'ноль (формы перемешаны внутри семей, 10 зёрен): {n:.3f} ± {sd:.3f}, M {nm:.3f}')
    print(f'ноль даёт {(n - 1) / (r - 1):.0%} избытка рукописи')
    v = 'объясняют' if ci[0] <= n <= ci[1] else 'объясняют с запасом' if n > ci[1] else 'не объясняют'
    print(f'\nИТОГ по правилу: семьи на страницах {v} избыток страницы')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
