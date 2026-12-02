"""Section 37. Do the word families of section 36 rise and fall per bifolium one by one, or together in a few "modes"?
Is the main mode the Currier A-B axis inside a stratum?

Units: bifolia (Q, B) inside a stratum (section + language), pages >= 50 words; check: pages. For the 31 most frequent
narrow families (pagerates_family.narrow): z = (n - E) / sqrt(E), E = unit tokens x family share in the stratum.
Covariance of families over units, eigenvalues (Jacobi). Null: tokens shuffled within strata (parallel analysis,
eigenvalues matched by rank). Reported: number of components above the null's 95th percentile of the same rank;
share of the excess in the first two, sum_{k<=2}(l_k - null_k) / sum_k max(0, l_k - null_k).
A-B axis: log rate ratio of each family in herbal B vs herbal A; |r| with the loadings of the first component,
null = the same for the first component of the shuffled texts.
Known-answer texts (manuscript vocabulary, family weights planted per bifolium): two shared axes; every family on its
own; shuffled. The real manuscript runs only with --real.
usage: python3 -I scripts/pagerates_modes.py [--real] [--nshuf N]"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
from pagerates_family import narrow

K = 31


def jacobi_eig(A, tol=1e-12, max_sweeps=100):
    n = len(A)
    A = [row[:] for row in A]
    V = [[float(i == j) for j in range(n)] for i in range(n)]
    for _ in range(max_sweeps):
        off = sum(A[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off < tol:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(A[p][q]) < 1e-15:
                    continue
                th = (A[q][q] - A[p][p]) / (2 * A[p][q])
                t = (1 if th >= 0 else -1) / (abs(th) + math.sqrt(th * th + 1))
                c = 1 / math.sqrt(t * t + 1); s = t * c
                for k in range(n):
                    akp, akq = A[k][p], A[k][q]
                    A[k][p] = c * akp - s * akq; A[k][q] = s * akp + c * akq
                for k in range(n):
                    apk, aqk = A[p][k], A[q][k]
                    A[p][k] = c * apk - s * aqk; A[q][k] = s * apk + c * aqk
                for k in range(n):
                    vkp, vkq = V[k][p], V[k][q]
                    V[k][p] = c * vkp - s * vkq; V[k][q] = s * vkp + c * vkq
    ev = [A[i][i] for i in range(n)]
    order = sorted(range(n), key=lambda i: -ev[i])
    return [ev[i] for i in order], [[V[k][i] for k in range(n)] for i in order]


def families(pages):
    tot = Counter()
    for p in pages:
        if len(p['toks']) >= pc.MIN_PAGE_WORDS:
            for t in p['toks']:
                tot[narrow(t)] += 1
    return [f for f, _ in sorted(tot.items(), key=lambda x: (-x[1], x[0]))[:K]]


def unit_key(p, meta, level):
    return p['name'] if level == 'page' else (meta[p['name']].get('Q'), meta[p['name']].get('B'))


def zmatrix(pages, fams, meta, level):
    by = defaultdict(list)
    for p in pages:
        if len(p['toks']) >= pc.MIN_PAGE_WORDS:
            by[p['key']].append(p)
    rows = []
    for k in sorted(by, key=str):
        units = defaultdict(Counter)
        for p in by[k]:
            units[unit_key(p, meta, level)].update(narrow(t) for t in p['toks'])
        if len(units) < 2:
            continue
        tot = Counter()
        for c in units.values():
            tot.update(c)
        N = sum(tot.values())
        for u in sorted(units, key=str):
            n_u = sum(units[u].values())
            row = []
            for f in fams:
                E = n_u * tot[f] / N
                row.append((units[u][f] - E) / math.sqrt(E) if E > 0 else 0.0)
            rows.append(row)
    return rows


def cov(rows):
    n, m = len(rows), len(rows[0])
    return [[sum(r[a] * r[b] for r in rows) / n for b in range(m)] for a in range(m)]


def ab_axis(V, fams):
    a, b = Counter(), Counter()
    for p in V:
        if p['key'][0] == 'H':
            (a if p['key'][1] == 'A' else b).update(narrow(t) for t in p['toks'])
    na, nb = sum(a.values()), sum(b.values())
    return [math.log((b[f] + 0.5) / nb) - math.log((a[f] + 0.5) / na) for f in fams]


def corr(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def analyse(pages, V, meta, level, n_shuf, label, axis=None, fams=None, show=False, seed=3701):
    fams = fams or families(V)
    ev, vec = jacobi_eig(cov(zmatrix(pages, fams, meta, level)))
    rng = random.Random(seed)
    null, null_r = [], []
    for _ in range(n_shuf):
        e0, v0 = jacobi_eig(cov(zmatrix(pc.shuffled(pages, rng), fams, meta, level)))
        null.append(e0)
        if axis:
            null_r.append(abs(corr(v0[0], axis)))
    mean0 = [sum(e[k] for e in null) / len(null) for k in range(K)]
    p95 = [sorted(e[k] for e in null)[int(.95 * len(null))] for k in range(K)]
    n_sig = 0
    for k in range(K):
        if ev[k] > p95[k]:
            n_sig += 1
        else:
            break
    exc = [max(0.0, ev[k] - mean0[k]) for k in range(K)]
    share2 = sum(exc[:2]) / sum(exc) if sum(exc) > 0 else float('nan')
    n_units = len(zmatrix(pages, fams, meta, level))
    print(f'-- {label}: единиц {n_units}; λ1..4 {", ".join(f"{x:.2f}" for x in ev[:4])} '
          f'(ноль {", ".join(f"{x:.2f}" for x in mean0[:4])}); значимых компонент {n_sig}; '
          f'доля избытка в двух первых {share2:.2f}; избыток всего {sum(exc):.2f}')
    out = dict(n_sig=n_sig, share2=share2, ev=ev, vec=vec, fams=fams)
    if axis:
        r = corr(vec[0], axis)
        p = (1 + sum(1 for x in null_r if x >= abs(r))) / (1 + len(null_r))
        r2 = corr(vec[1], axis)
        print(f'   ось A–B: r с 1-й компонентой {r:+.2f} (ноль: 95 % {sorted(null_r)[int(.95 * len(null_r))]:.2f}, '
              f'p {p:.3f}); r со 2-й {r2:+.2f}')
        out['r'] = r
    if show:
        for k in range(2):
            ld = sorted(zip(vec[k], fams))
            print(f'   компонента {k + 1}: минус — {", ".join(f for _, f in ld[:6])}; '
                  f'плюс — {", ".join(f for _, f in ld[::-1][:6])}')
    return out


def planted(V, meta, mode, sd=0.5, seed=13):
    """Family weights per bifolium (and stratum): 'two' = a1 M1_F + a2 M2_F (M ~ N(0,1) per family, shared by all
    strata; a ~ N(0, sd^2 / 2)); 'own' = N(0, sd^2) per family and bifolium."""
    rng = random.Random(seed)
    fams_all = sorted(set(narrow(t) for p in V for t in p['toks']))
    M = [{f: rng.gauss(0, 1) for f in fams_all} for _ in range(2)]
    by = defaultdict(list)
    for p in V:
        by[p['key']].append(p)
    out = {}
    for k in sorted(by, key=str):
        cnt = Counter(t for p in by[k] for t in p['toks'])
        vocab = sorted(cnt, key=lambda w: (-cnt[w], w))
        fw = [narrow(w) for w in vocab]
        G = {}
        for p in by[k]:
            g = unit_key(p, meta, 'sheet')
            if g not in G:
                if mode == 'two':
                    a = [rng.gauss(0, sd / math.sqrt(2)) for _ in range(2)]
                    X = {f: a[0] * M[0][f] + a[1] * M[1][f] for f in set(fw)}
                else:
                    X = {f: rng.gauss(0, sd) for f in sorted(set(fw))}
                G[g] = [cnt[w] * math.exp(X[f]) for w, f in zip(vocab, fw)]
            out[p['name']] = dict(p, toks=rng.choices(vocab, weights=G[g], k=len(p['toks'])))
    return [out[p['name']] for p in V]


def main():
    args = sys.argv[1:]
    n_shuf = int(args[args.index('--nshuf') + 1]) if '--nshuf' in args else 200
    V = pc.voynich_pages()
    meta = {p['name']: p['meta'] for p in V}
    fams = families(V)
    print('== проверки на известном ответе (двойные листы)')
    analyse(pc.shuffled(V, random.Random(5)), V, meta, 'sheet', n_shuf, 'перемешано (ожидание: 0 компонент)', fams=fams)
    for sd in (0.5, 0.2, 0.1):
        for s in (13, 14, 15):
            analyse(planted(V, meta, 'two', sd=sd, seed=s), V, meta, 'sheet', n_shuf,
                    f'два режима, σ {sd}, зерно {s} (ожидание: доля ≥ 0,6)', fams=fams)
            analyse(planted(V, meta, 'own', sd=sd, seed=s), V, meta, 'sheet', n_shuf,
                    f'каждая семья сама по себе, σ {sd}, зерно {s} (ожидание: доля < 0,4)', fams=fams)
    if '--real' in args:
        axis = ab_axis(V, fams)
        print('\n== рукопись')
        analyse(V, V, meta, 'sheet', n_shuf, 'рукопись, двойные листы', axis=axis, fams=fams, show=True)
        analyse(V, V, meta, 'page', n_shuf, 'рукопись, страницы', axis=axis, fams=fams, show=True)
        Vh = pc.voynich_pages(key='slh')
        analyse(Vh, V, meta, 'sheet', n_shuf, 'рукопись, двойные листы, слои + писец', axis=axis, fams=fams)


if __name__ == '__main__':
    main()
