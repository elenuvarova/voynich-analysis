"""Section 121: which alternations carry the part of the page excess that families of the page do not explain.

Sections 119-120: the null that keeps the manuscript's text and redraws only the form of every repeated word among
its one-sign neighbours (weight c(v) ** 0.7, section 120; h2 kept) gives about 70 % of the page excess of one-sign
pairs (1.25 against 1.35); no model of form choice gave the rest. Here the rest is split by alternation:
  alternation  the edit between the two words of a pair: a substitution x / y (unordered) or a sign added / dropped
               x / - ; signs are EVA characters.
  residual     for each alternation a: (same-page rate - other-page rate) of the manuscript minus the same for the
               null (mean of 10 seeds 300-309); rates over all word pairs, as near_anatomy (5 partner pages, same
               language). Shares of the total residual.
Whole manuscript, true pages, both languages (pages of the other language never serve as partners).
Gates: G1 two null seed sets against each other: total residual within +-0.01 of the manuscript's page rate scale
(|total| <= 10 % of the manuscript's total); G2 known answer: a null redraw where on a random 30 % of pages a form is
boosted x50 when it differs by o / a from a form already on the page (50 % of pages; seeds SEED + 12103..12105,
mean) - against the plain null, o / a is the largest alternation of the residual and carries at least half of it.
Rule (findings.md, section 121, before the run): the rest is 'concentrated' if the three largest alternations carry
at least 60 % of the residual and at least twice their share of all one-sign pairs on pages; 'spread' if they carry
less than 40 %; otherwise 'undecided'.
usage: python3 -I scripts/near_residual.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_set as LS
import narrow_rule as NR
import near_anatomy as NA
import page_families2 as PF
import voy

SEEDS = range(300, 310)
SEEDS_B = range(400, 410)
SEED_OTHER = NR.SEED + 12101
SEED_PLANT = NR.SEED + 12103
GAMMA = 0.7


def alt(a, b):
    if len(a) == len(b):
        i = next(k for k in range(len(a)) if a[k] != b[k])
        return '/'.join(sorted((a[i], b[i])))
    if len(a) < len(b):
        a, b = b, a
    i = next(k for k in range(len(a)) if a[:k] + a[k + 1:] == b)
    return a[i] + '/-'


def manuscript():
    L = [l for l in voy.lines(voy.load('data/pages.json')) if l['words'] and l['lang'] in ('A', 'B')]
    pages, keys, last = [], [], None
    for l in L:
        if l['page'] != last:
            pages.append([])
            keys.append((l['section'] or '-', l['lang']))
            last = l['page']
        pages[-1].append(l['words'])
    return pages, keys


def rates(pages, keys):
    """-> {alternation: same rate - other rate}, and {alternation: same-page pair count}."""
    fl = [[w for l in p for w in l] for p in pages]
    nb = NA.neighbours(Counter(w for p in fl for w in p))
    al = {}
    cnt = [Counter(p) for p in fl]
    rng = random.Random(SEED_OTHER)
    by = defaultdict(list)
    for i, k in enumerate(keys):
        by[k[1]].append(i)
    same, other = Counter(), Counter()
    S = O = 0
    for pi, c in enumerate(cnt):
        n = len(fl[pi])
        S += n * (n - 1) / 2
        for a, ca in c.items():
            for b, _ in nb.get(a, ()):
                if a < b and b in c:
                    k = al.setdefault((a, b), alt(a, b))
                    same[k] += ca * c[b]
        cand = [q for q in by[keys[pi][1]] if q != pi]
        for _ in range(NA.PARTNERS):
            q = cand[rng.randrange(len(cand))]
            cq = cnt[q]
            O += n * len(fl[q])
            for a, ca in c.items():
                for b, _ in nb.get(a, ()):
                    if b in cq:
                        k = al.setdefault((min(a, b), max(a, b)), alt(a, b))
                        other[k] += ca * cq[b]
    keys_ = set(same) | set(other)
    return {k: same[k] / S - other[k] / O for k in keys_}, same


HOT = None


def redraw(pages, c, cand, seed, boost=None):
    rng = random.Random(seed)
    out = []
    for pi, p in enumerate(pages):
        seen = set()
        hot = boost is not None and pi in HOT
        pg = []
        for l in p:
            nl = []
            for w in l:
                if w in cand and len(cand[w]) > 1:
                    vs = cand[w]
                    ws = []
                    for v in vs:
                        x = c[v] ** GAMMA
                        if hot and any(u in seen and alt(u, v) == boost for u in PF.NB[v]):
                            x *= 50
                        ws.append(x)
                    w = rng.choices(vs, ws)[0]
                nl.append(w)
                seen.add(w)
            pg.append(nl)
        out.append(pg)
    return out


_J = None


def _job(a):
    seed, boost = a
    P, K, c, cand = _J
    return rates(redraw(P, c, cand, seed, boost), K)[0]


def null_mean(P, K, seeds, boost=None):
    global _J
    c, cand = PF.neigh(P)
    _J = (P, K, c, cand)
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        rs = pool.map(_job, [(s, boost) for s in seeds])
    out = Counter()
    for r in rs:
        for k, v in r.items():
            out[k] += v / len(rs)
    return out


def residual(a, b):
    ks = set(a) | set(b)
    return {k: a.get(k, 0) - b.get(k, 0) for k in ks}


def top(res, n=8):
    tot = sum(res.values())
    return tot, sorted(res.items(), key=lambda kv: -kv[1])[:n]


def gates():
    global HOT
    P, K = manuscript()
    na = null_mean(P, K, SEEDS)
    nb = null_mean(P, K, SEEDS_B)
    ms, _ = rates(P, K)
    tot_ms = sum(residual(ms, na).values())
    tot_nn = sum(residual(nb, na).values())
    g1 = abs(tot_nn) <= 0.1 * abs(tot_ms)
    print(f'G1 ноль против нуля: остаток {tot_nn * 1e4:+.3f} на 10⁴ пар (нужно ≤ 10 % от остатка рукописи по модулю) '
          f'{"✓" if g1 else "✗"}')
    c, cand = PF.neigh(P)
    acc = Counter()
    for k in range(3):
        rng = random.Random(SEED_PLANT + k)
        HOT = set(rng.sample(range(len(P)), int(.5 * len(P))))
        for a, v in residual(rates(redraw(P, c, cand, SEED_PLANT + k, 'a/o'), K)[0], na).items():
            acc[a] += v / 3
    HOT = None
    t, tp = top(dict(acc))
    share = dict(tp).get('a/o', 0) / t if t > 0 else float('nan')
    g2 = tp[0][0] == 'a/o' and share >= 0.5
    print(f'G2 заложенное o / a: остаток {t * 1e4:+.3f}; первые: ' + ', '.join(f'{k} {v / t:.0%}' for k, v in tp[:4])
          + f' {"✓" if g2 else "✗"}')
    ok = g1 and g2
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, P, K, ms, na


def real():
    ok, P, K, ms, na = gates()
    if not ok:
        sys.exit(1)
    res = residual(ms, na)
    tot, tp = top(res, 12)
    _, same = rates(P, K)
    allp = sum(same.values())
    exc = sum(ms.values())
    print(f'\nИзбыток рукописи (на 10⁴ пар) {exc * 1e4:.3f}, у нуля {sum(na.values()) * 1e4:.3f}, остаток {tot * 1e4:.3f} '
          f'({tot / exc:.0%} избытка)')
    print(f'  {"чередование":<12} {"остаток":>8} {"доля":>6} {"накопл.":>7} {"доля всех пар на стр.":>22}')
    acc = 0
    for k, v in tp:
        acc += v
        print(f'  {k:<12} {v * 1e4:8.3f} {v / tot:6.0%} {acc / tot:7.0%} {same[k] / allp:22.1%}')
    top3 = sum(v for _, v in tp[:3]) / tot
    base3 = sum(same[k] for k, _ in tp[:3]) / allp
    verdict = ('сосредоточен' if top3 >= 0.6 and top3 >= 2 * base3 else 'размазан' if top3 < 0.4 else 'не решено')
    print(f'\nИТОГ по правилу: три первых чередования несут {top3:.0%} остатка при {base3:.0%} всех пар → {verdict}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
