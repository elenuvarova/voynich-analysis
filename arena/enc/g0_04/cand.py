# Mechanism: codebook with homophones + a scribe who watches his neighbours.
# Stem = Dante's words in order.  A code = P + core + S: core (onset, e-run, maybe a
# second onset) is fixed per stem word and unique together with its base P0,S0; the
# affixes P,S are what the scribe may vary among homophones (frequent stems get
# several (P,S) variants).  Scribe rules, each a single-letter edit habit:
#  page: prefers variants within one edit of words he wrote lately on this page
#        (deletion keys) -> page words resemble each other;
#  line: with prob QREP writes again a code already in this line (a random one,
#        instead of the next stem word) -> repeats spread over the line, as a shuffle
#        of the line would give;
#  line start / end: adds a line-initial (p,f,t,k) / line-final (m,g) letter;
#  page habit: each page has a favourite prefix and suffix he often substitutes (page words
#        differ from other pages' words by more edits);
#  slip: with prob PC copies a recent page word with one letter changed (skips the stem word);
#  junction: after a word ending in letter class X, may prepend a linking letter.
import random, math
from collections import Counter

ONS = [('ch',.26),('sh',.1),('k',.12),('t',.07),('d',.2),('l',.07),('s',.05),('r',.03),('p',.02),('f',.01),('',.09)]
PRE = [('',.55),('o',.2),('q',.1),('a',.1),('qo',.05)]
SUF = [('dy',.25),('y',.25),('iin',.1),('in',.06),('ol',.08),('or',.04),('ar',.04),('al',.04),('aiin',.04),('',.1)]
INI = ['p','f','t','k']
FIN = ['m','g']

def pick(rng, tab):
    r = rng.random() * sum(w for _, w in tab)
    for s, w in tab:
        r -= w
        if r <= 0:
            return s
    return tab[-1][0]

def core(rng):
    w = pick(rng, ONS) + pick(rng, [('', .1), ('e', .5), ('ee', .25), ('a', .07), ('o', .08)])
    if rng.random() < P2:
        w += pick(rng, [('k', .3), ('t', .2), ('d', .3), ('l', .2)]) + pick(rng, [('e', .5), ('ee', .3), ('o', .2)])
    return w or 'o'

def keys(w):
    return [w] + [w[:i] + w[i + 1:] for i in range(len(w))]

LC = {'y': 'a', 'n': 'b', 'l': 'c', 'r': 'c', 'm': 'b'}
LINK = {'a': [('', 6), ('d', 3), ('s', 1)], 'b': [('q', 5), ('o', 4), ('', 1)], 'c': [('', 3), ('ch', 5), ('sh', 2)], 'z': [('o', 3), ('a', 3), ('', 4)]}

def generate(shape, seed, read):
    rng = random.Random(seed)
    ws = [w.lower() for w in read('dante')]
    fr = Counter(ws)
    book = {}
    taken = set()
    for w in sorted(fr, key=lambda x: (-fr[x], x)):
        r = random.Random(w + '|' + str(seed))
        for _ in range(30 if fr[w] < 2 else TRY):
            c = core(r); p0 = pick(r, PRE); s0 = pick(r, SUF)
            if p0 + c + s0 not in taken or UNIQ == 0:
                break
        taken.add(p0 + c + s0)
        m = 1 + int(MH * max(0, math.log(fr[w] / 8.0 + 1)))
        book[w] = (c, [(p0, s0)] + [(pick(r, PRE), pick(r, SUF)) for _ in range(m - 1)])
    i = 0
    out = []
    for pg in shape:
        page = Counter()
        pf = pick(rng, PRE); sf = pick(rng, SUF)
        recent = []
        P = []
        for par in pg['pars']:
            L = []
            for n in par:
                line = []
                for pos in range(n):
                    w = ws[i % len(ws)]; i += 1
                    if line and rng.random() < QREP:
                        ch = rng.choice(line)
                    elif len(recent) > 3 and rng.random() < PC:
                        b = rng.choice(recent); j = rng.randrange(len(b) + 1)
                        a = rng.choice('eodykaln')
                        t = rng.random()
                        if t < .4 or len(b) < 4: ch = b[:j] + a + b[j:]
                        elif t < .7: ch = b[:j] + b[j + 1:]
                        else: ch = b[:j] + a + b[j + 1:]
                        ch = ch or b
                    else:
                        c, vs = book[w]
                        sc = []
                        for (p, s) in vs:
                            sc.append(1 + BETA * sum(page[k] for k in keys(p + c + s)))
                        r = rng.random() * sum(sc)
                        p, s = vs[-1]
                        for v, x in zip(vs, sc):
                            r -= x
                            if r <= 0:
                                p, s = v; break
                        if rng.random() < PH: p = pf
                        if rng.random() < SH: s = sf
                        if line and rng.random() < PL:
                            lk = pick(rng, LINK[LC.get(line[-1][-1], 'z')])
                            p = lk
                        if pos == 0 and rng.random() < PI:
                            p = rng.choice(INI) + p
                        if pos == n - 1 and rng.random() < PF:
                            s = s + rng.choice(FIN)
                        ch = p + c + s
                    line.append(ch)
                    recent.append(ch)
                    for k in keys(ch): page[k] += 1
                    if len(recent) > WIN:
                        for k in keys(recent.pop(0)): page[k] -= 1
                L.append(line)
            P.append(L)
        out.append(P)
    return out

MH = 0.05
UNIQ = 1
TRY = 1
BETA = 2.0
WIN = 40
QREP = 0.014
PI = 0.5
PF = 0.08
PL = 0.55
P2 = 0.06
PC = 0.05
PH = 0.85
SH = 0.2
