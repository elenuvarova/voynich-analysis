"""Section 134: is there a period in the text - a key that goes round a circle once per word or once per line
(7 planets, 12 signs, 28 lunar mansions, 30 degrees of a sign)?

If the table is changed round a circle of p positions at every word (or every line), words (lines) a whole circle
apart are written with the same table and agree more often than those one step nearer or further.
  words  distance d = 1..61 along all words of a page in reading order; only internal words of lines are compared
         (first and last word of a line have their own forms, sections 11, 46); rate e(d) = equal pairs / pairs.
  lines  pairs of lines of one page at distance D = 1..31; rate = equal word pairs among (internal word of one line,
         internal word of the other) pairs.
  peak   pk(d) = e(d) / mean(e(d - 1), e(d + 1)) (rates with +0.5 / +1); score of a period p = mean of log pk over the
         multiples of p that fit (d + 1 <= the largest distance, and d - 1, d, d + 1 each with >= 2000 pairs: without
         pairs the +0.5 / +1 rate is 0.5, found at the self-test). A peak counts only above 1. A smooth fall of similarity with distance (section
         98) gives no such peak.
  null   words: internal words shuffled inside their line (positions of internal and edge words kept); lines: the
         order of lines shuffled inside the page. One-sided p = (1 + null >= observed) / (1 + n).
  ci     95 % interval of exp(score) by resampling pages (500, SEED_BOOT).
Named periods: 7, 12, 28, 30 for words and for lines (8 checks). Any period: words 4-30, lines 3-15; the statistic
is the largest score, against the largest scores of the null. Distances 1-3 of words are not a period of the rule
(the known similarity 'through one word', sections 99-102).
Gates (before the rule is written; the manuscript's own scores are not printed by --gates):
  G1 known answer: Dante (verse = line, pages of 29 lines) in the whole-word code of section 93 with a key of period
     7, 12, 28, 30 on words and on lines, two kinds: 'table' (each key position hands out the same codes anew,
     word_code_families.reassign) and 'shift' (the number of the word inside its length class is shifted by the key
     position). Passes if the own period is found (p < 0.006, peak above 1) in at least 3/4 of the texts where it
     can be measured (first written as '12 of 16'; on Dante's pages of 29 lines line periods 28 and 30 have no
     pairs, so 12 texts are measurable: changed to the share at the self-test, before any manuscript number), and an unrelated named period (neither a divisor nor a multiple)
     is found in at most 2 of all unrelated checks.
  G2 false alarms: Dante, Dante in the code without key, Caesar (lines of 9 words), German prose 1400-1450,
     Timm's generator (seeds 19, 55, 7), the Naibbe cipher, the section-27 model (one seed): passes if a named
     period is found in at most 2 of the 72 checks and any period in at most 1 of the 18.
  G3 power: a key planted in the manuscript's own lines: at every key position a share q of word types get one
     sign changed, the change different at each position. For each cell (words / lines x period) the smallest q of
     5, 10, 20, 50 % found (ZL rule) in 4 of 5 seeds is printed; a cell where 50 % is not found leaves the rule.
usage: python3 -I scripts/key_period.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import math
import operator
import os
import random
import string
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_verbose as AV
import gibberish as GB
import line_or_distance as LOD
import narrow_rule as NR
import sandhi as sd
import voy
import word_code_families as W

DW, DL = 61, 31
NAMED = (7, 12, 28, 30)
ANY = {'words': range(4, 31), 'lines': range(3, 16)}
N_PERM = 1000
N_PERM_GATE = 200
N_BOOT = 500
P_ZL, P_RF = 0.006, 0.05
MIN_PAIRS = 2000   # a multiple counts only if d - 1, d and d + 1 each have this many pairs (found at the self-test)
SEED = NR.SEED + 11901
SEED_BOOT = NR.SEED + 11902
SEED_PLANT = NR.SEED + 11903
SEED_KEY = NR.SEED + 11904
WORKERS = 12
PER_PAGE = 29
QS = (0.05, 0.10, 0.20, 0.50)
TIMM = [f'data/gibberish/timm_4200_s{s}.txt' for s in (19, 55, 7)]


# ---------- texts as pages of lines ----------

def ms_pages(path):
    pages, last = [], None
    for l in voy.lines(voy.load(path)):
        if l['page'] != last:
            pages.append([]); last = l['page']
        pages[-1].append(l['words'])
    return [[l for l in p if l] for p in pages if any(p)]


def blocks(lines):
    lines = [l for l in lines if l]
    return [lines[i:i + PER_PAGE] for i in range(0, len(lines), PER_PAGE)]


def dante_lines():
    return sd.flat(NR.load_dante())


# ---------- counting ----------

class Text:
    """Pages as integer ids: words -> per page a list (edge words get unique negative ids, never equal);
    lines -> per page a list of Counters of internal word ids."""

    def __init__(self, pages):
        ids, neg = {}, [0]

        def wid(w):
            return ids.setdefault(w, len(ids))

        def edge():
            neg[0] -= 1
            return neg[0]
        self.wpages, self.lpages = [], []
        for p in pages:
            seq, spans, lc = [], [], []
            for l in p:
                if len(l) >= 3:
                    a = len(seq)
                    seq += [edge()] + [wid(w) for w in l[1:-1]] + [edge()]
                    spans.append((a + 1, a + len(l) - 1))
                    lc.append(Counter(wid(w) for w in l[1:-1]))
                else:
                    seq += [edge() for _ in l]
                    lc.append(Counter())
            self.wpages.append((seq, spans))
            self.lpages.append(lc)
        self.wpairs = [[sum(1 for a, b in zip(s, s[d:]) if a >= 0 and b >= 0) for d in range(DW + 1)]
                       for s, _ in self.wpages]
        self.lpairs = [[sum(sum(lc[i].values()) * sum(lc[i + d].values()) for i in range(len(lc) - d))
                        if d else 0 for d in range(DL + 1)] for lc in self.lpages]


def w_eq(seq):
    return [0] + [sum(map(operator.eq, seq, seq[d:])) for d in range(1, DW + 1)]


def l_eq(lc):
    out = [0] * (DL + 1)
    for d in range(1, min(DL, len(lc) - 1) + 1):
        s = 0
        for i in range(len(lc) - d):
            a, b = lc[i], lc[i + d]
            if len(a) > len(b):
                a, b = b, a
            s += sum(v * b[k] for k, v in a.items() if k in b)
        out[d] = s
    return out


def counts(T, kind, rng=None):
    """Per page equal counts; rng given -> under the null."""
    out = []
    if kind == 'words':
        for seq, spans in T.wpages:
            if rng is not None:
                seq = seq[:]
                for a, b in spans:
                    mid = seq[a:b]; rng.shuffle(mid); seq[a:b] = mid
            out.append(w_eq(seq))
    else:
        for lc in T.lpages:
            if rng is not None:
                lc = lc[:]; rng.shuffle(lc)
            out.append(l_eq(lc))
    return out


def rates(eq, pairs, idx=None):
    idx = range(len(eq)) if idx is None else idx
    D = len(eq[0]) - 1
    E = [0.0] * (D + 1)
    for d in range(1, D + 1):
        e = sum(eq[i][d] for i in idx); n = sum(pairs[i][d] for i in idx)
        E[d] = (e + 0.5) / (n + 1)
    return E


def score(E, p, npairs=None):
    D = len(E) - 1
    ms = [m for m in range(p, D, p) if npairs is None or min(npairs[m - 1:m + 2]) >= MIN_PAIRS]
    if not ms:
        return None
    return sum(math.log(E[m] / ((E[m - 1] + E[m + 1]) / 2)) for m in ms) / len(ms)


def scores(E, kind, npairs):
    named = {p: score(E, p, npairs) for p in NAMED}
    anyv = [score(E, p, npairs) for p in ANY[kind]]
    anyv = [v for v in anyv if v is not None]
    return named, max(anyv) if anyv else None, max(ANY[kind], key=lambda p: score(E, p, npairs) or -9)


def pair_totals(T, kind):
    P = T.wpairs if kind == 'words' else T.lpairs
    return [sum(p[d] for p in P) for d in range(len(P[0]))]


_T = None


def _perm(a):
    kind, seed = a
    rng = random.Random(seed)
    P = _T.wpairs if kind == 'words' else _T.lpairs
    E = rates(counts(_T, kind, rng), P)
    named, mx, _ = scores(E, kind, pair_totals(_T, kind))
    return named, mx


def null(T, kind, n, seed):
    global _T
    _T = T
    with multiprocessing.get_context('fork').Pool(WORKERS) as pool:
        return pool.map(_perm, [(kind, seed + i) for i in range(n)], chunksize=4)


def test(T, kind, n_perm, seed=SEED, boot=True):
    """-> dict: named {p: (score, p-value, ci)}, any (max score, p-value, argmax)."""
    P = T.wpairs if kind == 'words' else T.lpairs
    eq = counts(T, kind)
    E = rates(eq, P)
    npairs = pair_totals(T, kind)
    named, mx, arg = scores(E, kind, npairs)
    nl = null(T, kind, n_perm, seed)
    out = {'named': {}, 'E': E}
    rng = random.Random(SEED_BOOT)
    bs = []
    if boot:
        for _ in range(N_BOOT):
            idx = [rng.randrange(len(eq)) for _ in eq]
            bs.append(rates(eq, P, idx))
    for p in NAMED:
        s = named[p]
        if s is None:
            out['named'][p] = None
            continue
        pv = (1 + sum(1 for x, _ in nl if x[p] is not None and x[p] >= s)) / (1 + len(nl))
        ci = None
        if boot:
            v = sorted(math.exp(score(b, p, npairs)) for b in bs)
            ci = (v[int(.025 * N_BOOT)], v[int(.975 * N_BOOT) - 1])
        out['named'][p] = (math.exp(s), pv, ci)
    mxs = sorted(x for _, x in nl if x is not None)
    out['any'] = (math.exp(mx), (1 + sum(1 for x in mxs if x >= mx)) / (1 + len(mxs)), arg)
    return out


def found(r, p, thr=P_ZL):
    v = r['named'][p]
    return v is not None and v[0] > 1 and v[1] < thr and (v[2] is None or v[2][0] > 1)


# ---------- keys ----------

def classes(codes):
    """Length classes of the frequency code: {word: (class list, rank)}."""
    words, cl = list(codes), list(codes.values())
    out, i = {}, 0
    while i < len(cl):
        j = i
        while j < len(cl) and len(cl[j]) == len(cl[i]):
            j += 1
        seg = cl[i:j]
        for r, w in enumerate(words[i:j]):
            out[w] = (seg, r)
        i = j
    return out


def keyed(lines, codes, unit, p, kind):
    """Dante lines written in the word code with a key of period p on words or lines."""
    if kind == 'table':
        tabs = [W.reassign(codes, 'rand', SEED_KEY + k) for k in range(p)]
    else:
        C = classes(codes)
    out, n = [], 0
    for li, l in enumerate(lines):
        o = []
        for w in l:
            k = (n if unit == 'words' else li) % p
            n += 1
            if kind == 'table':
                o.append(tabs[k][w])
            else:
                seg, r = C[w]
                o.append(seg[(r + k) % len(seg)])
        out.append(o)
    return out


def plant(pages, unit, p, q, seed):
    """At every key position a share q of word types get one sign changed, the change fixed for (type, position)."""
    alph = sorted({c for pg in pages for l in pg for w in l for c in w})
    cache = {}

    def form(w, k):
        key = (w, k)
        if key not in cache:
            r = random.Random(f'{seed}|{w}|{k}')
            if r.random() < q and w:
                i = r.randrange(len(w))
                c = r.choice([x for x in alph if x != w[i]])
                cache[key] = w[:i] + c + w[i + 1:]
            else:
                cache[key] = w
        return cache[key]
    out, n, li = [], 0, 0
    for pg in pages:
        po = []
        for l in pg:
            o = []
            for w in l:
                o.append(form(w, (n if unit == 'words' else li) % p))
                n += 1
            po.append(o)
            li += 1
        out.append(po)
    return out


def related(a, b):
    return a % b == 0 or b % a == 0


# ---------- gates ----------

def g1():
    print('\n== G1. Известный ответ: Данте в коде слов раздела 93 с ключом периода p (200 перестановок)')
    dl = dante_lines()
    codes = W.freq_code(AV.words(NR.load_dante()))
    own_ok = own_n = 0
    un_hit = un_n = 0
    for unit in ('words', 'lines'):
        for kind in ('table', 'shift'):
            for p in NAMED:
                T = Text(blocks(keyed(dl, codes, unit, p, kind)))
                r = test(T, unit, N_PERM_GATE, boot=False)
                cells = []
                for q in NAMED:
                    v = r['named'][q]
                    hit = found(r, q)
                    cells.append(f'{q}:' + ('—' if v is None else f'{v[0]:.2f}{"*" if hit else ""}'))
                    if q == p and v is not None:
                        own_n += 1; own_ok += hit
                    elif not related(p, q) and v is not None:
                        un_n += 1; un_hit += hit
                print(f'  {unit:<5} {kind:<5} p={p:<3} ' + '  '.join(cells))
    ok = own_ok >= 0.75 * own_n and un_hit <= 2
    print(f'  свой период найден в {own_ok} из {own_n}; чужой — в {un_hit} из {un_n}  (нужно ≥ 3/4 и ≤ 2) '
          f'{"✓" if ok else "✗"}')
    return ok


def comparison_texts():
    dl = dante_lines()
    codes = W.freq_code(AV.words(NR.load_dante()))
    out = [('Данте', blocks(dl)), ('Данте, код слов без ключа', blocks([[codes[w] for w in l] for l in dl])),
           ('Цезарь, строки по 9', sd.caesar()), ('немецкая проза 1400–1450', blocks(sd.flat(sd.german())))]
    for t in TIMM:
        out.append((f'Тимм, {os.path.basename(t)[10:-4]}', GB.timm(t, PER_PAGE)))
    out.append(('шифр Naibbe', blocks([l.split() for l in open('data/naibbe/nathist_lines.txt', encoding='utf-8')])))
    L, halves = LOD.halves_of(voy.load('data/pages.json'))
    H = LOD.test_setup(L, halves, 0, 1)
    out.append(('модель раздела 27, зерно 200', LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'],
                                                             H['av'], random.Random(200))))
    return out


def g2():
    print('\n== G2. Ложные срабатывания на текстах без ключа (200 перестановок)')
    n_named = n_any = checks = 0
    for tag, pages in comparison_texts():
        cells = []
        for unit in ('words', 'lines'):
            r = test(Text(pages), unit, N_PERM_GATE, boot=False)
            for q in NAMED:
                v = r['named'][q]
                if v is not None:
                    checks += 1
                    n_named += found(r, q)
                cells.append(f'{unit[0]}{q}:' + ('—' if v is None else f'{v[1]:.3f}'))
            a = r['any']
            hit = a[1] < 0.01
            n_any += hit
            cells.append(f'{unit[0]}any:{a[1]:.3f}{"*" if hit else ""}')
        print(f'  {tag:<30} ' + ' '.join(cells))
    ok = n_named <= 2 and n_any <= 1
    print(f'  названный период: {n_named} из {checks}; любой: {n_any} из 18  (нужно ≤ 2 и ≤ 1) {"✓" if ok else "✗"}')
    return ok


def g3(full):
    print('\n== G3. Мощность: ключ, заложенный в строки рукописи (ZL), наименьшая доля q, которую правило находит '
          'в 4 зёрнах из 5 (200 перестановок)')
    pages = ms_pages('data/pages.json')
    keep = {}
    for unit in ('words', 'lines'):
        for p in NAMED:
            got = None
            for q in (QS if full else QS[-1:]):
                hits = 0
                for s in range(5 if full else 1):
                    T = Text(plant(pages, unit, p, q, SEED_PLANT + 100 * s))
                    r = test(T, unit, N_PERM_GATE, seed=SEED + 7 + s, boot=False)
                    hits += found(r, p)
                if hits >= (4 if full else 1):
                    got = q
                    break
            keep[(unit, p)] = got
            print(f'  {unit:<5} p={p:<3} ' + (f'q = {got:.0%}' if got else 'не видно и при 50 % — ячейка выпадает'))
    return keep


def gates(full):
    ok1 = g1()
    ok2 = g2() if full else True
    keep = g3(full)
    ok = ok1 and ok2
    print(f'\nворота: G1 {"✓" if ok1 else "✗"}, G2 {"✓" if ok2 else "✗"}; '
          f'ячеек в правиле {sum(v is not None for v in keep.values())} из 8')
    return ok, keep


# ---------- main run ----------

def vigenere_h2():
    import stream as ST
    print('\n== Для описания: Виженер с ключом периода p на Цезаре и Данте (раздел 60 — p = 7), h2 слов')
    for p in NAMED:
        class Vp(ST.Vigenere):
            def __init__(self, rng, p=p):
                self.key = [rng.randrange(26) for _ in range(p)]
        hs = []
        for name, ls in (('Цезарь', ST.caesar()), ('Данте', ST.dante())):
            hs.append(f'{name} {voy.h2([w for l in ST.encipher(ls, Vp, "подряд") for w in l]):.2f}')
        print(f'  p = {p:<3} ' + '; '.join(hs) + '  (рукопись 2,11)')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        ok, _ = gates(full=False)
        sys.exit(0 if ok else 1)
    ok, keep = gates(full=True)
    if not ok:
        sys.exit(1)
    if '--gates' in args:
        return
    res = {}
    for tag, path in (('ZL3b', 'data/pages.json'), ('RF1b', 'data/pages_rf.json')):
        T = Text(ms_pages(path))
        for unit in ('words', 'lines'):
            res[(tag, unit)] = test(T, unit, N_PERM)
    print(f'\n== Рукопись ({N_PERM} перестановок; пик — среднее геометрическое по кратным; * — по правилу)')
    verdicts = []
    for unit in ('words', 'lines'):
        for p in NAMED:
            z, f = res[('ZL3b', unit)]['named'][p], res[('RF1b', unit)]['named'][p]
            if keep.get((unit, p)) is None:
                v = 'мера не видит'
            elif z and f and found(res[('ZL3b', unit)], p) and f[1] < P_RF and f[2][0] > 1:
                v = 'есть'
            else:
                v = 'нет'
            verdicts.append(v)
            fz = '—' if z is None else f'{z[0]:.3f} [{z[2][0]:.3f}–{z[2][1]:.3f}] p {z[1]:.3f}'
            ff = '—' if f is None else f'{f[0]:.3f} [{f[2][0]:.3f}–{f[2][1]:.3f}] p {f[1]:.3f}'
            print(f'  {unit:<5} p={p:<3} ZL {fz:<34} RF {ff:<34} → {v}')
        az, af = res[('ZL3b', unit)]['any'], res[('RF1b', unit)]['any']
        v = 'есть' if az[1] < 0.01 and af[1] < 0.05 else 'нет'
        print(f'  {unit:<5} любой период: ZL наибольший пик {az[0]:.3f} при p = {az[2]}, p {az[1]:.3f}; '
              f'RF {af[0]:.3f} при p = {af[2]}, p {af[1]:.3f} → {v}')
    print('\n== Для описания: доля одинаковых слов e(d) у рукописи (ZL), ×1000')
    E = res[('ZL3b', 'words')]['E']
    print('  слова, d = 1…61: ' + ' '.join(f'{1000 * x:.2f}' for x in E[1:]))
    E = res[('ZL3b', 'lines')]['E']
    print('  строки, Δ = 1…31: ' + ' '.join(f'{1000 * x:.2f}' for x in E[1:]))
    vigenere_h2()


if __name__ == '__main__':
    main()
