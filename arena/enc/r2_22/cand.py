# Mechanism: frequency-ranked slot syllabary over a vernacular source (Venetian wiki; was Latin Picatrix in the model), written like a nomenclator.
# 1. Source words are ranked by frequency in the whole source. The 300 commonest get the r*3-th most
#    probable word of a slot grammar HEAD+BODY+TAIL (product of table weights): short, narrow glyph tables
#    -> low conditional entropy, and the frequent words form edit-1 families.
# 2. Rarer words: stem (word minus 1-2 final letters) picks HEAD+BODY(+MID), ending picks a short TAIL, so
#    inflections of one stem are edit-1 neighbours; the commonest stems share codes (merging), singletons stay unique.
# 3. Page "style": blocks of 3 pages pick one of 10 styles = 3 preferred heads; every head on the page is
#    folded onto them -> words of one page sit close in code space (page excess of edit-1 pairs).
# 4. Scribe rules: line-first word gets a line-initial head, line-last word a line-final tail; the head
#    follows the last glyph of the previous word (coarticulation); occasionally the previous code is written
#    again instead of the next source word (stutter); mid-frequency words are sometimes spelt with an extra glyph.
import random, re
from collections import Counter
HEADS = ['', 'q', 'o', 'qo', 'ch', 'sh', 'd', 's', 'k', 't', 'p', 'l', 'y', 'ok', 'ot', 'ol', 'f', 'r', 'c', 'ke', 'te', 'cth', 'ckh']
HW = [14, 3, 9, 8, 14, 6, 9, 6, 8, 7, 2, 4, 2, 6, 5, 4, 1, 1, 1, 2, 2, 1, 1]
BODY = ['', 'e', 'ee', 'a', 'ai', 'o', 'ed', 'ek', 'ol', 'ar', 'or', 'al', 'ch', 'che', 'ched', 'sh', 'od', 'ke', 'te', 'cho', 'cha', 'eo', 'ot', 'ok']
BW = [6, 13, 4, 8, 3, 6, 5, 3, 4, 4, 4, 4, 4, 6, 4, 2, 3, 4, 3, 3, 2, 1, 2, 3]
TAIL = ['y', 'dy', 'in', 'iin', 'aiin', 'ol', 'or', 'ar', 'l', 'r', 's', 'n', 'm', 'am', 'al', 'chy', 'ey', 'eey', 'edy', 'ody', 'g', 'ain', 'an']
TW = [10, 13, 7, 8, 7, 6, 5, 5, 3, 3, 2, 2, 1, 3, 4, 4, 3, 3, 5, 3, 1, 3, 1]
FOLLOW = {'y': ['q', 'qo', 'o', 'ok', 'ot', 'y'], 'n': ['ch', 'sh', 'd', 's'], 'l': ['d', 'k', 't', 'ke', 'te'], 'r': ['s', 'o', 'ol', 'p', 'l'], 'm': ['d', 't'], 's': ['ch', 'k', 'f'], 'g': ['d', 'qo']}
LHEAD = ['p', 't', 'f', 'k', 'd', 'to', 'po']
LTAIL = ['m', 'g', 'n', 'y', 'am', 'om']
SRC = 'dante'
JUNC = 0.3
STUT = 0.006
SF = 90
LP = 0.55
BK = 300

MID = ['', 'e', 'i', 'l', 'o', 'a', 'k', 'd', 'r', 'h', 'ee', 'ke', 'ot', 'ch', 'sh', 'y']
MW = [70, 8, 8, 8, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 2, 2]
RT = ['y', 'dy', 'n', 'in', 'l', 'r', 's', 'm', 'iin', 'ol', 'or', 'am']
RTW = [10, 14, 4, 10, 3, 3, 2, 1, 8, 5, 5, 2]
NF = 400
PV = 0.5
CV = 4
VARG = 'eiolkdhrya'
SP = 3.0
MB = 450
RM = 1500
XM = 1500
HBL = []
HP = 1.6
PREF = 1
NPREF = 2
PST = 0.6
PEN = 0.18
NSTY = 4
FK = 2500
BLK = 8

