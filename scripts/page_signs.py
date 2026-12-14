"""Section 151: where a page's set of forms comes from - a page's own sign combinations, or families of ready words.

Sections 118-125: a manuscript page changes the frequencies of ready words inside families; Codex (section 149,
sequential, page_forms) found that what the manuscript has beyond order and line is the page's vocabulary: its own
page helps to predict how a rare form is spelt. Two mechanisms give that help:
  signs     the page has slightly its own probabilities of sign combinations; similar words then come by themselves,
            and every word of the page carries the preference;
  families  the page holds a family of ready forms; the help comes from the target's relatives only.
Test. A target word w on page p is scored by a sign model of the language (interpolated sign trigram, Witten-Bell,
trained on the language without page p and its control pages) with the page on top: a Dirichlet prior (strength BETA) of the background,
updated with the sign trigrams and bigrams of the page's other words (page trigram -> page bigram -> background).
gain(w) = bits of w with a control page on top - bits with its own page on top (positive: own page helps). The
controls are the CTL pages of the same text and language nearest in word count. Before training, every word within
edit distance r of w is removed from the own page and from the control pages:
  r 0  only the copies of w (other tokens of the same type);  r 1  also words one sign apart;  r 2  two signs apart.
If the help survives r 2 it is carried by the page's other words, signs; if it vanishes, by the relatives, families.
Targets: T1 tokens of types that occur once in the text's language (new words, as Codex's held-out forms); T2 tokens
of types with 3-19 occurrences in the language (the M class of section 118). Words of at least 3 signs.
G_r = mean gain over targets; 95 % interval by resampling pages (BOOT, seed SEED); R_r = G_r / G_0.
Rule (findings.md, section 151, before the run; manuscript languages A and B separately, T1 and T2 separately):
  'помощь страницы' if the interval of G_0 lies above 0, else 'помощи нет' (no further verdict);
  then 'знаки' if the interval of G_2 lies above 0 and R_2 >= 0.5; 'семьи' if R_2 <= 0.25; else 'смешанное'.
Gates. K0 the manuscript's words shuffled across the pages of each language: interval of G_0 contains 0 (T1 and T2).
K1 signs, planted: words drawn independently from the language-A sign model with a per-page multiplier exp(SIG z) on
every sign bigram (z standard normal per page and bigram), pages of the manuscript's language-A sizes: verdict 'знаки'.
K2 families, planted: language A's words shuffled across its pages, then on every page FAM_F of the tokens replaced by
members of FAM_N page families (a stem drawn from the page's words of 4+ signs; a member is the stem with one random
edit, or the stem itself with probability 0.3): verdict 'семьи' on T1. All gates on T1; K0 also on T2.
Description: F229, F120 (German scribes of ReF, pages as in sections 138-150) and Dante (29-line blocks).
Supplement after the run (--near, not under the rule): controls the CTL pages nearest in the text's order, same
language and, in the manuscript, same section; for German and Dante the nearest pages in order.
usage: python3 -I scripts/page_signs.py --gates | --real | --near"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oracle_handout as OH
import voy

SEED = 151000
BETA = 5.0
CTL = 5
RADII = (0, 1, 2)
BOOT = 1000
SIG = 0.3
FAM_N, FAM_F = 8, 0.1
BOS, EOS = '^', '$'


# ---------- sign models ----------

def grams(w):
    s = BOS + BOS + w + EOS
    return [(s[i - 2], s[i - 1], s[i]) for i in range(2, len(s))]


class Counts:
    """Trigram, bigram, unigram counts of signs with context totals and distinct continuations."""

    def __init__(self):
        self.t, self.b, self.u = Counter(), Counter(), Counter()
        self.ht, self.hb = Counter(), Counter()
        self.nt, self.nb = Counter(), Counter()
        self.n = 0

    def add(self, w, k=1):
        for a, b, c in grams(w):
            for C, H, N, key, h in ((self.t, self.ht, self.nt, (a, b, c), (a, b)), (self.b, self.hb, self.nb, (b, c), b)):
                before = C[key]
                C[key] += k
                H[h] += k
                if before == 0 and k > 0:
                    N[h] += 1
                elif before + k == 0 and k < 0:
                    N[h] -= 1
            self.u[c] += k
            self.n += k


class Background:
    """Witten-Bell interpolated trigram from Counts; frozen alphabet for the base."""

    def __init__(self, cnt, alphabet):
        self.c = cnt
        self.V = len(alphabet)

    def p1(self, c):
        return (self.c.u[c] + 1) / (self.c.n + self.V)

    def p2(self, b, c):
        h, T = self.c.hb[b], self.c.nb[b]
        lo = self.p1(c)
        return lo if h == 0 else (self.c.b[(b, c)] + T * lo) / (h + T)

    def p3(self, a, b, c):
        h, T = self.c.ht[(a, b)], self.c.nt[(a, b)]
        lo = self.p2(b, c)
        return lo if h == 0 else (self.c.t[(a, b, c)] + T * lo) / (h + T)


def page_bits(w, bg, pg, drop):
    """Bits of w under the background with the page on top; pg: page Counts; drop: Counter of grams to remove."""
    bits = 0.
    for a, b, c in grams(w):
        pb = bg.p3(a, b, c)
        nb = pg.b[(b, c)] - drop[('b', b, c)]
        hb = pg.hb[b] - drop[('hb', b)]
        q2 = (nb + BETA * pb) / (hb + BETA)
        nt = pg.t[(a, b, c)] - drop[('t', a, b, c)]
        ht = pg.ht[(a, b)] - drop[('ht', a, b)]
        q3 = (nt + BETA * q2) / (ht + BETA)
        bits -= math.log2(q3)
    return bits


def drop_of(words):
    d = Counter()
    for w in words:
        for a, b, c in grams(w):
            d[('t', a, b, c)] += 1
            d[('ht', a, b)] += 1
            d[('b', b, c)] += 1
            d[('hb', b)] += 1
    return d


def lev_le(a, b, r):
    """Levenshtein distance of a and b is at most r (r <= 2)."""
    if abs(len(a) - len(b)) > r:
        return False
    if a == b:
        return True
    if r == 0:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        lo = cur[0]
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            lo = min(lo, cur[j])
        if lo > r:
            return False
        prev = cur
    return prev[-1] <= r


# ---------- one text ----------

def score_text(pages, langs, tsets=('T1', 'T2'), groups=None):
    """pages -> list of word lists (one per page); langs per page. -> {(lang, T): [(page, {r: gain})]}"""
    out = defaultdict(list)
    for L in sorted(set(langs)):
        idx = [i for i, x in enumerate(langs) if x == L]
        tot = Counter(w for i in idx for w in pages[i])
        alphabet = sorted({ch for w in tot for ch in w} | {EOS})
        full = Counts()
        for w, k in tot.items():
            full.add(w, k)
        pc = {}
        for i in idx:
            c = Counts()
            for w in pages[i]:
                c.add(w)
            pc[i] = c
        size = {i: len(pages[i]) for i in idx}
        if groups is None:
            ctl = {i: sorted((j for j in idx if j != i), key=lambda j: (abs(size[j] - size[i]), j))[:CTL] for i in idx}
        else:
            ctl = {i: sorted((j for j in idx if j != i and groups[j] == groups[i]), key=lambda j: (abs(j - i), j))[:CTL]
                   for i in idx}
        cache = {}

        def near(u, v):
            key = (u, v) if u <= v else (v, u)
            if key not in cache:
                cache[key] = 0 if u == v else (1 if lev_le(u, v, 1) else (2 if lev_le(u, v, 2) else 3))
            return cache[key]

        for i in idx:
            if not ctl[i]:
                continue
            bgc = Counts()
            bgc.t, bgc.b, bgc.u = full.t.copy(), full.b.copy(), full.u.copy()
            bgc.ht, bgc.hb, bgc.nt, bgc.nb, bgc.n = full.ht.copy(), full.hb.copy(), full.nt.copy(), full.nb.copy(), full.n
            for j in [i] + ctl[i]:
                for w in pages[j]:
                    bgc.add(w, -1)
            bg = Background(bgc, alphabet)
            for pos, w in enumerate(pages[i]):
                if len(w) < 3:
                    continue
                f = tot[w]
                T = 'T1' if f == 1 else ('T2' if 3 <= f <= 19 else None)
                if T not in tsets:
                    continue
                own = pages[i][:pos] + pages[i][pos + 1:]
                gains = {}
                for r in RADII:
                    d_own = drop_of([w] + [v for v in own if near(w, v) <= r])
                    b_own = page_bits(w, bg, pc[i], d_own)
                    b_ctl = 0.
                    for j in ctl[i]:
                        b_ctl += page_bits(w, bg, pc[j], drop_of([v for v in pages[j] if near(w, v) <= r]))
                    gains[r] = b_ctl / len(ctl[i]) - b_own
                out[(L, T)].append((i, gains))
    return out


def summarise(rows, seed):
    """rows [(page, {r: gain})] -> n, {r: (G, lo, hi)}, {r: R}"""
    byp = defaultdict(list)
    for p, g in rows:
        byp[p].append(g)
    pages = sorted(byp)
    n = len(rows)
    G = {r: sum(g[r] for _, g in rows) / n for r in RADII}
    rng = random.Random(seed)
    boots = {r: [] for r in RADII}
    for _ in range(BOOT):
        s = {r: 0. for r in RADII}
        m = 0
        for p in (rng.choice(pages) for _ in pages):
            for g in byp[p]:
                for r in RADII:
                    s[r] += g[r]
                m += 1
        for r in RADII:
            boots[r].append(s[r] / m)
    out = {}
    for r in RADII:
        b = sorted(boots[r])
        out[r] = (G[r], b[int(0.025 * BOOT)], b[int(0.975 * BOOT) - 1])
    R = {r: (G[r] / G[0] if G[0] > 0 else float('nan')) for r in RADII}
    return n, out, R


def verdict(s, R):
    if s[0][1] <= 0:
        return 'помощи нет'
    if s[2][1] > 0 and R[2] >= 0.5:
        return 'знаки'
    if R[2] <= 0.25:
        return 'семьи'
    return 'смешанное'


def fmt(x):
    return f'{x:+.4f}'


def report(name, res, seed):
    verdicts = {}
    for (L, T) in sorted(res):
        n, s, R = summarise(res[(L, T)], seed)
        v = verdict(s, R)
        verdicts[(L, T)] = v
        cells = '  '.join(f'G{r} {fmt(s[r][0])} [{fmt(s[r][1])} … {fmt(s[r][2])}]' for r in RADII)
        print(f'{name:22s} {L:3s} {T}  n {n:5d}  {cells}  R1 {R[1]:.2f}  R2 {R[2]:.2f}  → {v}')
    return verdicts


# ---------- texts ----------

def ms_pages(sections=False):
    by, lang, sec = {}, {}, {}
    for l in voy.lines(voy.load('data/pages.json')):
        if l['lang'] in ('A', 'B') and l['words']:
            by.setdefault(l['page'], []).extend(l['words'])
            lang[l['page']] = l['lang']
            sec[l['page']] = l['section']
    keys = list(by)
    if sections:
        return [by[k] for k in keys], [lang[k] for k in keys], [sec[k] for k in keys]
    return [by[k] for k in keys], [lang[k] for k in keys]


def shuffled(pages, langs, rng):
    out = [None] * len(pages)
    for L in sorted(set(langs)):
        idx = [i for i, x in enumerate(langs) if x == L]
        pool = [w for i in idx for w in pages[i]]
        rng.shuffle(pool)
        k = 0
        for i in idx:
            out[i] = pool[k:k + len(pages[i])]
            k += len(pages[i])
    return out


def planted_signs(pages, rng):
    """K1: words from the language's sign model with a per-page bigram multiplier; same page sizes."""
    cnt = Counts()
    for p in pages:
        for w in p:
            cnt.add(w)
    alphabet = sorted({ch for p in pages for w in p for ch in w})
    syms = alphabet + [EOS]
    bg = Background(cnt, syms)
    lens = Counter(len(w) for p in pages for w in p)
    maxlen = max(lens) + 2
    out = []
    for p in pages:
        z = defaultdict(lambda: rng.gauss(0, 1))
        words = []
        for _ in p:
            a, b, w = BOS, BOS, ''
            while True:
                ws = [bg.p3(a, b, c) * math.exp(SIG * z[(b, c)]) for c in syms]
                if len(w) < 1:
                    ws[-1] = 0.
                c = rng.choices(syms, ws)[0]
                if c == EOS or len(w) >= maxlen:
                    break
                w += c
                a, b = b, c
            words.append(w)
        out.append(words)
    return out


