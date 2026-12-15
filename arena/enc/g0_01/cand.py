# Mechanism: nomenclator with a scribe rule. Base text: Dante (read('dante')), lower-cased, letters only.
# Every distinct base word gets its own unique stem code, built from 6 small EVA slot tables (prefix,
# core consonant, vowel, closing consonant, optional vowel / consonant); the code of a word is a
# one-slot mutation of an earlier word's code (frequent words are the roots, rare words attach to a
# mid-frequency word that stands near them in the text), so frequent words are one sign apart from each
# other (dense neighbourhood) and slot tables are skewed (low letter entropy). Scribe rule: the final
# sign is y for most words; for the 130 most frequent words it becomes l/r when the NEXT word of the
# same line starts with o/q/s (link at the junction, none across the line break); a frequent first
# word of a line often takes p/f in front, a frequent last word takes m/n; rare words seen twice are
# sometimes written with a second ending (n/d/m/r). Words keep base order and fill the lines;
# a few top words are doubled (adjacent repeats).
import random, re
from collections import Counter
S1 = ['', 'o', 'q', 'd']
S2 = ['k', 't', 'c', 's']
S3 = ['e', 'o', 'a']
S4 = ['d', 'l', 'r', 'k']
EXTRA = ['d', 'l', 'r', 'n', 'k', 't', 'e', 'o', 'a', 's', 'y', 'i']
GRP = {'o': 2, 'q': 2, 's': 2}
EL = ['y'] * 30 + ['n']
EL1 = ['l', 'l', 'l', 'r']
EL2 = ['n', 'd', 'm', 'r']
FIRST_PRE = ['p', 'f', 'p', 'f', 'p']
LAST_END = ['m', 'n', 'm', 'y']
SW = 0.65
RV = 130
RF = 8
WIN = 14
RT = 130
PNB = 0.97
PS = 0.22
DUP = 0.012
PF, PL = 0.6, 0.3
NLAT = 100
SKEW = 1.8

def hs(w):
    x = 5381
    for c in w: x = (x * 33 + ord(c)) % 1000000007
    return x

def pk(h, lst):
    return lst[int(len(lst) * h.random() ** SKEW)]

SL = [['', 'o', 'q', 'd', 's'], ['k', 't', 'ch', 'p', 'f'], ['e', 'o', 'a', 'i'],
      ['d', 'l', 'r', 'k', 't', 'n'], ['', 'e', 'o', 'a'], ['', 'l', 'r', 'd', 'n']]
PW = 1.3
SKW = 2.8
WS = [1, 1, 2, 2, 3, 3, 3, 0, 5]
SKO = 6.0

def mutate(p, h, t):
    p = list(p)
    k = WS[h.randrange(len(WS))]
    lst = SL[k]
    for _ in range(9):
        v = lst[int(len(lst) * h.random() ** (SKO if k in (0, 4, 5) else SKW))]
        if v != p[k]: break
    p[k] = v
    if t > 20:
        p[h.randrange(len(SL))] = h.choice(SL[h.randrange(len(SL))] or [''])
    return tuple(p)

def generate(shape, seed, read):
    rnd = random.Random(seed)
    base = [re.sub(r'[^a-z]', '', w.lower()) for w in read('dante')]
    base = [w for w in base if w]
    cnt = Counter(base)
    order = [w for w, _ in cnt.most_common()]
    rank = {w: i for i, w in enumerate(order)}
    code = {}
    code_t = {}
    first = {}
    for j, x in enumerate(base):
        if x not in first: first[x] = j
    used = set()
    lst = []
    for w in order:
        h = random.Random(hs(w))
        i = rank[w]
        if i == 0:
            s = ('', 'k', 'e', 'd', '', '')
        elif i < RF:
            for t in range(300):
                s = tuple(L2[int(len(L2) * h.random() ** (SKO if k in (0, 4, 5) else SKW))] for k, L2 in enumerate(SL))
                if len(''.join(s)) <= 4 and all(sum(x != y for x, y in zip(s, q)) >= 2 for q in lst) and s not in used: break
        else:
            nb = [code_t[x] for x in base[max(0, first[w] - WIN):first[w] + WIN] if x in code_t and rank[x] >= RT]
            for t in range(60):
                if nb and i >= RT and h.random() < PNB: par = h.choice(nb)
                else: par = lst[int(i * h.random() ** PW)]
                s = mutate(par, h, t)
                if s not in used: break
            else:
                s = par + (str(i),)
        used.add(s); lst.append(s); code_t[w] = s
        code[w] = ''.join(s)
    pos = 0
    n = len(base)
    pages = []
    for pg in shape:
        pars = []
        for par in pg['pars']:
            lines = []
            for cw in par:
                ws = []
                dup = set()
                while len(ws) < cw:
                    w = base[pos % n]; pos += 1
                    ws.append(w)
                    if len(ws) < cw and rank[w] < 60 and rnd.random() < DUP:
                        dup.add(len(ws)); ws.append(w)
                out = []
                for i, w in enumerate(ws):
                    if i in dup:
                        out.append(out[-1]); continue
                    s = code[w]
                    h = random.Random(hs(w) + 7)
                    e0 = h.choice(EL); e1 = h.choice(EL1)
                    fq = rank[w] < RV
                    if i + 1 < len(ws):
                        nx = code[ws[i + 1]][0]
                        if fq: e = e1 if (GRP.get(nx, 0) == 2 and h.random() < SW) else e0
                        elif cnt[w] == 2 and rnd.random() < PS: e = h.choice(EL2)
                        else: e = e0
                    else:
                        e = h.choice(LAST_END) if (fq and rnd.random() < PL) else e0
                    if i == 0 and len(ws) > 1 and fq and rnd.random() < PF:
                        s = h.choice(FIRST_PRE) + s
                    out.append(s + e)
                lines.append(out)
            pars.append(lines)
        pages.append(pars)
    return pages
