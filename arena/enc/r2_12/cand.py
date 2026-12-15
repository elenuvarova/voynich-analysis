# Mechanism: a homophonic codebook over Dante (one code = one stem word, readable) and a scribe who copies his own hand.
# Stem = Dante's words in order, each written once; the only insertions are ~1.5 % copies of a line word.
# Codes P+core+S come from a slot grammar, ranked by probability and handed out by stem frequency (frequent stem =
# probable short code -> low h2).  Most rare stems share the code of a mid-frequency stem (nomenclator homonyms) to
# keep types/hapax right.  Frequent stems get several homophones (other P or S); the scribe picks the one that is one
# edit from words already in this line (strong) and on the last 200 words of the page (weaker), and prefers the page's
# favourite prefix/suffix -> same-page pairs of frequent words (K2, K3).  Single-code words take the page suffix, a
# prefix chosen by the previous word's last letter (junction), line-start/end letters.
import random, math
from collections import Counter

ONS = [('ch',.4),('sh',.08),('k',.08),('t',.05),('d',.25),('l',.04),('s',.03),('r',.01),('',.06)]
PRE = [('',.5),('o',.25),('q',.2),('a',.03),('qo',.02)]
SUF = [('dy',.24),('y',.26),('iin',.08),('in',.05),('ol',.06),('or',.03),('ar',.03),('al',.03),('aiin',.02),('',.06),('l',.05),('r',.04),('n',.03),('m',.01),('s',.01)]
VOW = [('e',.72),('ee',.14),('a',.07),('o',.07)]
CON1 = [('k', .35), ('t', .2), ('d', .25), ('l', .2)]
CON2 = [('k', .3), ('t', .2), ('d', .3), ('l', .2)]
VOW2 = [('e', .7), ('ee', .2), ('o', .1)]
VPRE = PRE + [('ch', .12), ('d', .12), ('sh', .06), ('s', .06)]
PVT = [('e', .4), ('ee', .3), ('a', .15), ('o', .15)]
POT = [('ch', .3), ('d', .25), ('k', .15), ('sh', .1), ('t', .1), ('l', .1)]
PV = 0.0
PO = 0.0
LA = .2
LB = .3
NOISE = .4
EXT = [('', 1 - LA)] + [(a, LA * (1 - LB) * x) for a, x in CON1] + [(a + b, LA * LB * x * y) for a, x in CON2 for b, y in VOW2]
INI = ['p', 'f', 't', 'k']
FIN = ['m', 'g']
LC = {'y': 'a', 'n': 'b', 'l': 'c', 'r': 'c', 'm': 'b'}
LINK = {'a': [('d', 8), ('', 1), ('s', 1)], 'b': [('q', 8), ('o', 2)], 'c': [('ch', 7), ('sh', 2), ('', 1)], 'z': [('o', 4), ('a', 3), ('', 3)]}

def pick(rng, tab):
    r = rng.random() * sum(w for _, w in tab)
    for s, w in tab:
        r -= w
        if r <= 0:
            return s
    return tab[-1][0]

def core(rng, p2):
    w = pick(rng, ONS) + pick(rng, VOW)
    if rng.random() < p2:
        w += pick(rng, CON2) + pick(rng, VOW2)
    return w or 'o'

def dels(w):
    return [w[:i] + w[i + 1:] for i in range(len(w))]

class Bag:
    def __init__(s):
        s.E = Counter(); s.D = Counter()
    def add(s, w, d=1):
        s.E[w] += d
        for k in dels(w): s.D[k] += d
    def near(s, v):
        ds = dels(v)
        return sum(s.D[k] + s.E[k] for k in ds) + s.D[v] - len(v) * s.E[v]

