"""Section 88: are the line-edge forms ordinary words changed at the edge, or a lexicon of their own?

Two models of the exact spelling of the first word of a line (start) and of the last word of a line (end):
  T (transformation): w = r(b), b a word of the mid-line vocabulary (bans.Unigram over the training mid-line words:
    Good-Turing + a 3-sign letter chain, so every string has a probability), r a rule on the edge sign: identity; add a
    sign; replace the edge sign; drop the edge sign (start: the first sign; end: the last sign). P(r | edge sign of b)
    is fitted by EM on the training edge words, add-0.1 over the applicable rules.
      P_T(w) = sum over (r, b) with r(b) = w of P(r | edge sign of b) * P_mid(b).
  L (lexicon of its own): bans.Unigram over the training edge words, its letter chain trained on edge words only.
  T0: identity only (the edge word is just a mid-line word) -- does the rule add anything beyond reuse?
Held out twice: bifolia (two folds by bifolium; the test pages are never trained on) and bases (base types are split in
two halves by CRC32; EM sees only training edge words whose mid-vocabulary candidate bases other than the word itself
all fall in half A; the decisive test words are those whose candidates all fall in half B and whose form was never an
edge word in training). Score: log2 P(w) per test edge word, model against model; 95 % by resampling test pages.
Rule (findings.md, section 88, before the run): productive transformation if on the decisive words T beats L and T
beats T0, both with the lower end above 0; a lexicon of its own if L beats T on all test edge words with the lower end
above 0 and T does not beat L on the decisive words (upper end <= 0); otherwise undecided. Known answers: a planted
transformation (y- added to line-first words on a ch/sh base, from mid-line words) must come out productive; a planted
foreign lexicon (line-first words from Dante) must not, nor a lexicon of its own that spells like the real line-first
words (1500 strings from a letter chain trained on them, Zipf frequencies).
usage: python3 -I scripts/edge_transform.py [--selftest] [--real]"""
import math
import os
import random
import sys
import zlib
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bans
import voy

EM_ITER = 40
ALPHA = 0.1
NBOOT = 2000
SEED = 8801


def edge_of(w, side):
    return w[0] if side == 'start' else w[-1]


def rules_for(alphabet):
    return ['id'] + [('add', c) for c in alphabet] + [('rep', c) for c in alphabet] + ['drop']


def apply_rule(r, b, side):
    if r == 'id': return b
    if r == 'drop': return (b[1:] if side == 'start' else b[:-1]) if len(b) > 1 else None
    k, c = r
    if k == 'add': return c + b if side == 'start' else b + c
    return c + b[1:] if side == 'start' else b[:-1] + c


def candidates(w, alphabet, side):
    """All (rule, base) with rule(base) == w."""
    out = [('id', w)]
    if len(w) > 1:
        out.append((('add', edge_of(w, side)), w[1:] if side == 'start' else w[:-1]))
    for c in alphabet:
        b = c + w[1:] if side == 'start' else w[:-1] + c
        if b != w: out.append((('rep', edge_of(w, side)), b))
        out.append(('drop', c + w if side == 'start' else w + c))
    return out


class T:
    def __init__(self, mid_words, edge_train, alphabet, side, rules=None, base_ok=None):
        self.side, self.alphabet = side, alphabet
        self.U = bans.Unigram(mid_words, bans.Chain(mid_words, alphabet))
        self.rules = rules or rules_for(alphabet)
        self.p = {}
        self.cache = {}
        train = [w for w in edge_train if base_ok is None or base_ok(w)]
        self.fit(train)

    def pb(self, b):
        x = self.cache.get(b)
        if x is None: x = self.cache[b] = self.U.p(b)
        return x

    def applicable(self, b):
        return [r for r in self.rules if apply_rule(r, b, self.side) is not None]

    def pr(self, r, b):
        e = edge_of(b, self.side)
        tab = self.p.get(e)
        app = self.applicable(b)
        if r not in app: return 0.
        if tab is None: return 1 / len(app)
        z = sum(tab.get(x, 0.) + ALPHA for x in app)
        return (tab.get(r, 0.) + ALPHA) / z

    def fit(self, train):
        for _ in range(EM_ITER):
            acc = defaultdict(lambda: defaultdict(float))
            for w in train:
                cs = [(r, b, self.pr(r, b) * self.pb(b)) for r, b in candidates(w, self.alphabet, self.side)]
                if self.rules != rules_for(self.alphabet):
                    cs = [x for x in cs if x[0] in self.rules]
                z = sum(x for _, _, x in cs)
                if z <= 0: continue
                for r, b, x in cs:
                    acc[edge_of(b, self.side)][r] += x / z
            self.p = {e: dict(t) for e, t in acc.items()}

    def logp(self, w):
        s = sum(self.pr(r, b) * self.pb(b) for r, b in candidates(w, self.alphabet, self.side) if r in self.rules)
        return math.log2(s) if s > 0 else -200.


