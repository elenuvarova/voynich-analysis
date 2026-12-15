# Mechanism: reversible slot syllabary over a Latin source (Picatrix): written word = HEAD + CORE + TAIL.
# 1. The word of the base is carried ONLY by CORE+TAIL (the "rest"). Every base word type gets its own rest:
#    its stem (word minus 1-2 letters) gets a CORE, its ending a TAIL, so inflections of one stem are edit-1
#    neighbours; stems are handed out in order of frequency to the most probable CORE whose TAILs are still free
#    (narrow tables -> low conditional entropy). A small fraction of rare words share a rest (keeps the count of
#    hapaxes where the manuscript has it).
# 2. The HEAD (letters before the first e/a) carries nothing of the base: it is chosen by the page (blocks of 3 pages
#    pick one of 10 styles = 2 preferred heads, every head is folded onto them), by the line (75% of tokens take the
#    line's head) and by the scribe (head follows the last glyph of the previous word; line-first head). So words of
#    one page/line are close in code space (page excess, K3, K4, K5) while the rest, which names the word, is intact.
# 4. Rare words: some hapaxes/rare words share the rest of a frequent word (lossy shorthand, align stays true).
# 3. Line end: tail y->m, n->g (a bijection, m and g are not native tail ends). After a frequent written form the
#    scribe sometimes writes it twice (insertion, align = [], under 2%; chance by rank from a first pass).
# Faithfulness: source words are written in order, one written word per source word; align = [source index].
import random, re
from collections import Counter
HEADS = ['', 'o', 'q', 'qo', 'ch', 'sh', 'k', 't', 'p', 'f', 'ok', 'ot', 'kch', 'tch']
HW = [30, 12, 3, 12, 20, 6, 8, 6, 2, 1, 5, 4, 2, 1]
CF = ['e', 'a', 'ee', 'ai', 'ae', 'i', 'ea', 'ei', 'u', 'ia', 'eu', 'au']
CFW = [30, 20, 6, 6, 3, 3, 3, 2, 1, 1, 1, 1]
CM = ['', 'l', 'r', 'll', 'rl', 'lr', 'rr', 'il', 'ir', 'el', 'ar', 'er', 'al', 'ur']
CMW = [60, 10, 10, 3, 2, 2, 1, 3, 3, 2, 2, 2, 2, 1]
CG = ['', 'e', 'a', 'i', 'u', 'ee', 'o', 'oe']
CGW = [70, 8, 8, 6, 1, 3, 4, 2]
TAIL = ['y', 'dy', 'n', 'dn', 'yn', 'd', 'ny', 'ddy', 'ydy', 'ndy', 'yd', 'dd', 'dyn', 'nn', 'nd', 'yy', 'dny', 'ynd', 'dyd', 'ydd', 'nyn', 'nyd', 'ddn', 'yny']
TW = [14, 14, 8, 6, 6, 5, 4, 5, 4, 3, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1]
HA = ['', 'o', 'q', 'qo', 'ok', 'ot']
HAW = [28, 12, 3, 12, 5, 4]
HB = ['ch', 'sh', 'k', 't', 'p', 'f', 'kch', 'tch']
HBW = [20, 6, 8, 6, 2, 1, 2, 1]
PA = 44
PC = 2
JA = 'yg'
FOLLOW_ = {'y': ['q', 'qo', 'o'], 'n': ['ch', 'sh', 'k'], 'd': ['t', 'p', 'k'], 'm': ['t', 'f'], 'g': ['qo', 'o']}
LHEAD = ['p', 't', 'f', 'to']
HR = ['', 'o', 'c', 'k', 't', 'q']
HRW = [60, 10, 10, 8, 8, 4]
LEND = {'y': 'm', 'n': 'g'}
SRC = 'hist:Picatrix'
JUNC = 0.718
PEN = 0.151
VT = 37
PST = 0.841
SCL = [0.0109668, 0.008151, 0.0020748]
LN = 1
PLF = 77
NPREF = 2
NSTY = 8
BLK = 3
MH = 1065
MC = 1678
HC = 94
MP = 300
PV = 0.2
HL = 'kto'
RS = 2
DT = 1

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

def cores():
    c = {}
    for a, x in zip(CF, CFW):
        for b, y in zip(CM, CMW):
            for g, z in zip(CG, CGW):
                w = a + b + g
                c[w] = c.get(w, 0) + x * y * z
    return [w for w, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))]

def ed(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a):
        q = [i + 1]
        for j, y in enumerate(b):
            q.append(min(p[j + 1] + 1, q[j] + 1, p[j] + (x != y)))
        p = q
    return p[-1]

def stem(w):
    return w[:-2] if len(w) >= 5 else w[:-1] if len(w) >= 3 else w

def SP_(r):
    return SCL[0] if r < 10 else SCL[1] if r < 100 else SCL[2]

