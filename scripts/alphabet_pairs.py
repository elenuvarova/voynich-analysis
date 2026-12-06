"""Section 73. Is '15 pairs against 29-91' (section 64) a product of the small alphabet of word edges in EVA?

The number of end -> start pairs that carry 80 % of the positive junction (K80, junction_table, section 57e) is
counted over the grid 'last sign x first sign'. A smaller grid could give fewer pairs by itself; so could a stronger
junction, because weak signal leaves more of the positive mass to noise. Measures, per text (the texts of section 64):
  E x S       distinct last and first signs, the grid, and the effective alphabet 2^H of each edge;
  K80, Kpos   as section 64; K80 as a share of the grid;
  Neff        a measure without a threshold: (sum d+)^2 / sum (d+)^2 over the positive pair excesses d+;
  Ksig        pairs whose excess is above 3 SD of their own permutation null;
  noise       K80 and Neff of the same text shuffled inside lines (no junction at all): the floor that noise alone
              reaches at this size and alphabet;
  reduced     languages with a larger edge alphabet than the manuscript's EVA (23 ends x 22 starts) brought down to it
              by 200 random merges: the rarest class is merged into a class chosen uniformly among the others until
              the target is reached (ends and starts separately); K80 and Neff, median and 2.5-97.5 %.
The manuscript in other alphabets: EVA characters (as section 64), glyphs (ch, sh and the bench gallows as one sign,
pagecov.glyphs), and the same on RF1b.
Known answers (--selftest; gates written in findings.md, section 73, before the run):
  (a) 5 pairs planted into the shuffled manuscript (EVA; junction_table.PLANT) give K80 <= 6 in EVA, in glyphs and in
      200 random reductions to 15 x 15 and to 10 x 10;
  (b) 5 pairs planted into the shuffled Ramayana (29 x 37) give K80 <= 6 before and after reduction to 23 x 22;
  (c) a broad rule (every end sign of the shuffled Ramayana sends the next word to its own start sign) gives K80 >= 20
      before reduction; after reduction it is reported, not gated.
usage: python3 -I scripts/alphabet_pairs.py [--selftest] [--real]"""
import contextlib
import io
import math
import os
import random
import statistics
import sys
from collections import Counter
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junction_table as JT
import pagecov as pc
import sandhi as sd
import voy

SEED = 7300
NMERGE = 200
TARGET = (23, 22)          # the manuscript's EVA edge alphabet: distinct last signs, distinct first signs
PROCS = max(1, min(14, (os.cpu_count() or 2) - 2))


# ---------- texts as lines of words; a word is reduced to its two edge signs ----------

def edges(lines, signs=None):
    """-> lines of (first, last) edge signs. signs: word -> list of signs (default: one character = one sign)."""
    out = []
    for l in lines:
        r = []
        for w in l:
            g = signs(w) if signs else w
            if g: r.append((g[0], g[-1]))
        if r: out.append(r)
    return out


def code_edges(el):
    """Edge signs (any strings) -> one character each, so that junction_table.analyse(mode='eva') reads them."""
    m = {}
    def c(s):
        if s not in m: m[s] = chr(0xE000 + len(m))
        return m[s]
    return [[c(a) + c(b) for a, b in l] for l in el]


def alphabet(el):
    E = Counter(b for l in el for _, b in l)
    S = Counter(a for l in el for a, _ in l)
    def eff(c):
        n = sum(c.values()); return 2 ** -sum(v / n * math.log2(v / n) for v in c.values())
    return len(E), len(S), eff(E), eff(S), E, S


def measure(el, seed=SEED):
    """K80, Kpos, Neff, Ksig of an edge-coded text."""
    words = code_edges(el)
    r = JT.analyse(JT.wrap(words), 'eva', seed=seed)
    vals = [r['d'][p] for p in JT.ordered(r)]
    pos = [v for v in vals if v > 0]
    k80 = JT.crossing(vals, .8 * sum(pos))
    neff = sum(pos) ** 2 / sum(v * v for v in pos) if pos else float('nan')
    ksig = sum(1 for p in r['d'] if r['d'][p] > 3 * r['sd'][p] and r['sd'][p] > 0)
    return dict(k80=k80, kpos=len(pos), neff=neff, ksig=ksig, excess=r['excess'])


def shuffled(el, seed):
    rng = random.Random(seed)
    out = []
    for l in el:
        l = list(l); rng.shuffle(l); out.append(l)
    return out