def fnv(s, salt):
    h = 2166136261 ^ salt
    for c in s:
        h = ((h ^ ord(c)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 15; h = (h * 2246822519) & 0xFFFFFFFF; h ^= h >> 13
    return h

def pick(tab, wts, h):
    r = h % sum(wts)
    for x, w in zip(tab, wts):
        if r < w: return x
        r -= w

def lattice():
    c = {}
    for h, a in zip(HEADS, HW):
        for b, x in zip(BODY, BW):
            for t, y in zip(TAIL, TW):
                w = (h, b, t)
                c[w] = c.get(w, 0) + a * x * y
    return [w for w, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]

def hbm():
    c = {}
    for h, a in zip(HEADS, HW):
        for b, x in zip(BODY, BW):
            for m, y in zip(MID, MW):
                w = (h, b + m)
                c[w] = c.get(w, 0) + a * x * y
    return [w for w, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]

def hbi(j):
    return j % MB if j < RM else MB + (j - RM) % XM

def stem(w):
    return w[:-3] if len(w) >= 8 else w[:-2] if len(w) >= 5 else w[:-1] if len(w) >= 3 else w

def generate(shape, seed, read):
    rnd = random.Random(seed)
    salt = seed * 7919
    raw = [re.sub(r'[^a-zà-ÿ]', '', x.lower()) for x in read(SRC)]
    ix = [j for j, x in enumerate(raw) if x]
    src = [raw[j] for j in ix]
    cnt = Counter(src)
    first = {}
    for i, w in enumerate(src):
        first.setdefault(w, i)
    order = sorted(cnt, key=lambda w: (-cnt[w], first[w]))
    lat = lattice(); hb = hbm()
    global HBL
    HBL = hb
    sc = Counter()
    for w, n in cnt.items():
        sc[stem(w)] += n
    sord = sorted(sc, key=lambda x: (-sc[x], x))
    sidx = {x: i for i, x in enumerate(sord)}
    code = {}
    rk = {w: r for r, w in enumerate(order)}
    for r, w in enumerate(order):
        if r < NF:
            code[w] = lat[int(r * SP)]
    out = []; AL = []; i = 0
    for pi, pg in enumerate(shape):
        P = []; AP = []
        sty = fnv(str(pi // BLK), salt) % NSTY
        pr = random.Random(sty * 977 + 5)
        pref = []
        while len(pref) < NPREF:
            hh = pick(HEADS, HW, pr.randrange(10 ** 6))
            if hh not in pref: pref.append(hh)
        pk = (1, {h: h for h in pref}, pref)
        for par in pg['pars']:
            L = []; AL2 = []
            for n in par:
                line = []; last = []; al = []; lrk = 10 ** 9; lh = pref[rnd.randrange(NPREF)]
                for k in range(n):
                    stut = k > 0 and lrk < SF and rnd.random() < (STUT * 1.6 if lrk < 12 else STUT)
                    w = src[i % len(src)]
                    if not stut: i += 1
                    if rk[w] < NF:
                        h, b, t = code[w]
                    else:
                        st = stem(w)
                        h, b = hb[hbi(sidx[st])]
                        t = pick(RT, RTW, fnv(w[len(st):], salt))
                    if PREF and rk[w] < FK:
                        h = pk[1].get(h) or pk[2][fnv(h + w[:1], salt + sty) % len(pk[2])]
                    if rnd.random() < LP: h = lh
                    if rk[w] >= NF and 2 <= cnt[w] <= CV and rnd.random() < PV:
                        b = b + VARG[rnd.randrange(len(VARG))]
                    if stut:
                        h, b, t = last
                    else:
                        if k > 0 and fnv(w + line[-1][-1], salt + 9) % 1000 < JUNC * 1000:
                            fl = FOLLOW.get(line[-1][-1], ['d'])
                            h = fl[fnv(w, salt) % len(fl)]
                        if k == 0 and rnd.random() < PST:
                            h = LHEAD[fnv(w, salt + 1) % len(LHEAD)]
                        if k == n - 1 and rnd.random() < PEN:
                            t = LTAIL[fnv(w, salt + 2) % len(LTAIL)]
                    if not stut and last and rk[w] >= BK and h + b + t == ''.join(last):
                        b = b + VARG[fnv(w, salt + 5) % len(VARG)]
                    last = (h, b, t)
                    if not stut: lrk = rk[w]
                    line.append(h + b + t)
                    al.append([] if stut else [ix[(i - 1) % len(src)]])
                L.append(line); AL2.append(al)
            P.append(L); AP.append(AL2)
        out.append(P); AL.append(AP)
    return {'pages': out, 'base': SRC, 'align': AL}
