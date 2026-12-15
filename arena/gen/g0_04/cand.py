# Mechanism: slot grammar + Zipf lexicon + page families.
# 1. Slot grammar: word = prefix + gallows + middle + middle2 + tail + suffix, each slot a small sharpened weighted
#    table (may be empty); later slots are weighted by the last sign so far (e->d/y, a->i/r, k->e/o ...), which keeps
#    letter-level entropy (h2) low. Language B has its own shifts.
# 2. Per language a lexicon of ~1200 grammar words with Mandelbrot-Zipf weights (heavy head, so types/repeats fit);
#    ~76% of tokens come from it, the rest are fresh: one/two-sign edits (class substitution, insertion, deletion)
#    of lexicon words or flat-grammar words (-> many hapaxes, many one-edit neighbours across pages).
# 3. Page level: slot weights jittered per page; each page has a small "family" (a few lexicon words plus their
#    one-edit variants) drawn often on that page, plus a few boosted lexicon words -> same-page pairs exceed other-page.
# 4. Every candidate passes acceptance by position: first sign of line-initial words (gallows-rich), last sign of
#    line-final words (m/g/y), and previous-last -> first sign (junction) table; immediate repeats are not forced.
import random, math, bisect

PRE = [('',40),('qo',22),('o',16),('d',8),('s',5),('y',4),('l',3),('ch',3),('sh',2),('p',2),('t',2),('k',2)]
GAL = [('k',18),('t',16),('p',4),('f',2),('ch',14),('sh',8),('',30),('ckh',3),('cth',3),('cph',1),('cfh',1),('d',3),('s',3)]
MID = [('e',20),('ee',8),('o',14),('a',10),('',20),('eo',4),('ai',4),('ol',3),('i',3),('ei',2),('ke',2)]
MID2 = [('',60),('e',8),('o',8),('ch',6),('k',5),('t',5),('d',5),('l',5),('s',4),('r',3),('a',4)]
TAIL = [('dy',16),('y',14),('in',6),('aiin',12),('ol',10),('ar',9),('or',8),('al',5),('am',3),('l',6),('r',6),('s',4),('n',4),('ey',5),('edy',4),('chy',2),('',3),('ain',5),('ody',3),('eey',3),('air',3),('iin',4),(' chol',0.001)]
SUF = [('',70),('y',6),('s',4),('n',3),('l',3),('r',3),('m',1),('d',3),('ey',2),('in',3)]
SLOTS = [PRE, GAL, MID, MID2, TAIL, SUF]
P_PAGE, P_VAR = 0.01, 0.02
SH = 1.3
SH_LEX = 2.2
JP = 1.4
EP = 1.8
REPK = 1.0
P_FAM = 0.15
FAMS = 3
FAMN = 4
EMP = 1.0
NLEX = 1200
ZIPF = 1.3
OFF = 10
P_LEX = 0.76
PBN = 12
PM = 0.0
P_MUT = 0.7
P_DBL = 0.4
CWF = 1.0
PBLO = 15
P_BOOST = 0.15
START = {'p':6,'t':6,'k':5,'f':5,'q':0.4,'o':0.7,'d':0.5,'s':1.0}
NOTSTART = {'p':0.5,'t':0.5,'k':0.5,'f':0.3}
ENDL = {'m':8,'g':5,'y':1.5,'n':0.5,'r':0.8,'s':0.6,'l':0.8}
NOTEND = {'m':0.15,'g':0.2}
JUNC = {'n':{'q':2.5,'o':1.6,'d':1.5,'s':0.5,'k':0.5,'t':0.5},'y':{'q':1.8,'d':2.0,'o':0.6,'s':0.7},
        'l':{'s':2.0,'k':1.6,'q':0.4,'o':0.6},'r':{'s':2.0,'t':1.6,'q':0.4,'o':0.6},'s':{'o':2.0,'q':0.5}}

def norm(tab, rng, noise, boost=None, SH=SH):
    w = []
    for s, x in tab:
        v = (x ** SH) * math.exp(rng.gauss(0, noise))
        if s == '': v *= EMP
        if boost and s in boost: v *= boost[s]
        w.append((s, v))
    return w

SUBS = ['eoa','ktpf','dlrsny','iy','mn','ei']
INS = 'eoy'
def mutate(rng, b):
    r = mutate1(rng, b)
    return r if r else b

def mutate1(rng, b):
    op = rng.random()
    i = rng.randrange(len(b))
    c = b[i]
    if op < 0.5:
        for g in SUBS:
            if c in g:
                return b[:i] + rng.choice(g) + b[i+1:]
        return b[:i] + b[i+1:]
    if op < 0.75: return b[:i] + (c if rng.random() < 0.6 else rng.choice(INS)) + b[i:]
    return b[:i] + b[i+1:]

