# Mechanism: syllable-by-syllable writing of Hawaiian (Wikipedia, wiki:Hawaiian) with a constant syllabary and no
# word codebook. Every source word is split into (consonant, vowels) syllables; a fixed table sends the consonant
# (h k l m n p w, none) to a sign group (sh / k / d) and each vowel to a sign (a e o), long vowels are not marked.
# The tables are narrow, so the text is low-entropy and words are short; Hawaiian has few word types, so the
# vocabulary is widened by the scribe rules below, not by a table of words.
# Scribe rules: (1) each page has a "hand" (one of 8 bit patterns, minimum distance 3): for each of five
# allograph swaps (a/e, c/s, k/t, l/r, d/n) the hand either keeps the usual sign or uses its twin in every word of
# the page, so all words of a page share sign preferences and variants (page excess, page-level sign preferences,
# K4); (2) rarer neighbouring words are sometimes written as one word (compound; align lists both base words);
# (3) a frequent word in a "variant line" (a minority of lines) often takes a one-sign ending, a rare word a
# random one-sign change: line-level and page-level families of near-equal frequent words (K2, K3); (4) after a
# frequent word an adjacent copy sometimes appears (an insertion, align = [], under 1 %), by frequency class (K1);
# (5) inside a line a word may begin with a sign taken from the end of the previous word by a fixed rule of the word
# (sandhi), not across the line break; line-first words sometimes take a gallows start, line-last words -m / -y.
# Faithfulness: source words are written in order, one written word per source word or per compound; align = indices.
# Known limit: K5 (page preferences without 3-sign shared chunks) is not met: 31-49 % of the page's help survives
# removing words that share a 3-sign piece, 50 % is needed; a wider sign alphabet raises that share but also h2.
import random, re

LONG = {'ā': 'a', 'ē': 'e', 'ī': 'i', 'ō': 'o', 'ū': 'u', 'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u'}
ONS = {'': '', 'h': 'sh', 'k': 'k', 'l': 'd', 'm': 'sh', 'n': 'd', 'p': 'k', 'w': 'sh'}
VOW = {'a': 'a', 'e': 'e', 'i': 'e', 'o': 'o', 'u': 'o'}
VL = ''
RX = re.compile(r'([^aeiouāēīōūáéíóú]*)([aeiouāēīōūáéíóú]+)')
LMP = 0.25
LMUL = [3.6, 0.1]
MERGE = 0.25
MERGE2 = 0.0
RARE = 40
FRQ = 400
DT = [0.0, 0.0, 0.0085]
VD = [0.0, 0.2, 0.2]
VAR2 = 0.5
VAR3 = 0.8
RV = [0.35, 0.1, 0.25]
JUNC = 0.24
TAILP = 0.07
HEADP = 0.14
HANDS = ['000000', '100110', '010101', '001011', '110011', '101101', '011110', '111000']
CIPH = [{'a': 'e', 'e': 'a'}, {'c': 's', 's': 'c'}, {'k': 't', 't': 'k'}, {'l': 'r', 'r': 'l'}, {'d': 'n', 'n': 'd'}]
STARTS = ['p', 'p', 't', 'k', 'f']
JT = {'y': 'ch', 'n': 'd', 'l': 'sh', 'r': 'qo', 'm': 'k', 's': 't', 'o': 'ch', 'd': 'qo', 'a': 'd', 'e': 'k', 'h': 'sh'}
VARS = 'ylrdn'
VSET = 'ylrdnmskoa'
NV = 2


def enc(w):
    out = ''
    for m in RX.finditer(w.lower()):
        c = m.group(1)[-1:]
        out += ONS.get(c, 'sh') if c else ''
        for v in m.group(2):
            out += VOW[LONG.get(v, v)] + (VL if v in LONG else '')
    return out or 'qo'


def vary(w, rng, vs):
    r = rng.random()
    if r < 0.4 or len(w) < 3:
        return w + rng.choice(vs)
    if r < 0.7:
        return w[:-1]
    return w[:-1] + rng.choice(vs)


def cls(f):
    return 0 if f <= RARE else 1 if f <= FRQ else 2


def generate(shape, seed, read):
    rng = random.Random(seed)
    src = read('wiki:Hawaiian')
    n_src = len(src)
    i = 0
    freq = {}
    for t in src:
        freq[t] = freq.get(t, 0) + 1
    cache = {}

    def nxt():
        nonlocal i
        k = src[i % n_src]
        i += 1
        if k not in cache:
            cache[k] = enc(k)
        return cache[k], freq[k], i - 1

    out = []
    aln = []
    for pg in shape:
        pp = []
        pa = []
        hand = {}
        vs = 'y'
        for cm, bit in zip(CIPH, rng.choice(HANDS)):
            if bit == '1':
                hand.update(cm)
        for par in pg['pars']:
            pl = []
            qa = []
            for n in par:
                ln = []
                la = []
                raw = []
                pc = 0
                lm = LMUL[0] if rng.random() < LMP else LMUL[1]
                for j in range(n):
                    w, fq, ix = nxt()
                    ids = [ix]
                    c = cls(fq)
                    if j > 0 and rng.random() < DT[pc]:
                        w = raw[-1]
                        ids = []
                        i -= 1
                        c = pc
                    elif rng.random() < (MERGE if c == 0 else MERGE2):
                        w2, _, i2 = nxt()
                        w += w2
                        ids = [ix, i2]
                    pc = c
                    same = bool(raw) and w == raw[-1]
                    o = w
                    if same:
                        var = ids and rng.random() > VD[c]
                    else:
                        var = w in raw and rng.random() < (VAR2 if c == 0 else VAR3)
                    raw.append(o)
                    if same and not var:
                        ln.append(ln[-1]); la.append(ids)
                        continue
                    if var:
                        w = vary(w, rng, vs)
                    elif ids and rng.random() < RV[c] * lm:
                        w = vary(w, rng, 'y')
                    if hand:
                        w = ''.join(hand.get(ch, ch) for ch in w)
                    if j == 0:
                        if rng.random() < HEADP:
                            w = rng.choice(STARTS) + w.lstrip('qockhstpf')
                    elif ids and (sum(map(ord, o)) * 7 + len(o) * 13) % 100 < JUNC * 100:
                        w = JT.get(ln[-1][-1], 'o') + w.lstrip('qockhstpfdlrnyh')
                    if j == n - 1 and rng.random() < TAILP:
                        w += rng.choice(['m', 'm', 'm', 'y'])
                    ln.append(w)
                    la.append(ids)
                pl.append(ln)
                qa.append(la)
            pp.append(pl)
            pa.append(qa)
        out.append(pp)
        aln.append(pa)
    return {'pages': out, 'base': 'wiki:Hawaiian', 'align': aln}
