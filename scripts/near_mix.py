"""Section 122: does a page mix the forms of a family more or less than the text's overall choice would?

Section 121: the measure 'same page - other pages' cannot split the rest of the page excess - a planted preference
for writing o / a forms together came out with the opposite sign. Here the family's frequency on the page is held:
  for every pair (a, b) of repeated types (count >= 3) one sign apart (voy.near) and every page where the two have
  n = c_p(a) + c_p(b) >= 2 tokens together: observed - both forms on the page (0 / 1); expected - 1 - pi^n -
  (1 - pi)^n with pi = c(a) / (c(a) + c(b)) in the whole text (the page's tokens split between the forms as the text
  splits them).
  M = sum observed / sum expected. M > 1: the page writes both forms more often than its family frequency asks
  (mixing); M < 1: it keeps to one form (preference). 95 % interval by resampling pages (500, SEED + 12201).
  Breakdown by alternation (near_residual.alt): observed - expected per alternation and its share.
Texts: the manuscript (true pages, all, A, B); for description Latin, Italian, French Wikipedia and Dante in the 9/29
cut of section 117 (near_lb).
Gates: G1 the manuscript with words shuffled across the whole text gives M 0.95-1.05; G2 the section-119 redraw with
page preferences (alpha = 0.5) gives a lower M than the same redraw without them (null), by at least 0.05; G3 the
section-121 plant (o / a boosted x50 on 50 % of pages, near_residual.redraw) gives for a/o pairs a higher M than its
null by at least 0.05.
Rule (findings.md, section 122, before the run): the manuscript 'mixes' if the 95 % interval of M lies above 1,
'keeps one form' if below 1, otherwise 'undecided'.
usage: python3 -I scripts/near_mix.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrow_rule as NR
import near_anatomy as NA
import near_lb as NL
import near_residual as RD
import page_families as P1
import page_families2 as P2

SEED_BOOT = NR.SEED + 12201
SEED_SHUF = NR.SEED + 12202
N_BOOT = 500


def per_page(pages):
    """pages: lists of words -> per page {alternation: [observed, expected]}."""
    c = Counter(w for p in pages for w in p)
    rep = sorted(t for t, n in c.items() if n >= 3)
    nb = NA.neighbours(rep)
    pairs = sorted({(min(a, b), max(a, b)) for a in nb for b, _ in nb[a]})
    alt = {pr: RD.alt(*pr) for pr in pairs}
    by_type = defaultdict(list)
    for pr in pairs:
        by_type[pr[0]].append(pr)
        by_type[pr[1]].append(pr)
    out = []
    for p in pages:
        cp = Counter(p)
        acc = defaultdict(lambda: [0.0, 0.0])
        todo = sorted({pr for t in cp for pr in by_type.get(t, ())})   # a pair counts if either form is on the page
        for pr in todo:
            if True:
                a, b = pr
                n = cp.get(a, 0) + cp.get(b, 0)
                if n < 2:
                    continue
                pi = c[a] / (c[a] + c[b])
                k = alt[pr]
                acc[k][0] += 1 if cp.get(a, 0) and cp.get(b, 0) else 0
                acc[k][1] += 1 - pi ** n - (1 - pi) ** n
        out.append(dict(acc))
    return out


def M(C, idx=None, key=None):
    idx = range(len(C)) if idx is None else idx
    o = e = 0.0
    for i in idx:
        for k, (x, y) in C[i].items():
            if key is None or k == key:
                o += x
                e += y
    return o / e if e else float('nan')


def boot(C):
    rng = random.Random(SEED_BOOT)
    n = len(C)
    xs = sorted(M(C, [rng.randrange(n) for _ in range(n)]) for _ in range(N_BOOT))
    return xs[int(.025 * N_BOOT)], xs[int(.975 * N_BOOT) - 1]


def flat(pages):
    return [[w for l in p for w in l] for p in pages]


def gates():
    P, K = RD.manuscript()
    fl = flat(P)
    ws = [w for p in fl for w in p]
    random.Random(SEED_SHUF).shuffle(ws)
    sh, i = [], 0
    for p in fl:
        sh.append(ws[i:i + len(p)])
        i += len(p)
    m1 = M(per_page(sh))
    g1 = 0.95 <= m1 <= 1.05
    print(f'G1 рукопись, перемешанная по всему тексту: M {m1:.3f} (нужно 0,95–1,05) {"✓" if g1 else "✗"}')
    c, cand = P1.neigh(P)
    mp = M(per_page(flat(P1.redraw(P, c, cand, 0.5, 1))))
    mn = M(per_page(flat(P1.redraw(P, c, cand, None, 1))))
    g2 = mp <= mn - 0.05
    print(f'G2 предпочтения страницы (α = 0,5): M {mp:.3f} против нуля {mn:.3f} (ниже хотя бы на 0,05) '
          f'{"✓" if g2 else "✗"}')
    c, cand = P2.neigh(P)
    RD.HOT = set(random.Random(RD.SEED_PLANT).sample(range(len(P)), len(P) // 2))
    pl = per_page(flat(RD.redraw(P, c, cand, RD.SEED_PLANT, 'a/o')))
    RD.HOT = None
    nl = per_page(flat(RD.redraw(P, c, cand, RD.SEED_PLANT, None)))
    ma, mb = M(pl, key='a/o'), M(nl, key='a/o')
    g3 = ma >= mb + 0.05
    print(f'G3 заложенное смешение o / a: M пар a/o {ma:.3f} против нуля {mb:.3f} (выше хотя бы на 0,05) '
          f'{"✓" if g3 else "✗"}')
    ok = g1 and g2 and g3
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, P, K


def real():
    ok, P, K = gates()
    if not ok:
        sys.exit(1)
    fl = flat(P)
    print(f'\n{"текст":<22} {"M":>6} {"95 %":>14} {"страниц":>8}')
    res = {}
    for tag, pages in (('рукопись', fl), ('рукопись, язык A', [p for p, k in zip(fl, K) if k[1] == 'A']),
                       ('рукопись, язык B', [p for p, k in zip(fl, K) if k[1] == 'B'])):
        C = per_page(pages)
        res[tag] = (M(C), boot(C), C)
        print(f'{tag:<22} {M(C):6.3f} [{res[tag][1][0]:.3f}–{res[tag][1][1]:.3f}] {len(pages):8d}')
    for n in ('Latin', 'Italian', 'French'):
        L = NL.cut(NL.template_filter(NL.sample(n)))
        C = per_page(NA.from_lines(L)[0])
        print(f'{n:<22} {M(C):6.3f} [{boot(C)[0]:.3f}–{boot(C)[1]:.3f}]')
    C = per_page(NA.from_lines(NL.cut(NL.template_filter(NL.dante_words())))[0])
    print(f'{"Данте 9/29":<22} {M(C):6.3f} [{boot(C)[0]:.3f}–{boot(C)[1]:.3f}]')
    m, ci, C = res['рукопись']
    tot = Counter()
    for d in C:
        for k, (x, y) in d.items():
            tot[k] += x - y
    s = sum(tot.values())
    print(f'\nРукопись по чередованиям: наблюдаемое − ожидаемое (сумма {s:+.1f})')
    for k, v in sorted(tot.items(), key=lambda kv: -abs(kv[1]))[:10]:
        print(f'  {k:<6} {v:+8.1f} {v / s:7.0%}  M {M(C, key=k):.3f}')
    verdict = 'смешивает формы' if ci[0] > 1 else 'держится одной формы' if ci[1] < 1 else 'не решено'
    print(f'\nИТОГ по правилу: страница рукописи {verdict} (M {m:.3f} [{ci[0]:.3f}–{ci[1]:.3f}])')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
