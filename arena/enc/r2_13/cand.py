# Mechanism: syllabic writing of Hakka (Wikipedia, wiki:Hakka). Each source word is one syllable: onset, vowel, coda,
# tone, each written by a fixed group of signs from a constant table (a homophonic syllabary: groups are shared by
# several sounds, but most written words still have one reading, so the writing stays readable). The table is
# tuned so that the sign sequence is internally predictable (low h2) and short words dominate.
# Neighbouring syllables are sometimes written as one word (compounds, rarer syllables fuse more often), which gives
# the wide, hapax-rich vocabulary; the alignment lists both base words behind a fused word.
# Scribe rules: (1) each page is written in a "hand": two letter-swap habits (a/o, e/y, l/r ...) that the scribe
# applies to a word with some probability, so words of one page share sign preferences and variants (page excess,
# page-level sign preferences in all words); (2) inside a line a word may begin with a sign copied from the end of
# the previous word (sandhi), not across the line break; (3) line-first words sometimes take a gallows start,
# line-last words an -m / -y tail; (4) a repeated base word inside one line is sometimes written in its second form.
import random, re

TONES = {}
for base, forms in {'a':'áàâ', 'e':'éèê', 'i':'íìî', 'o':'óòô', 'u':'úùû'}.items():
    for k, ch in enumerate(forms):
        TONES[ch] = (base, 'ABC'[k])
ONS = {'':'qo','p':'qo','ph':'qo','b':'ch','m':'sh','t':'d','th':'k','n':'d','l':'d','k':'k','kh':'k','g':'ch','ng':'d','h':'sh','ch':'ch','chh':'ch','s':'sh','j':'d','ts':'d','tsh':'k','f':'qo','v':'qo','c':'ch','d':'d','r':'d','y':'qo','w':'qo','z':'sh','x':'sh','q':'k'}
VOW = {'a':'a','e':'e','i':'ee','o':'o','u':'y','ṳ':'e'}
CODA = {'':'','n':'n','m':'iin','ng':'in','p':'l','t':'r','k':'r','h':'l'}
TONE = {'':'', 'A':'y', 'B':'dy', 'C':'ol'}
RX = re.compile(r'^(ng|chh|ch|ph|th|kh|tsh|ts|[pbmtnlkghsjfvcdrywzxq])?([aeiouṳ]*)(ng|[mnptkh])?$')
MERGE = 0.4
MERGE2 = 0.16
RARE = 40
DITTO = 0.004
JUNC = 0.27
PH = 0
TAILP = 0.07
VAR2 = 0.5
VAR3 = 0.5
VARS = 0.1
VARR = 1.0
PCLS = 0.5
CIPH = [{'a': 'e', 'e': 'a'}, {'c': 's', 's': 'c', 'k': 't', 't': 'k', 'l': 'r', 'r': 'l'}]
STARTS = ['p', 'p', 't', 'k', 'f']
JT = {'y': 'ch', 'n': 'd', 'l': 'sh', 'r': 'qo', 'm': 'k', 's': 't', 'o': 'ch', 'd': 'qo', 'a': 'd', 'e': 'k', 'h': 'sh'}

def enc(w):
    tone = ''
    s = ''
    for c in w.lower():
        if c in TONES:
            s += TONES[c][0]; tone = TONES[c][1]
        else:
            s += c
    m = RX.match(s)
    if not m:
        return ''.join(ONS.get(c, 'o') for c in s[:1]) + 'o'
    return ONS.get(m.group(1) or '', 'o') + ''.join(VOW.get(x, 'e') for x in m.group(2)) + CODA.get(m.group(3) or '', '') + TONE[tone]

def generate(shape, seed, read):
    rng = random.Random(seed)
    src = read('wiki:Hakka')
    n_src = len(src)
    i = 0
    freq = {}
    for t in src:
        freq[t] = freq.get(t, 0) + 1
    def nxt():
        nonlocal i
        k = src[i % n_src]
        i += 1
        return enc(k), freq[k], i - 1
    out = []
    aln = []
    for pg in shape:
        pp = []
        pa = []
        cls = {}
        for cm in CIPH:
            if rng.random() < PCLS:
                cls.update(cm)
        for par in pg['pars']:
            pl = []
            qa = []
            for n in par:
                ln = []
                la = []
                raw = []
                pf = 0
                for j in range(n):
                    w, fq, ix = nxt()
                    ids = [ix]
                    if j > 0 and pf > RARE and rng.random() < DITTO:
                        w = raw[-1]
                        ids = []
                        i -= 1
                    elif rng.random() < (MERGE if fq <= RARE else MERGE2):
                        w2, _, i2 = nxt()
                        w += w2
                        ids = [ix, i2]
                    pf = fq
                    same = bool(raw) and w == raw[-1]
                    o = w
                    var = w in raw and rng.random() < ((VARS if fq > RARE else VARR) if same else VAR2 if fq <= RARE else VAR3)
                    raw.append(o)
                    if same and not var:
                        ln.append(ln[-1]); la.append(ids)
                        continue
                    if var:
                        w = w[:-1] if w[-1] in 'yl' else w + 'y'
                    if cls:
                        w = ''.join(cls.get(c, c) for c in w)
                    if j == 0:
                        if rng.random() < 0.14:
                            w = rng.choice(STARTS) + w.lstrip('qockhstpf')
                    elif ids and (sum(map(ord, o)) * 7 + len(o) * 13) % 100 < JUNC * 100:
                        w = JT.get(ln[-1][-1], 'o') + w.lstrip('qockhstpfdlrnyh')
                    if j == n - 1 and rng.random() < TAILP:
                        w += rng.choice(['m', 'm', 'm', 'y'])
                    ln.append(w)
                    la.append(ids)
                pl.append(ln)
                qa.append(la)
            pp.append(pl)
            pa.append(qa)
        out.append(pp)
        aln.append(pa)
    return {'pages': out, 'base': 'wiki:Hakka', 'align': aln}
