# r2_22: simplification of r2_13. Removed: word families (NFAM/NVAR/PFAM), unigram page memory of signs (CSG), the ramp,
# dead parameters. Page memory of signs now lives only in sign PAIRS (BSG=0.4): each page draws a random log-weight for
# every sign pair and weights every word (table words and fresh ones, best of NC candidates) by the sum over its pairs,
# so the page shifts frequencies in ALL words, not in word families (K4/K5). Zipf rank offset 3 flattens the head of
# the table so adjacent repeats stay below the manuscript's tolerance on every seed.
# Kept (each removal broke something): page factors on pieces (PSG), the tail damping TAILD/NTOP, the one-edit
# neighbour pull PN and page-word mutation PMUT (K2, K3), junction/line-start/line-end acceptance (JF, LF, EF).
# Mechanism: table-and-grid (Rugg-like). Three columns of word pieces (starts, middles, ends) in EVA signs.
# A card with slots (the grid) lies on the table; a word is start+middle(s)+end seen in the slots. The scribe's
# table gives a lexicon of ~2500 recurrent words (ranked Zipf-like) and, from freshly laid grids, rare words
# (about 17 % of tokens). Every page has its own grid position: row weights of the table are multiplied by a page
# factor (wider for language B), so words of one page share pieces and many words are one-sign neighbours; pages
# differ. The card slides along the line: a word is accepted by the class of the previous end sign (junction), the
# first word of a line is read from a different part of the start column, the last from another part of the end
# column, and the slide restarts at each line break.
import random, math, bisect

S = ['', 'q', 'o', 'd', 's', 'ch', 'sh', 'y', 'k', 't', 'p', 'f', 'l', 'ok', 'ot', 'qo', 'da', 'so', 'ol', 'ke', 'te',
     'r', 'cth', 'ckh', 'ct', 'yk', 'yt', 'op', 'of', 'dal', 'sa', 'ta', 'ka', 'cho', 'sho', 'qok', 'qot', 'lk', 'lch', 'ar']
SW = [5, 5, 7, 7, 5, 8, 3, 3, 5, 4, 2, 1, 2, 5, 4, 6, 4, 3, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 2, 1, 1, 1, 1]
M = ['', 'e', 'ee', 'a', 'o', 'ch', 'k', 't', 'ed', 'ke', 'te', 'ai', 'ol', 'or', 'ar', 'al', 'ck', 'ckh', 'cth', 'eo',
     'od', 'sh', 'p', 'f', 'l', 'd', 'eed', 'ek', 'et', 'cho', 'sho', 'aii', 'oe', 'ey', 'ot', 'ok']
MW = [2, 8, 4, 7, 5, 6, 5, 4, 4, 3, 2, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 2, 1, 1, 2, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1]
E = ['dy', 'y', 'in', 'iin', 'ol', 'or', 'al', 'ar', 'aiin', 'chy', 'edy', 'ey', 'm', 'l', 'r', 's', 'd', 'n', 'eey',
     'ain', 'am', 'ody', 'chol', 'ok', 'og', 'ky', 'ty', 'ly', 'ry', 'ary', 'eody', 'aiir', 'eedy', 'chd', 'cthy']