def generate(shape, seed, read):
    salt = seed * 7919
    raw = [re.sub(r'[^a-zà-ÿ]', '', x.lower()) for x in read(SRC)]
    idx = [j for j, x in enumerate(raw) if x]
    src = [raw[j] for j in idx]
    need = sum(sum(sum(p['pars'], [])) for p in shape)
    cnt = Counter(src[:need + 50])
    first = {}
    for i, w in enumerate(src[:need + 50]):
        first.setdefault(w, i)
    types = sorted(cnt, key=lambda w: (-cnt[w], first[w]))
    sc = Counter(); sw = {}
    for w in types:
        s = stem(w)
        sc[s] += cnt[w]; sw.setdefault(s, []).append(w)
    sord = sorted(sc, key=lambda x: (-sc[x], x))
    ec = Counter()
    for w in types:
        ec[w[len(stem(w)):]] += cnt[w]
    tm = {}; cum = 0; tot = sum(ec.values()); wsum = sum(TW)
    for e, c in sorted(ec.items(), key=lambda x: (-x[1], x[0])):
        u = (cum + c / 2) / tot * wsum; cum += c
        a = 0
        for k, x in enumerate(TW):
            a += x
            if u < a: break
        tm[e] = k
    cl = cores()
    NB = {t: [u for _, _, u in sorted((ed(t, u), j, u) for j, u in enumerate(TAIL)) if ed(t, u) <= DT] for t in TAIL}
    used = set(); rest = {}
    nt = len(TAIL)
    for s in sord:
        tl = {}
        taken = set()
        for w in sw[s]:
            k = tm[w[len(s):]]
            while TAIL[k % nt] in taken:
                k += 1
            taken.add(TAIL[k % nt]); tl[w] = TAIL[k % nt]
        if sc[s] > RS:
            for c in cl:
                if all(c + t not in used for t in tl.values()):
                    break
            for w, t in tl.items():
                rest[w] = c + t; used.add(c + t)
            continue
        for c in cl:
            got = {}; tk = set()
            for w, t in tl.items():
                for u in NB[t]:
                    if u not in tk and c + u not in used:
                        got[w] = u; tk.add(u); break
                if w not in got:
                    break
            if len(got) == len(tl):
                break
        else:
            got = tl
        for w, t in got.items():
            rest[w] = c + t; used.add(c + t)
    hosts = [w for w in types if cnt[w] >= HC]
    hrest = set(rest[w] for w in hosts)
    for lo, hi, m in ((1, 1, MH), (2, 3, MC)):
        rare = sorted([w for w in types if lo <= cnt[w] <= hi], key=lambda w: fnv(w, salt - 3))
        for k in range(min(m, len(rare))):
            rest[rare[k]] = rest[hosts[fnv(rare[k], salt + 21) % len(hosts)]]
    rare = sorted([w for w in types if cnt[w] == 1 and rest[w] not in hrest], key=lambda w: fnv(w, salt - 5))
    for k in range(min(MP, len(rare) // 2)):
        rest[rare[2 * k + 1]] = rest[rare[2 * k]]

    def emit(wr, rnd):
        out = []; al = []; i = 0
        for pi, pg in enumerate(shape):
            P = []; Q = []
            sty = fnv(str(pi // BLK), salt) % NSTY
            pr = random.Random(sty * 977 + 5)
            pa = []; pb = []
            while len(pa) < PC:
                hh = pick(HA, HAW, pr.randrange(10 ** 6))
                if hh not in pa: pa.append(hh)
            while len(pb) < PC:
                hh = pick(HB, HBW, pr.randrange(10 ** 6))
                if hh not in pb: pb.append(hh)
            pref = pa + pb
            for par in pg['pars']:
                L = []; M = []
                for n in par:
                    line = []; al_l = []; last = ''
                    lm = rnd.randrange(PC)
                    for k in range(n):
                        if k > 0 and rnd.random() < SP_(wr.get(last, 10 ** 9)):
                            line.append(last); al_l.append([])
                            continue
                        w = src[i % len(src)]; j = idx[i % len(src)]; i += 1
                        if cnt[w] >= VT or cnt[w] == 1:
                            mb = lm if rnd.randrange(100) < PLF else fnv(w, salt + sty) % PC
                            h = pa[mb] if fnv(w, salt + 11) % 100 < PA else pb[mb]
                            if k > 0 and rnd.random() < JUNC:
                                h = pa[mb] if line[-1][-1] in JA else pb[mb]
                            if k == 0 and rnd.random() < PST:
                                h = LHEAD[fnv(w, salt + 1) % len(LHEAD)]
                            if cnt[w] >= VT and rnd.random() < PV:
                                c = HL[rnd.randrange(len(HL))]
                                u = rnd.randrange(3)
                                if u == 0 or not h:
                                    h = c + h if rnd.random() < 0.5 else h + c
                                elif u == 1:
                                    h = h[1:] if rnd.random() < 0.5 else h[:-1]
                                else:
                                    h = c + h[1:] if rnd.random() < 0.5 else h[:-1] + c
                        else:
                            h = pick(HR, HRW, fnv(w, salt + 11))
                        r = rest[w]
                        if k == n - 1 and (cnt[w] >= VT or cnt[w] == 1) and r[-1] in LEND and rnd.random() < PEN:
                            r = r[:-1] + LEND[r[-1]]
                        last = h + r
                        line.append(last); al_l.append([j])
                    L.append(line); M.append(al_l)
                P.append(L); Q.append(M)
            out.append(P); al.append(Q)
        return out, al

    out, al = emit({}, random.Random(seed))
    c2 = Counter(w for p in out for q in p for l in q for w in l)
    wr = {w: r for r, (w, _) in enumerate(sorted(c2.items(), key=lambda x: (-x[1], x[0])))}
    out, al = emit(wr, random.Random(seed + 1))
    return {'pages': out, 'base': SRC, 'align': al}
