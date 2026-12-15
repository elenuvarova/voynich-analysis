"""Section 162: can the many weak rules of word order (161) be reduced to a few simple ones?

Question put to a model: two words of one page with the same place in the line and the same first and last glyphs; which of the two
arrangements is the real one? p = logistic(weights x (features of the real arrangement - features of the swapped one)). Gain = mean
log2(2p) in bits per question on bifolia the model has not seen; a coin gives 0.
FEW(k)  k simple rules, one weight each, picked one by one on the training bifolia from a pool written beforehand: "the left word has
        property X and the right word has property Y" (contents, length, the two glyphs at the space) and rules of likeness
        (same gallows, same glyph across the space, close lengths and so on)
FEW     k of at most 5, the number chosen inside the training part (0 allowed); MANY = the same with at most 40
FULL    all the features of 161 at once (thousands of weights with a penalty chosen inside the training part)
Q = FEW / max(FULL, MANY).
Four random halvings of the bifolia, each used both ways. LINE = the same gain on questions where both words stand in one line:
crowding of like words in lines cannot help there.

usage: python3 -I scripts/few_rules.py --gates | --real"""
import multiprocessing
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_parts as O
import order_places as P

SPLITS, PARTNERS, STEPS, K, RIDGE = 4, 4, 40, 5, 60
GAL = {'k', 't', 'p', 'f', 'ckh', 'cth', 'cph', 'cfh'}
BENCH = {'ch', 'sh'}


def props(g):
    """Properties of a word that do not depend on its side."""
    s = set(g)
    p = {f'есть {x}' for x in ('k', 't', 'ch', 'sh', 'e', 'i', 'a', 'o', 'd', 'l', 'r') if x in s}
    for name, c in (('есть p/f', {'p', 'f'}), ('есть виселица', GAL), ('есть cXh', GAL - set('ktpf')), ('есть скамья', BENCH)):
        if s & c:
            p.add(name)
    if any(x == y == 'e' for x, y in zip(g, g[1:])):
        p.add('есть ee')
    n = len(g)
    return p | ({'длинное'} if n >= 6 else set()) | ({'короткое'} if n <= 3 else set()) | ({'чётное'} if n % 2 == 0 else set())


def simple(a, b):
    """Simple rules that hold for the neighbours a b (glyph lists): {name: value}."""
    left = {f'A {x}' for x in props(a)} | {f'A ..{a[-1]}'} | ({f'A ..{a[-2]}?'} if len(a) > 1 else {'A один знак'})
    right = {f'B {x}' for x in props(b)} | {f'B {b[0]}..'} | ({f'B ?{b[1]}..'} if len(b) > 1 else {'B один знак'})
    r = {f'{x} + {y}': 1 for x in sorted(left) for y in sorted(right)}   # sorted: the same numbering in every run
    ga, gb = [x for x in a if x in GAL], [x for x in b if x in GAL]
    like = {'= предпоследний и первый': len(a) > 1 and a[-2] == b[0], '= последний и второй': len(b) > 1 and a[-1] == b[1],
            '= предпоследний и второй': len(a) > 1 and len(b) > 1 and a[-2] == b[1], '= одна и та же виселица': bool(set(ga) & set(gb)),
            '= разные виселицы': bool(ga and gb and not set(ga) & set(gb)), '= одинаковые два первых': a[:2] == b[:2],
            '= одинаковые два последних': a[-2:] == b[-2:], '= чётность': len(a) % 2 == len(b) % 2,
            '= разность длин': abs(len(a) - len(b)) / 2, '= общих знаков внутри': len(set(a[1:-1]) & set(b[1:-1])) / 2,
            '= доля общих знаков': len(set(a) & set(b)) / len(set(a) | set(b))}
    r.update({k: float(v) for k, v in like.items() if v})
    return r


