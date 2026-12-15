# Mechanism: a four-slot sign grammar (onset / gallows / vowel core / ending, small tables) gives a tight
# word space (low h2, short words, many one-sign neighbours).  A global lexicon of grammar words with Zipf
# weights carries the repeated words; a fraction of tokens are fresh grammar words, or one-sign edits of
# words already on the same page (page-local neighbours -> excess of same-page pairs).  Each page also
# up-weights a random subset of the lexicon (page topic).  Tokens are drawn by rejection sampling with a
# (last sign -> next first sign) table (junction), line-start and line-end sign preferences.  Draws are
# independent within the line otherwise, so adjacent repeats stay at the shuffle expectation.
import random, math

def pick(r, t):
    x = r.random() * sum(w for _, w in t)
    for s, w in t:
        x -= w
        if x <= 0:
            return s
    return t[-1][0]

ON = [('', 12), ('qo', 14), ('o', 10), ('ch', 22), ('sh', 8), ('d', 5), ('s', 2), ('k', 2), ('t', 2), ('l', 2), ('y', 2), ('p', 1), ('f', 1), ('qok', 2), ('ot', 3), ('ok', 3)]
GA = [('', 64), ('k', 12), ('t', 9), ('p', 3), ('f', 2), ('ke', 5), ('te', 3)]
VO = [('e', 20), ('ee', 8), ('o', 14), ('a', 12), ('', 38)]
EN = [('dy', 18), ('y', 16), ('in', 10), ('iin', 8), ('ain', 8), ('aiin', 9), ('ol', 9), ('or', 7), ('ar', 5), ('al', 4), ('l', 4), ('r', 4), ('s', 2), ('m', 1), ('n', 1), ('ey', 3), ('edy', 6), ('eedy', 3), ('eey', 3), ('chy', 2), ('ody', 2), ('air', 1)]

VO2 = [('e', 45), ('o', 22), ('ee', 12), ('a', 10), ('', 11)]
GA2 = [('', 80), ('k', 6), ('t', 6), ('ke', 4), ('te', 4)]

def word(r):
    while True:
        on = pick(r, ON)
        if on[-1:] == 'h':
            w = on + pick(r, GA2) + pick(r, VO2) + pick(r, EN)
        else:
            w = on + pick(r, GA) + pick(r, VO) + pick(r, EN)
        if 2 <= len(w) <= 11:
            return w

SUB = {'e': 'oaio', 'o': 'ea', 'a': 'oe', 'i': 'ee', 'y': 'n', 'd': 'l', 'l': 'dr', 'r': 'l', 'k': 't', 't': 'kp', 'n': 'ir', 's': 'r', 'h': 'e', 'c': 's', 'q': 'o', 'p': 't', 'f': 'k', 'm': 'n'}

def edit(r, w):
    k = r.random()
    i = r.randrange(len(w))
    if k < 0.45:
        return w[:i] + r.choice(SUB.get(w[i], 'e')) + w[i + 1:]
    if k < 0.8:
        return w[:i] + (w[i] if r.random() < 0.9 else 'e') + w[i:]
    return w[:i] + w[i + 1:] if len(w) > 3 else w + w[-1]

def compat(a, b):
    # junction table: pseudo-random but fixed preference of next first sign given previous last sign
    return 1.0 if (ord(a) * 7 + ord(b) * 13) % 5 < 3 else 0.25

def generate(shape, seed, read):
    r = random.Random(seed)
    lex = []
    seen = set()
    while len(lex) < 1250:
        w = word(r)
        if w not in seen:
            seen.add(w)
            lex.append(w)
    lw = [1.0 / (i + 4) ** 1.4 for i in range(len(lex))]
    S = W = 0.0
    for i in range(80):
        k = min(range(i, i + 40), key=lambda j: abs((S + lw[i] * len(lex[j])) / (W + lw[i]) - 4.95))
        lex[i], lex[k] = lex[k], lex[i]
        S += lw[i] * len(lex[i])
        W += lw[i]
    cum = []
    t = 0
    for x in lw:
        t += x
        cum.append(t)
    import bisect
    def gdraw():
        return lex[bisect.bisect(cum, r.random() * t)]
    out = []
    for pg in shape:
        topic = []
        for _ in range(4):
            b0 = gdraw() if r.random() < 0.25 else lex[r.randrange(len(lex))]
            topic += [b0] + [edit(r, b0) for _ in range(3)]
        local = []
        own = list(topic)
        pages = []
        for p in pg['pars']:
            pp = []
            for L in p:
                line = []
                prev = None
                for j in range(L):
                    for _ in range(40):
                        u = r.random()
                        if u < 0.30:
                            v = r.random()
                            if v < 0.5 and own:
                                w = edit(r, r.choice(own))
                                own.append(w)
                            elif v < 0.55:
                                w = edit(r, gdraw())
                            else:
                                w = word(r)
                        elif u < 0.43 and topic:
                            w = r.choice(topic)
                        else:
                            w = gdraw()
                        a = 1.0
                        if prev:
                            a *= 0.7 if w == prev else compat(prev[-1], w[0])
                        if j == 0:
                            a *= 1.0 if w[0] in 'pktfso' else 0.07
                        if j == L - 1:
                            a *= 1.0 if w[-1] in 'mgnlr' else 0.1
                        if r.random() < a:
                            break
                    line.append(w)
                    local.append(w)
                    prev = w
                pp.append(line)
            pages.append(pp)
        out.append(pages)
    return out