def merge_map(counts, target, rng):
    """Rarest class merged into a uniformly chosen other class until `target` classes remain."""
    cls = {s: s for s in counts}
    size = Counter(counts)
    while len(size) > target:
        rare = min(size, key=lambda s: (size[s], s))
        into = rng.choice(sorted(s for s in size if s != rare))
        size[into] += size.pop(rare)
        for s in cls:
            if cls[s] == rare: cls[s] = into
    return cls


def reduce(el, target, seed):
    _, _, _, _, E, S = alphabet(el)
    rng = random.Random(seed)
    me = merge_map(E, target[0], rng)
    ms = merge_map(S, target[1], rng)
    return [[('S' + ms[a], 'E' + me[b]) for a, b in l] for l in el]


def _reduced_one(args):
    el, target, seed = args
    with contextlib.redirect_stdout(io.StringIO()):
        return measure(reduce(el, target, seed))


def reduced(el, target, n=NMERGE, seed=SEED + 1):
    with Pool(PROCS) as pool:
        rs = pool.map(_reduced_one, [(el, target, seed + i) for i in range(n)])
    return rs


def q(xs, f):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(f * len(xs)))]


def spread(rs, key):
    xs = [r[key] for r in rs if r[key] != 'NA']
    return statistics.median(xs), q(xs, .025), q(xs, .975)


# ---------- planted rules (known answers) ----------

def plant(el, rule, seed, p=.98):
    """Shuffled text; after a word whose last sign is in `rule`, with probability p the next word is replaced by a
    word (edge pair) drawn from the text's own words that start with rule[last]."""
    rng = random.Random(seed)
    pool = {}
    for l in el:
        for w in l: pool.setdefault(w[0], []).append(w)
    out = []
    for l in shuffled(el, seed):
        r = [l[0]]
        for w in l[1:]:
            t = rule.get(r[-1][1])
            if t is not None and t in pool and rng.random() < p:
                w = rng.choice(pool[t])
            r.append(w)
        out.append(r)
    return out


def manuscript(path='data/pages.json'):
    out, cur, page = [], [], None
    for l in voy.lines(voy.load(path)):
        if l['page'] != page or l['par']:
            if cur: out.append(cur)
            cur, page = [], l['page']
        if l['words']: cur.append(l['words'])
    if cur: out.append(cur)
    return sd.flat(sd.cut(out))


def selftest():
    ok = True
    M = edges(manuscript())
    Mg = edges(manuscript(), pc.glyphs)
    rule = dict(JT.PLANT)
    rule_g = {e: s for e, s in rule.items()}
    rule_e = {e: s[0] for e, s in rule.items()}
    print('== (a) 5 pairs planted into the shuffled manuscript:', rule)
    a1 = measure(plant(M, rule_e, SEED + 10))
    a2 = measure(plant(Mg, rule_g, SEED + 11))
    print(f'  EVA     K80 {a1["k80"]}  Neff {a1["neff"]:.1f}  Ksig {a1["ksig"]}')
    print(f'  glyphs  K80 {a2["k80"]}  Neff {a2["neff"]:.1f}  Ksig {a2["ksig"]}')
    ok &= a1['k80'] <= 6 and a2['k80'] <= 6
    PM = plant(M, rule_e, SEED + 10)
    for tg in ((15, 15), (10, 10)):
        rs = reduced(PM, tg, seed=SEED + 20)
        m, lo, hi = spread(rs, 'k80')
        print(f'  EVA reduced to {tg[0]} x {tg[1]}: K80 median {m}, 2.5-97.5 % {lo}-{hi}')
        ok &= m <= 6
    print('== (b) 5 pairs planted into the shuffled Ramayana with sandhi')
    S, _, _, _ = sd.ramayana()
    R = edges(sd.flat(S))
    E, St, _, _, Ec, Sc = alphabet(R)
    ends = [s for s, _ in Ec.most_common(5)]
    starts = [s for s, _ in Sc.most_common(5)]
    rule_r = dict(zip(ends, starts[1:] + starts[:1]))
    b1 = measure(plant(R, rule_r, SEED + 12))
    print(f'  {E} x {St}: K80 {b1["k80"]}  Neff {b1["neff"]:.1f}  Ksig {b1["ksig"]}')
    rs = reduced(plant(R, rule_r, SEED + 12), TARGET, seed=SEED + 30)
    m, lo, hi = spread(rs, 'k80')
    print(f'  reduced to {TARGET[0]} x {TARGET[1]}: K80 median {m}, 2.5-97.5 % {lo}-{hi}')
    ok &= b1['k80'] <= 6 and m <= 6
    print('== (c) broad rule: every end sign of the shuffled Ramayana sends the next word to its own start sign')
    rng = random.Random(SEED + 13)
    sl = sorted(Sc)
    rule_b = {e: rng.choice(sl) for e in sorted(Ec)}
    BR = plant(R, rule_b, SEED + 14)
    c1 = measure(BR)
    print(f'  {len(rule_b)} planted pairs, {E} x {St}: K80 {c1["k80"]}  Neff {c1["neff"]:.1f}  Ksig {c1["ksig"]}')
    rs = reduced(BR, TARGET, seed=SEED + 40)
    m, lo, hi = spread(rs, 'k80'); mn, ln, hn = spread(rs, 'neff')
    print(f'  reduced to {TARGET[0]} x {TARGET[1]}: K80 median {m} ({lo}-{hi}), Neff {mn:.1f} ({ln:.1f}-{hn:.1f})'
          '  (reported, not gated)')
    ok &= c1['k80'] >= 20
    print('== noise: shuffled manuscript (EVA)')
    n1 = measure(shuffled(M, SEED + 15))
    print(f'  K80 {n1["k80"]}  Neff {n1["neff"]:.1f}  Ksig {n1["ksig"]}')
    print('SELFTEST', 'PASS' if ok else 'FAIL')
    return ok


