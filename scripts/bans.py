"""Section 63. One count for every model: Turing's weight of evidence, in decibans per word.

A model is trained on the even pages of a text (book order) and predicts every word of the odd pages, word by word,
knowing what came before on the page and where the line breaks are. The gain of a step = 10 log10 of the ratio of the
probabilities it and the previous step give the words, averaged per word (decibans; 1 bit = 3.01 dB). Steps:
  0. words: frequencies of the training words; the Good-Turing share of unseen words (hapaxes / words) is spread over
     new words by a letter chain with a 3-sign memory (as synth.py), so the model gives every string a probability;
  1. + page vocabulary: a share lc of the probability goes to the words already written on the page;
  2. + edit of a recent word: a share le goes, evenly, to the training words one sign away from one of the last 20
     words of the page;
  3. + junction: probabilities reweighted by P(first sign | last sign of the previous word in the line, '^' at line
     start) / P(first sign), renormalised exactly over the training words and the words of steps 1-2;
  4. + line-edge forms: also by P(last sign | last word of the line or not) / P(last sign);
  5. + bifolium: a share lb goes to the words of the training pages of the same bifolium; control 5': the same number
     of training pages from other bifolia of the same quire.
Mixture shares are fitted on the even pages alone (words of every 4th page from 0, shares tuned on every 4th from 2).
Intervals: 95 % bootstrap over the odd pages. Rule (findings.md, section 63): a step counts if the lower end of its
interval is above 0; the bifolium counts if step 5 beats its control 5' with the lower end above 0.
usage: python3 -I scripts/bans.py [--selftest] [--real]"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_timm as PT
import voy

DB = 10 / math.log(10)
GRID = (0.01, 0.03, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5)
RECENT = 20


# ---------- texts: pages = dicts(name, lines, q, b) in book order ----------

def voynich(path='data/pages.json'):
    P = voy.load(path)
    meta = {p['page']: p['meta'] for p in P}
    by = {}
    order = []
    for l in voy.lines(P):
        if not l['words']: continue
        if l['page'] not in by:
            by[l['page']] = []; order.append(l['page'])
        by[l['page']].append(l['words'])
    out = []
    for n in order:
        f = pc.folio(n)
        m = meta[n]
        b = (m.get('Q'), m.get('B')) if f and not f[2] and m.get('B') else None
        out.append(dict(name=n, lines=by[n], q=m.get('Q'), b=b))
    return out


def lines_file(path, bind=False):
    ls = [l for l in PT.read_lines(path) if l]
    pages = [ls[i:i + PT.PER_PAGE] for i in range(0, len(ls), PT.PER_PAGE)]
    if not bind:
        return [dict(name=str(i), lines=p, q=None, b=None) for i, p in enumerate(pages)]
    return [dict(name=p['name'], lines=p['toks'], q=p['meta']['Q'], b=(p['meta']['Q'], p['meta']['B']))
            for p in PT.bind(pages)]


def german(paths):
    import same_position as SP
    out = []
    for p in paths:
        for pg in SP.german_pages(p):
            ls = [l for l in pg if l]
            if ls: out.append(dict(name=f'{p}:{len(out)}', lines=ls, q=None, b=None))
    return out


# ---------- model parts ----------

class Chain:
    def __init__(self, words, alphabet, k=3, delta=.1):
        self.k, self.delta = k, delta
        self.n = defaultdict(Counter)
        for w in words:
            s = '^' * k + w + '$'
            for i in range(k, len(s)): self.n[s[i - k:i]][s[i]] += 1
        self.tot = {c: sum(v.values()) for c, v in self.n.items()}
        self.A = len(alphabet) + 1
        self.memo = {}

    def p(self, w):
        r = self.memo.get(w)
        if r is None:
            lp, ctx = 0., '^' * self.k
            for ch in w + '$':
                c = self.n.get(ctx)
                lp += math.log(((c[ch] if c else 0) + self.delta) / (self.tot.get(ctx, 0) + self.delta * self.A))
                ctx = (ctx + ch)[-self.k:]
            r = self.memo[w] = math.exp(lp)
        return r


class Unigram:
    def __init__(self, words, chain):
        self.C = Counter(words); self.N = len(words)
        self.p0 = sum(v == 1 for v in self.C.values()) / self.N
        self.chain = chain
        self.qseen = sum(chain.p(v) for v in self.C)

    def p(self, w):
        c = self.C.get(w)
        if c: return (1 - self.p0) * c / self.N
        return self.p0 * self.chain.p(w) / (1 - self.qseen)


def ratio_table(pairs, keys_a, keys_b, s=.5):
    """P(b | a) / P(b), add-s smoothed."""
    jb = Counter(b for _, b in pairs); n = len(pairs)
    pb = {b: (jb[b] + s) / (n + s * len(keys_b)) for b in keys_b}
    ja = defaultdict(Counter)
    for a, b in pairs: ja[a][b] += 1
    out = {}
    for a in keys_a:
        na = sum(ja[a].values())
        out[a] = {b: ((ja[a][b] + s) / (na + s * len(keys_b))) / pb[b] for b in keys_b}
    return out


class Model:
    def __init__(self, train_pages, alphabet):
        words = [w for p in train_pages for l in p['lines'] for w in l]
        self.alpha = alphabet
        self.chain = Chain(words, alphabet)
        self.L0 = Unigram(words, self.chain)
        self.V = self.L0.C
        signs = sorted(alphabet)
        lasts = signs + ['^']
        jp, ep = [], []
        for p in train_pages:
            for l in p['lines']:
                for i, w in enumerate(l):
                    jp.append(('^' if i == 0 else l[i - 1][-1], w[0]))
                    ep.append((i == len(l) - 1, w[-1]))
        self.J = ratio_table(jp, lasts, signs)
        self.E = ratio_table(ep, (True, False), signs)
        self.TJ, self.TJE = {}, {}
        for l in lasts:
            self.TJ[l] = sum(self.L0.p(v) * self.J[l][v[0]] for v in self.V)
            for f in (True, False):
                self.TJE[(l, f)] = sum(self.L0.p(v) * self.J[l][v[0]] * self.E[f][v[-1]] for v in self.V)
        self.nb = {}
        # bifolium / quire pools from the training pages
        self.by_b, self.by_q = defaultdict(list), defaultdict(list)
        for p in train_pages:
            if p['b']: self.by_b[p['b']].append(p); self.by_q[p['q']].append(p)

    def neighbours(self, r):
        nb = self.nb.get(r)
        if nb is None:
            cand = set()
            for i in range(len(r) + 1):
                for c in self.alpha:
                    cand.add(r[:i] + c + r[i:])
                    if i < len(r): cand.add(r[:i] + c + r[i + 1:])
                if i < len(r): cand.add(r[:i] + r[i + 1:])
            cand.discard(r)
            nb = self.nb[r] = [v for v in cand if v in self.V]
        return nb

    def pools(self, page, rng):
        """Bifolium and control word distributions for a test page (from training pages only)."""
        if not page['b']: return None, None
        same = [p for p in self.by_b.get(page['b'], []) if p['name'] != page['name']]
        if not same: return None, None
        other = [p for p in self.by_q.get(page['q'], []) if p['b'] != page['b']]
        if len(other) < len(same): return None, None
        ctl = rng.sample(other, len(same))
        dist = lambda ps: (lambda c: {w: v / sum(c.values()) for w, v in c.items()})(
            Counter(w for p in ps for l in p['lines'] for w in l))
        return dist(same), dist(ctl)

    def sums(self, dist, l, f):
        sj = sje = 0.
        J, E = self.J[l], self.E[f]
        for u, pu in dist.items():
            x = pu * J.get(u[0], 1.)
            sj += x; sje += x * E.get(u[-1], 1.)
        return sj, sje

    def records(self, pages, seed=6301):
        """One record per word of the given pages: everything the probability formulas need."""
        rng = random.Random(seed)
        out = []
        for pi, page in enumerate(pages):
            bif, ctl = self.pools(page, rng)
            cache = Counter(); n_cache = 0; recent = []
            for line in page['lines']:
                for i, w in enumerate(line):
                    l = '^' if i == 0 else line[i - 1][-1]
                    f = i == len(line) - 1
                    J, E = self.J[l], self.E[f]
                    rec = dict(page=pi, L0=self.L0.p(w), inV=w in self.V,
                               FJ=J.get(w[0], 1.), FJE=J.get(w[0], 1.) * E.get(w[-1], 1.),
                               T=(self.TJ[l], self.TJE[(l, f)]), comp={})
                    cx = [0., 0., 0.]
                    if n_cache:
                        d = {u: c / n_cache for u, c in cache.items()}
                        rec['comp']['cache'] = (d.get(w, 0.),) + self.sums(d, l, f)
                        for u in cache:
                            if u not in self.V:
                                p0 = self.L0.p(u); x = p0 * J.get(u[0], 1.)
                                cx[0] += p0; cx[1] += x; cx[2] += x * E.get(u[-1], 1.)
                    ed = defaultdict(float)
                    rs = [r for r in dict.fromkeys(reversed(recent[-RECENT:])) if self.neighbours(r)]
                    for r in rs:
                        nb = self.nb[r]
                        for v in nb: ed[v] += 1 / len(nb) / len(rs)
                    if ed:
                        rec['comp']['edit'] = (ed.get(w, 0.),) + self.sums(ed, l, f)
                    for name, d in (('bif', bif), ('quire', ctl)):
                        if d: rec['comp'][name] = (d.get(w, 0.),) + self.sums(d, l, f)
                    rec['cx'] = cx
                    out.append(rec)
                    cache[w] += 1; n_cache += 1; recent.append(w)
        return out


def logp(rec, lam, typ, p0):
    """lam: {component: share}; typ: 'mix', 'J' or 'JE'."""
    a = {c: s for c, s in lam.items() if c in rec['comp']}
    a0 = 1 - sum(a.values())
    base = a0 * rec['L0'] + sum(s * rec['comp'][c][0] for c, s in a.items())
    if typ == 'mix':
        return math.log(base)
    inS = rec['inV'] or any(rec['comp'][c][0] > 0 for c in a)
    if not inS:
        return math.log(a0 * rec['L0'])
    k = 1 if typ == 'J' else 2
    F = rec['FJ'] if typ == 'J' else rec['FJE']
    BS = a0 * ((1 - p0) + rec['cx'][0]) + sum(a.values())
    SF = a0 * (rec['T'][k - 1] + rec['cx'][k]) + sum(s * rec['comp'][c][k] for c, s in a.items())
    return math.log(base * F * BS / SF)


STEPS = [('0', 'слова (Гуд–Тьюринг)', (), 'mix'), ('1', '+ словарь страницы', ('cache',), 'mix'),
         ('2', '+ правка недавнего слова', ('cache', 'edit'), 'mix'), ('3', '+ стык', ('cache', 'edit'), 'J'),
         ('4', '+ формы края строки', ('cache', 'edit'), 'JE'),
         ('5', '+ двойной лист', ('cache', 'edit', 'bif'), 'JE'),
         ("5'", "  контроль: другой двойной лист тетради", ('cache', 'edit', 'quire'), 'JE')]


def fit(recs, p0, with_bif):
    """Shares by grid search on tuning records: lc, then (lc, le), then lb and lq."""
    ll = lambda lam, typ='mix': sum(logp(r, lam, typ, p0) for r in recs)
    lc = max(GRID, key=lambda x: ll({'cache': x}))
    best = max(((x, y) for x in GRID for y in GRID if x + y < .9), key=lambda t: ll({'cache': t[0], 'edit': t[1]}))
    lam = {'cache': best[0], 'edit': best[1]}
    out = {'1': {'cache': lc}, '2': lam, '3': lam, '4': lam}
    if with_bif:
        for c, key in (('bif', '5'), ('quire', "5'")):
            x = max((g for g in GRID if g + sum(lam.values()) < .95), key=lambda g: ll(dict(lam, **{c: g}), 'JE'))
            out[key] = dict(lam, **{c: x})
    return out


def evaluate(pages, with_bif=False, label='', n_boot=2000, seed=6302):
    alphabet = sorted({c for p in pages for l in p['lines'] for w in l for c in w})
    even = pages[0::2]; odd = pages[1::2]
    tune_m = Model(even[0::2], alphabet)
    lam = fit(tune_m.records(even[1::2]), tune_m.L0.p0, with_bif)
    m = Model(even, alphabet)
    recs = m.records(odd)
    steps = [s for s in STEPS if with_bif or s[0] not in ('5', "5'")]
    lp = {}
    for key, _, _, typ in steps:
        L = lam.get(key, {})
        lp[key] = [logp(r, L, typ, m.L0.p0) for r in recs]
    # per page sums for the bootstrap
    npg = len(odd)
    def by_page(xs):
        s = [0.] * npg
        for r, x in zip(recs, xs): s[r['page']] += x
        return s
    cnt = by_page([1.] * len(recs))
    diffs = [('0', None)] + [(steps[i][0], steps[i - 1][0]) for i in range(1, len(steps)) if steps[i][0] != "5'"]
    if with_bif: diffs += [("5'", '4'), ('5', "5'")]
    rng = random.Random(seed)
    res = {}
    for a, b in diffs:
        xs = lp[a] if b is None else [x - y for x, y in zip(lp[a], lp[b])]
        if b is None: xs = [-x for x in xs]     # step 0: cross-entropy, nats per word (positive)
        s = by_page(xs)
        tot = sum(s) / sum(cnt) * DB
        boots = []
        for _ in range(n_boot):
            idx = [rng.randrange(npg) for _ in range(npg)]
            boots.append(sum(s[i] for i in idx) / max(sum(cnt[i] for i in idx), 1) * DB)
        boots.sort()
        res[(a, b)] = (tot, boots[int(.025 * n_boot)], boots[int(.975 * n_boot) - 1])
    print(f'\n== {label}: обучение {sum(len(l) for p in even for l in p["lines"])} слов, '
          f'проверка {len(recs)} слов на {npg} страницах; доли: ' +
          '; '.join(f'{k}: ' + ', '.join(f'{c} {v}' for c, v in L.items()) for k, L in lam.items() if k in ('2', '5', "5'")))
    t, lo, hi = res[('0', None)]
    print(f'   0  слова (Гуд–Тьюринг): {t / 3.0103:.2f} бита на слово ({t:.1f} дБ)')
    names = {s[0]: s[1] for s in STEPS}
    for (a, b), (t, lo, hi) in res.items():
        if b is None: continue
        tag = f'{a} − {b}'
        ok = 'считается' if lo > 0 else 'не считается'
        nm = names[a] if (a, b) != ('5', "5'") else 'двойной лист сверх контроля'
        print(f'   {tag:7s} {nm:40s} {t:+.3f} дБ на слово [{lo:+.3f}…{hi:+.3f}] — {ok}')
    return res


# ---------- known answers ----------

def plant_edits(pages, p=.1, seed=6303):
    """Replace a share p of words by a training-vocabulary neighbour (one sign away) of one of the last 20 words."""
    rng = random.Random(seed)
    V = set(w for pg in pages for l in pg['lines'] for w in l)
    alpha = sorted({c for w in V for c in w})
    out = []
    for pg in pages:
        recent, nl = [], []
        for l in pg['lines']:
            row = []
            for w in l:
                if recent and rng.random() < p:
                    r = rng.choice(recent[-RECENT:])
                    cand = [r[:i] + c + r[i + 1:] for i in range(len(r)) for c in alpha] + \
                           [r[:i] + r[i + 1:] for i in range(len(r))]
                    cand = [v for v in cand if v != r and v in V and v]
                    if cand: w = rng.choice(cand)
                row.append(w); recent.append(w)
            nl.append(row)
        out.append(dict(pg, lines=nl))
    return out


def shuffle_lines(pages, seed=6304):
    rng = random.Random(seed)
    return [dict(pg, lines=[voy.shuffled(l, rng) for l in pg['lines']]) for pg in pages]


def normalisation():
    """Toy text over two signs: the probabilities of all strings up to length 16 must sum to almost 1, for the plain
    word model and for the full reweighted model in one context."""
    rng = random.Random(6305)
    words = [''.join(rng.choice('ab') for _ in range(rng.choice((1, 2, 2, 3, 3, 4, 5)))) for _ in range(400)]
    lines = [words[i:i + 8] for i in range(0, 400, 8)]
    pages = [dict(name=str(k), lines=lines[i:i + 5], q='q', b=('q', k // 2)) for k, i in enumerate(range(0, 50, 5))]
    m = Model(pages[0::2], ['a', 'b'])
    allw = [''.join(t) for n in range(1, 17) for t in __import__('itertools').product('ab', repeat=n)]
    s0 = sum(m.L0.p(w) for w in allw)
    # one context: page 1 after its first 12 words, inside a line
    test = pages[1]
    lam = {'cache': .2, 'edit': .2, 'bif': .1}
    flat = [w for l in test['lines'] for w in l]
    probe = dict(test, lines=[flat[:12] + ['?']])
    tot = {}
    for typ in ('mix', 'J', 'JE'):
        t = 0.
        for w in allw:
            recs = m.records([dict(probe, lines=[flat[:12] + [w]])])
            t += math.exp(logp(recs[-1], lam, typ, m.L0.p0))
        tot[typ] = t
    print(f'  нормировка (два знака, все строки до 16 знаков): слова {s0:.5f}; полная модель: смесь {tot["mix"]:.5f}, '
          f'со стыком {tot["J"]:.5f}, со стыком и краем {tot["JE"]:.5f}')
    return all(abs(x - 1) < 1e-3 for x in [s0] + list(tot.values()))


def selftest():
    ok = normalisation()
    c = lines_file('data/stream/Цезарь_plain.txt')
    evaluate(c, label='Цезарь')
    evaluate(plant_edits(c), label='Цезарь, заложено: 10 % слов — правка недавнего слова')
    evaluate(shuffle_lines(c), label='Цезарь, слова перемешаны внутри строк')
    evaluate(lines_file('data/stream/Данте_plain.txt'), label='Данте')
    print('самопроверка нормировки ' + ('пройдена' if ok else 'НЕ ПРОЙДЕНА'))


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        selftest(); return
    if '--real' not in args:
        print(__doc__); return
    evaluate(voynich(), with_bif=True, label='рукопись Войнича')
    import period_ms as pm
    for label, pages, wb in (('Цезарь', lines_file('data/stream/Цезарь_plain.txt'), False),
                             ('Данте', lines_file('data/stream/Данте_plain.txt'), False),
                             ('немецкая проза 1400–1450, 6 рукописей', german(pm.POOL[:6]), False),
                             ('генератор Тимма, зерно 19', lines_file('data/gibberish/timm_4200_s19.txt', True), True),
                             ('генератор Тимма с правилами (раздел 56), зерно 19',
                              lines_file('data/gibberish/timm_rules_s19.txt', True), True),
                             ('шифр Naibbe', lines_file('data/naibbe/nathist_lines.txt', True), True)):
        evaluate(pages, with_bif=wb, label=label)


if __name__ == '__main__':
    main()