class Data:
    """Questions about a text. Features are numbered; tables = the features of 161, pool = the simple rules."""
    def __init__(self, rows, seed, letters=False):
        self.T = T = P.Text(rows, letters)
        self.G = [O.WO.glyph(x, letters) for x in T.types]
        rng = random.Random(seed)
        self.num, self.names, self.memo = {}, [], {}
        self.bif = [rows[l]['bif'] for l in T.line]
        qs, inline = [], []
        for c in T.cells:
            for i in c:
                for _ in range(PARTNERS):
                    j = rng.choice(c)
                    if T.ids[i] != T.ids[j]:
                        qs.append((i, j))
            for n, i in enumerate(c):
                inline += [(i, j) for j in c[n + 1:] if T.line[i] == T.line[j] and T.ids[i] != T.ids[j]]
        self.qs = {True: self.build(qs), False: None}
        self.inline = self.build(inline)
        self.qs = self.qs[True]

    def feats(self, a, b):
        k = (a, b)
        if k not in self.memo:
            if self.T.like(a, b):
                v = {}
            else:
                v = {('p', x): y for x, y in simple(self.G[a], self.G[b]).items()}
                for f in self.T.keys(a, b, True):
                    v['t', f] = v.get(('t', f), 0) + 1
            out = []
            for f, y in v.items():
                if f not in self.num:
                    self.num[f] = len(self.names)
                    self.names.append(f)
                out.append((self.num[f], y))
            self.memo[k] = out
        return self.memo[k]

    def build(self, qs):
        """[(bifolium, pool features, table features)], features = [(number, difference)]."""
        T, out = self.T, []
        ids, prev, nxt = T.ids, T.prev, T.next
        for i, j in qs:
            ln = [k for k in {prev[i], i, prev[j], j} if k >= 0 and nxt[k] >= 0]
            d = defaultdict(float)
            for s in (1, -1):
                for k in ln:
                    for f, y in self.feats(ids[k], ids[nxt[k]]):
                        d[f] += s * y
                ids[i], ids[j] = ids[j], ids[i]
            x = [(f, y) for f, y in d.items() if y]
            out.append((self.bif[i], [q for q in x if self.names[q[0]][0] == 'p'], [q for q in x if self.names[q[0]][0] == 't']))
        return out


def prob(s):
    return 1 / (1 + math.exp(-max(-30, min(30, s))))


def greedy(qs, steps):
    """Rules picked by the score test, all weights refitted after every pick. Returns the list of models {feature: weight}."""
    th, s, path, col = {}, [0.0] * len(qs), [], defaultdict(list)
    for n, (_, x, _) in enumerate(qs):
        for f, y in x:
            col[f].append((n, y))
    col = {f: c for f, c in col.items() if len(c) >= 30}
    for _ in range(steps):
        r = [1 - prob(v) for v in s]
        best, bf = 0, None
        for f, c in col.items():
            if f not in th:
                g = h = 0.0
                for n, y in c:
                    e = r[n]
                    g += e * y
                    h += e * (1 - e) * y * y
                if g * g / (h + RIDGE) > best:
                    best, bf = g * g / (h + RIDGE), f
        th[bf] = 0.0
        for _ in range(3):
            for f in th:
                g = h = 0.0
                for n, y in col[f]:
                    e = 1 - prob(s[n])
                    g += e * y
                    h += e * (1 - e) * y * y
                d = max(-1, min(1, (g - RIDGE * th[f]) / (h + RIDGE)))
                th[f] += d
                for n, y in col[f]:
                    s[n] += d * y
        path.append(dict(th))
    return path


def full(qs, rng, pen, epochs=12):
    """All table features; AdaGrad with an L2 penalty (pen = the weight of the penalty in questions)."""
    th, acc, order = defaultdict(float), defaultdict(lambda: 1.0), list(range(len(qs)))
    freq = Counter(f for q in qs for f, _ in q[2])
    for ep in range(epochs):
        rng.shuffle(order)
        for n in order:
            x = qs[n][2]
            e = 1 - prob(sum(th[f] * y for f, y in x))
            for f, y in x:
                g = e * y - pen * th[f] / freq[f]
                acc[f] += g * g
                th[f] += 0.15 * g / acc[f] ** .5
    return dict(th)


def gains(qs, th, col):
    """Gain in bits per question by bifolium: {bif: [sum, n]}."""
    r = defaultdict(lambda: [0.0, 0])
    for q in qs:
        v = r[q[0]]
        v[0] += 1 + math.log2(prob(sum(th.get(f, 0) * y for f, y in q[col])))
        v[1] += 1
    return r


def total(g):
    return sum(v[0] for v in g.values()) / sum(v[1] for v in g.values())