# ---------- the real run ----------

def texts():
    with contextlib.redirect_stdout(io.StringIO()):
        S, U, _, _ = sd.ramayana()
        T, _ = sd.torah(); T0, _ = sd.torah(pointed=False)
        CY, _ = sd.welsh_verse()
        out = [('«Рамаяна» с сандхи', sd.flat(S)), ('«Рамаяна» без сандхи', sd.flat(U)),
               ('Тора с огласовкой', sd.flat(T)), ('Тора без огласовки', sd.flat(T0)),
               ('валлийский, проза', sd.flat(sd.leipzig(f'{sd.D}/cy.txt', sd.cy_signs))),
               ('ирландский, проза', sd.flat(sd.leipzig(f'{sd.D}/ga.txt', sd.ga_signs))),
               ('валлийские стихи XIV в.', sd.flat(CY)),
               ('Цезарь, строки по 9 слов', sd.flat(sd.caesar())), ('Данте', sd.flat(sd.dante())),
               ('немецкая проза 1400–1450', sd.flat(sd.german()))]
    return [(n, edges([l for l in ls if l])) for n, ls in out]


def row(name, el, reduce_it, noise=True):
    E, S, eE, eS, _, _ = alphabet(el)
    r = measure(el)
    n = measure(shuffled(el, SEED + 2)) if noise else None
    s = (f'  {name:<34} {E:>3} x {S:<3} {E * S:>5}  {eE:5.1f} {eS:5.1f}  {r["k80"]:>4} {r["kpos"]:>4} '
         f'{100 * r["k80"] / (E * S):5.1f}%  {r["neff"]:6.1f} {r["ksig"]:>4}')
    if n: s += f'   {n["k80"]:>4} {n["neff"]:6.1f}'
    print(s)
    if reduce_it and (E > TARGET[0] or S > TARGET[1]):
        rs = reduced(el, TARGET)
        m, lo, hi = spread(rs, 'k80'); mn, ln, hn = spread(rs, 'neff')
        print(f'  {"":<34} сведено к {TARGET[0]} x {TARGET[1]} ({NMERGE} слияний): K80 {m} [{lo}…{hi}], '
              f'Neff {mn:.1f} [{ln:.1f}…{hn:.1f}]')
        return r, n, (m, lo, hi, mn)
    return r, n, None


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__); return
    print('  текст                               конец x начало сетка  2^H к. 2^H н.   K80 Kpos K80/сетка  '
          'Neff Ksig  шум: K80   Neff')
    print('== рукопись в разных алфавитах')
    for name, path in (('ZL3b', 'data/pages.json'), ('RF1b', 'data/pages_rf.json')):
        ms = manuscript(path)
        row(f'рукопись {name}, EVA', edges(ms), False)
        row(f'рукопись {name}, глифы', edges(ms, pc.glyphs), False)
    print('== языки (раздел 64)')
    for name, el in texts():
        row(name, el, True)
    print('\n  (K80 — пар на 80 % положительной связи; Kpos — пар с положительным избытком; Neff = (Σd⁺)² / Σ(d⁺)²; '
          'Ksig — пар с избытком выше 3 SD своего нуля; шум — тот же текст, перемешанный внутри строк; '
          'сведено — случайные слияния редких знаков до алфавита рукописи, медиана [2,5…97,5 %])')


if __name__ == '__main__':
    main()
