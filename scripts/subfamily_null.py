"""Section 125: does a page pick a sub-family inside the large family (reading of section 123)?

Same null as section 123 (family_null.null: forms shuffled inside each family over the family's places in the
whole text), with families made finer by limiting the climb to k steps toward the most frequent one-sign neighbour:
  k = 1   a type's label is its more frequent neighbour (or itself if none); k = 2, 3; k = inf is section 123.
Finer families leave more of the page's choice of form in place, so the null keeps more of the excess.
Reading of 123: the excess the null keeps should rise as families get finer, and at k = 1 reach well above 1.142.
Gates: G1 the k = 1 null on a text that is itself a k = 1 null draw (seed 1) gives the same ratio within 0.02;
G2 k = inf reproduces section 123 (1.142 within 0.01; seeds 300-309); G3 family sizes fall with k (mean forms per
multi-form family at k = 1 below that at k = inf).
Rule (findings.md, section 125, before the run): the sub-family reading 'holds' if the null ratio falls with k
(k=1 >= k=2 >= k=3 >= k=inf, each within 0.005 allowed) and k = 1 keeps at least 70 % of the manuscript's excess;
'partly' if it falls with k but k = 1 keeps 55-70 %; 'does not hold' otherwise.
usage: python3 -I scripts/subfamily_null.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import family_null as FN
import line_set as LS
import near_anatomy as NA
import near_residual as RD

KS = (1, 2, 3, None)


def families(pages, k):
    c = Counter(w for p in pages for l in p for w in l)
    rep = sorted(t for t, n in c.items() if n >= 3)
    nb = NA.neighbours(rep)
    up = {}
    for t in rep:
        best = max([u for u, _ in nb.get(t, ())] + [t], key=lambda u: (c[u], u))
        up[t] = best if c[best] > c[t] else t
    head = {}
    for t in rep:
        h, s = t, 0
        while up[h] != h and (k is None or s < k):
            h, s = up[h], s + 1
        head[t] = h
    return head


_J = None


def _job(seed):
    P, K, head = _J
    return FN.ratio(FN.null(P, head, seed), K)


def null_mean(P, K, k, seeds=range(300, 310)):
    global _J
    _J = (P, K, families(P, k))
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        rs = pool.map(_job, list(seeds))
    return statistics.mean(rs), statistics.pstdev(rs)


def size(head):
    f = Counter(head.values())
    m = [v for v in f.values() if v > 1]
    return len(m), statistics.mean(m)


def name(k):
    return '∞' if k is None else str(k)


def gates():
    P, K = RD.manuscript()
    h1 = families(P, 1)
    q = FN.null(P, h1, 1)
    r1 = FN.ratio(q, K)
    n1, _ = null_mean(q, K, 1, range(310, 315))
    g1 = abs(n1 - r1) <= 0.02
    print(f'G1 ноль k = 1 на тексте-нуле: {n1:.3f} против {r1:.3f} (разница ≤ 0,02) {"✓" if g1 else "✗"}')
    ni, _ = null_mean(P, K, None)
    g2 = abs(ni - 1.142) <= 0.01
    print(f'G2 k = ∞ повторяет раздел 123: {ni:.3f} (1,142 ± 0,01) {"✓" if g2 else "✗"}')
    sz = {k: size(families(P, k)) for k in KS}
    g3 = sz[1][1] < sz[None][1]
    for k in KS:
        print(f'   k = {name(k)}: семей с двумя и больше формами {sz[k][0]}, форм в такой семье в среднем {sz[k][1]:.2f}')
    print(f'G3 семьи мельчают с k: {sz[1][1]:.2f} < {sz[None][1]:.2f} {"✓" if g3 else "✗"}')
    ok = g1 and g2 and g3
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, P, K


def real():
    ok, P, K = gates()
    if not ok:
        sys.exit(1)
    r, ci = FN.ratio(P, K, ci=True)
    print(f'\nрукопись: страница / другая {r:.3f} [{ci[0]:.3f}–{ci[1]:.3f}]')
    res = {}
    for k in KS:
        n, sd = null_mean(P, K, k)
        res[k] = n
        print(f'ноль k = {name(k)}: {n:.3f} ± {sd:.3f}, доля избытка {(n - 1) / (r - 1):.0%}')
    falls = all(res[a] >= res[b] - 0.005 for a, b in zip(KS, KS[1:]))
    share = (res[1] - 1) / (r - 1)
    v = 'держится' if falls and share >= 0.70 else 'держится отчасти' if falls and share >= 0.55 else 'не держится'
    print(f'\nпадает с k: {"да" if falls else "нет"}; k = 1 даёт {share:.0%}')
    print(f'ИТОГ по правилу: прочтение «страница выбирает подсемью» {v}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
