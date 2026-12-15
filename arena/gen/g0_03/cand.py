# Mechanism: lexicon of word families + a stream of fresh variants, with page and line rules.
# Stems (core+vowel+tail, from sign tables sharpened by GAM so the sign chain has low entropy) form
# S families; each family gets a few variants by changing its prefix or suffix by one sign.
# Family weights are Zipfian (repeats, hapax tail) and every page multiplies them by its own
# log-normal factors (words of one page resemble each other: page pairs, page/other).
# A share PNEW of tokens are fresh words: a one-sign mutation of a page-weighted word or a new stem
# (hapaxes, number of types). Line rules by rejection sampling: the first word of a line must start
# with a gallows/sibilant-type sign, the last word end in m/g/n/l/r, and the first sign of a word
# must fit the last sign of the previous word (junction). Equal neighbours are thinned (RR).
import random, math, bisect

PRE = {'': 20, 'q': 14, 'o': 14, 'd': 10, 's': 7, 'ch': 8, 'sh': 5, 'y': 3, 'k': 3, 't': 3, 'p': 1.5, 'f': 1, 'l': 3, 'a': 4}
CORE = {'ch': 18, 'sh': 8, 'k': 10, 't': 8, 'd': 12, 'l': 9, 'r': 4, 'ke': 4, 'te': 3, 'p': 2, 'f': 1.2, 's': 5, 'ckh': 3, 'cth': 2, 'e': 4, 'a': 6, 'o': 6}
MID = {'': 11, 'e': 14, 'ee': 6, 'o': 12, 'a': 14, 'ai': 5, 'ol': 5, 'or': 4, 'ar': 5, 'al': 4, 'ed': 4, 'ek': 2, 'ot': 2, 'od': 3, 'eo': 3, 'ei': 2, 'i': 4}
TAIL = {'': 9, 'd': 9, 'k': 6, 't': 5, 'l': 8, 'r': 5, 'n': 6, 's': 4, 'ch': 3, 'e': 4, 'o': 3, 'a': 3, 'ke': 2, 'te': 2, 'in': 4, 'ir': 2, 'iin': 3}
SUF = {'y': 26, '': 4, 'dy': 14, 'n': 9, 'in': 9, 'l': 8, 'r': 7, 'ol': 4, 'm': 2, 's': 5, 'iin': 6, 'ey': 6, 'edy': 5, 'chy': 3, 'ky': 3, 'ty': 2, 'am': 2, 'g': 0.5, 'or': 2, 'al': 3, 'ar': 3, 'od': 2}
SUFL = {'y': 14, '': 3, 'dy': 6, 'n': 14, 'in': 6, 'l': 14, 'r': 14, 'ol': 7, 'm': 12, 's': 3, 'iin': 4, 'ey': 3, 'am': 5, 'g': 3, 'or': 6, 'al': 6, 'ar': 6, 'od': 3, 'edy': 2}
PREF = {'': 10, 'q': 6, 'o': 6, 'd': 8, 's': 6, 'ch': 8, 'sh': 8, 'y': 2, 'k': 10, 't': 10, 'p': 9, 'f': 6, 'l': 3, 'a': 4}
GAM = 3.6
for _t in (PRE, CORE, MID, TAIL, SUF, PREF, SUFL):
    for _k in _t:
        _t[_k] = _t[_k] ** GAM
T = {'PRE': PRE, 'CORE': CORE, 'MID': MID, 'TAIL': TAIL, 'SUF': SUF, 'PREF': PREF, 'SUFL': SUFL}
# junction: multiplier on prefix by class of previous word's last sign
JUN = {'y': 'qk', 'n': 'od', 'l': 'od', 'r': 'oy', 'm': 'd', 's': 'cy', 'd': 'cs', 'g': 'o'}
JD = 0.165
def wchoice(rng, tab, mult=None, ex=1.0):
    items = [(k, w ** ex) for k, w in tab.items()]
    if mult:
        ws = [w * mult.get(k, 1.0) for k, w in items]
    else:
        ws = [w for _, w in items]
    r = rng.random() * sum(ws)
    for (k, _), w in zip(items, ws):
        r -= w
        if r <= 0:
            return k
    return items[-1][0]