CTX = {'e':{'d':3,'y':2,'o':.3,'a':.2,'i':.3,'l':.8,'r':.5,'s':.6,'n':.3,'e':.6},
       'o':{'l':3,'r':3,'d':1.5,'y':1,'a':.5,'i':.3,'n':.4,'k':1.5,'t':1.5},
       'a':{'i':4,'r':2,'l':2,'m':2,'d':.4,'y':.3,'n':.5,'o':.3,'e':.2},
       'i':{'i':3,'n':3,'r':2,'d':.5,'y':.5,'l':.5},
       'y':{'k':.5,'t':.5},
       'k':{'e':2,'o':2,'a':1.5,'i':.3,'d':.3,'y':.3,'l':.3,'r':.3},
       't':{'e':2,'o':2,'a':1.5,'i':.3,'d':.3,'y':.3,'l':.3,'r':.3},
       'p':{'e':2,'o':2,'a':1.5,'i':.3,'d':.3,'y':.3},
       'f':{'e':2,'o':2,'a':1.5},
       'h':{'e':2.5,'o':2,'a':1.5,'i':.3,'d':.3,'y':.3,'l':.3,'r':.3},
       'l':{'k':1.5,'t':1.5,'d':1.5,'y':1.2,'o':.5,'e':.5},
       'd':{'y':3,'a':2,'o':1,'e':.5},'q':{'o':6,'e':.3,'a':.2},'s':{'e':1.5,'o':1.5,'a':1.5,'y':1},
       'r':{'y':1,'e':.5}}
CW = 3.0
def gen(rng, tabs, CW=CW):
    out = ''
    for i, t in enumerate(tabs):
        if out and i >= 1:
            m = CTX.get(out[-1])
            if m:
                t = [(s_, v_ * (m.get(s_[0], 1.0) ** CW if s_ else 1.0)) for s_, v_ in t]
        out += pick(rng, t)
    return out or 'o'

def pick(rng, w):
    t = sum(v for _, v in w) * rng.random()
    for s, v in w:
        t -= v
        if t <= 0: return s
    return w[-1][0]

def generate(shape, seed, read):
    rng = random.Random(seed)
    out = []
    lex = {}
    for L in 'AB':
        lt = [norm(t, rng, 0.0, None, SH_LEX) for t in SLOTS]
        if L == 'B':
            lt = [[(s, v * (1.8 if s in ('ed','edy','ee','eo','ol','or','ch','sh') else 1)) for s, v in t] for t in lt]
        words = []
        seen = set()
        kids = []
        while len(words) < NLEX:
            par = -1
            if len(words) > 20 and rng.random() < PM:
                par = int(len(words) * rng.random() ** 1.5)
                w = mutate(rng, words[par])
            else:
                w = gen(rng, lt)
            if w not in seen and len(w) >= 2:
                seen.add(w); words.append(w); kids.append([])
                if par >= 0:
                    kids[par].append(len(words) - 1)
        cum = []; c = 0.0
        for i in range(NLEX):
            c += 1.0 / (i + 1 + OFF) ** ZIPF; cum.append(c)
        lex[L] = (words, cum, kids)
    for pg in shape:
        lang = pg['lang']
        words_l, cum_l, kids_l = lex[lang]
        pboost = []
        for _ in range(PBN):
            c = rng.randrange(PBLO, NLEX)
            pboost.append(c); pboost.extend(kids_l[c])
        tabs = []
        for tab in SLOTS:
            f = rng.choice(tab)[0]
            tabs.append(norm(tab, rng, 0.35, {f: 2.5}))
        if lang == 'B':
            tabs = [[(s, v * (1.8 if s in ('ed','edy','ee','eo','ol','or','ch','sh') else 1)) for s, v in t] for t in tabs]
        pcache = []
        pfam = []
        for _ in range(FAMS):
            b = words_l[rng.randrange(NLEX)]
            pfam.append(b)
            for _ in range(FAMN): pfam.append(mutate(rng, b))
        def fresh():
            if rng.random() < P_LEX:
                if rng.random() < P_BOOST: return words_l[rng.choice(pboost)]
                return words_l[bisect.bisect_left(cum_l, rng.random() * cum_l[-1])]
            if rng.random() < P_MUT:
                w = mutate(rng, words_l[rng.randrange(NLEX)])
                if rng.random() < P_DBL: w = mutate(rng, w)
                return w
            return gen(rng, tabs, CWF)
        def cand():
            r = rng.random()
            if r < P_FAM: return rng.choice(pfam)
            r -= P_FAM
            if pcache and r < P_PAGE:
                return rng.choice(pcache)
            r -= P_PAGE
            if pcache and r < P_VAR:
                b = rng.choice(pcache)
                op = rng.random()
                i = rng.randrange(len(b))
                al = 'oeaydlrkt'
                if op < 0.4 and len(b) > 3: return b[:i] + b[i+1:]
                if op < 0.7: return b[:i] + rng.choice(al) + b[i:]
                return b[:i] + rng.choice(al) + b[i+1:]
            return fresh()
        pages = []
        for par in pg['pars']:
            lines = []
            for n in par:
                ws = []
                prev = ''
                for j in range(n):
                    for _ in range(80):
                        w = cand()
                        a = 1.0
                        if j == 0: a *= START.get(w[0], 1.0) / 6.0
                        else: a *= NOTSTART.get(w[0], 1.0)
                        if j == n - 1: a *= (ENDL.get(w[-1], 1.0) / 8.0) ** EP
                        else: a *= NOTEND.get(w[-1], 1.0) ** EP
                        if j > 0 and w == ws[-1]: a *= REPK
                        if prev and j > 0: a *= (JUNC.get(prev, {}).get(w[0], 1.0) / 2.5) ** JP
                        if rng.random() < a: break
                    ws.append(w); prev = w[-1]
                    pcache.append(w)
                lines.append(ws)
            pages.append(lines)
        out.append(pages)
    return out
