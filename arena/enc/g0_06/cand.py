# Mechanism: abjad. Unvocalised Hebrew (Bereshit + wiki:Hebrew) is cut to its consonants, folded to ~10 classes, each
# class written by an EVA sign (k, t, d, l, r, ch, sh, p, f). The vowel signs (e, o, a/ai, y) are not in the source; they
# are supplied by a fixed rule from the previous consonant (e after k/ch/sh, ai after d/r, ...) and weak letters
# (alef, he, yod, vav) become vowels, final -im/-ot/-h/-n become the -aiin/-ol/-y/-ain endings, so letters are
# predictable from the previous sign (low h2). Words with more than 2 consonants are mostly skipped (word length, types).
# Scribe rules: sandhi (first sign of a word follows the previous word's last sign, inside a line only: junction),
# special first sign of a line and 'm' at line end, rare doubled word (repeats), and "drift": a word is sometimes
# replaced by a one-sign variant of a recent word of the same page (page-local near-pairs, extra rare forms).
import random
CL = {'ע':'ch','ח':'ch','ב':'k','כ':'k','ך':'k','ק':'f','ג':'p','ד':'d','ת':'t','ט':'p',
      'ש':'sh','ס':'sh','צ':'sh','ז':'r','ל':'l','ר':'r','מ':'d','נ':'r','ם':'d','ן':'r','פ':'f','ף':'f'}
WK = {'א':'o','ה':'e','י':'ai','ו':'o'}
PRE = {'ו':'o','ה':'qo','ב':'o','ל':'o','כ':'o','מ':'o','ש':'s'}
FIL = {'k':'e','t':'o','p':'o','ch':'e','sh':'e','d':'ai','l':'o','r':'ai','f':'o','s':'o'}
MAXC = 2
PRE = {}
VOW = ('o','e','a','ai')
P3 = 0.04
VAR = 0.0
DRF = 0.14
MRG = 0.0
ENDV = 0.0
def enc(w, r=0.0):
    cs = [c for c in w if c in CL or c in WK]
    if not cs: return ''
    out = ''
    if len(cs) > 3 and cs[0] in PRE:
        out = PRE[cs[0]]; cs = cs[1:]
    suf = ''
    if len(cs) > 2:
        if cs[-2:] == ['י','ם']: suf = 'aiin'; cs = cs[:-2]
        elif cs[-2:] == ['ו','ת']: suf = 'ol'; cs = cs[:-2]
        elif cs[-1] in 'הי': suf = 'y'; cs = cs[:-1]
        elif cs[-1] in 'םן': suf = 'ain'; cs = cs[:-1]
    if sum(1 for c in cs if c in CL) > MAXC + (r < P3): return ''
    toks = []
    for c in cs:
        if c in CL: toks.append(CL[c])
        elif not toks or toks[-1] not in VOW: toks.append(WK[c])
    for j, t in enumerate(toks):
        out += t
        if j + 1 < len(toks) and t not in VOW and toks[j+1] not in VOW:
            out += FIL[t]
    if toks and not suf:
        t = toks[-1]
        suf = '' if t in VOW else ('dy' if t in ('k','t') else 'y')
    return out + suf
SAND = {'y':'q','n':'s','l':'o','r':'d','m':'t','o':'y','a':'c'}
def generate(shape, seed, read):
    rng = random.Random(seed)
    src = read('hist:Hebrew_Bereshit') + read('wiki:Hebrew')
    ws = [e for e in (enc(w, rng.random()) for w in src) if e]
    i = 0
    out = []
    for pn, pg in enumerate(shape):
        pp = []
        pwl = []
        for par in pg['pars']:
            pl = []
            for n in par:
                ln = []
                while len(ln) < n:
                    w = ws[i]; i += 1
                    if len(w) < 5 and rng.random() < MRG and i < len(ws) - 1 and len(w) + len(ws[i]) < 8:
                        w = (w[:-2] if w.endswith('dy') else w.rstrip('y')) + ws[i]; i += 1
                    k = len(ln)
                    if w[-1] == 'y' and len(w) > 2 and rng.random() < ENDV:
                        w = w[:-1] + rng.choice('nlr')
                    if len(pwl) > 8 and rng.random() < DRF:
                        w = rng.choice(pwl[-60:])
                        if len(w) > 3:
                            j = rng.randrange(1, len(w))
                            w = w[:j] + rng.choice(('', 'e', 'o', 'a', 'y'))  + w[j+1:]
                    if len(w) > 3 and rng.random() < VAR:
                        j = 1 + (pn * 31 + sum(map(ord, w))) % (len(w) - 2)
                        w = w[:j] + '' + w[j+1:]
                    if k == 0:
                        if rng.random() < 0.35: w = rng.choice('ptyk') + w[1:]
                    elif rng.random() < 0.21 and ln[-1][-1] in SAND:
                        w = SAND[ln[-1][-1]] + w[1:]
                        if w[0] == 'q' and w[1:2] != 'o': w = 'qo' + w[1:]
                    if k and ln[-1][-1] in 'nlr' and len(w) > 2 and w[1] in 'eo':
                        w = w[0] + ('o' if w[1] == 'e' else 'e') + w[2:]
                    ln.append(w); pwl.append(w)
                    if len(ln) < n and rng.random() < 0.004: ln.append(w)
                if rng.random() < 0.05: ln[-1] = ln[-1][:-1] + 'm'
                pl.append(ln)
            pp.append(pl)
        out.append(pp)
    return out
