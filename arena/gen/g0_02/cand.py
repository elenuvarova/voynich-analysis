# Mechanism: scribe self-citation over a slot grammar.
# 1. A left-to-right slot grammar (prefix q/qo/o.., gallows or ch/sh, vowel by consonant, coda, final y/n/l/r)
#    builds a small head lexicon (Zipf-weighted) -> low h2, length ~5, dense one-sign neighbours across pages.
# 2. Each page draws its own subset of the lexicon (page topic); most words come from it.
# 3. About 3/4 of non-copied words are a tail: a head word with one or two sign edits (substitute / insert /
#    delete) -> most types are hapaxes, one-sign pairs on the same and other pages.
# 4. Some words are citations: copy of a word of the same line / the line above / recent lines, usually edited.
# 5. Line-start / line-end / junction forms: candidates are accepted by first-sign-of-line, last-sign-of-line
#    and last-sign-of-previous-word -> first-sign rules (rejection sampling). Pages open from a small stock.
import random
import bisect
import re
PCOPY=0.12
PEDIT=0.85
PTAIL=0.74
PFRESH=0.05
PAGEMIX=0.65
STARTOK='ptkfds'
ENDOK='rmln'
JUNC={'y':'qodsc','n':'ots','l':'oydk','r':'aoy','d':'aoy'}

def pick(r, tab):
    t = 0
    for w, p in tab: t += p
    x = r.random() * t
    for w, p in tab:
        x -= p
        if x < 0: return w
    return tab[-1][0]

PRE = [('', 58), ('qo', 30), ('o', 6), ('d', 3), ('s', 3)]
GAL = [('k', 13), ('t', 9), ('ch', 46), ('sh', 14), ('p', 1), ('l', 5), ('d', 11), ('r', 1), ('s', 1)]
VOWT = {'k': [('e', 60), ('o', 35), ('a', 5)], 't': [('e', 55), ('o', 40), ('a', 5)],
        'ch': [('e', 78), ('o', 17), ('a', 5)], 'sh': [('e', 80), ('o', 20)],
        'p': [('o', 60), ('e', 40)], 'l': [('o', 70), ('a', 30)],
        'd': [('a', 70), ('o', 25), ('e', 5)], 'r': [('o', 50), ('a', 50)], 's': [('o', 60), ('a', 40)]}
COD = [('i', 30), ('e', 25), ('', 45)]
CODC = [('n', 60), ('l', 20), ('r', 8), ('d', 12)]
FIN = [('y', 74), ('n', 5), ('l', 7), ('r', 5), ('', 4), ('dy', 5)]

def fresh(r):
    g = pick(r, GAL)
    w = pick(r, PRE) + g + pick(r, VOWT[g])
    if r.random() < 0.28:
        c = pick(r, COD)
        w += c + pick(r, CODC) if c != 'e' else 'e' + r.choice(['d','d','o','y'])
    w += pick(r, FIN)
    return w or 'o'

SUB = {'o': 'oaaee', 'a': 'aooee', 'e': 'eeeoa', 'i': 'ie', 'y': 'ynlrr', 'ch': ['sh', 'ch', 'ch'], 'sh': ['ch', 'sh', 'sh'],
       'd': 'dllrnn', 'l': 'lldrn', 'r': 'rrnly', 'n': 'nnrly', 'k': 'kkt', 't': 'ttk', 'q': 'qd', 'p': 'pt',
       's': 'sd', 'f': 'fp'}
INS = 'eeeeyyyodl'
TOK = re.compile('ch|sh|.')
def edit(w, r):
    t = TOK.findall(w)
    k = r.random()
    i = r.randrange(len(t))
    if k < 0.5:
        t[i] = r.choice(SUB.get(t[i], t[i]))
    elif k < 0.8 and len(t) < 8:
        t.insert(i, r.choice(INS))
    elif len(t) > 2:
        del t[i]
    return ''.join(t)

STOCK = ['daiin','chedy','qokeedy','shedy','okaiin','ol','chol','qokain','tol','sol']
NLEX = 600

def generate(shape, seed, read):
    r = random.Random(seed)
    lex = []
    seen = set()
    while len(lex) < NLEX:
        w = fresh(r)
        if w not in seen: seen.add(w); lex.append(w)
    wts = [1.0 / (i + 12) ** 1.0 for i in range(NLEX)]
    cum = []
    t = 0
    for x in wts: t += x; cum.append(t)

    def draw(sub=None):
        if sub is not None and r.random() < PAGEMIX:
            return sub[min(int(r.random() ** 2 * len(sub)), len(sub) - 1)]
        return lex[min(bisect.bisect(cum, r.random() * t), NLEX - 1)]
    out = []
    for pg in shape:
        sub = [draw() for _ in range(60)]
        hist = []
        pages = []
        for par in pg['pars']:
            lines = []
            for n in par:
                line = []
                for j in range(n):
                    if not hist and not line:
                        w = r.choice(STOCK) if r.random() < 0.7 else draw()
                    elif r.random() < PCOPY:
                        if line and r.random() < 0.3: src = line
                        elif hist: src = hist[-1] if r.random() < 0.5 else r.choice(hist[-6:])
                        else: src = line
                        w = r.choice(src)
                        if r.random() < PEDIT: w = edit(w, r)
                    else:
                        w = draw(sub)
                        x = r.random()
                        if x < PTAIL:
                            w = edit(w, r)
                            if r.random() < 0.4: w = edit(w, r)
                        elif x < PTAIL + PFRESH: w = fresh(r)
                    if line and w == line[-1] and r.random() < 0.15: w = draw(sub)
                    for _ in range(14):
                        ok = 1.0
                        if j == 0: ok = 1.0 if w[0] in STARTOK else 0.08
                        elif line: ok = 1.0 if (w[0] in JUNC.get(line[-1][-1], w[0])) else 0.12
                        if j == n - 1 and w[-1] not in ENDOK: ok *= 0.12
                        if r.random() < ok: break
                        w = draw(sub)
                    line.append(w or 'o')
                lines.append(line); hist.append(line)
            pages.append(lines)
        out.append(pages)
    return out
