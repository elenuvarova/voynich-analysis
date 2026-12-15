# Mechanism: frequency-ranked slot syllabary over a Latin source (Picatrix), written like a nomenclator.
# 1. Source words are ranked by frequency. The 300 commonest get the r*3-th most probable word of a slot grammar
#    HEAD+BODY+TAIL (product of table weights): narrow glyph tables -> low conditional entropy, edit-1 families.
# 2. Rarer words: stem (word minus 1-2 final letters) picks HEAD+BODY, ending picks a short TAIL, so inflections of
#    one stem are edit-1 neighbours; the commonest stems share codes, singletons stay unique.
# 3. Page "style" (blocks of 3 pages): every head on the page is folded onto 3 preferred heads -> page excess of
#    edit-1 pairs. Line "style": 60% of tokens fold again onto 1 of those 3 heads, chosen per line -> words of one
#    line are closer than words of different lines of the page (K3).
# 4. Scribe rules: line-first word gets a line-initial head, line-last a line-final tail; the head follows the last
#    glyph of the previous word; after a frequent written form the scribe sometimes writes it twice (the second is an
#    insertion, align = []; at most 2%; chance depends on the written form's rank, found by a first pass).
# Faithfulness: source words are written in order, one written word per source word; align = [source index].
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
SRC = 'hist:Picatrix'
JUNC = 0.37
SCL = [0.0148, 0.011, 0.0028]
LN = 1
PLF = 75
PFR = 1000
LFR = 10 ** 9

MID = ['', 'e', 'i', 'l', 'o', 'a', 'k', 'd', 'r', 'h', 'ee', 'ke', 'ot', 'ch', 'sh', 'y']
MW = [45, 8, 8, 8, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 2, 2]
RT = ['y', 'dy', 'n', 'in', 'l', 'r', 's', 'm', 'iin', 'ol', 'or', 'am']
RTW = [20, 25, 3, 14, 2, 2, 1, 1, 12, 4, 4, 1]
NF = 300
PV = 0.5
CV = 4
VARG = 'eiolkdhrya'
SP = 3.0
MB = 500
RM = 1500
HBL = []
HP = 1.6
PREF = 1
NPREF = 2
PST = 0.6
PEN = 0.18
NSTY = 10
BLK = 3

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
    return j % MB if j < RM else min(MB + j - RM, len(HBL) - 1)

def stem(w):
    return w[:-2] if len(w) >= 5 else w[:-1] if len(w) >= 3 else w

def SP_(r):
    return SCL[0] if r < 10 else SCL[1] if r < 100 else SCL[2]

def generate(shape, seed, read):
    salt = seed * 7919
    raw = [re.sub(r'[^a-zà-ÿ]', '', x.lower()) for x in read(SRC)]
    idx = [j for j, x in enumerate(raw) if x]
    src = [raw[j] for j in idx]
    cnt = Counter(src)
    first = {}
    for i, w in enumerate(src):
        first.setdefault(w, i)
    order = sorted(cnt, key=lambda w: (-cnt[w], first[w]))
    lat = lattice(); hb = hbm()
    global HBL
    HBL = hb
    rk0 = {w: r for r, w in enumerate(order)}
    sc = Counter()
    for w, n in cnt.items():
        sc[stem(w)] += n
    sord = sorted(sc, key=lambda x: (-sc[x], x))
    sidx = {x: i for i, x in enumerate(sord)}
    ec = Counter(w[len(stem(w)):] for w in src if rk0[w] >= NF)
    tm = {}; cum = 0; tot = sum(ec.values()); wsum = sum(RTW)
    for e, c in sorted(ec.items(), key=lambda x: (-x[1], x[0])):
        u = (cum + c / 2) / tot * wsum; cum += c
        a = 0
        for t, x in zip(RT, RTW):
            a += x
            if u < a: break
        tm[e] = t
    code = {}
    rk = {w: r for r, w in enumerate(order)}
    for r, w in enumerate(order):
        if r < NF:
            code[w] = lat[int(r * SP)]
    def emit(wr, rnd):
        out = []; al = []; i = 0
        for pi, pg in enumerate(shape):
            P = []; Q = []
            sty = fnv(str(pi // BLK), salt) % NSTY
            pr = random.Random(sty * 977 + 5)
            pref = []
            while len(pref) < NPREF:
                hh = pick(HEADS, HW, pr.randrange(10 ** 6))
                if hh not in pref: pref.append(hh)
            pk = (1, {h: h for h in pref}, pref)
            for par in pg['pars']:
                L = []; M = []
                for n in par:
                    line = []; al_l = []; last = []
                    lp = sorted(pref, key=lambda x: fnv(x, rnd.randrange(10 ** 6)))[:LN]
                    for k in range(n):
                        if k > 0 and rnd.random() < SP_(wr.get(''.join(last), 10 ** 9)):
                            h, b, t = last
                            line.append(h + b + t); al_l.append([])
                            continue
                        w = src[i % len(src)]; j = idx[i % len(src)]; i += 1
                        if rk[w] < NF:
                            h, b, t = code[w]
                        else:
                            st = stem(w)
                            h, b = hb[hbi(sidx[st])]
                            t = tm[w[len(st):]]
                        if rk[w] < PFR:
                            h = pk[1].get(h) or pk[2][fnv(h + w[:1], salt + sty) % len(pk[2])]
                        if rk[w] >= NF and 2 <= cnt[w] <= CV and rnd.random() < PV:
                            b = b + VARG[rnd.randrange(len(VARG))]
                        if h not in lp and rk[w] < LFR and rnd.randrange(100) < PLF:
                            h = lp[fnv(h + w[:1], salt + 7) % LN]
                        if k > 0 and rnd.random() < JUNC:
                            fl = FOLLOW.get(line[-1][-1], ['d'])
                            h = fl[fnv(w, salt) % len(fl)]
                        if k == 0 and rnd.random() < PST:
                            h = LHEAD[fnv(w, salt + 1) % len(LHEAD)]
                        if k == n - 1 and rnd.random() < PEN:
                            t = LTAIL[fnv(w, salt + 2) % len(LTAIL)]
                        last = (h, b, t)
                        line.append(h + b + t); al_l.append([j])
                    L.append(line); M.append(al_l)
                P.append(L); Q.append(M)
            out.append(P); al.append(Q)
        return out, al

    out, al = emit({}, random.Random(seed))
    c2 = Counter(w for p in out for q in p for l in q for w in l)
    wr = {w: r for r, (w, _) in enumerate(sorted(c2.items(), key=lambda x: (-x[1], x[0])))}
    out, al = emit(wr, random.Random(seed + 1))
    return {'pages': out, 'base': SRC, 'align': al}