EW = [9, 8, 7, 4, 5, 3, 3, 3, 6, 3, 4, 3, 2, 3, 3, 1, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
PW = 5.0
SIG = 0.9
NLEX = 2400
PFRESH = 0.17
PMUT = 0.03
PN = 0.06
NTOP = 500
TAILD = 0.6
NC = 5
CF = 1.3
PREP = 0.0015
BSG = 0.4
EFD = 0.005
PSG = 0.8
GAM = 0.8
WSG = 0.5
PLOC = 1.0
ZIPF = 0.8
# acceptance: previous end class x first sign of next word
JF = {0: {'o': 1.0, 'q': 1.0, 'd': 1.0, 'ch': 0.2, 'k': 0.3, 's': 0.2, 't': 0.3, 'y': 0.3},
      1: {'ch': 1.0, 's': 0.9, 'sh': 0.9, 'd': 0.12, 'o': 0.15, 'q': 0.1, 'y': 0.2},
      2: {'o': 1.0, 'ok': 1.0, 'ch': 0.2, 'd': 0.25, 'q': 0.15, 's': 0.2},
      3: {'d': 1.0, 's': 0.7, 'ch': 0.5, 'o': 0.3, 'q': 0.2}}
LF = {'p': 1.0, 'f': 1.0, 't': 0.8, 'k': 0.6, 'd': 0.2, 'y': 0.5, 'o': 0.06, 'q': 0.05, 's': 0.07, 'c': 0.12}
EF = {'m': 1.0, 'r': 0.6, 'l': 0.5, 'y': 0.3}
ECL = {'n': 0, 'y': 1, 'l': 2, 'r': 2, 'm': 3, 'd': 3, 's': 3}


LAST = []


def pick(rng, items, w):
    return rng.choices(items, weights=w)[0]


def comp(rng, sw, mw, ew):
    st = pick(rng, S, sw)
    nm = 1 if rng.random() < 0.5 else (0 if rng.random() < 0.75 else 2)
    mids = [pick(rng, M, mw) for _ in range(nm)]
    mid = ''.join(mids)
    en = pick(rng, E, ew)
    LAST.append((st, mids, en))
    return (st + mid + en) or 'y'


CL = ['ktpf', 'eoa', 'dlrsn', 'ymn', 'ie', 'ch', 'sc']


def mut(rng, w, bg):
    for _ in range(8):
        k = rng.randrange(3)
        i = rng.randrange(len(w))
        L = ' ' + w + ' '
        j = i + 1
        if k == 2:
            n = (w[:i] + w[i + 1:])
            if n and (L[j - 1] + L[j + 1]) in bg:
                return n
            continue
        cl = [c for c in CL if w[i] in c] or ['eo']
        c = rng.choice(cl[0] if k == 0 else 'eoyaidlrnkcht')
        if k == 0:
            n = w[:i] + c + w[i + 1:]
            ok = (L[j - 1] + c) in bg and (c + L[j + 1]) in bg
        else:
            n = w[:i] + c + w[i:]
            ok = (L[j - 1] + c) in bg and (c + L[j]) in bg
        if ok:
            return n
    return w + rng.choice('ynlr') if False else w[:-1] + rng.choice('ynlr') if len(w) > 2 else w + 'y'


def generate(shape, seed, read):
    rng = random.Random(seed)
    base = [(w ** PW) for w in SW], [(w ** PW) for w in MW], [(w ** PW) for w in EW]
    bf = [(w ** 3.0) for w in SW], [(w ** 3.0) for w in MW], [(w ** 3.0) for w in EW]
    lex = []
    seen = set()
    lpc = []
    while len(lex) < NLEX:
        w = comp(rng, *base)
        pc = LAST.pop()
        del LAST[:]
        if w not in seen:
            seen.add(w)
            lex.append(w)
            lpc.append(pc)
    bg = set()
    for w in lex:
        L = ' ' + w + ' '
        bg.update(L[i:i + 2] for i in range(len(L) - 1))
    zw = [1.0 / (i + 3) ** ZIPF for i in range(NLEX)]
    keys = {}
    for ix, w in enumerate(lex):
        if len(w) >= 3 and ix < NTOP:
            for k in range(len(w)):
                keys.setdefault((w[:k] + w[k + 1:], k), []).append(ix)
    nbm = {}
    lset = {w: ix for ix, w in enumerate(lex) if len(w) >= 3 and ix < NTOP}
    for (kw, k), g in keys.items():
        for a in g:
            for b in g:
                if a != b:
                    nbm.setdefault(a, set()).add(b)
        if kw in lset:
            for a in g:
                nbm.setdefault(a, set()).add(lset[kw])
                nbm.setdefault(lset[kw], set()).add(a)
    nbm = {a: sorted(v) for a, v in nbm.items()}
    lpos = {w: ix for ix, w in enumerate(lex)}
    pages = []
    used = set()
    for pg in shape:
        sg = SIG * (1.15 if pg['lang'] == 'B' else 1.0)
        fs = {x: rng.gauss(0, 1) * sg * PSG for x in S}
        fm = {x: rng.gauss(0, 1) * sg * PSG for x in M}
        fe = {x: rng.gauss(0, 1) * sg * PSG for x in E}
        fbg = {}
        cs = []
        for w in lex:
            t = 0.0
            L = ' ' + w + ' '
            for i in range(len(L) - 1):
                if L[i:i + 2] not in fbg:
                    fbg[L[i:i + 2]] = rng.gauss(0, 1) * BSG
                t += fbg[L[i:i + 2]]
            cs.append(t)
        def csc(w):
            t = 0.0
            L = ' ' + w + ' '
            for i in range(len(L) - 1):
                if L[i:i + 2] not in fbg:
                    fbg[L[i:i + 2]] = rng.gauss(0, 1) * BSG
                t += fbg[L[i:i + 2]]
            return t

        def newcomp():
            cands = [comp(rng, *gs) for _ in range(NC)]
            return rng.choices(cands, weights=[math.exp(csc(c) * CF) for c in cands])[0]
        pf = [math.exp(cs[ix] + (fs[a] + sum(fm[m] for m in b) + fe[c] + sg * WSG * rng.gauss(0, 1)) * (1.0 if ix < NTOP else TAILD)) for ix, (a, b, c) in enumerate(lpc)]
        cum = []
        t = 0.0
        for a, b in zip(zw, pf):
            t += a * b
            cum.append(t)
        tot = t
        gs = [[w * math.exp(sg * rng.gauss(0, 1)) for w in b] for b in bf]
        out = []
        pw = []
        for par in pg['pars']:
            pl = []
            for nw in par:
                ws = []
                lf = False
                cls = 4
                for i in range(nw):
                    fr = rng.random() < PFRESH
                    if ws and lf and rng.random() < PREP:
                        ws.append(ws[-1])
                        lf = False
                        continue
                    nbl = nbm.get(lpos.get(ws[-1], -1)) if ws and not fr else None
                    nbl = nbl if nbl and rng.random() < PN else None
                    for _try in range(80):
                        if nbl and _try < 40:
                            w = lex[rng.choices(nbl, weights=[zw[j] * pf[j] for j in nbl])[0]]
                        elif fr:
                            if pw and rng.random() < PMUT:
                                w = mut(rng, rng.choice(pw) if rng.random() < PLOC else lex[min(bisect.bisect(cum, rng.random() * tot), NLEX - 1)], bg)
                            else:
                                w = newcomp()
                        else:
                            w = lex[min(bisect.bisect(cum, rng.random() * tot), NLEX - 1)]
                        if fr and w in used:
                            continue
                        p = 1.0
                        if i == 0:
                            f = w[0]
                            p = LF.get(w[:2] if w[:2] in LF else f, 0.5)
                        else:
                            d = JF.get(cls, {})
                            p = d.get(w[:2] if w[:2] in d else w[0], 0.25 if d else 1.0) ** GAM
                        if i == nw - 1:
                            p *= EF.get(w[-1], EFD)
                        if rng.random() < p:
                            break
                    lf = fr
                    ws.append(w)
                    used.add(w)
                    pw.append(w)
                    cls = ECL.get(w[-1], 3)
                pl.append(ws)
            out.append(pl)
        pages.append(out)
    return pages
