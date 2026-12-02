"""Section 35. Were the plants laid out by bifolium? Herbal drawing features (Gheuens/Rapaport, data/drawings_gr.json)
against the page classes of section 32g (leaf, opening, bifolium, rest of the quire; pagerates_leaf.classifier).

Step 1: drawing similarity of a pair = Jaccard of the two feature sets (0 if both are empty); class value = mean over
pairs; null = feature sets permuted among the pages of a stratum; 95 % CI = bootstrap over leaves (as in
pagerates_leaf). Run for all features, for plant features and for manner features (lists fixed below, before the run).
Step 2: word similarity of a pair = sum over the 31 most frequent words of B1 / sum of D1 (pagecov terms, the per-pair
g1; the mean of per-word ratios failed the known-answer check);
OLS over pairs inside one quire and stratum: words ~ leaf + opening + bifolium [+ drawing Jaccard], quire pairs are
the base; 95 % CI = bootstrap over leaves (weights a*b). Known-answer texts: word weights driven by the drawing
features; a planted bifolium unrelated to the drawings. The real manuscript runs only with --real.
usage: python3 -I scripts/pagerates_drawings.py [--real] [--nboot N]"""
import json
import math
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_leaf as L

PLANT = {'α: no fruits or flowers', 'α: berries that have no added circles', 'α: two distinct leaf shapes',
         'α: two or more leaf clusters/clumps', 'α: pinwheel',
         'α: all leaves connect to one point, flowers or fruit above', 'α: everything is at the top of the stem',
         "β: 'grass'", "β: 'daisy in a cup'", 'β: broad many-fingered calyx',
         'β: leaves parallel and fused together on one stalk', 'β: all leaves point to one side'}
MANNER = {'α: stem-root line', 'α: veined leaves', 'α: flat-topped root', 'α: flower(s) seen from the side',
          'α: typical α calyx shape', 'α: stalk connects to leaf centre', 'α: feature interrupts the main stem',
          'α: unnatural connections', 'β: root platform'}
CLS = ['лист', 'разворот', 'двойной лист', 'тетрадь']


def load_feats(path='data/drawings_gr.json'):
    return {k: set(v) for k, v in json.load(open(path)).items() if not k.startswith('_')}


def herbal(pages, F):
    return [p for p in pages if p['key'][0] == 'H' and p['name'] in F]


def pair_list(T):
    byname = {p['name']: p for p in T.pages}
    cf = L.classifier(byname)
    out = []
    for si, s in enumerate(T.strata):
        for i in range(s['m']):
            for j in range(i + 1, s['m']):
                c = cf(s, i, j)
                if c in CLS:
                    out.append((si, i, j, c))
    return out


def jacc(a, b):
    u = a | b
    return len(a & b) / len(u) if u else 0.0


def boot_mults(T, rng):
    leaves = [[L.leaf_of(n) for n in s['names']] for s in T.strata]
    mult = []
    for lv in leaves:
        uniq = sorted(set(lv), key=str)
        cnt = defaultdict(int)
        for _ in range(len(uniq)):
            cnt[uniq[rng.randrange(len(uniq))]] += 1
        mult.append(cnt)
    return leaves, mult


def pw(leaves, mult, si, i, j):
    a, b = leaves[si][i], leaves[si][j]
    return mult[si][a] if a == b else mult[si][a] * mult[si][b]


q = lambda xs, p: sorted(xs)[min(len(xs) - 1, max(0, int(p * len(xs))))] if xs else float('nan')


# ---------- step 1 ----------

