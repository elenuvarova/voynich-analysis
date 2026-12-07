"""Section 88b: do the frequencies of line-edge forms follow the frequencies of their mid-line bases?

If an edge form w is made from an ordinary word b by an edge rule (w = c + b at the line start), the more often b is
written mid-line, the more often w is written at the edge. A lexicon of its own that merely spells like that has no
reason for its word frequencies to follow the frequencies of the mid-line words it happens to contain.
Pairs (start, rule 'add'): every line-first word type w = c + b whose base b occurs >= MIN_BASE times mid-line.
End, rule 'm' (the line-end form of section 87): w = s + 'm', bases s + 'r' and s + 'l' (counts summed).
End, rule 'add': w = b + c. Line-first/last words are taken from lines of >= 3 words; mid-line words are the rest.
  y  = log(edge count of w)
  x1 = log(mid-line count of b)                      -- the coupling
  covariates: log(mid-line count of w + 0.5)  (w itself is also a mid-line word),
              log P(b), log P(w) under a 2-sign-context letter chain trained on mid-line tokens, and
              log P(w) under the same chain trained on edge tokens, each with the tokens of b and w themselves left
              out (how common their spelling is, not how common they are).
  strata (fixed effects): (added sign c, the sign of b next to it, length of b: <=3, 4, 5, 6, 7+).
beta = coefficient of x1 after strata and covariates (Frisch-Waugh); null: the residualised x1 permuted within strata,
NPERM times; z = (beta - mean) / sd of the permuted betas.
Rule (findings.md, section 88b, before the run), main = start 'add': frequencies coupled (for a transformation) if
z > 3 and beta > 0; not coupled (for a lexicon of its own) if |z| <= 2 and the power check passed; otherwise undecided.
End rules are secondary, same rule.
Known answers (each on 3 seeds, all must hold, else no real run): a planted transformation z > 3 and beta > 0; a
lexicon of its own spelt like the real edge words (frequencies Zipf; by the spelling of the mid-line vocabulary; by the
mid-line letter chain; by the edge letter chain of an uncoupled look-alike text) not called coupled (z <= 3).
Power check (decides only whether 'not coupled' can be said): half the edge words transformation, half look-alike,
z > 3 on all 3 seeds.
usage: python3 -I scripts/edge_freq.py [--real]"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_transform as ET

MIN_BASE = 2
NPERM = 2000
CH_ALPHA = 0.5
SEED = 8811
SEEDS = (1, 2, 3)
CAL_SEEDS = tuple(range(11, 21))
N_TYPES = 1500


# ---------- letter chain with words left out

def trans(w):
    s = '^^' + w + '$'
    return [(s[i - 2:i], s[i]) for i in range(2, len(s))]


class Chain:
    def __init__(self, counts):
        self.n = defaultdict(Counter)
        signs = {'$'}
        for w, k in counts.items():
            for ctx, ch in trans(w):
                self.n[ctx][ch] += k
                signs.add(ch)
        self.tot = {c: sum(v.values()) for c, v in self.n.items()}
        self.V = len(signs)
        self.counts = counts

    def lp(self, w, leave_out=()):
        sub, subtot = Counter(), Counter()
        for x in set(leave_out):
            k = self.counts.get(x, 0)
            if not k: continue
            for ctx, ch in trans(x):
                sub[(ctx, ch)] += k; subtot[ctx] += k
        s = 0.0
        for ctx, ch in trans(w):
            num = self.n[ctx][ch] - sub[(ctx, ch)] + CH_ALPHA if ctx in self.n else CH_ALPHA
            den = self.tot.get(ctx, 0) - subtot[ctx] + CH_ALPHA * self.V
            s += math.log(num / den)
        return s


def lse(xs):
    m = max(xs)
    return m + math.log(sum(math.exp(x - m) for x in xs))


# ---------- pairs and the measure

def lenb(n):
    return '<=3' if n <= 3 else str(n) if n < 7 else '7+'


def words(pages, side):
    mid, first, last = ET.split_words(pages)
    edge = first if side == 'start' else last
    return Counter(mid), Counter(w for _, w in edge)


def pairs(midc, edgec, side, rule):
    chain, echain = Chain(midc), Chain(edgec)
    rows = []
    for w, k in sorted(edgec.items()):
        if len(w) < 2: continue
        if rule == 'add':
            c, b = (w[0], w[1:]) if side == 'start' else (w[-1], w[:-1])
            bases = [b]
            nxt = b[0] if side == 'start' else b[-1]
        else:  # 'm': s + m from s + r / s + l
            if w[-1] != 'm': continue
            c, b = 'm', w[:-1]
            bases = [b + 'r', b + 'l']
            nxt = b[-1]
        m = sum(midc.get(x, 0) for x in bases)
        if m < MIN_BASE: continue
        out = bases + [w]
        rows.append(dict(w=w, s=(c, nxt, lenb(len(b))), y=math.log(k), x1=math.log(m),
                         cov=[math.log(midc.get(w, 0) + .5),
                              lse([chain.lp(x, out) for x in bases]),
                              chain.lp(w, out),
                              echain.lp(w, out)]))
    return rows


def solve(a, v):
    n = len(v)
    m = [row[:] + [v[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        if abs(m[i][i]) < 1e-12: return [0.0] * n
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                for j in range(i, n + 1): m[r][j] -= f * m[i][j]
    return [m[i][n] / m[i][i] for i in range(n)]


def resid(y, X):
    k = len(X[0]) if X else 0
    if not k: return y[:]
    a = [[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    v = [sum(r[i] * yy for r, yy in zip(X, y)) for i in range(k)]
    b = solve(a, v)
    return [yy - sum(bi * ri for bi, ri in zip(b, r)) for yy, r in zip(y, X)]


def analyse(rows, seed, covariates=True):
    groups = defaultdict(list)
    for r in rows: groups[r['s']].append(r)
    keep = [g for g in groups.values() if len(g) >= 2]
    y, x1, X, strat = [], [], [], []
    for gi, g in enumerate(keep):
        my = sum(r['y'] for r in g) / len(g)
        mx = sum(r['x1'] for r in g) / len(g)
        mc = [sum(r['cov'][j] for r in g) / len(g) for j in range(4)]
        for r in g:
            y.append(r['y'] - my); x1.append(r['x1'] - mx)
            X.append([r['cov'][j] - mc[j] for j in range(4)] if covariates else [])
            strat.append(gi)
    n = len(y)
    if n < 10: return dict(n=n, beta=float('nan'), z=float('nan'), r=float('nan'))
    ry, rx = resid(y, X), resid(x1, X)
    sxx = sum(v * v for v in rx)
    syy = sum(v * v for v in ry)
    if sxx < 1e-12: return dict(n=n, beta=float('nan'), z=float('nan'), r=float('nan'))
    beta = sum(a * b for a, b in zip(ry, rx)) / sxx
    idx = defaultdict(list)
    for i, s in enumerate(strat): idx[s].append(i)
    rng = random.Random(seed)
    perm = []
    rxp = rx[:]
    for _ in range(NPERM):
        for ii in idx.values():
            vals = [rx[i] for i in ii]; rng.shuffle(vals)
            for i, v in zip(ii, vals): rxp[i] = v
        perm.append(sum(a * b for a, b in zip(ry, rxp)) / sxx)
    mu = sum(perm) / NPERM
    sd = (sum((p - mu) ** 2 for p in perm) / (NPERM - 1)) ** .5
    return dict(n=n, beta=beta, z=(beta - mu) / sd if sd > 0 else float('nan'),
                r=beta * (sxx / syy) ** .5 if syy > 0 else float('nan'), strata=len(keep))


def measure(pages, side, rule, seed, covariates=True):
    midc, edgec = words(pages, side)
    rows = pairs(midc, edgec, side, rule)
    return analyse(rows, seed, covariates)


# ---------- plants

def plant_transform_end(pages, seed, rule):
    """Line-last words replaced by mid-line words drawn by frequency; rule 'm': a final r/l becomes m with
    probability 0.5; rule 'add': m is appended with probability 0.25."""
    rng = random.Random(seed)
    mid = [w for p in pages for l in p['lines'] if len(l) >= 3 for w in l[1:-1]]
    out = []
    for p in pages:
        nl = []
        for l in p['lines']:
            if len(l) >= 3:
                w = rng.choice(mid)
                if rule == 'm' and w[-1] in 'rl' and rng.random() < .5: w = w[:-1] + 'm'
                if rule == 'add' and rng.random() < .25: w = w + 'm'
                l = l[:-1] + [w]
            nl.append(l)
        out.append(dict(p, lines=nl))
    return out


def plant_transform(pages, seed, side, rule):
    return ET.plant_transform(pages, seed) if side == 'start' else plant_transform_end(pages, seed, rule)


def lookalike(pages, seed, side, weights):
    """A lexicon of its own (N_TYPES strings from a 3-sign letter chain trained on the real edge words of that side)
    with frequencies that know spelling but not the edge frequencies: 'zipf' (1/(k+1) in random order), 'midtypes'
    (probability under a chain trained on the mid-line word types, each once), 'mid' (under a chain trained on the
    mid-line tokens), 'edge0' (under a chain trained on the edge tokens of another, uncoupled look-alike text: a chain
    trained on the real edge words would carry the real edge frequencies, the very thing tested)."""
    rng = random.Random(seed)
    midc, edgec = words(pages, side)
    nxt = defaultdict(Counter)
    for w, k in edgec.items():
        s = '^^' + w + '$'
        for i in range(2, len(s)): nxt[s[i - 2:i]][s[i]] += k
    lex = set()
    while len(lex) < N_TYPES:
        ctx, w = '^^', ''
        while len(w) < 15:
            c = nxt[ctx]; ch = rng.choices(list(c), list(c.values()))[0]
            if ch == '$': break
            w += ch; ctx = ctx[1] + ch
        if w: lex.add(w)
    lex = sorted(lex); rng.shuffle(lex)
    if weights == 'zipf':
        wts = [1 / (k + 1) for k in range(len(lex))]
    else:
        if weights == 'edge0':
            ch = Chain(words(lookalike(pages, seed + 5000, side, 'zipf'), side)[1])
        else:
            ch = Chain(Counter(set(midc)) if weights == 'midtypes' else midc)
        lps = [ch.lp(w) for w in lex]
        m = max(lps)
        wts = [math.exp(v - m) for v in lps]
    out = []
    for p in pages:
        nl = []
        for l in p['lines']:
            if len(l) >= 3:
                w = rng.choices(lex, wts)[0]
                l = [w] + l[1:] if side == 'start' else l[:-1] + [w]
            nl.append(l)
        out.append(dict(p, lines=nl))
    return out


def mix(a, b, seed, side):
    rng = random.Random(seed)
    out = []
    for pa, pb in zip(a, b):
        nl = []
        for la, lb in zip(pa['lines'], pb['lines']):
            if len(la) >= 3 and rng.random() < .5:
                la = [lb[0]] + la[1:] if side == 'start' else la[:-1] + [lb[-1]]
            nl.append(la)
        out.append(dict(pa, lines=nl))
    return out


# ---------- gates and the run

RULES_ALL = (('start', 'add', 'начало строки, приставка'),
         ('end', 'm', 'конец строки, r/l → m'),
         ('end', 'add', 'конец строки, прибавка'))
RULES = RULES_ALL


def fmt(res):
    return (f"n = {res['n']:4d}  β = {res['beta']:+.3f}  r = {res['r']:+.3f}  z = {res['z']:+.2f}"
            if res['n'] >= 10 else f"n = {res['n']} (мало)")


def gates(pages, side, rule):
    ok = True
    k = 100 * (RULES_ALL.index(next(r for r in RULES_ALL if r[:2] == (side, rule))) + 1)
    tests = [('заложено преобразование', lambda s: plant_transform(pages, SEED + k + s, side, rule), 'pos'),
             ('свой словарь, частоты Ципфа', lambda s: lookalike(pages, SEED + k + 10 + s, side, 'zipf'), 'null'),
             ('свой словарь, частоты по правописанию словаря середины',
              lambda s: lookalike(pages, SEED + k + 20 + s, side, 'midtypes'), 'null'),
             ('свой словарь, частоты по цепочке середины',
              lambda s: lookalike(pages, SEED + k + 30 + s, side, 'mid'), 'null'),
             ('свой словарь, частоты по цепочке края несвязанного текста',
              lambda s: lookalike(pages, SEED + k + 80 + s, side, 'edge0'), 'null'),
             ('половина преобразование, половина свой словарь',
              lambda s: mix(plant_transform(pages, SEED + k + 40 + s, side, rule),
                            lookalike(pages, SEED + k + 50 + s, side, 'zipf'), SEED + k + 60 + s, side), 'power')]
    power = True
    for name, make, kind in tests:
        for s in SEEDS:
            res = measure(make(s), side, rule, SEED + k + 70 + s)
            if kind == 'null':  # must not be called coupled; too few pairs cannot be
                good = not (res['n'] >= 10 and res['z'] > 3)
            else:
                good = res['n'] >= 10 and res['z'] > 3 and res['beta'] > 0
            print(f'  {"мощность" if kind == "power" else "ворота"}: {name}, семя {s}: {fmt(res)} — '
                  f'{"как нужно" if good else "НЕ КАК НУЖНО"}')
            if kind == 'power': power &= good
            else: ok &= good
    zs = []
    for name, make, kind in tests:
        if kind != 'null': continue
        for s in CAL_SEEDS:
            res = measure(make(s), side, rule, SEED + k + 70 + s)
            if res['n'] >= 10: zs.append(res['z'])
    print(f'  калибровка (описательно, нулевые генераторы × {len(CAL_SEEDS)} других семян): '
          f'z > 3 в {sum(z > 3 for z in zs)} из {len(zs)}, z > 2 в {sum(z > 2 for z in zs)}, '
          f'среднее z {sum(zs) / len(zs):+.2f}, наибольшее {max(zs):+.2f}')
    return ok, power


def verdict(res, power):
    if res['n'] >= 10 and res['z'] > 3 and res['beta'] > 0: return 'частоты связаны (довод за преобразование)'
    if res['n'] >= 10 and abs(res['z']) <= 2 and power: return 'частоты не связаны (довод за отдельный словарь)'
    return 'не решено'


def main():
    pages = ET.pages_with_folds()
    real = '--real' in sys.argv
    all_ok, power, passed = True, {}, {}
    for side, rule, label in RULES:
        print(f'\n== {label}: ворота')
        ok, pw = gates(pages, side, rule)
        power[(side, rule)], passed[(side, rule)] = pw, ok
        main_rule = (side, rule) == ('start', 'add')
        print(f'  ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}{"" if main_rule else " (второстепенная мера)"}; '
              f'мощность {"есть" if pw else "НЕТ: вывод «не связаны» недоступен"}')
        if main_rule: all_ok &= ok
        midc, edgec = words(pages, side)
        n = len(pairs(midc, edgec, side, rule))
        print(f'  настоящий текст: пар {n}')
    print('\nSELFTEST', 'passed' if all_ok else 'FAILED')
    if not real: return
    if not all_ok: sys.exit(1)
    for side, rule, label in RULES:
        k = 100 * (RULES_ALL.index((side, rule, label)) + 1)
        print(f'\n== {label}, настоящий текст')
        if not passed[(side, rule)]:
            print('  ворота не пройдены — мера не считается'); continue
        res = measure(pages, side, rule, SEED + k + 90)
        res0 = measure(pages, side, rule, SEED + k + 91, covariates=False)
        print(f'  с поправками:        {fmt(res)}')
        print(f'  без поправок (опис.): {fmt(res0)}')
        print(f'  итог: {verdict(res, power[(side, rule)])}')


if __name__ == '__main__':
    main()
