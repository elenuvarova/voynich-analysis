# Mechanism: positional letter-group cipher with page habit. Base: Italian Wikipedia, letters only.
# Stem letters are taken in groups of 3-6; the j-th letter of a group is written by a
# position-specific many-to-one table into a short EVA chunk, so a word is a slot-grammar
# word. Tables are quantile maps: letters are put in a fixed pseudo-random order, and each
# letter's mid cumulative frequency u selects chunk inv[int(n*u**e)] (skewed inventory, so the
# chunk distribution is controlled, not luck). The first chunk's table depends on the class of
# the previous word's last char (junction signal). Each (position, letter) has two options
# (two orders); each page ("scribe's habit") favours one, giving same-page near-neighbours.
# At every line break 1-3 stem letters are skipped (no junction across the break);
# line-initial and line-final chunks sometimes use their own tables; rare copy rule.
import random

INV = [
    ['ol', 'ch', 'qo', 'cho', 'da', 'sh', 'ok', 'ot', 'or', 'qok', 'sa', 'ya', 'ke', 'te', 'cha', 'la'],
    ['ke', 'che', 'ee', 'te', 'ko', 'eo', 'ol', 'a', 'she', 'ck', 'ct', 'ai', 'po', 'fo', 'o'],
    ['ed', 'ee', 'o', 'ey', 'a', 'ch', 'ol', 'ko', 'od', 'ar', 'al', 'ai', 'y', 'to'],
    ['y', 'dy', 'in', 'n', 'l', 'ar', 'iin', 'r', 'al', 'ol', 'or', 'm', 'ey', 'ain', 'aiin'],
]
I0 = [
    ['q', 'q', 'o', 'o', 'o', 'k', 't', 'ch', 'ch', 'qo', 'ok', 'ot'],
    ['d', 'd', 's', 's', 'y', 'ch', 'sh', 'sh', 'l', 'l', 'r', 'k'],
    ['o', 'o', 'ch', 'ch', 'sh', 'd', 'd', 'k', 'p', 'f', 'e', 'a'],
]
START = ['p', 'f', 'k', 't', 'ch', 'sh', 'ko', 'to']
END = ['m', 'g', 'n', 'y', 'l', 'r', 'am', 'om', 'iin', 'dy']
CL = {'y': 0, 'n': 0, 'l': 1, 'r': 1, 'm': 2, 'g': 2, 's': 1, 'd': 2, 'o': 0, 'e': 2, 'a': 1, 'i': 0}
GS = [2, 2, 2, 3, 3, 3, 4, 4, 4, 5]
SJ = [4.1, 3.5, 3.5, 4.5]
S0 = 3.8
SUB = {'e': 'oa', 'o': 'ea', 'a': 'oe', 'd': 'lr', 'l': 'dr', 'r': 'dl', 'k': 't', 't': 'k', 'y': 'nm', 'n': 'ym', 'm': 'ny', 'h': 'h', 'i': 'e', 'p': 'f', 'f': 'p', 's': 'd', 'q': 'q'}
CP = .24
MU = 1.0

def qmap(r, ls, fr, inv, e):
    o = list(ls)
    r.shuffle(o)
    m = {}
    cum = 0.0
    for c in o:
        u = cum + fr[c] / 2
        cum += fr[c]
        m[c] = inv[int(len(inv) * u ** e)]
    return m

def two(r, ls, fr, inv, e):
    a = qmap(r, ls, fr, inv, e)
    b = qmap(r, ls, fr, inv, e)
    return {c: [a[c], a[c] if r.random() < .35 else b[c]] for c in ls}

def generate(shape, seed, read):
    rng = random.Random(seed)
    tr = random.Random(777)
    text = ''.join(read('wiki:Italian')[:150000]).lower()
    text = ''.join(c for c in text if c.isalpha())
    ls = sorted(set(text))
    fr = {c: text.count(c) / len(text) for c in ls}
    T = [two(tr, ls, fr, INV[j], SJ[j]) for j in range(4)]
    T0 = [two(tr, ls, fr, I0[k], S0) for k in range(3)]
    ST = qmap(tr, ls, fr, START, 1.0)
    EN = qmap(tr, ls, fr, END, 1.0)
    pos = rng.randrange(0, 1000)
    pages = []
    for pg in shape:
        pref = {(j, c): rng.randrange(2) for j in range(4) for c in ls}
        pref0 = {(j, c): rng.randrange(2) for j in range(3) for c in ls}
        P = []
        hist = []
        for par in pg['pars']:
            L = []
            for n in par:
                pos += rng.randrange(1, 4)
                line = []
                for k in range(n):
                    if hist and rng.random() < CP:
                        w = rng.choice(hist[-40:])
                        if rng.random() < MU and len(w) > 1:
                            i = rng.randrange(len(w))
                            x = SUB.get(w[i])
                            if x:
                                w = w[:i] + rng.choice(x) + w[i + 1:]
                        line.append(w)
                        hist.append(w)
                        continue
                    g = rng.choice(GS)
                    ch = []
                    for j in range(g):
                        c = text[pos + j]
                        fl = 1 if rng.random() < .02 else 0
                        if j == 0 and k == 0:
                            ch.append(ST[c] if rng.random() < .5 else T0[0][c][(pref0[(0, c)] + fl) % 2])
                        elif j == 0:
                            cl = CL.get(line[-1][-1], 0) if rng.random() < .72 else 2
                            ch.append(T0[cl][c][(pref0[(cl, c)] + fl) % 2])
                        elif j == g - 1 and k == n - 1 and rng.random() < .7:
                            ch.append(EN[c])
                        else:
                            jj = 3 if j == g - 1 else min(j, 2)
                            ch.append(T[jj][c][(pref[(jj, c)] + fl) % 2])
                    pos += g
                    line.append(''.join(ch))
                    hist.append(line[-1])
                L.append(line)
            P.append(L)
        pages.append(P)
    return pages
