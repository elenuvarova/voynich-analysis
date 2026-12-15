# r2_23: scribe of starts, middles and ends. Word = start + 0-2 middles + end, all from global tables shared by every
# page; no word lexicon, no families, no copying. Page habit: 3 favourite starts drawn per page; each line keeps one of
# them (LB) and with prob PF a word takes a favourite start whatever middle/end follow. So pages share first signs and
# hence sign and sign-pair frequencies in ALL words (K4/K5), and the page excess of one-edit pairs sits in frequent
# words that differ in start only (K2) and is stronger inside a line than between lines (K3). With prob PR a word gets
# an extra random 2-4 sign piece: rare words, far from everything else (hapax share, type count, K2 rare share).
# Junction and line-edge acceptance tables as in earlier rounds.
import random, math

S = ['', 'q', 'o', 'd', 's', 'ch', 'sh', 'y', 'k', 't', 'p', 'f', 'l', 'ok', 'ot', 'qo', 'da', 'so', 'ol', 'ke', 'te',
     'r', 'cth', 'ckh', 'ct', 'yk', 'yt', 'op', 'of', 'dal', 'sa', 'ta', 'ka', 'cho', 'sho', 'qok', 'qot', 'lk', 'lch', 'ar']
SW = [5, 5, 7, 7, 5, 8, 3, 3, 5, 4, 2, 1, 2, 5, 4, 6, 4, 3, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 2, 1, 1, 1, 1]
M = ['', 'e', 'ee', 'a', 'o', 'ch', 'k', 't', 'ed', 'ke', 'te', 'ai', 'ol', 'or', 'ar', 'al', 'ck', 'ckh', 'cth', 'eo',
     'od', 'sh', 'p', 'f', 'l', 'd', 'eed', 'ek', 'et', 'cho', 'sho', 'aii', 'oe', 'ey', 'ot', 'ok']
MW = [2, 8, 4, 7, 5, 6, 5, 4, 4, 3, 2, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 2, 1, 1, 2, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1]
E = ['dy', 'y', 'in', 'iin', 'ol', 'or', 'al', 'ar', 'aiin', 'chy', 'edy', 'ey', 'm', 'l', 'r', 's', 'd', 'n', 'eey',
     'ain', 'am', 'ody', 'chol', 'ok', 'og', 'ky', 'ty', 'ly', 'ry', 'ary', 'eody', 'aiir', 'eedy', 'chd', 'cthy']
EW = [9, 8, 7, 4, 5, 3, 3, 3, 6, 3, 4, 3, 2, 3, 3, 1, 3, 1, 2, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
PW = 3.0
NFAV = 3
PF = 0.7
LB = 0.7
PR = 0.065
RL = 'eeeoooaaycchhdkklrstqpinm'
NMW = [3,5,2,0]
JF = {0: {'o': 1.0, 'q': 1.0, 'd': 1.0, 'ch': 0.2, 'k': 0.3, 's': 0.2, 't': 0.3, 'y': 0.3},
      1: {'ch': 1.0, 's': 0.9, 'sh': 0.9, 'd': 0.12, 'o': 0.15, 'q': 0.1, 'y': 0.2},
      2: {'o': 1.0, 'ok': 1.0, 'ch': 0.2, 'd': 0.25, 'q': 0.15, 's': 0.2},
      3: {'d': 1.0, 's': 0.7, 'ch': 0.5, 'o': 0.3, 'q': 0.2}}
LF = {'p': 1.0, 'f': 1.0, 't': 0.8, 'k': 0.6, 'd': 0.2, 'y': 0.5, 'o': 0.06, 'q': 0.05, 's': 0.07, 'c': 0.12}
EF = {'m': 1.0, 'r': 0.6, 'l': 0.5, 'y': 0.3}
ECL = {'n': 0, 'y': 1, 'l': 2, 'r': 2, 'm': 3, 'd': 3, 's': 3}
GAM = 0.9
EFD = 0.005


def generate(shape, seed, read):
    rng = random.Random(seed)
    sw = [w ** PW for w in SW]
    mw = [w ** PW for w in MW]
    ew = [w ** PW for w in EW]
    pages = []
    for pg in shape:
        fav = rng.choices(S, weights=sw, k=NFAV)
        out = []
        for par in pg['pars']:
            pl = []
            for nw in par:
                lfv = rng.choice(fav)
                ws = []
                cls = 4
                for i in range(nw):
                    for _t in range(60):
                        if rng.random() < PF:
                            st = lfv if rng.random() < LB else rng.choice(fav)
                        else:
                            st = rng.choices(S, weights=sw)[0]
                        nm = rng.choices((0, 1, 2, 3), weights=NMW)[0]
                        mid = ''.join(rng.choices(M, weights=mw, k=nm))
                        en = rng.choices(E, weights=ew)[0]
                        if rng.random() < PR:
                            mid += ''.join(rng.choices(RL, k=rng.choice((2, 3, 3, 4))))
                        w = (st + mid + en) or 'y'
                        if i == 0:
                            p = LF.get(w[:2] if w[:2] in LF else w[0], 0.5)
                        else:
                            d = JF.get(cls, {})
                            p = d.get(w[:2] if w[:2] in d else w[0], 0.25 if d else 1.0) ** GAM
                        if i == nw - 1:
                            p *= EF.get(w[-1], EFD)
                        if rng.random() < p:
                            break
                    ws.append(w)
                    cls = ECL.get(w[-1], 3)
                pl.append(ws)
            out.append(pl)
        pages.append(out)
    return pages