class L:
    def __init__(self, edge_train, alphabet):
        self.U = bans.Unigram(edge_train, bans.Chain(edge_train, alphabet))

    def logp(self, w):
        return math.log2(self.U.p(w))


# ---------- data ----------

def pages_with_folds():
    pages = bans.voynich()
    keys = sorted({p['b'] or ('page', p['name']) for p in pages}, key=repr)
    fold = {k: i % 2 for i, k in enumerate(keys)}
    for p in pages: p['fold'] = fold[p['b'] or ('page', p['name'])]
    return pages


def split_words(pages):
    """-> (mid-line words, line-first words, line-last words) with page index for the edge words."""
    mid, first, last = [], [], []
    for pi, p in enumerate(pages):
        for l in p['lines']:
            if len(l) < 3: continue
            first.append((pi, l[0])); last.append((pi, l[-1]))
            mid += l[1:-1]
    return mid, first, last


def half(b):
    return zlib.crc32(b.encode()) % 2


def cand_bases(w, side, alphabet, vocab):
    return {b for r, b in candidates(w, alphabet, side) if r != 'id' and b in vocab}


def evaluate(pages, side, alphabet, label, verbose=True):
    """Two folds by bifolium; -> per test word dict(page, w, decisive, lT, lL, lT0)."""
    out = []
    for f in (0, 1):
        tr = [p for p in pages if p['fold'] != f]
        te = [(pi, p) for pi, p in enumerate(pages) if p['fold'] == f]
        mid, first, last = split_words(tr)
        edge_tr = [w for _, w in (first if side == 'start' else last)]
        vocab = set(mid)
        seen_edge = set(edge_tr)
        okA = lambda w: all(half(b) == 0 for b in cand_bases(w, side, alphabet, vocab))
        mT = T(mid, edge_tr, alphabet, side, base_ok=okA)
        mT0 = T(mid, edge_tr, alphabet, side, rules=['id'])
        mL = L(edge_tr, alphabet)
        for pi, p in te:
            for l in p['lines']:
                if len(l) < 3: continue
                w = l[0] if side == 'start' else l[-1]
                cb = cand_bases(w, side, alphabet, vocab)
                dec = bool(cb) and all(half(b) == 1 for b in cb) and w not in seen_edge
                out.append(dict(page=pi, w=w, decisive=dec, lT=mT.logp(w), lL=mL.logp(w), lT0=mT0.logp(w)))
        if verbose:
            top = sorted(((e, r, v) for e, t in mT.p.items() for r, v in t.items() if r != 'id'),
                         key=lambda x: -x[2])[:8]
            print(f'   {label} {side} fold {f}: rules fitted on {sum(okA(w) for w in edge_tr)} of {len(edge_tr)} '
                  f'training edge words; top non-identity rules (edge sign of base, rule, expected count): '
                  + ', '.join(f'{e}:{r if isinstance(r, str) else r[0] + "+" + r[1]} {v:.0f}' for e, r, v in top),
                  flush=True)
    return out


def boot(rows, key, npg, seed=SEED):
    S = defaultdict(float); C = defaultdict(int)
    for r in rows:
        S[r['page']] += key(r); C[r['page']] += 1
    pages = sorted(S)
    tot = sum(S.values()) / sum(C.values())
    rng = random.Random(seed)
    bs = []
    for _ in range(NBOOT):
        idx = [rng.choice(pages) for _ in pages]
        bs.append(sum(S[i] for i in idx) / max(sum(C[i] for i in idx), 1))
    bs.sort()
    return tot, bs[int(.025 * NBOOT)], bs[int(.975 * NBOOT) - 1]