def planted_families(pages, rng):
    """K2: words shuffled across pages, then FAM_F of each page's tokens replaced by members of FAM_N page families."""
    base = shuffled(pages, ['x'] * len(pages), rng)
    uni = Counter(ch for p in pages for w in p for ch in w)
    chars, wts = list(uni), list(uni.values())
    out = []
    for p in base:
        p = list(p)
        cand = [w for w in p if len(w) >= 4] or p
        stems = [rng.choice(cand) for _ in range(FAM_N)]
        for k in rng.sample(range(len(p)), int(round(FAM_F * len(p)))):
            s = rng.choice(stems)
            if rng.random() >= 0.3:
                op, i = rng.randrange(3), rng.randrange(len(s))
                if op == 0:
                    s = s[:i] + rng.choices(chars, wts)[0] + s[i + 1:]
                elif op == 1:
                    s = s[:i] + rng.choices(chars, wts)[0] + s[i:]
                elif len(s) > 3:
                    s = s[:i] + s[i + 1:]
            p[k] = s
        out.append(p)
    return out


def flat(pages):
    return [[w for l in p for w in l] for p in pages]


# ---------- gates and run ----------

def _gate_job(k):
    pages, langs = ms_pages()
    rng = random.Random(SEED + k)
    if k == 0:
        return 'K0', score_text(shuffled(pages, langs, rng), langs)
    a = [p for p, L in zip(pages, langs) if L == 'A']
    if k == 1:
        return 'K1', score_text(planted_signs(a, rng), ['A'] * len(a), ('T1',))
    return 'K2', score_text(planted_families(a, rng), ['A'] * len(a), ('T1',))