def fold(D, train, rng):
    """Models learned on the bifolia `train`."""
    a = [q for q in D.qs if q[0] in train]
    bs = sorted(train)
    inner = set(rng.sample(bs, max(1, len(bs) // 3)))
    x, y = [q for q in a if q[0] not in inner], [q for q in a if q[0] in inner]
    pen = max((3, 30, 300, 3000), key=lambda p: total(gains(y, full(x, random.Random(1), p), 2)))
    g = [0] + [total(gains(y, th, 1)) for th in greedy(x, STEPS)]
    few, many = max(range(K + 1), key=lambda k: g[k]), max(range(STEPS + 1), key=lambda k: g[k])
    path = [{}] + greedy(a, STEPS)
    return path, few, many, full(a, rng, pen), pen


def job(a):
    """One direction of one halving."""
    tag, make, seed, n = a
    made = make[0](*make[1:])
    rows, planted = made if isinstance(made, tuple) else (made, [])
    D, rng = Data(rows, seed), random.Random(seed * 100 + abs(n) // 2)
    bs = sorted({q[0] for q in D.qs})
    rng.shuffle(bs)
    train = set(bs[::2] if n % 2 else bs[1::2]) if n >= 0 else {r['bif'] for r in rows if r['part'] == 'AB'[n + 2]}
    path, few, many, f, pen = fold(D, train, rng)
    test = [q for q in D.qs if q[0] not in train]
    line = [q for q in D.inline if q[0] not in train]
    res = {f'F{k}': gains(test, path[k], 1) for k in (1, 2, 3, 5, 10, 20, 40)}
    res['FEW'], res['MANY'] = gains(test, path[few], 1), gains(test, path[many], 1)
    res['FULL'] = gains(test, f, 2)
    ln = {'FEW': total(gains(line, path[few], 1)), 'MANY': total(gains(line, path[many], 1)), 'FULL': total(gains(line, f, 2))}
    return tag, {k: dict(v) for k, v in res.items()}, ln, [(D.names[f][1], w) for f, w in path[few].items()], (pen, few, many), planted, len(test), len(line)


def join(rs):
    """Average over the directions and halvings; z from the spread between bifolia."""
    r = {}
    for k in rs[0][1]:
        by = defaultdict(lambda: [0.0, 0])
        for x in rs:
            for b, (s, n) in x[1][k].items():
                by[b][0] += s
                by[b][1] += n
        g = total(by)
        se = math.sqrt(sum((s - g * n) ** 2 for s, n in by.values())) / sum(n for _, n in by.values())
        r[k] = (g, g / se)
    r['line'] = {k: statistics.mean(x[2][k] for x in rs) for k in rs[0][2]}
    r['rules'], r['weights'] = Counter(n for x in rs for n, _ in x[3]), defaultdict(list)
    for x in rs:
        for n, w in x[3]:
            r['weights'][n].append(w)
    r['planted'], r['pen'], r['n'], r['nl'] = rs[0][5], [x[4] for x in rs], rs[0][6], rs[0][7]
    r['top'] = max(r['FULL'][0], r['MANY'][0])
    r['Q'] = r['FEW'][0] / r['top'] if r['top'] > 0 else float('nan')
    r['folds'] = len(rs)
    return r


SEE, LOW, HIGH = 3.0, 0.4, 0.7


def verdict(r):
    if max(r['FULL'][1], r['MANY'][1]) <= SEE:
        return 'не видно'
    return 'несколько простых правил' if r['Q'] >= HIGH else 'много мелких правил' if r['Q'] <= LOW else 'частью'


def show(tag, r):
    print(f'{tag}: вопросов {r["n"]}; бит на вопрос ×1000: ' + ', '.join(f'{k} {1000 * r[k][0]:+.2f} (z {r[k][1]:.1f})' for k in ('F1', 'F2', 'F3', 'F5', 'F10', 'F20', 'F40', 'FEW', 'MANY', 'FULL'))
          + f'; Q {r["Q"]:.2f} — {verdict(r)}')
    print(f'    внутри одной строки ({r["nl"]}): ' + ', '.join(f'{k} {1000 * v:+.2f}' for k, v in r['line'].items()) + f'; штраф, число правил FEW и MANY: {r["pen"]}')
    print('    правила: ' + '; '.join(f'{n} [{statistics.mean(r["weights"][n]):+.2f}] {c}/{r["folds"]}' for n, c in r['rules'].most_common(8))
          + (f'\n    заложено: {"; ".join(r["planted"])}' if r['planted'] else ''), flush=True)


# ---------- gates ----------

class Rules(dict):
    def __init__(self, T, th):
        self.T, self.th, self.G = T, th, [O.WO.glyph(x, T.letters) for x in T.types]

    def __missing__(self, k):
        a, b = divmod(k, self.T.N)
        v = self[k] = 0 if self.T.like(a, b) else sum(self.th.get(n, 0) * y for n, y in simple(self.G[a], self.G[b]).items())
        return v


class Plus(dict):
    def __init__(self, *w):
        self.w = w

    def __missing__(self, k):
        v = self[k] = sum(w[k] for w in self.w)
        return v


def planted(few, s, many, seed):
    """The whole book shuffled in its cells, with `few` rules of the pool of strength s and random signs of strength `many` on all
    features of 161."""
    rows, rng = P.ms_rows(), random.Random(seed)
    T = O.Text(rows)
    ids = T.shuffle(rng)
    c = Counter()
    for i, j in T.links[1]:
        c.update(simple(O.WO.glyph(T.w[i], False), O.WO.glyph(T.w[j], False)).keys())
    n = len(T.links[1])
    names = sorted(k for k, v in c.items() if .04 * n < v < .5 * n and not ('B' in k and '..' in k and '?' not in k and 'A ..' in k and '?' not in k))
    th = {k: rng.choice((-s, s)) for k in rng.sample(names, few)}
    W = [Rules(T, th)] if few else []
    if many:
        W.append(O.Weights(T, P.Both(*[O.Signs(rng, many * x, t) for t, x in (((1, 2), 1.0), ((3, 4), 0.4))]), True))
    if W:
        T.sweep(ids, Plus(*W), rng, 20)
    it = iter(ids)
    rows = [dict(r, words=[T.types[next(it)] for _ in r['words']]) for r in rows]
    U = O.Text(rows)
    t = U.mi(U.ids, 1) - statistics.mean(U.mi(U.shuffle(rng), 1) for _ in range(20))
    return rows, [f'T {t:+.4f}'] + [f'{k} [{v:+.2f}]' for k, v in th.items()]


def run(texts):
    jobs = [(tag, make, seed, n) for tag, make, seed in texts for n in range(2 * SPLITS)]
    res = defaultdict(list)
    for r in O.pool_map(job, jobs):
        res[r[0]].append(r)
    out = {}
    for tag, rs in res.items():
        out[tag] = join(rs)
        show(tag, out[tag])
    return out


def gates():
    t = []
    for s in (1, 2):
        for n, (tag, few, st, many) in enumerate((('ничего', 0, 0, 0), ('пять правил', 5, .7, 0), ('пять правил, слабее', 5, .45, 0), ('много правил', 0, 0, .4),
                                                  ('много правил, слабее', 0, 0, .25), ('три сильных и много', 3, .6, .25))):
            t.append((f'{tag}, {s}', (planted, few, st, many, 162100 + 10 * n + s), 162200 + s))
    run(t)


# ---------- the run ----------

SEEDS, DRAWS = (162001, 162002, 162003), 40


def langs():
    """A bifolium with pages of both languages is split between them."""
    return [dict(r, bif=r['part'] + r['bif']) for r in P.ms_rows(by='lang')]


def order_job(a):
    """How much of T (157) texts drawn from the rules have; rules learned on the whole book."""
    what, seed = a
    D, rng = Data(P.ms_rows(), seed), random.Random(seed)
    T = D.T
    path, few, many, f, pen = fold(D, {q[0] for q in D.qs}, rng)
    if what == 'FULL':
        W = O.Weights(T, defaultdict(float, {D.names[k][1]: v for k, v in f.items() if D.names[k][0] == 't'}), True)
    else:
        W = Rules(T, {D.names[k][1]: v for k, v in path[few if what == 'FEW' else many].items()})
    null = statistics.mean(T.mi(T.shuffle(rng), 1) for _ in range(DRAWS))
    ids = T.sweep(T.shuffle(rng), W, rng, 20)
    out = []
    for _ in range(DRAWS):
        out.append(T.mi(T.sweep(ids, W, rng, O.SWEEPS), 1) - null)
    rules = [f'{D.names[k][1]} [{v:+.2f}]' for k, v in path[few].items()]
    return what, T.mi(T.ids, 1) - null, statistics.mean(out), statistics.pstdev(out), rules


def real():
    jobs = [('рукопись', (P.ms_rows,), s, n) for s in SEEDS for n in range(2 * SPLITS)]
    jobs += [('язык B', (P.ms_rows, 'B'), SEEDS[0], n) for n in range(2 * SPLITS)]
    jobs += [(tag, (langs,), s, n) for tag, n in (('учим на A, проверяем на B', -2), ('учим на B, проверяем на A', -1)) for s in SEEDS]
    res = defaultdict(list)
    for r in O.pool_map(job, jobs):
        res[r[0]].append(r)
    R = {}
    for tag, rs in res.items():
        R[tag] = join(rs)
        show(tag, R[tag])
    n = 2 * SPLITS
    print('рукопись по зёрнам: ' + ', '.join(f'Q {q["Q"]:.2f} ({verdict(q)})' for q in (join(res['рукопись'][k:k + n]) for k in (0, n, 2 * n))))
    for what, o, m, sd, rules in O.pool_map(order_job, [(w, SEEDS[0]) for w in ('FEW', 'MANY', 'FULL')]):
        print(f'порядок слов T рукописи {o:+.4f}; тексты по правилам {what}: {m:+.4f} ± {sd:.4f} ({m / o:.0%})')
    print('короткий набор по всей книге: ' + '; '.join(rules))
    print(f'\nитог (рукопись целиком): {verdict(R["рукопись"])}')


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
