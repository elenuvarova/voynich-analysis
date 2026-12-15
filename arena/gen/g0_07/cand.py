# Mechanism: a scribe who writes by habit and by re-citing what is already on the page (a Chinese-restaurant /
# Pitman-Yor process over words, with the language A and B each keeping its own stock of words).
# Every token is: (a) a word re-used from the current page's own recent words, (b) a word re-used from the
# language-wide stock (picked by how often it was written), (c) a near-copy of a word on the page with one sign
# altered, or (d) a new word built from a slot grammar onset - body - ending (the pen habit).
# Proposals are accepted with a weight depending on the sign that ended the previous word (junction habit) and on
# whether the slot is line-first or line-last (line-start and line-end habits). This gives low sign entropy,
# a long tail of rare words, same-page clustering of near-identical words, and sign-pair preferences at joins.
import random

ON = [('', 10), ('q', 12), ('qo', 14), ('o', 12), ('d', 8), ('s', 6), ('ch', 12), ('sh', 7), ('ok', 6), ('ot', 5),
      ('y', 2), ('l', 3), ('ol', 3), ('a', 3), ('p', 1), ('f', 1), ('ykch', 1), ('tch', 2), ('kch', 2)]
BODY = [('ked', 8), ('ted', 4), ('ol', 5), ('or', 5), ('ar', 3), ('al', 3), ('cho', 5), ('sho', 3), ('kai', 4),
        ('ai', 3), ('eo', 3), ('ke', 7), ('te', 4), ('che', 6), ('she', 4), ('dai', 3), ('ee', 4), ('ch', 3),
        ('sh', 2), ('ok', 4), ('ot', 3), ('chok', 2), ('cth', 1), ('ckh', 1), ('lk', 2), ('ld', 2), ('e', 6), ('o', 6)]
END = [('y', 14), ('dy', 14), ('in', 8), ('iin', 10), ('ol', 6), ('or', 6), ('ar', 4), ('al', 3), ('aiin', 8),
       ('am', 2), ('l', 4), ('r', 4), ('s', 2), ('n', 2), ('edy', 6), ('eedy', 3), ('ey', 3), ('eey', 2), ('d', 3),
       ('chy', 1), ('m', 2), ('g', 1), ('ody', 3), ('ain', 4), ('ky', 1)]
SH = 2.25
DSC = 0.75
RARE = 99
LOCMIN = 3
LOCP = 0.35
PN = 0.3
RECENT = 8
AFS = 1.4
PL, PM, PT = 0.25, 0.29, 0.97


def pick(r, tab):
    return r.choices([a for a, b in tab], [b for a, b in tab])[0]


def newword(r, wt):
    s = pick(r, wt[0])
    for _ in range(r.choices([0, 1, 2, 3], [4, 6, 1, 0])[0]):
        b = pick(r, wt[1])
        s += b
    return s + pick(r, wt[2])


def mutate(r, w):
    o = r.random()
    if o < 0.5 and len(w) > 1:
        i = r.randrange(len(w))
        return w[:i] + r.choice('eeeyyooddaaikl') + w[i + 1:]
    if o < 0.8:
        i = r.randrange(len(w) + 1)
        return w[:i] + r.choice('eeyyoddaikl') + w[i:]
    if len(w) > 3:
        i = r.randrange(len(w))
        return w[:i] + w[i + 1:]
    return w + 'y'


# junction: weight of (previous last sign, next first sign)
def jw(pl, f):
    if pl is None:
        return 1.0
    if pl in 'ny':
        return {'q': 2.5, 'o': 1.0, 'd': 1.5, 's': 0.5, 'c': 0.3, 'k': 0.4, 't': 0.3, 'y': 0.1, 'l': 0.1, 'r': 0.1}.get(f, 0.3)
    if pl in 'lr':
        return {'q': 0.1, 'o': 0.5, 'd': 0.6, 's': 2.0, 'c': 2.5, 'k': 1.0, 'y': 1.5, 'a': 1.5}.get(f, 0.5)
    if pl == 'd':
        return {'q': 0.5, 'o': 2.0, 'c': 1.0, 's': 0.6, 'y': 0.3}.get(f, 0.8)
    return 1.0


def sw(f):  # line start
    return {'p': 8, 't': 3, 'k': 2, 'd': 2.5, 's': 1.5, 'f': 8, 'q': 0.15, 'y': 0.3, 'l': 0.3}.get(f, 0.8)


def ew(l):  # line end
    return {'m': 8, 'g': 8, 'n': 2, 'r': 1.4, 'y': 0.4, 'd': 0.4}.get(l, 0.8)


def generate(shape, seed, read):
    r = random.Random(seed)
    stock = {'A': {}, 'B': {}}
    toks = {'A': [], 'B': []}
    cnt = {}
    out = []
    for pg in shape:
        L = pg['lang']
        st = stock[L]
        tk = toks[L]
        wt = [[(a, (b ** SH) * r.uniform(0.25, 2.5)) for a, b in t] for t in (ON, BODY, END)]
        loc = []
        af = {}
        pages = []
        for par in pg['pars']:
            lines = []
            for n in par:
                ws = []
                for j in range(n):
                    pl = ws[-1][-1] if ws else None
                    for _ in range(40):
                        u = r.random()
                        w = None
                        if u < PL and loc:
                            w = r.choice(loc)
                            if cnt[w] < LOCMIN and r.random() > LOCP:
                                w = None
                        elif u < PM and loc:
                            w = r.choice(loc[-RECENT:])
                            if cnt[w] > RARE:
                                w = None
                            else:
                                w = mutate(r, w)
                        elif u < PT and tk:
                            w = r.choice(tk)
                            if r.random() < DSC / cnt[w]:
                                w = None
                            else:
                                k1 = 'a' + w[:2]
                                k2 = 'z' + w[-2:]
                                if k1 not in af:
                                    af[k1] = r.lognormvariate(0, AFS)
                                if k2 not in af:
                                    af[k2] = r.lognormvariate(0, AFS)
                                if r.random() > af[k1] * af[k2] / 8:
                                    w = None
                        if w is None:
                            if loc and r.random() < PN:
                                w = mutate(r, r.choice(loc[-RECENT:]))
                            else:
                                w = newword(r, wt)
                        a = jw(pl, w[0]) ** 0.95 * (sw(w[0]) if j == 0 else 1) * (ew(w[-1]) if j == n - 1 else 1)
                        if r.random() < a / 10:
                            break
                    if ws and w == ws[-1] and r.random() < 0.22:
                        w = newword(r, wt)
                    ws.append(w)
                    loc.append(w)
                    tk.append(w)
                    cnt[w] = cnt.get(w, 0) + 1
                lines.append(ws)
            pages.append(lines)
        out.append(pages)
    return out
