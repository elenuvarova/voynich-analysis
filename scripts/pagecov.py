"""Section 32 library: how unit rates vary over pages, alone and together, with exact random-allocation corrections.

Same setting and notation as scripts/pagerates.py. A text is a list of pages in book order, each page a dict
(key = stratum, toks = tokens, name, meta); pages shorter than MIN_PAGE_WORDS are dropped, strata need >= 2 pages.
Inside stratum s: page lengths n_t, N = sum n_t, p_t = n_t / N; unit u has page counts Y_{u,t}, total C_u, and
deviations d_{u,t} = Y_{u,t} - C_u p_t. Under random allocation of the stratum's tokens to its pages
(multivariate hypergeometric) every moment below has expectation exactly 0.

  self, same page     B0_uu = sum_t [ d_u,t^2 - Y_u,t (1 - p_t) (N - C_u) / (N - 1) ]      D0_uu = C_u (C_u - 1) sum_t p_t^2
  self, page pairs A  B1_uu = sum_A [ d_u,i d_u,j + C_u p_i p_j (N - C_u) / (N - 1) ]       D1_uu = C_u (C_u - 1) sum_A p_i p_j
  cross, same page    B0_uv = sum_t [ d_u,t d_v,t + (Y_u,t C_v + Y_v,t C_u) (1 - p_t) / (2 (N - 1)) ]   D0_uv = C_u C_v sum_t p_t^2
  cross, page pairs   B1_uv = sum_A [ (d_u,i d_v,j + d_v,i d_u,j) / 2 - C_u C_v p_i p_j / (N - 1) ]      D1_uv = C_u C_v sum_A p_i p_j

g = sum_s B / sum_s D. Self moments use strata with C_u >= 2 (as pagerates.py, so g0_uu equals its g0_w exactly);
cross moments use every stratum (terms vanish when C_u or C_v is 0). Under the log-normal model of pagerates.py
g0_uu ~ exp(sigma_u^2) - 1 and g0_uv ~ exp(cov(X_u, X_v)) - 1, so r_uv = g0_uv / sqrt(g0_uu g0_vv) is a correlation
of log-rates; classes of pairs are pooled as ratios of sums (weights D0_uv, i.e. roughly inverse null variance).
Merge identity: with all strata kept, g0 of the merged unit u+v = (B_uu + B_vv + 2 B_uv) / (D_uu + D_vv + 2 D_uv).

Flat units: a unit is called flat when its g0 is within 2 null SDs of zero, the SD taken from >= 200 shuffles of
tokens within strata (sections 30b and 31 used sigma < 0.2, which most words pass even in a shuffled text).

usage: python3 -I scripts/pagecov.py --selftest [pages.json latin.words]
"""
import math
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy

MIN_PAGE_WORDS = 50
GLYPH = re.compile(r'cth|ckh|cph|cfh|ch|sh|.')


def glyphs(w):
    """EVA word -> glyphs; bench gallows and ch/sh count as one glyph."""
    return GLYPH.findall(w)


# ---------- texts ----------

def voynich_pages(path='data/pages.json', key='sl', inner=False):
    """Paragraph text of the manuscript as pages. key: 'sl' section+language (sections 30-31), 'slh' + hand.
    inner: drop the first and last word of every line (line-edge rules, section 30b)."""
    P = voy.load(path)
    meta = {p['page']: p['meta'] for p in P}
    pg, order, k = defaultdict(list), [], {}
    for l in voy.lines(P):
        if l['page'] not in pg:
            order.append(l['page'])
        ws = l['words']
        if inner:
            ws = ws[1:-1] if len(ws) >= 3 else []
        pg[l['page']] += ws
        k[l['page']] = (l['section'], l['lang']) + ((l['hand'],) if key == 'slh' else ())
    return [dict(key=k[p], toks=pg[p], name=p, meta=meta[p]) for p in order]