def step1(T, F, n_boot, n_perm, seed=3501):
    pairs = pair_list(T)
    print(f'\n== шаг 1: похожесть рисунков (Жаккар), пар: '
          + ', '.join(f'{c} {sum(1 for p in pairs if p[3] == c)}' for c in CLS))
    for lab, keep in (('все признаки', None), ('признаки растения', PLANT), ('признаки манеры', MANNER)):
        fs = [[(F[n] if keep is None else F[n] & keep) for n in s['names']] for s in T.strata]

        def cv(fs_, wt=lambda si, i, j: 1):
            acc = defaultdict(lambda: [0.0, 0.0])
            for si, i, j, c in pairs:
                w = wt(si, i, j)
                if w:
                    acc[c][0] += w * jacc(fs_[si][i], fs_[si][j]); acc[c][1] += w
            return {c: a / b for c, (a, b) in acc.items() if b}
        obs = cv(fs)
        rng = random.Random(seed)
        perm = defaultdict(list)
        for _ in range(n_perm):
            ps_ = []
            for s_f in fs:
                x = list(s_f); rng.shuffle(x); ps_.append(x)
            v = cv(ps_)
            for c in CLS:
                perm[c].append(v.get(c, float('nan')))
            perm['d'].append(v['двойной лист'] - v['тетрадь']); perm['l'].append(v['лист'] - v['тетрадь'])
        boot = defaultdict(list)
        for _ in range(n_boot):
            leaves, mult = boot_mults(T, rng)
            v = cv(fs, lambda si, i, j: pw(leaves, mult, si, i, j))
            boot['d'].append(v['двойной лист'] - v['тетрадь']); boot['l'].append(v['лист'] - v['тетрадь'])
        print(f'-- {lab}: ' + ', '.join(f'{c} {obs[c]:.3f} (перестановки {sum(perm[c]) / len(perm[c]):.3f})'
                                       for c in CLS))
        for k, name in (('l', 'лист − тетрадь'), ('d', 'двойной лист − тетрадь')):
            o = obs['лист' if k == 'l' else 'двойной лист'] - obs['тетрадь']
            p = (1 + sum(1 for x in perm[k] if x >= o)) / (1 + len(perm[k]))
            print(f'   {name:24s} {o:+.3f}  ДИ [{q(boot[k], .025):+.3f}…{q(boot[k], .975):+.3f}]  '
                  f'перестановки: ноль {sum(perm[k]) / len(perm[k]):+.3f}, p(≥) {p:.3f}')


# ---------- step 2 ----------

def word_sim(T, pairs, k=31):
    words = T.top(k)
    num = defaultdict(float); cnt = defaultdict(float)
    for w in words:
        vec = T.vec(w)
        for si, i, j, c in pairs:
            C, ys, ds = vec[si]
            if C < 2:
                continue
            s = T.strata[si]; N, ps = s['N'], s['ps']; fpc = (N - C) / (N - 1.0)
            d1 = C * (C - 1) * ps[i] * ps[j]
            if d1 > 0:
                num[(si, i, j)] += ds[i] * ds[j] + C * ps[i] * ps[j] * fpc; cnt[(si, i, j)] += d1
    return {key: num[key] / cnt[key] for key in num}


