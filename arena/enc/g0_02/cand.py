# Mechanism: syllabic writing of Hakka (Wikipedia). A source word is one syllable: onset + vowel + coda + tone,
# each written by a hand-built EVA group (qo, ch, sh, ee, iin, dy, ol ... are internally predictable, so h2 is low).
# Some neighbouring syllables are fused into one written word (compounds written together), which gives the
# manuscript's wide, hapax-rich vocabulary; rarer syllables fuse more often.
# Scribe rules: (1) every page is written in one of a few "hands": a fixed swap of letter pairs (a/o, e/y, c/s,
# k/t, l/r) -> same-page words stay close, words of other pages are usually 2+ signs apart (page excess);
# (2) inside a line the first sign of a word follows the previous word's last sign (sandhi), reset at line start,
# so the junction link exists within lines but not across the line break; (3) line-initial words sometimes take a
# gallows start, line-final words sometimes an -m / -y tail; (4) a word is now and then written twice in a row
# (dittography replacing the next source word), keeping adjacent repeats at the chance level of the line.
import random, re

TONES = {}
for base, forms in {'a':'áàâ', 'e':'éèê', 'i':'íìî', 'o':'óòô', 'u':'úùû'}.items():
    for k, ch in enumerate(forms):
        TONES[ch] = (base, 'ABC'[k])
ONS = {'':'qo','p':'qo','ph':'qo','b':'ch','m':'sh','t':'d','th':'k','n':'d','l':'d','k':'k','kh':'k','g':'ch','ng':'d','h':'sh','ch':'ch','chh':'ch','s':'sh','j':'d','ts':'d','tsh':'k','f':'qo','v':'qo','c':'ch','d':'d','r':'d','y':'qo','w':'qo','z':'sh','x':'sh','q':'k'}
VOW = {'a':'a','e':'e','i':'ee','o':'o','u':'y','ṳ':'e'}
CODA = {'':'','n':'n','m':'iin','ng':'in','p':'l','t':'r','k':'r','h':'l'}
TONE = {'':'', 'A':'y', 'B':'dy', 'C':'ol'}
RX = re.compile(r'^(ng|chh|ch|ph|th|kh|tsh|ts|[bmtnlkghsjfvcdrywzxq])?([aeiouṳ]*)(ng|[mnptkh])?$')
MERGE = 0.26
MERGE2 = 0.17
RARE = 40
DITTO = 0.005
VARY = 0.0
JUNC = 0.25
CIPH = [{'a': 'o', 'o': 'a', 'e': 'y', 'y': 'e'}, {'c': 's', 's': 'c', 'k': 't', 't': 'k', 'l': 'r', 'r': 'l'}]
STARTS = ['p', 'p', 't', 'k', 'f']

def parse(w):
    tone = ''
    s = ''
    for c in w.lower():
        if c in TONES:
            s += TONES[c][0]; tone = TONES[c][1]
        else:
            s += c
    m = RX.match(s)
    if not m:
        return None
    return m.group(1) or '', m.group(2), m.group(3) or '', tone

def enc(w):
    p = parse(w)
    if p is None:
        return None
    o, v, c, t = p
    return ONS.get(o, 'o') + ''.join(VOW[x] for x in v) + CODA.get(c, '') + TONE[t]

def vary(w, rng):
    if len(w) < 4:
        return w
    k = rng.randrange(len(w))
    r = rng.random()
    if r < 0.4:
        return w[:k] + w[k+1:]
    if r < 0.7:
        return w[:k] + rng.choice('eyaol') + w[k:]
    return w[:k] + rng.choice('eyaol') + w[k+1:]

def generate(shape, seed, read):
    rng = random.Random(seed)
    src = read('wiki:Hakka')
    i = 0
    freq = {}
    for t in src:
        freq[t] = freq.get(t, 0) + 1
    def nxt():
        nonlocal i
        w = None
        while w is None:
            w = enc(src[i % len(src)]); k = src[i % len(src)]; i += 1
        return w, freq[k]
    lasts = 'ynlrmsodaeh'
    jt = dict(zip(lasts, ['ch', 'd', 'sh', 'qo', 'k', 't', 'ch', 'qo', 'd', 'k', 'sh']))
    out = []
    gc = {}
    for pg in shape:
        pp = []
        seen = set()
        pc = {}
        cls = {}
        for cm in CIPH:
            if rng.random() < 0.3:
                cls.update(cm)
        for par in pg['pars']:
            pl = []
            for n in par:
                ln = []
                raw = []
                for j in range(n):
                    w, fq = nxt()
                    if j > 0 and rng.random() < DITTO:
                        w = raw[-1]
                    elif rng.random() < (MERGE if fq <= RARE else MERGE2):
                        w += nxt()[0]
                    same = j > 0 and w == raw[-1]
                    raw.append(w)
                    if cls:
                        w = ''.join(cls.get(c, c) for c in w)
                    if same:
                        ln.append(w)
                        continue
                    if j == 0:
                        if rng.random() < 0.14:
                            w = rng.choice(STARTS) + w.lstrip('qockhstpf')
                    elif rng.random() < JUNC:
                        w = jt.get(ln[-1][-1], 'o') + w.lstrip('qockhstpfdlrnyh')
                    if j == n - 1 and rng.random() < 0.07:
                        w += rng.choice(['m', 'm', 'm', 'y'])
                    if w in seen and len(w) >= 4 and pc.get(w, 0) >= 1 and pc[w] >= 0.6 * gc[w] and not (ln and ln[-1] == w) and rng.random() < VARY:
                        w = vary(w, rng)
                    seen.add(w)
                    pc[w] = pc.get(w, 0) + 1
                    gc[w] = gc.get(w, 0) + 1
                    ln.append(w)
                pl.append(ln)
            pp.append(pl)
        out.append(pp)
    return out