def generate(shape, seed, read):
    rng = random.Random(seed)
    ws = [w.lower() for w in read('dante')]
    fr = Counter(ws)
    book = {}
    own = {}
    pool = []
    cp = [0]
    CODES = []
    for p, pw in PRE:
        for o, ow in ONS:
            for v, vw in VOW:
                for e, ew in EXT:
                    for s_, sw in SUF:
                        CODES.append((pw * ow * vw * ew * sw * math.exp(rng.gauss(0, NOISE)), p, (o + v + e) or 'o', s_, len(o), len(v)))
    CODES.sort(key=lambda x: (-x[0], x[1:]))
    CODES = [x[1:] for x in CODES]
    for w in sorted(fr, key=lambda x: (-fr[x], x)):
        r = random.Random(w + '|' + str(seed))
        f = fr[w]
        if pool and r.random() < (PM if MF >= f >= 2 else PMH if f == 1 else 0):
            book[w] = r.choice(pool)
            continue
        while cp[0] < len(CODES) and ''.join(CODES[cp[0]][:3]) in own:
            cp[0] += 1
        p0, c, s0, ol, vl = CODES[min(cp[0], len(CODES) - 1)]
        vs = [(p0, s0)]
        m = min(MM, 1 + f // DIV) if f >= FH else 2 if f >= 2 and r.random() < PV2 else 1
        for _ in range(8 * m):
            if len(vs) >= m: break
            v = (pick(r, VPRE), s0) if r.random() < .5 else (p0, pick(r, SUF))
            if v not in vs and v[0] + c + v[1] not in own: vs.append(v)
        ent = (c, vs, len(vs) > 1, ol, vl)
        for p, s in vs: own[p + c + s] = ent
        book[w] = ent
        if 8 <= f <= 300: pool.append(ent)
    def run(CLS, qrep):
      rng = random.Random(seed)
      i = 0
      out = []; aout = []
      for pg in shape:
          pgb = Bag(); recent = []
          pf = pick(rng, PRE); sf = pick(rng, SUF); pv = pick(rng, PVT); po = pick(rng, POT)
          P = []; AP = []
          for par in pg['pars']:
              L = []; AL = []
              for n in par:
                  line = []; al = []; lb = Bag(); lcl = []
                  for pos in range(n):
                      ww = [WT[x] for x in lcl]
                      if line and rng.random() < qrep and rng.random() < sum(ww) / ACC:
                          j = 0; r = rng.random() * sum(ww)
                          for j, x in enumerate(ww):
                              r -= x
                              if r <= 0: break
                          if rng.random() < PA * ww[-1] / WT[0]: j = len(line) - 1
                          ch = line[j]; wd = None
                      else:
                          w = ws[i % len(ws)]; wd = i; i += 1
                          c, vs, fq, ol, vl = book[w]
                          c0 = c
                          if rng.random() < PV: c = c[:ol] + pv + c[ol + vl:]
                          if rng.random() < PO: c = po + c[ol:]
                          if fq and len(vs) > 1:
                              jc = LINK[LC.get(line[-1][-1], 'z')] if line else []
                              jt = sum(x for _, x in jc) or 1
                              jd = dict(jc)
                              sc = [(1 + BL * lb.near(p + c + s)) * (1 + BP * pgb.near(p + c + s))
                                    * (1 + JB * jd.get(p, 0) / jt) * (1 + BF * (p == pf)) * (1 + BG * (s == sf)) for p, s in vs]
                              r = rng.random() * sum(sc)
                              p, s = vs[-1]
                              for v, x in zip(vs, sc):
                                  r -= x
                                  if r <= 0:
                                      p, s = v; break
                          else:
                              p, s = vs[0]
                              k = 1.0 if fr[w] <= 2 else MID
                              if rng.random() < PH * k: p = pf
                              if rng.random() < SH * k: s = sf
                              if line and rng.random() < PL * (1.0 if fr[w] == 1 else KJ):
                                  p = pick(rng, LINK[LC.get(line[-1][-1], 'z')])
                              if own.get(p + c + s, book[w]) is not book[w]: p, s = vs[0]
                          if pos == 0 and rng.random() < PI * (1.0 if fq or fr[w] <= 2 else MID):
                              p = rng.choice(INI) + p
                          if pos == n - 1 and rng.random() < PF * (1.0 if fq or fr[w] <= 2 else MID):
                              s = s + rng.choice(FIN)
                          ch = p + c + s
                          if own.get(ch, book[w]) is not book[w]: ch = vs[0][0] + c0 + vs[0][1]
                      lcl.append(CLS.get(ch, 2))
                      line.append(ch); al.append([] if wd is None else [wd])
                      lb.add(ch); recent.append(ch); pgb.add(ch)
                      if len(recent) > WIN:
                          pgb.add(recent.pop(0), -1)
                  L.append(line); AL.append(al)
              P.append(L); AP.append(AL)
          out.append(P); aout.append(AP)
      return out, aout
    out, aout = run({}, 0.0)
    cn = Counter(w for p in out for x in p for l in x for w in l)
    CLS = {w: 0 if j < 10 else 1 if j < 100 else 2 for j, (w, _) in enumerate(sorted(cn.items(), key=lambda x: (-x[1], x[0])))}
    out, aout = run(CLS, QREP)
    return {'pages': out, 'base': 'dante', 'align': aout}

MM = 8
TRYL = 4
PM = 0.7
MF = 8
PV2 = 0.5
DIV = 25
FH = 30
P2F = .03
P2M = .15
P2R = .2
BL = 2.2
BP = 2.6
BS = 0.0
BF = 8.0
BG = 4.0
WIN = 200
QREP = 0.032
PA = 0.4
MID = 0.5
PMH = 0.0
FRESH = 0
MP = 1.5
PNEW = 0.15
KJ = 1.0
WT = [2.5, 1.0, 0.2]
ACC = 4.0
JB = 200.0
PI = 0.2
PF = 0.12
PL = 0.9
PH = 1.0
SH = 0.95