def mutate(rng, w):
    r = rng.random()
    i = rng.randrange(len(w))
    if r < 0.4:
        return w[:i] + wchoice(rng, MUT) + w[i + 1:]
    if r < 0.7:
        return w[:i] + wchoice(rng, MUT) + w[i:]
    if len(w) > 2:
        return w[:i] + w[i + 1:]
    return w

def mkstem(rng, ex=1.0):
    core = wchoice(rng, CORE, None, ex); mid = wchoice(rng, MID, None, ex); tail = wchoice(rng, TAIL, None, ex)
    if rng.random() < SHORT:
        mid = ''; tail = ''
    return core + mid + tail

def generate(shape, seed, read):
    rng = random.Random(seed)
    lex = []; fam = []; fw = []
    seen = set()
    for f in range(S):
        st = mkstem(rng)
        pre = wchoice(rng, PRE); suf = wchoice(rng, SUF)
        n = 1
        while rng.random() < PVAR and n < 12:
            n += 1
        zf = (f + 1.0 + KOFF) ** -ZA
        k = 0
        tries = 0
        while k < n and tries < 30:
            tries += 1
            if k == 0:
                p, q = pre, suf
            else:
                r = rng.random()
                p, q = pre, suf
                if r < 0.45:
                    p = wchoice(rng, PRE)
                elif r < 0.9:
                    q = wchoice(rng, SUF)
                else:
                    p = wchoice(rng, PRE); q = wchoice(rng, SUF)
            w = p + st + q
            if w in seen:
                continue
            seen.add(w)
            lex.append(w); fam.append(f)
            fw.append(zf * (1.0 if k == 0 else 0.15 + 0.5 * rng.random()))
            k += 1
    V = len(lex)
    lw = {}
    for L in 'AB':
        fm = [math.exp(rng.gauss(0, SL)) for _ in range(S)]
        lw[L] = [fw[k] * fm[fam[k]] for k in range(V)]
    out = []
    for pg in shape:
        L = pg['lang']
        pf = [math.exp(rng.gauss(0, SIG)) for _ in range(S)]
        cum = []
        t = 0.0
        for k in range(V):
            t += lw[L][k] * pf[fam[k]] * math.exp(rng.gauss(0, SIG2))
            cum.append(t)
        pars = []
        for p in pg['pars']:
            lines = []
            for n in p:
                line = []
                prev = None
                for i in range(n):
                    first = i == 0
                    last = i == n - 1 and n > 1
                    for _ in range(60):
                        j = bisect.bisect_left(cum, rng.random() * t)
                        if j >= V:
                            j = V - 1
                        w = lex[j]
                        if rng.random() < PNEW:
                            w = mutate(rng, w) if rng.random() < PMUT else wchoice(rng, PRE, None, FX) + mkstem(rng, FX) + wchoice(rng, SUF, None, FX)
                        a = 1.0
                        if first:
                            a *= 1.0 if w[0] in FIRST else FD
                        elif prev:
                            a *= 1.0 if w[0] in JUN.get(prev, 'ocdsqyk') else JD
                        if last:
                            a *= 1.0 if w[-1] in LAST else LD
                        if line and w == line[-1] and rng.random() < RR:
                            continue
                        if rng.random() * AMAX < a:
                            break
                    line.append(w)
                    prev = w[-1]
                lines.append(line)
            pars.append(lines)
        out.append(pars)
    return out
AMAX = 1.0
RR = 0.12
FX = 0.8
PNEW = 0.39
PMUT = 0.5
MUT = {'e': 5, 'o': 4, 'a': 4, 'y': 3, 'd': 3, 'l': 3, 'r': 2, 'i': 3, 'n': 2, 'k': 2, 't': 2, 'h': 1, 'c': 1, 's': 1}
FIRST = 'ptkfsc'
FD = 0.3
LAST = 'mgnlr'
LD = 0.12
S = 3500
PVAR = 0.5
ZA = 1.1
KOFF = 22
SL = 0.3
SIG = 1.4
SIG2 = 0.3
SHORT = 0.25
