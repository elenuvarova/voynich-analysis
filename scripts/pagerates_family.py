"""Section 36. Does the bifolium correlation of frequent words live in the choice of a word inside its "family" of
look-alike words, or in the rate of the family as a whole?

Families (fixed before the run): narrow - drop initial q, gallows t p f -> k, benches -> cth, sh -> ch, e-runs -> e;
broad - narrow + i-runs -> i, a -> o, final l m n -> r, -dy -> -y.
Page pairs inside a stratum (section + language) are classed as in pagerates_leaf (leaf, opening, bifolium, rest of
the quire). Per unit and pair: (B, D); class value = median over units of sum B / sum D; 95 % CI = bootstrap over
leaves (pair weights a*b, as pagerates_leaf).
  family rate:  units = the 31 most frequent families, B = d_i d_j + C p_i p_j fpc, D = C (C-1) p_i p_j (pagecov g1).
  choice:       units = words with 50+ tokens in families with 2+ such words; e_i = n_wi - n_Fi pi_w (pi_w = share of
                w in F in the stratum, M = family tokens in the stratum); B = e_i e_j + n_Fi n_Fj pi (1-pi) / (M-1)
                (exact hypergeometric correction: null mean 0 when words are shuffled inside the family),
                D = n_Fi n_Fj pi (1-pi).
Known-answer texts: shuffled; family rate planted per bifolium; choice inside the family planted per bifolium with the
family mass kept. The real manuscript runs only with --real.
usage: python3 -I scripts/pagerates_family.py [--real] [--nboot N]"""
import math
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_leaf as L


def narrow(w):
    w = re.sub('^q', '', w); w = re.sub('c[kpf]h', 'cth', w); w = re.sub('[tpf]', 'k', w)
    return re.sub('e+', 'e', w.replace('sh', 'ch'))


def broad(w):
    w = re.sub('i+', 'i', narrow(w)).replace('a', 'o')
    return re.sub('dy$', 'y', re.sub('[lmn]$', 'r', w))


CLS = ['лист', 'разворот', 'двойной лист', 'тетрадь']
CONTR = [('двойной лист', 'тетрадь'), ('лист', 'тетрадь'), ('разворот', 'тетрадь')]
q = lambda xs, p: sorted(xs)[min(len(xs) - 1, max(0, int(p * len(xs))))] if xs else float('nan')


def pairs_of(T):
    cf = L.classifier({p['name']: p for p in T.pages})
    out = []
    for si, s in enumerate(T.strata):
        for i in range(s['m']):
            for j in range(i + 1, s['m']):
                c = cf(s, i, j)
                if c in CLS:
                    out.append((si, i, j, c))
    return out


def family_terms(T, fam, pairs, k=31):
    """unit -> list of (B, D) aligned with pairs, for the k most frequent families."""
    ftot = Counter()
    for u, c in T.tot.items():
        ftot[fam(u)] += c
    units = [f for f, _ in sorted(ftot.items(), key=lambda x: (-x[1], x[0]))[:k]]
    cnt = [[Counter() for _ in s['cnt']] for s in T.strata]
    for si, s in enumerate(T.strata):
        for pi_, c in enumerate(s['cnt']):
            for u, n in c.items():
                cnt[si][pi_][fam(u)] += n
    out = {}
    for f in units:
        rows = []
        per = []
        for si, s in enumerate(T.strata):
            ys = [c[f] for c in cnt[si]]
            C = sum(ys)
            per.append((C, [y - C * p for y, p in zip(ys, s['ps'])]))
        for si, i, j, c in pairs:
            C, ds = per[si]
            s = T.strata[si]
            if C < 2:
                rows.append((0.0, 0.0)); continue
            N, ps = s['N'], s['ps']; fpc = (N - C) / (N - 1.0)
            rows.append((ds[i] * ds[j] + C * ps[i] * ps[j] * fpc, C * (C - 1) * ps[i] * ps[j]))
        out[f] = rows
    return out


def choice_terms(T, fam, pairs, min_tok=50):
    by = defaultdict(list)
    for u, c in T.tot.items():
        if c >= min_tok:
            by[fam(u)].append(u)
    words = sorted(w for f, ws in by.items() if len(ws) >= 2 for w in ws)
    members = defaultdict(list)
    for u in T.tot:
        members[fam(u)].append(u)
    out = {}
    for w in words:
        F = fam(w)
        per = []
        for s in T.strata:
            nF = [sum(c[v] for v in members[F]) for c in s['cnt']]
            nw = [c[w] for c in s['cnt']]
            M, K = sum(nF), sum(nw)
            pi = K / M if M else 0.0
            per.append((M, pi, nF, [a - b * pi for a, b in zip(nw, nF)]))
        rows = []
        for si, i, j, c in pairs:
            M, pi, nF, e = per[si]
            v = pi * (1 - pi)
            if M < 2 or v == 0:
                rows.append((0.0, 0.0)); continue
            rows.append((e[i] * e[j] + nF[i] * nF[j] * v / (M - 1), nF[i] * nF[j] * v))
        out[w] = rows
    return out


