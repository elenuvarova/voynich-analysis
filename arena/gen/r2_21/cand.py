# r2_21 (stability of r2_13). Spread between seeds came from repeats left to chance and from a loose page memory.
# (1) fixrep(): the count of equal neighbours is computed, not drawn: per frequency class (top 10 / 10-100 / rest) the
# observed count is brought to TG x the count expected under line shuffling (surplus pairs broken by a page word of
# the same line position, missing ones made by copying the left neighbour). RJ lowers in-line duplicates in generation
# so the expectation itself sits near the manuscript's. (2) Page signs/pairs weights stronger (CSG, BSG), word-piece
# weights weaker (PSG): the page shifts sign frequencies in all words, K5 stops depending on the seed.
# Round 2 changes (r2_13). (1) Page memory is also at the level of single signs and sign pairs: each page draws a
# random log-weight for every sign and sign pair, and every word (table words and freshly made ones, best of NC
# candidates) is weighted by the sum over its signs, so the page shifts frequencies in ALL words, not only in word
# families (K4/K5). (2) Page preference for frequent words acts fully on the top 500 table words, weaker on the tail;
# a frequent word may pull a one-edit neighbour from the frequent head (PN), so the page excess of near pairs sits in
# pairs of two frequent words, and rare words are almost never near other words (K2); a rare word may repeat
# once (PREP) for the rare-class repeat ratio (K1).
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
PREP = 0.0
RJ = 0.3
TG = (0.95, 1.05, 1.2)
CSG = 0.35
BSG = 0.28
EFD = 0.005
NFAM = 12
NVAR = 2
PFAM = 0.0
RAMP = 0.0
PSG = 0.7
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
    nm = 1 if rng.random() < 0.5 else (0 if rng.random() < 0.85 else 2)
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


def fixrep(pages, rng):
    # Repeat control: the number of equal neighbours is not left to chance. Per frequency class (top 10 / 10-100 /
    # rest by rank) the observed count is brought to TG x the count expected when each line is shuffled: surplus
    # pairs are broken by a page word of the same line position, missing ones made by copying the left neighbour.
    lines = [(pi, l) for pi, pg in enumerate(pages) for par in pg for l in par]
    for _rd in range(4):
        cnt = {}
        for _p, l in lines:
            for w in l:
                cnt[w] = cnt.get(w, 0) + 1
        rk = {w: i for i, w in enumerate(sorted(cnt, key=lambda x: (-cnt[x], x)))}
        cl = lambda w: 0 if rk[w] < 10 else (1 if rk[w] < 100 else 2)
        obs = [0, 0, 0]
        exp = [0.0, 0.0, 0.0]
        reps = [[], [], []]
        for li, (_p, l) in enumerate(lines):
            n = len(l)
            for i in range(1, n):
                if l[i] == l[i - 1]:
                    obs[cl(l[i])] += 1
                    reps[cl(l[i])].append((li, i))
            if n >= 2:
                c = {}
                for w in l:
                    c[w] = c.get(w, 0) + 1
                for w, f in c.items():
                    exp[cl(w)] += f * (f - 1) / n
        pool = {}
        for pi, l in lines:
            n = len(l)
            for i, w in enumerate(l):
                pool.setdefault((pi, 0 if i == 0 else (2 if i == n - 1 else 1)), []).append(w)
        for k in range(3):
            need = int(round(TG[k] * exp[k] - obs[k]))
            if need < 0:
                rr = reps[k]
                rng.shuffle(rr)
                for li, i in rr[:-need]:
                    pi, l = lines[li]
                    n = len(l)
                    pl = pool[(pi, 0 if i == 0 else (2 if i == n - 1 else 1))]
                    for _t in range(30):
                        w = rng.choice(pl)
                        if w in l:
                            continue
                        if i > 0:
                            d = JF.get(ECL.get(l[i - 1][-1], 3), {})
                            if rng.random() > d.get(w[:2] if w[:2] in d else w[0], 0.25 if d else 1.0) ** GAM:
                                continue
                        if i == n - 1 and rng.random() > EF.get(w[-1], EFD):
                            continue
                        l[i] = w
                        break
            else:
                done = 0
                for _t in range(60000):
                    if done >= need:
                        break
                    pi, l = lines[rng.randrange(len(lines))]
                    n = len(l)
                    if n < 3:
                        continue
                    i = rng.randrange(1, n - 1)
                    w = l[i - 1]
                    if cl(w) != k or l[i] == w:
                        continue
                    d = JF.get(ECL.get(w[-1], 3), {})
                    if rng.random() > d.get(w[:2] if w[:2] in d else w[0], 0.25 if d else 1.0) ** GAM:
                        continue
                    l[i] = w
                    done += 1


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
    zw = [1.0 / (i + 1) ** ZIPF for i in range(NLEX)]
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
        fc = {}
        fbg = {}
        cs = []
        for w in lex:
            t = 0.0
            L = ' ' + w + ' '
            for i in range(len(L) - 1):
                if L[i + 1] not in fc:
                    fc[L[i + 1]] = rng.gauss(0, 1) * CSG
                if L[i:i + 2] not in fbg:
                    fbg[L[i:i + 2]] = rng.gauss(0, 1) * BSG
                t += fc[L[i + 1]] + fbg[L[i:i + 2]]
            cs.append(t)
        def csc(w):
            t = 0.0
            L = ' ' + w + ' '
            for i in range(len(L) - 1):
                if L[i + 1] not in fc:
                    fc[L[i + 1]] = rng.gauss(0, 1) * CSG
                if L[i:i + 2] not in fbg:
                    fbg[L[i:i + 2]] = rng.gauss(0, 1) * BSG
                t += fc[L[i + 1]] + fbg[L[i:i + 2]]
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
                    ff = rng.random() < PFAM
                    for _try in range(80):
                        if nbl and _try < 40:
                            w = lex[rng.choices(nbl, weights=[zw[j] * pf[j] for j in nbl])[0]]
                        elif ff:
                            w = rng.choice(fam)
                        elif fr:
                            if pw and rng.random() < PMUT:
                                w = mut(rng, rng.choice(pw) if rng.random() < PLOC else lex[min(bisect.bisect(cum, rng.random() * tot), NLEX - 1)], bg)
                            else:
                                w = newcomp()
                        else:
                            w = lex[min(bisect.bisect(cum, rng.random() * tot), NLEX - 1)]
                        if fr and w in used:
                            continue
                        if w in ws and rng.random() < RJ:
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
    fixrep(pages, rng)
    return pages
