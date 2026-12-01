"""Test 16. Are Currier A and B two systems or one system with different habits?
1. A 'B-score' per page: mean log-ratio of B vs A frequencies of its words, with the word ratios learned on the
   other half of the pages (two-fold, so no page scores itself). Two clouds or a continuum? Tied to hand, section?
2. Where the difference sits: word endings and beginnings, A vs B.
usage: dialects.py pages.json"""
import os, sys, math, random
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy


def pages_(P):
    out = []
    for p in P:
        ws = [w for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if not voy.bad(w)]
        if len(ws) >= 80: out.append(dict(page=p['page'], L=p['meta'].get('L'), H=p['meta'].get('H'),
                                         I=p['meta'].get('I'), ws=ws))
    return out


def ratios(train):
    a = Counter(); b = Counter()
    for p in train:
        (a if p['L'] == 'A' else b).update(p['ws'])
    na, nb = sum(a.values()), sum(b.values()); voc = set(a) | set(b)
    return {w: math.log((b[w] + .5) / (nb + .5 * len(voc))) - math.log((a[w] + .5) / (na + .5 * len(voc)))
            for w in voc if a[w] + b[w] >= 10}


def scores(pg, rng):
    idx = list(range(len(pg))); rng.shuffle(idx); half = set(idx[:len(idx) // 2]); out = {}
    for fold in (True, False):
        train = [p for i, p in enumerate(pg) if (i in half) == fold and p['L'] in ('A', 'B')]
        r = ratios(train)
        for i, p in enumerate(pg):
            if (i in half) != fold:
                v = [r[w] for w in p['ws'] if w in r]
                out[i] = sum(v) / len(v) if v else 0.
    return [out[i] for i in range(len(pg))]


def hist(vals, lo, hi, bins=16):
    h = [0] * bins
    for v in vals: h[min(bins - 1, max(0, int((v - lo) / (hi - lo) * bins)))] += 1
    return h


if __name__ == '__main__':
    rng = random.Random(16)
    pg = pages_(voy.load(sys.argv[1])); sc = scores(pg, rng)
    lo, hi = min(sc), max(sc)
    print(f"== 1. «B-оценка» страницы (страниц с ≥80 словами: {len(pg)}); гистограмма от {lo:.2f} до {hi:.2f}")
    for L in ('A', 'B', None):
        h = hist([s for s, p in zip(sc, pg) if p['L'] == L], lo, hi)
        print(f"  {str(L or 'без метки'):10s}" + ''.join(f"{x:3d}" for x in h))
    a = [s for s, p in zip(sc, pg) if p['L'] == 'A']; b = [s for s, p in zip(sc, pg) if p['L'] == 'B']
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = (sum((x - ma) ** 2 for x in a) / len(a)) ** .5; sb = (sum((x - mb) ** 2 for x in b) / len(b)) ** .5
    gap = sum(1 for x in a if x > (ma + mb) / 2) + sum(1 for x in b if x < (ma + mb) / 2)
    print(f"  A: среднее {ma:.2f} σ {sa:.2f};  B: среднее {mb:.2f} σ {sb:.2f};  разрыв в σ: {(mb - ma) / ((sa + sb) / 2):.1f};"
          f" страниц не на своей стороне: {gap}")

    print("\n== по писцам и разделам (средняя B-оценка, число страниц)")
    for key, name in [('H', 'писец'), ('I', 'раздел')]:
        g = defaultdict(list)
        for s, p in zip(sc, pg): g[(p[key], p['L'])].append(s)
        print(f"  {name}: " + '; '.join(f"{voy.SECTIONS.get(k, k) if key == 'I' else k}/{L}: {sum(v) / len(v):+.2f} ({len(v)})"
                                     for (k, L), v in sorted(g.items(), key=lambda x: (str(x[0][0]), str(x[0][1])))))
    # inside B: is the score graded by hand or section, i.e. a continuum within the 'language'?
    gb = defaultdict(list)
    for s, p in zip(sc, pg):
        if p['L'] == 'B': gb[p['I']].append(s)
    print("  внутри B по разделам: " + '; '.join(f"{voy.SECTIONS.get(k, k)} {sum(v) / len(v):+.2f} ({len(v)})" for k, v in gb.items()))

    print("\n== 2. где разница: окончания и начала слов, доля в A и в B")
    A = [w for p in pg if p['L'] == 'A' for w in p['ws']]; B = [w for p in pg if p['L'] == 'B' for w in p['ws']]
    for part, f in [('окончание', lambda w: w[-3:] if len(w) >= 3 else w), ('начало', lambda w: w[:2])]:
        ca, cb = Counter(map(f, A)), Counter(map(f, B))
        top = sorted(set(ca) | set(cb), key=lambda k: -abs(ca[k] / len(A) - cb[k] / len(B)))[:10]
        print(f"  {part}: " + ', '.join(f"-{k} {ca[k] / len(A):.1%}/{cb[k] / len(B):.1%}" if part == 'окончание' else
                                         f"{k}- {ca[k] / len(A):.1%}/{cb[k] / len(B):.1%}" for k in top))
    # how much of the A/B word difference is carried by the 'edy' ending alone
    def strip(w): return w[:-3] + 'ey' if w.endswith('edy') else w
    freq = {w for w, n in Counter(A + B).items() if n >= 30}  # rare words are mostly sampling noise

    def tv(x, y):
        x = [w for w in x if w in freq]; y = [w for w in y if w in freq]
        cx, cy = Counter(x), Counter(y); return sum(abs(cx[k] / len(x) - cy[k] / len(y)) for k in set(cx) | set(cy)) / 2
    print(f"\n  частых слов (≥30): {len(freq)}")
    print(f"  расстояние между словарями A и B (доля частот, которую надо перенести): {tv(A, B):.2f}")
    print(f"  то же, если в B заменить -edy на -ey: {tv(A, [strip(w) for w in B]):.2f}")
    half = len(A) // 2
    print(f"  для сравнения: первая половина A против второй половины A: {tv(A[:half], A[half:]):.2f}; "
          f"B против B: {tv(B[:len(B) // 2], B[len(B) // 2:]):.2f}")