def class_vals(terms, pairs, wts):
    vals = defaultdict(list)
    for u, rows in terms.items():
        acc = defaultdict(lambda: [0.0, 0.0])
        for (si, i, j, c), (b, d), w in zip(pairs, rows, wts):
            if w and d:
                acc[c][0] += w * b; acc[c][1] += w * d
        for c, (b, d) in acc.items():
            if d > 0:
                vals[c].append(b / d)
    return {c: statistics.median(v) for c, v in vals.items() if v}


def analyse(pages, fam, n_boot, label, seed=3601):
    T = pc.Text(pages)
    pairs = pairs_of(T)
    leaves = [[L.leaf_of(n) for n in s['names']] for s in T.strata]
    terms = {'частота семьи': family_terms(T, fam, pairs), 'выбор внутри семьи': choice_terms(T, fam, pairs)}
    obs = {k: class_vals(t, pairs, [1] * len(pairs)) for k, t in terms.items()}
    rng = random.Random(seed)
    boot = defaultdict(list)
    for _ in range(n_boot):
        mult = []
        for lv in leaves:
            uniq = sorted(set(lv), key=str)
            cnt = defaultdict(int)
            for _k in range(len(uniq)):
                cnt[uniq[rng.randrange(len(uniq))]] += 1
            mult.append(cnt)
        wts = []
        for si, i, j, c in pairs:
            a, b = leaves[si][i], leaves[si][j]
            wts.append(mult[si][a] if a == b else mult[si][a] * mult[si][b])
        for k, t in terms.items():
            v = class_vals(t, pairs, wts)
            for a, b in CONTR:
                if a in v and b in v:
                    boot[(k, a, b)].append(v[a] - v[b])
    print(f'\n-- {label}: пар ' + ', '.join(f'{c} {sum(1 for p in pairs if p[3] == c)}' for c in CLS))
    res = {}
    for k in terms:
        o = obs[k]
        print(f'   {k} ({len(terms[k])} ед.): ' + ', '.join(f'{c} {o.get(c, float("nan")):+.3f}' for c in CLS))
        for a, b in CONTR:
            if a not in o or b not in o:
                continue
            xs = boot[(k, a, b)]
            d = o[a] - o[b]
            res[(k, a, b)] = (d, q(xs, .025), q(xs, .975))
            print(f'      {a + " − " + b:24s} {d:+.3f} [{q(xs, .025):+.3f}…{q(xs, .975):+.3f}]')
    return res


def planted(pages, fam, unit, mode, sd=0.5, seed=11):
    """mode 'rate': weights c_w exp(X_{F(w), g}); mode 'choice': c_w exp(Y_{w, g}) renormalised so that every family
    keeps its stratum mass c_F in every group g."""
    rng = random.Random(seed)
    by = defaultdict(list)
    for p in pages:
        by[p['key']].append(p)
    out = {}
    for k in sorted(by, key=str):
        cnt = Counter(t for p in by[k] for t in p['toks'])
        vocab = sorted(cnt, key=lambda w: (-cnt[w], w))
        fams = [fam(w) for w in vocab]
        cF = Counter()
        for w, f in zip(vocab, fams):
            cF[f] += cnt[w]
        G = {}
        for p in by[k]:
            g = unit(p)
            if g not in G:
                if mode == 'rate':
                    X = {f: rng.gauss(0, sd) for f in sorted(cF)}
                    G[g] = [cnt[w] * math.exp(X[f]) for w, f in zip(vocab, fams)]
                else:
                    raw = [cnt[w] * math.exp(rng.gauss(0, sd)) for w in vocab]
                    s = Counter()
                    for r, f in zip(raw, fams):
                        s[f] += r
                    G[g] = [r * cF[f] / s[f] for r, f in zip(raw, fams)]
            out[(k, p['name'])] = dict(p, toks=rng.choices(vocab, weights=G[g], k=len(p['toks'])))
    return [out[(p['key'], p['name'])] for p in pages]


def main():
    args = sys.argv[1:]
    n_boot = int(args[args.index('--nboot') + 1]) if '--nboot' in args else 300
    V = pc.voynich_pages()
    meta = {p['name']: p['meta'] for p in V}
    sheet = lambda p: (meta[p['name']].get('Q'), meta[p['name']].get('B'))
    print('== проверки на известном ответе (узкие семьи, σ 0,5)')
    analyse(pc.shuffled(V, random.Random(5)), narrow, n_boot, 'перемешано (ожидание: всё 0)')
    analyse(planted(V, narrow, sheet, 'rate'), narrow, n_boot,
            'заложена частота семьи по двойному листу (ожидание: частота > 0, выбор ≈ 0)')
    analyse(planted(V, narrow, sheet, 'choice'), narrow, n_boot,
            'заложен выбор внутри семьи по двойному листу (ожидание: выбор > 0, частота ≈ 0)')
    if '--real' in args:
        print('\n== рукопись')
        analyse(V, narrow, n_boot, 'рукопись, узкие семьи, раздел + язык')
        analyse(pc.voynich_pages(key='slh'), narrow, n_boot, 'рукопись, узкие семьи, раздел + язык + писец')
        analyse(V, broad, n_boot, 'рукопись, широкие семьи, раздел + язык')


if __name__ == '__main__':
    main()