def wls(X, y, w):
    """Weighted least squares by normal equations (small p)."""
    p = len(X[0])
    A = [[0.0] * p for _ in range(p)]; b = [0.0] * p
    for xr, yr, wr in zip(X, y, w):
        if not wr:
            continue
        for a in range(p):
            b[a] += wr * xr[a] * yr
            for c in range(p):
                A[a][c] += wr * xr[a] * xr[c]
    # Gauss-Jordan
    M = [A[r] + [b[r]] for r in range(p)]
    for col in range(p):
        piv = max(range(col, p), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        if abs(M[col][col]) < 1e-12:
            return [float('nan')] * p
        for r in range(p):
            if r != col:
                f = M[r][col] / M[col][col]
                M[r] = [x - f * yv for x, yv in zip(M[r], M[col])]
    return [M[r][p] / M[r][r] for r in range(p)]


def step2(T, F, n_boot, label, seed=3502):
    pairs = pair_list(T)
    ws = word_sim(T, pairs)
    rows = [(si, i, j, c) for si, i, j, c in pairs if (si, i, j) in ws]
    y = [ws[(si, i, j)] for si, i, j, c in rows]
    J = [jacc(F[T.strata[si]['names'][i]], F[T.strata[si]['names'][j]]) for si, i, j, c in rows]
    X0 = [[1.0, c == 'лист', c == 'разворот', c == 'двойной лист'] for si, i, j, c in rows]
    X1 = [x + [jv] for x, jv in zip(X0, J)]
    one = [1] * len(rows)
    b0, b1 = wls(X0, y, one), wls(X1, y, one)
    rng = random.Random(seed)
    bs = defaultdict(list)
    for _ in range(n_boot):
        leaves, mult = boot_mults(T, rng)
        w = [pw(leaves, mult, si, i, j) for si, i, j, c in rows]
        c0, c1 = wls(X0, y, w), wls(X1, y, w)
        bs['d0'].append(c0[3]); bs['d1'].append(c1[3]); bs['J'].append(c1[4]); bs['l1'].append(c1[1])
        bs['drop'].append(c0[3] - c1[3])
    ci = lambda k: f'[{q(bs[k], .025):+.3f}…{q(bs[k], .975):+.3f}]'
    print(f'-- {label}: пар {len(rows)}')
    print(f'   без рисунков:  двойной лист {b0[3]:+.3f} {ci("d0")}, лист {b0[1]:+.3f}, разворот {b0[2]:+.3f}')
    print(f'   с рисунками:   двойной лист {b1[3]:+.3f} {ci("d1")}, лист {b1[1]:+.3f} {ci("l1")}, '
          f'рисунки (Жаккар) {b1[4]:+.3f} {ci("J")}')
    print(f'   падение коэффициента двойного листа {b0[3] - b1[3]:+.3f} {ci("drop")} '
          f'({(b0[3] - b1[3]) / b0[3] * 100 if b0[3] else float("nan"):.0f} %)')
    return b0, b1


def planted_by_drawing(pages, F, sd=0.5, seed=7):
    """Each page resampled from its stratum's vocabulary with weights c_w exp(sum_f X_{w,f} / sqrt(n_f)) over its
    drawing features f; X ~ N(0, sd^2) per word and feature (pages without features get X = 0)."""
    rng = random.Random(seed)
    by = defaultdict(list)
    for p in pages:
        by[p['key']].append(p)
    out = {}
    feats = sorted(set(x for v in F.values() for x in v))
    for k in sorted(by, key=str):
        cnt = defaultdict(int)
        for p in by[k]:
            for t in p['toks']:
                cnt[t] += 1
        vocab = sorted(cnt, key=lambda w: (-cnt[w], w))
        X = {f: [rng.gauss(0, sd) for _ in vocab] for f in feats}
        for p in by[k]:
            fs = sorted(F.get(p['name'], ()))
            e = [sum(X[f][a] for f in fs) / math.sqrt(len(fs)) if fs else 0.0 for a in range(len(vocab))]
            wts = [c * math.exp(x) for c, x in zip((cnt[w] for w in vocab), e)]
            out[p['name']] = dict(p, toks=rng.choices(vocab, weights=wts, k=len(p['toks'])))
    return [out[p['name']] for p in pages]


def main():
    args = sys.argv[1:]
    n_boot = int(args[args.index('--nboot') + 1]) if '--nboot' in args else 300
    F = load_feats()
    V = pc.voynich_pages()
    meta = {p['name']: p['meta'] for p in V}
    H = herbal(V, F)
    print(f'страниц гербария с разметкой и в слоях: {len(H)}')
    print('\n== шаг 2: проверки на известном ответе')
    step2(pc.Text(pc.shuffled(H, random.Random(5))), F, n_boot, 'перемешано (ожидание: всё около 0)')
    step2(pc.Text(planted_by_drawing(H, F)), F, n_boot, 'слова заданы рисунком (ожидание: рисунки > 0)')
    sheet = lambda p: (meta[p['name']].get('Q'), meta[p['name']].get('B'))
    step2(pc.Text(L.planted(H, sheet)), F, n_boot,
          'заложен двойной лист без связи с рисунком (ожидание: рисунки ≈ 0, двойной лист держится)')
    if '--real' in args:
        T = pc.Text(H)
        step1(T, F, n_boot, 1000)
        print('\n== шаг 2: рукопись')
        step2(T, F, n_boot, 'рукопись, раздел + язык')
        step2(pc.Text(herbal(pc.voynich_pages(key='slh'), F)), F, n_boot, 'рукопись, раздел + язык + писец')


if __name__ == '__main__':
    main()