def prose_pages(words, per=300, key='X'):
    """A flat token list cut into pages of `per` tokens (as burst.chop: a last page shorter than per/2 is dropped)."""
    return [dict(key=key, toks=words[i:i + per], name=f'p{i // per}', meta={})
            for i in range(0, len(words), per) if len(words[i:i + per]) >= per // 2]


def mapped(pages, f):
    """Same pages with every token replaced by f(token) (f may return None to drop it)."""
    out = []
    for p in pages:
        ts = [f(t) for t in p['toks']]
        out.append(dict(p, toks=[t for t in ts if t is not None]))
    return out


def shuffled(pages, rng):
    """Tokens shuffled within strata, page lengths kept (the null of every statistic here)."""
    pools = defaultdict(list)
    for p in pages:
        pools[p['key']].extend(p['toks'])
    for k in sorted(pools, key=str):
        rng.shuffle(pools[k])
    it = {k: iter(v) for k, v in pools.items()}
    return [dict(p, toks=[next(it[p['key']]) for _ in p['toks']]) for p in pages]


# ---------- strata ----------

class Text:
    """Counts of a text organised by strata, as pagerates.organize_strata (adjacent pairs = consecutive pages of a
    stratum in book order)."""

    def __init__(self, pages, min_words=MIN_PAGE_WORDS):
        kept = [p for p in pages if len(p['toks']) >= min_words]
        self.pages = kept
        self.tot = Counter(t for p in kept for t in p['toks'])   # frequency bins use every kept page (as pagerates)
        by = defaultdict(list)
        for p in kept:
            by[p['key']].append(p)
        self.strata = []
        for k in sorted(by, key=str):
            ps_ = by[k]
            if len(ps_) < 2:
                continue
            lens = [len(p['toks']) for p in ps_]
            N = sum(lens)
            ps = [n / N for n in lens]
            self.strata.append(dict(key=k, pages=ps_, names=[p['name'] for p in ps_], m=len(ps_), N=N, ps=ps,
                                    sp2=sum(x * x for x in ps), cnt=[Counter(p['toks']) for p in ps_],
                                    adj=[(i, i + 1) for i in range(len(ps_) - 1)]))

    def top(self, k=31):
        return [u for u, _ in sorted(self.tot.items(), key=lambda x: (-x[1], x[0]))[:k]]

    def band(self, lo, hi=10 ** 9):
        return sorted(u for u, c in self.tot.items() if lo <= c <= hi)

    def vec(self, u):
        """Per stratum (C, Y list, d list) for unit u."""
        out = []
        for s in self.strata:
            ys = [c[u] for c in s['cnt']]
            C = sum(ys)
            out.append((C, ys, [y - C * p for y, p in zip(ys, s['ps'])]))
        return out

    # --- moments ---
    def self_m(self, u, pairs=None, min_c=2, vec=None):
        """(B0, D0, B1, D1) of unit u summed over strata. pairs: None = adjacent pages, or a function stratum -> list
        of (i, j) index pairs (any pairs, i != j)."""
        vec = vec or self.vec(u)
        B0 = D0 = B1 = D1 = 0.0
        for s, (C, ys, ds) in zip(self.strata, vec):
            if C < min_c or C == 0:
                continue
            N, ps = s['N'], s['ps']
            fpc = (N - C) / (N - 1.0)
            B0 += sum(d * d - y * (1.0 - p) * fpc for d, y, p in zip(ds, ys, ps))
            D0 += C * (C - 1) * s['sp2']
            for i, j in (s['adj'] if pairs is None else pairs(s)):
                B1 += ds[i] * ds[j] + C * ps[i] * ps[j] * fpc
                D1 += C * (C - 1) * ps[i] * ps[j]
        return B0, D0, B1, D1

    def cross_m(self, vu, vv, pairs=None):
        """(B0, D0, B1, D1) of the pair (u, v), u != v, from their vectors."""
        B0 = D0 = B1 = D1 = 0.0
        for s, (Cu, yu, du), (Cv, yv, dv) in zip(self.strata, vu, vv):
            if Cu == 0 or Cv == 0:
                continue
            N, ps = s['N'], s['ps']
            B0 += sum(a * b for a, b in zip(du, dv)) + sum((y1 * Cv + y2 * Cu) * (1.0 - p)
                                                           for y1, y2, p in zip(yu, yv, ps)) / (2.0 * (N - 1.0))
            D0 += Cu * Cv * s['sp2']
            for i, j in (s['adj'] if pairs is None else pairs(s)):
                B1 += 0.5 * (du[i] * dv[j] + dv[i] * du[j]) - Cu * Cv * ps[i] * ps[j] / (N - 1.0)
                D1 += Cu * Cv * ps[i] * ps[j]
        return B0, D0, B1, D1

    def g0(self, u, min_c=2):
        B0, D0, _, _ = self.self_m(u, min_c=min_c)
        return B0 / D0 if D0 > 0 else float('nan')

    def g0_null_sd(self, u):
        """Poisson approximation of the null SD of g0_uu: sqrt(2 sum C^2 sp2) / sum C (C-1) sp2."""
        num = den = 0.0
        for s, (C, _, _) in zip(self.strata, self.vec(u)):
            if C >= 2:
                num += 2.0 * C * C * s['sp2']; den += C * (C - 1) * s['sp2']
        return math.sqrt(num) / den if den > 0 else float('nan')


def sigma_of(g):
    """Log-normal reading of a moment ratio: sqrt(log(1 + g)) (0 when g <= 0); no finite-stratum adjustment."""
    return math.sqrt(math.log(1.0 + g)) if g > 0 else 0.0


# ---------- flat units ----------

def flat_table(pages, units=None, k=31, n_shuf=200, seed=3201, min_words=MIN_PAGE_WORDS):
    """For the k most frequent units (or `units`): count, g0, null mean and SD of g0 over n_shuf shuffles within
    strata, z = (g0 - mean) / SD, sigma = sqrt(log(1+g0)). Returns (rows, n_flat) with flat = z < 2."""
    T = Text(pages, min_words)
    units = units or T.top(k)
    obs = {u: T.g0(u) for u in units}
    null = defaultdict(list)
    rng = random.Random(seed)
    for _ in range(n_shuf):
        Ts = Text(shuffled(T.pages, rng), min_words)
        for u in units:
            null[u].append(Ts.g0(u))
    rows = []
    for u in units:
        xs = [x for x in null[u] if math.isfinite(x)]
        mu = statistics.mean(xs); sd = statistics.pstdev(xs) or float('nan')
        z = (obs[u] - mu) / sd
        rows.append(dict(u=u, n=T.tot[u], g0=obs[u], mu=mu, sd=sd, z=z, sig=sigma_of(obs[u]), flat=z < 2.0))
    return rows, sum(r['flat'] for r in rows)


# ---------- page-pair classes (leaf, opening, sheet) ----------

def folio(name):
    """'f12v' -> (12, 'v', ''); foldout panels 'f67r1' -> (67, 'r', '1'); None if not a folio name."""
    m = re.fullmatch(r'f(\d+)([rv])(\d*)', name)
    return (int(m.group(1)), m.group(2), m.group(3)) if m else None


def class_moments(T, units, classify):
    """Per unit and pair class: (B1, D1) summed over strata, for every within-stratum page pair (i < j) whose class
    classify(stratum, i, j) is not None."""
    cls = {}
    for s in T.strata:
        for i in range(s['m']):
            for j in range(i + 1, s['m']):
                c = classify(s, i, j)
                if c is not None:
                    cls.setdefault(id(s), []).append((i, j, c))
    out = {}
    for u in units:
        acc = defaultdict(lambda: [0.0, 0.0])
        for s, (C, ys, ds) in zip(T.strata, T.vec(u)):
            if C < 2:
                continue
            N, ps = s['N'], s['ps']; fpc = (N - C) / (N - 1.0)
            for i, j, c in cls.get(id(s), []):
                acc[c][0] += ds[i] * ds[j] + C * ps[i] * ps[j] * fpc
                acc[c][1] += C * (C - 1) * ps[i] * ps[j]
        out[u] = dict(acc)
    return out


# ---------- self-tests ----------

def _latin_pages(path, n=35000):
    return prose_pages(open(path, encoding='utf-8').read().split()[:n])


def selftest(p_voy='data/pages.json', p_lat='data/ref/latin.words'):
    import pagerates as pr
    ok = True

    def check(name, cond, detail=''):
        nonlocal ok
        ok &= bool(cond)
        print(f"  [{'ok' if cond else 'FAIL'}] {name} {detail}")

    print('== 1. совпадение с pagerates.py')
    V = voynich_pages(p_voy)
    lat = _latin_pages(p_lat)
    for name, pages in [('Войнич', V), ('Цезарь', lat)]:
        res = pr.analyze_corpus([(p['key'], p['toks']) for p in pages], n_boot=0)
        T = Text(pages)
        for b in ('50-149', '150+'):
            pw = res['bins'][b]['per_word']
            dif0 = max(abs(T.g0(w) - g0) for w, _, _, _, g0, _ in pw)
            dif1 = 0.0
            for w, _, _, _, _, g1 in pw:
                _, _, B1, D1 = T.self_m(w)
                dif1 = max(dif1, abs(B1 / D1 - g1))
            check(f'{name} {b}: g0 и g1 каждого слова', dif0 < 1e-12 and dif1 < 1e-12,
                  f'(слов {len(pw)}, расхождение {max(dif0, dif1):.1e})')
        if name == 'Войнич':
            mg1 = statistics.median(T.self_m(w)[2] / T.self_m(w)[3] for w in T.band(150))
            check('Войнич 150+: медиана g1 соседних страниц = 0,1053 (раздел 30б)', abs(mg1 - 0.1053) < 5e-4,
                  f'({mg1:.4f})')

    print('== 2. тождество слияния (все слои, min_c=0)')
    T = Text(lat)
    for u, v in [('in', 'et'), ('caesar', 'caesaris'), ('hostes', 'hostium')]:
        vu, vv = T.vec(u), T.vec(v)
        Buu, Duu, _, _ = T.self_m(u, min_c=0, vec=vu); Bvv, Dvv, _, _ = T.self_m(v, min_c=0, vec=vv)
        Buv, Duv, _, _ = T.cross_m(vu, vv)
        Tm = Text(mapped(lat, lambda t: u if t == v else t))
        Bm, Dm, _, _ = Tm.self_m(u, min_c=0)
        lhs = (Buu + Bvv + 2 * Buv) / (Duu + Dvv + 2 * Duv)
        check(f'{u}+{v}', abs(lhs - Bm / Dm) < 1e-9, f'({lhs:.6f} / {Bm / Dm:.6f})')

    print('== 3. нулевая гипотеза: перемешанная рукопись, 200 зёрен')
    T = Text(V)
    top = T.top(12)
    pairs = [(top[i], top[j]) for i in range(len(top)) for j in range(i + 1, len(top))][:30]
    rng = random.Random(7)
    acc_self, acc_cross, acc_adj = [], [], []
    for _ in range(200):
        Ts = Text(shuffled(V, rng))
        vecs = {u: Ts.vec(u) for u in top}
        acc_self.append(statistics.mean(Ts.self_m(u, vec=vecs[u])[0] / Ts.self_m(u, vec=vecs[u])[1] for u in top))
        cs = [Ts.cross_m(vecs[a], vecs[b]) for a, b in pairs]
        acc_cross.append(sum(c[0] for c in cs) / sum(c[1] for c in cs))
        acc_adj.append(sum(c[2] for c in cs) / sum(c[3] for c in cs))
    for name, xs in [('g0 своих', acc_self), ('g0 пар', acc_cross), ('g1 пар', acc_adj)]:
        mu, sd = statistics.mean(xs), statistics.pstdev(xs)
        check(f'{name}: среднее 0', abs(mu) < 3 * sd / math.sqrt(len(xs)), f'({mu:+.5f} ± {sd / math.sqrt(len(xs)):.5f})')

    print('== 4. разброс g0 при нуле: приближение Пуассона против перемешиваний (Войнич, 31 слово)')
    rows, nflat = flat_table(V, n_shuf=200)
    rat = [r['sd'] / Text(V).g0_null_sd(r['u']) for r in rows]
    print(f'     SD по перемешиваниям / SD Пуассона: медиана {statistics.median(rat):.2f}, '
          f'размах {min(rat):.2f}–{max(rat):.2f}; ровных (z < 2): {nflat} из {len(rows)}')
    return ok


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if '--selftest' in sys.argv:
        good = selftest(*a)
        print('ИТОГ:', 'все проверки пройдены' if good else 'ЕСТЬ ОШИБКИ')
        sys.exit(0 if good else 1)
    print(__doc__)
