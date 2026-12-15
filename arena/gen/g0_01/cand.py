# Mechanism: "active vocabulary" scribe. A word is a 5-slot template (onset, vowel, stem consonant, 2nd vowel,
# coda) of EVA signs. The scribe holds ~28 words in mind per page (drawn from a global lexicon of ~600
# frequent words); each token is drawn from the set (front-biased), from the global head, or is a NEW word made
# by a slot-neighbour edit (o/a, k/t, ch/sh, y/dy/d, in/iin/n ...) of a word in the set, entering the set at the
# back (so it is rarely reused: hapax tail). Line starts/ends and the last->first sign link inside lines are
# shaped by small tables. Slot grammar is peaked so h2 is low; neighbour edits give the one-sign pair structure.
import random

S0 = [('', 4), ('q', 52), ('o', 8), ('ch', 20), ('sh', 5), ('d', 15), ('s', 3), ('k', 2), ('t', 2), ('l', 1), ('a', 1), ('f', 1), ('p', 1)]
S1 = [('o', 80), ('a', 16), ('e', 3), ('', 1)]
S2 = [('k', 40), ('t', 8), ('ch', 12), ('sh', 2), ('d', 10), ('l', 8), ('', 40)]
S3 = [('e', 27), ('ee', 9), ('', 84)]
S4 = [('dy', 20), ('y', 44), ('in', 11), ('n', 4), ('l', 8), ('r', 3), ('iin', 4), ('m', 2)]
SL = [S0, S1, S2, S3, S4]
NB = {'o': ['a', ''], 'a': ['o', ''], 'e': ['ee', 'o', ''], 'ee': ['e'], 'k': ['t', 'ke'], 't': ['k', 'te'], 'ch': ['sh', 'k', 'ch'], 'sh': ['ch'],
      'd': ['l', 'dy'], 'l': ['d', 'r'], 'r': ['l', 'n'], 'dy': ['y', 'd', 'edy'], 'y': ['dy', 'n', 'd'], 'in': ['iin', 'n', 'il'], 'iin': ['in'],
      'n': ['in', 'y'], 's': ['d', 'ch'], 'q': ['o', ''], 'f': ['p'], 'p': ['f'], 'ke': ['k', 'kee'], 'ol': ['o', 'or'], 'i': ['e', ''], 'ey': ['y', 'ee'], 'm': ['n'],
      '': ['o', 'e', 'y', 'd']}
ALL = ['o', 'a', 'e', 'y', 'd', 'k', 't', 'l', 'r', 'n', 'i', 's']
FIRST = [('p', 14), ('t', 12), ('k', 10), ('d', 10), ('s', 3), ('o', 6), ('q', 6), ('ch', 4), ('sh', 4), ('f', 8), ('y', 2), ('a', 2)]
LAST = [('y', 40), ('n', 20), ('l', 12), ('r', 10), ('m', 6), ('s', 4), ('d', 3), ('g', 1)]
PREF = {'y': 'qk', 'n': 'dsc', 'l': 'oy', 'r': 'ot', 'm': 'dc', 'd': 'yo', 's': 'd'}


def pick(rng, tab):
    t = sum(w for _, w in tab)
    x = rng.random() * t
    for s, w in tab:
        x -= w
        if x < 0:
            return s
    return tab[-1][0]


def fresh(rng):
    w = [pick(rng, t) for t in SL]
    if not w[0] and not w[1]:
        w[1] = 'o'
    return tuple(w)


def edit(rng, w):
    w = list(w)
    i = rng.choice([0, 1, 2, 2, 3, 3, 4, 4, 4])
    v = w[i]
    if v in NB and rng.random() < 0.95:
        w[i] = rng.choice(NB[v])
    else:
        w[i] = v + rng.choice(ALL) if rng.random() < 0.5 else rng.choice(ALL)
    if not ''.join(w):
        w[1] = 'o'
    return tuple(w)


def tos(w):
    return ''.join(w)


def split(s):
    out = []
    i = 0
    while i < len(s):
        if s[i:i + 2] in ('ch', 'sh'):
            out.append(s[i:i + 2]); i += 2
        else:
            out.append(s[i]); i += 1
    return out


SW0 = {'p': 14, 't': 9, 'k': 5, 'f': 14, 'd': 2, 'o': 1, 'q': 0.5, 's': 1, 'y': 1}
SW1 = {'y': 1, 'n': 3, 'l': 2, 'r': 1.5, 'm': 110, 's': 1, 'g': 8}
P_NEW = 0.33
P_GLOB = 0.15
SETSIZE = 64
GN = 350
NLOC = 5


def generate(shape, seed, read):
    rng = random.Random(seed)
    lex = []
    seen = set()
    while len(lex) < GN:
        w = fresh(rng)
        if w not in seen:
            seen.add(w)
            lex.append(w)

    def glob():
        return lex[min(int(rng.paretovariate(0.9)) - 1, GN - 1)] if rng.random() < 0.15 else lex[int(GN * rng.random() ** 1.4)]
    pages = []
    for pg in shape:
        act = [glob() for _ in range(SETSIZE)]
        for _ in range(NLOC):
            act[rng.randrange(1, 30)] = edit(rng, rng.choice(act[:30]))
        out_pg = []
        for par in pg['pars']:
            out_par = []
            for n in par:
                line = []
                for j in range(n):
                    def draw():
                        r = rng.random()
                        if r < P_NEW:
                            w = edit(rng, rng.choice(act))
                            if rng.random() < 0.7:
                                w = edit(rng, w)
                            act.pop(rng.randrange(40, len(act)))
                            act.insert(rng.randrange(61, 64), w)
                        elif r < P_NEW + P_GLOB:
                            w = glob()
                        else:
                            w = act[min(int(rng.expovariate(1.0 / 26)), len(act) - 1)]
                        return w
                    if j == 0 or j == n - 1:
                        cs = [draw() for _ in range(16)]
                        if j == 0:
                            ws = [SW0.get(tos(c)[:1], 1) * (4 if tos(c)[:2] in ('ch', 'sh') else 1) for c in cs]
                        else:
                            ws = [SW1.get(tos(c)[-1:], 0.1) for c in cs]
                        x = rng.random() * sum(ws)
                        w = cs[-1]
                        for c, q in zip(cs, ws):
                            x -= q
                            if x < 0:
                                w = c
                                break
                    else:
                        cs = [draw() for _ in range(8)]
                        pf = PREF.get(line[-1][-1:], '')
                        ws = [(5 if tos(c)[:1] in pf else 1) * (0.7 if tos(c) == line[-1] else 1) for c in cs]
                        x = rng.random() * sum(ws)
                        w = cs[-1]
                        for c, q in zip(cs, ws):
                            x -= q
                            if x < 0:
                                w = c
                                break
                    s = tos(w)
                    line.append(s)
                out_par.append(line)
            out_pg.append(out_par)
        pages.append(out_pg)
    return pages