def gates():
    print(f'== Ворота (BETA {BETA}, контрольных страниц {CTL}, бутстрэп {BOOT} по страницам)')
    with multiprocessing.Pool(3) as pool:
        res = dict(pool.map(_gate_job, (0, 1, 2)))
    v0 = report('K0 перемешанная', res['K0'], SEED)
    v1 = report('K1 заложены знаки', res['K1'], SEED)
    v2 = report('K2 заложены семьи', res['K2'], SEED)
    g0 = all(v == 'помощи нет' for v in v0.values())
    g1 = v1[('A', 'T1')] == 'знаки'
    g2 = v2[('A', 'T1')] == 'семьи'
    print(f'K0: интервал G0 захватывает ноль везде {"✓" if g0 else "✗"}; K1: «знаки» {"✓" if g1 else "✗"}; '
          f'K2: «семьи» {"✓" if g2 else "✗"}')
    ok = g0 and g1 and g2
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


def _real_job(name):
    if name == 'рукопись':
        pages, langs = ms_pages()
        return name, score_text(pages, langs)
    pages, _ = OH.load_base(name)
    pages = flat(pages)
    return name, score_text(pages, ['-'] * len(pages))


def real():
    if not gates():
        sys.exit(1)
    print('\n== Тексты')
    names = ['рукопись'] + list(OH.RULE_MS) + [OH.DANTE]
    with multiprocessing.Pool(4) as pool:
        res = dict(pool.map(_real_job, names))
    for nm in names:
        report(nm, res[nm], SEED)


def _near_job(name):
    if name == 'рукопись':
        pages, langs, secs = ms_pages(sections=True)
        return name, score_text(pages, langs, groups=secs)
    pages, _ = OH.load_base(name)
    pages = flat(pages)
    return name, score_text(pages, ['-'] * len(pages), groups=['-'] * len(pages))


def near():
    """Supplement after the run (not under the rule): controls are the CTL pages nearest in the text's order, of the
    same language and, in the manuscript, the same section (voy section); pages without such a page are left out."""
    print('== Дополнение после прогона: контрольные страницы - ближайшие по порядку, тот же язык и раздел')
    names = ['рукопись'] + list(OH.RULE_MS) + [OH.DANTE]
    with multiprocessing.Pool(4) as pool:
        res = dict(pool.map(_near_job, names))
    for nm in names:
        report(nm, res[nm], SEED)


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
    elif '--near' in sys.argv:
        near()
    else:
        print(__doc__)
