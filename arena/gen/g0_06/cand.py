# Mechanism: an open lexicon of word FAMILIES. A family = base word from a slot grammar
# (prefix + core + vowel/mid + suffix, EVA signs) plus 1-edit variants (sign substituted, inserted, dropped).
# Words are drawn from (a) a page-local Polya urn (topic of the page: pages repeat their own words and
# their near-variants -> same-page one-edit pairs), (b) a global family pool whose weights drift by a
# random walk page to page (neighbouring pages alike, far ones not), (c) brand-new families (long tail ->
# many types/hapaxes). A slowly replaced set of 'topic' families is boosted on each page (page drift).
# Grammar choices are skewed (power >1) and the ending depends on the vowel -> low h2.
# (Pool built from a fixed table RNG; singletons are 1-edit variants of pool words -> cross-page pairs.) A choice is then filtered by rejection: previous word's last sign vs this word's
# first sign (junction table), line-first words by first sign, line-last by last sign, and adjacent repeats.
import random, math, bisect

def generate(shape, seed, read):
    R = random.Random(seed)
    T = random.Random(777)  # fixed tables
    EXP = [1.7]
    def wchoice(rng, items, E=None):
        E = E or EXP[0]
        t = sum(w ** E for _, w in items); x = rng.random() * t
        for it, w in items:
            x -= w ** E
            if x <= 0: return it
        return items[-1][0]
    PRE = [('', 50), ('qo', 14), ('o', 12), ('d', 6), ('s', 3), ('y', 2), ('l', 3), ('qok', 0)]
    ONS = [('ch', 18), ('sh', 10), ('k', 12), ('t', 10), ('p', 2), ('f', 1), ('ckh', 3), ('cth', 3), ('cph', 1), ('', 10)]
    VOW = [('', 16), ('e', 45), ('ee', 12), ('a', 10), ('ai', 4), ('o', 9), ('ed', 3)]
    END = {'e': [('dy', 30), ('y', 16), ('d', 4), ('l', 6), ('r', 5), ('ol', 4), ('or', 3), ('s', 2), ('n', 2), ('in', 4), ('iin', 3), ('m', 2), ('', 3)],
           'a': [('in', 10), ('iin', 12), ('l', 6), ('r', 5), ('m', 5), ('n', 3), ('', 3), ('dy', 5), ('y', 6), ('s', 2), ('r', 3)],
           '': [('ol', 9), ('or', 6), ('al', 5), ('ar', 6), ('y', 8), ('dy', 6), ('aiin', 8), ('l', 4), ('r', 4), ('m', 2), ('s', 3), ('in', 3), ('iin', 3), ('n', 2)],
           'o': [('l', 6), ('r', 5), ('y', 8), ('dy', 4), ('in', 4), ('m', 2), ('s', 2), ('n', 2), ('iin', 2)]}
    def newword(rng):
        r = rng.random()
        if r < .12:
            return wchoice(rng, [('ol', 4), ('or', 3), ('ar', 3), ('al', 2), ('dy', 2), ('daiin', 4), ('aiin', 3), ('chol', 2), ('shol', 2), ('chor', 1), ('s', 1), ('y', 1), ('dar', 1), ('dal', 1), ('dor', 1)])
        w = wchoice(rng, PRE) + wchoice(rng, ONS) + wchoice(rng, VOW)
        if rng.random() < .2: w += wchoice(rng, ONS)+wchoice(rng, VOW)
        v = w[-1] if w and w[-1] in 'eaio' else ''
        v = 'e' if v in 'ei' and v else v
        v = 'a' if v == 'i' else v
        return w + wchoice(rng, END.get(v, END['']))
    lets = 'abcdefghiklmnoprstyq'
    subs = {'k': 'tpf', 't': 'kpf', 'p': 'tk', 'f': 'pk', 'd': 'lrs', 'l': 'dr', 'r': 'lsd', 's': 'dr', 'e': 'ao', 'a': 'oe', 'o': 'ae', 'y': 'n', 'n': 'ym', 'm': 'n', 'i': 'e', 'h': 'e', 'c': 's'}
    # junction table: last sign -> first-sign weight
    lasts = 'ynlrmsdgok'
    firsts = 'qodcsyltpkf'
    J = {a: {b: math.exp(1.05 * T.gauss(0, 1)) for b in firsts} for a in lasts}
    FS = {b: math.exp(0.9 * T.gauss(0, 1)) for b in firsts}
    FS.update({'p': 3.0, 't': 2.5, 'k': 1.5, 'f': 2.5, 'd': 1.5})
    LS = {a: math.exp(1.4 * T.gauss(0, 1)) for a in lasts}
    LS.update({'m': 8.0, 'r': 4, 'g': 4})
    def jw(a, b):
        return J.get(a, {}).get(b, 1.0)
    def mutate(rng, w):
        i = rng.randrange(len(w)); r = rng.random()
        if r < .4 and w[i] in subs: w = w[:i] + rng.choice(subs[w[i]]) + w[i + 1:]
        elif r < .75: w = w[:i] + w[i] + w[i:]
        elif len(w) > 2: w = w[:i] + w[i + 1:]
        return w if 'eee' not in w and 'iii' not in w and 'ooo' not in w else w[:-1]
    fams = []
    fw = []
    def mkfam(rng):
        w = newword(rng)
        i = rng.randrange(len(w)); c = w[i]
        cl = [x for x in subs.get(c, 'eoa')]
        k = rng.choice((2, 3, 3, 4, 5))
        fl = [c] + rng.sample(cl, min(len(cl), k - 1))
        if rng.random() < .6: fl.append('' if rng.random() < .5 else c)
        forms = []
        for f in fl:
            x = w[:i] + f + w[i + 1:]
            if x and x not in forms and 'eee' not in x: forms.append(x)
        return forms or [w]
    NF = 1800
    for _ in range(NF):
        f = mkfam(T)
        fams.append([f, [T.random() + .15 for _ in f]])
    fw[:] = [1.0 / (i + 1) ** 0.62 * 60 for i in T.sample(range(NF), NF)]
    PNEW, PLOC = 0.42, 0.38
    out = []
    topic = [R.randrange(len(fw)) for _ in range(25)]
    BOOST = 6
    for pg in shape:
        for i in range(len(fw)):
            fw[i] *= math.exp(R.gauss(0, .3))
            fw[i] = min(max(fw[i], 1e-3), 200)
        for k in range(len(topic)):
            if R.random() < .3: topic[k] = R.randrange(len(fw))
        bo = set(topic)
        cum = []; t = 0
        for ii, w in enumerate(fw):
            if ii in bo: w *= BOOST
            t += w; cum.append(t)
        urn = []
        page = []
        def draw(first, last, prev):
            for _ in range(40):
                r = R.random()
                if urn and r < PLOC:
                    fi = R.choice(urn)
                else:
                    fi = min(bisect.bisect(cum, R.random() * t), len(cum) - 1)
                f = fams[fi]
                if PLOC + PNEW > r >= PLOC:
                    w = mutate(R, R.choice(f[0]))
                    if R.random() < .4: w = mutate(R, w)
                    if R.random() < .3:
                        EXP[0] = 1.2; w = newword(R); EXP[0] = 1.7
                else:
                    w = R.choices(f[0], f[1])[0]
                a = 1.0
                if prev: a *= jw(prev[-1], w[0]) / 4
                if first: a *= FS.get(w[0], 0.7) / 3
                if last: a *= LS.get(w[-1], 0.7) / 6
                if w == prev: a *= 0.85
                if R.random() < a:
                    break
            urn.append(fi)
            return w
        for par in pg['pars']:
            lines = []
            for n in par:
                ws = []
                for k in range(n):
                    ws.append(draw(k == 0, k == n - 1, ws[-1] if ws else ''))
                lines.append(ws)
            page.append(lines)
        out.append(page)
    return out
