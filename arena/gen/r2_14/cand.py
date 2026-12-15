# r2_14 (round 2). Mechanism: table-and-grid scribe (start+middle+end pieces), as in g0_05, with two changes.
# (1) The ~300 most frequent table words form FAMILIES (one-sign variants of a parent word); each page tilts a whole family
#     up or down (clipped), so the page excess of one-edit pairs sits in pairs of two frequent words (K2) and families
#     sit inside lines via a small echo step (K3). (2) Rare words are one-sign mutants of GLOBALLY drawn table words
#     (no page link: few rare-word pairs, low h2). Page tilt of the pieces acts on all words, weaker on the tail
#     (MT), so the page shifts sign frequencies beyond the families (K4/K5). Junction/line-edge acceptance as in g0_05.
# Mechanism: table-and-grid (Rugg-like). Three columns of word pieces (starts, middles, ends) in EVA signs.
# A card with slots (the grid) lies on the table; a word is start+middle(s)+end seen in the slots. The scribe's
# table gives a lexicon of ~2500 recurrent words (table words, ranked Zipf-like) and, from freshly laid grids, rare
# words (about 14 % of tokens: skipped middle pieces, odd slots). Every page has its own grid position: row weights
# of the table are multiplied by a page factor (wider for language B), so words of one page share pieces and
# many words are one-sign neighbours; pages differ. The card slides along the line: a word is accepted by the
# class of the previous end sign (junction), the first word of a line is read from a different part of the start
# column, the last from another part of the end column, and the slide restarts at each line break.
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
PW = 6.0
PWM = 6.0
PWE = 6.0
SIG = 0.9
NLEX = 2400
PFRESH = 0.155
PMUT = 0.4
NFAM = 12
NVAR = 2
PFAM = 0.0
RAMP = 0.0
PECHO = 0.05
PM1 = 0.4
PSG = 0.9
NHEAD = 300
MT = 0.6
CL_ = 1.2
PVAR = 0.2
FSIG = 0.6
GAM = 0.78
WSG = 0.5
PLOC = 0.08
ZIPF = 0.65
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
    nm = 1 if rng.random() < PM1 else (0 if rng.random() < 0.8 else 2)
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
    base = [(w ** PW) for w in SW], [(w ** PWM) for w in MW], [(w ** PWE) for w in EW]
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
    fid = list(range(NLEX))
    for i in range(NHEAD):
        if i > 5 and rng.random() < PVAR:
            j = rng.randrange(i)
            fid[i] = fid[j]
            for _t in range(10):
                v = mut(rng, lex[j], bg)
                if v not in seen:
                    seen.add(v)
                    lex[i] = v
                    break
    fmem = {}
    for i in range(NHEAD):
        fmem.setdefault(fid[i], []).append(i)
    widx = {lex[i]: i for i in range(NHEAD)}
    zw = [1.0 / (i + 1) ** ZIPF for i in range(NLEX)]
    gcum = []
    t = 0.0
    for a in zw:
        t += a
        gcum.append(t)
    pages = []
    used = set()
    for pg in shape:
        sg = SIG * (1.15 if pg['lang'] == 'B' else 1.0)
        fs = {x: rng.gauss(0, 1) * sg * PSG for x in S}
        fm = {x: rng.gauss(0, 1) * sg * PSG for x in M}
        fe = {x: rng.gauss(0, 1) * sg * PSG for x in E}
        ff_ = {}
        pf = [math.exp(max(-CL_, min(CL_, ff_.setdefault(fid[k], FSIG * sg * rng.gauss(0, 1)))) if k < NHEAD else 0) * math.exp((1.0 if k < NHEAD else MT) * (fs[a] + sum(fm[m] for m in b) + fe[c] + sg * WSG * rng.gauss(0, 1))) for k, (a, b, c) in enumerate(lpc)]
        cum = []
        t = 0.0
        for a, b in zip(zw, pf):
            t += a * b
            cum.append(t)
        tot = t
        gs = [[w * math.exp(sg * rng.gauss(0, 1)) for w in b] for b in bf]
        fam = []
        for _f in range(NFAM):
            b0 = comp(rng, *gs)
            fam.append(b0)
            for _v in range(NVAR):
                fam.append(mut(rng, b0, bg))
        out = []
        pw = []
        for par in pg['pars']:
            pl = []
            for nw in par:
                ws = []
                cls = 4
                for i in range(nw):
                    fr = rng.random() < PFRESH
                    ff = rng.random() < PFAM
                    ec = None
                    if ws and rng.random() < PECHO:
                        ec = [widx[x] for x in ws if x in widx and len(fmem[fid[widx[x]]]) > 1]
                    for _try in range(80):
                        if ec:
                            g = fmem[fid[rng.choice(ec)]]
                            w = lex[rng.choice(g)]
                            if w in ws and _try < 40:
                                continue
                        elif ff:
                            w = rng.choice(fam)
                        elif fr:
                            if pw and rng.random() < PMUT:
                                w = mut(rng, rng.choice(pw) if rng.random() < PLOC else lex[min(bisect.bisect(gcum, rng.random() * t), NLEX - 1)], bg)
                            else:
                                w = comp(rng, *gs)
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
                            p *= EF.get(w[-1], 0.03)
                        if rng.random() < p:
                            break
                    ws.append(w)
                    used.add(w)
                    pw.append(w)
                    cls = ECL.get(w[-1], 3)
                pl.append(ws)
            out.append(pl)
        pages.append(out)
    return pages