def verdict(rows, npg, label):
    dec = [r for r in rows if r['decisive']]
    res = {}
    for name, sub in (('все слова края', rows), ('решающие (новые основы, новая форма)', dec)):
        for cmp, key in (('T − L', lambda r: r['lT'] - r['lL']), ('T − T0', lambda r: r['lT'] - r['lT0'])):
            res[name, cmp] = boot(sub, key, npg) if sub else (float('nan'),) * 3
            t, lo, hi = res[name, cmp]
            print(f'     {label}: {name} ({len(sub)} слов): {cmp} = {t:+.3f} бита на слово [{lo:+.3f}…{hi:+.3f}]')
    d_tl, d_tt0 = res['решающие (новые основы, новая форма)', 'T − L'], res['решающие (новые основы, новая форма)', 'T − T0']
    a_tl = res['все слова края', 'T − L']
    if d_tl[1] > 0 and d_tt0[1] > 0:
        v = 'продуктивное преобразование'
    elif a_tl[2] < 0 and d_tl[2] <= 0:
        v = 'отдельный словарь'
    else:
        v = 'не решено'
    print(f'     {label}: по правилу — {v}')
    return v


# ---------- known answers ----------

def plant_transform(pages, seed):
    """Line-first words replaced: a mid-line word of the same page set, drawn by frequency; if it is on a ch/sh base,
    y- is added with probability 0.5."""
    rng = random.Random(seed)
    mid = [w for p in pages for l in p['lines'] if len(l) >= 3 for w in l[1:-1]]
    out = []
    for p in pages:
        nl = []
        for l in p['lines']:
            if len(l) >= 3:
                w = rng.choice(mid)
                if w[:2] in ('ch', 'sh') and rng.random() < .5: w = 'y' + w
                l = [w] + l[1:]
            nl.append(l)
        out.append(dict(p, lines=nl))
    return out


def plant_foreign(pages, seed):
    """Line-first words replaced by words of Dante (a lexicon unrelated to the mid-line words)."""
    rng = random.Random(seed)
    words = [w for l in open('data/stream/Данте_plain.txt', encoding='utf-8') for w in l.split()]
    words = [w for w in words if w.isalpha()]
    out = []
    for p in pages:
        out.append(dict(p, lines=[[rng.choice(words)] + l[1:] if len(l) >= 3 else l for l in p['lines']]))
    return out


def plant_lookalike(pages, seed, n_types=1500):
    """A lexicon of its own that spells like the real line-first words: n_types strings from a 3-sign letter chain
    trained on the real line-first words (none built from mid-line words by rule), used with Zipf frequencies."""
    rng = random.Random(seed)
    firsts = [l[0] for p in pages for l in p['lines'] if len(l) >= 3]
    nxt = defaultdict(Counter)
    for w in firsts:
        s = '^^' + w + '$'
        for i in range(2, len(s)): nxt[s[i - 2:i]][s[i]] += 1
    lex = set()
    while len(lex) < n_types:
        ctx, w = '^^', ''
        while len(w) < 15:
            c = nxt[ctx]; ch = rng.choices(list(c), list(c.values()))[0]
            if ch == '$': break
            w += ch; ctx = ctx[1] + ch
        if w: lex.add(w)
    lex = sorted(lex); rng.shuffle(lex)
    wts = [1 / (k + 1) for k in range(len(lex))]
    return [dict(p, lines=[[rng.choices(lex, wts)[0]] + l[1:] if len(l) >= 3 else l for l in p['lines']])
            for p in pages]


def selftest():
    pages = pages_with_folds()
    ok = True
    for name, pg, want in (('заложено преобразование', plant_transform(pages, SEED + 1), True),
                           ('заложен чужой словарь (Данте)', plant_foreign(pages, SEED + 2), False),
                           ('заложен свой словарь с правописанием слов начала строки', plant_lookalike(pages, SEED + 3),
                            False)):
        alphabet = sorted({c for p in pg for l in p['lines'] for w in l for c in w})
        rows = evaluate(pg, 'start', alphabet, name, verbose=False)
        v = verdict(rows, len(pg), name)
        good = (v == 'продуктивное преобразование') == want
        print(f'SELFTEST {name}: {v} — {"как нужно" if good else "НЕ КАК НУЖНО"}')
        ok &= good
    print('SELFTEST', 'passed' if ok else 'FAILED')
    return ok


def main():
    if not selftest(): sys.exit(1)
    if '--real' not in sys.argv: return
    pages = pages_with_folds()
    alphabet = sorted({c for p in pages for l in p['lines'] for w in l for c in w})
    for side, label in (('start', 'начало строки'), ('end', 'конец строки')):
        print(f'\n== {label}')
        rows = evaluate(pages, side, alphabet, label)
        verdict(rows, len(pages), label)


if __name__ == '__main__':
    main()
