"""Section 163: which part of the word order T (157) is order inside the line, and which is words gathering in some lines?

T = MI of neighbours (200 frequent words, similar pairs left out) minus its mean over shuffles that keep page, place in line, first
and last glyph. Here the same excess is taken over narrower shuffles:
PAGE  as in 157
OPEN  words also stay in their kind of line: first line of a paragraph (M1 of section 86, marks <%> read from the IVTFF file) or not
FAKE  the same with the marks "first line" moved to random lines of the page: the loss that comes from smaller cells alone
B8..B2 words stay in their block of 8, 4, 2 lines of the page
LINE  words move only inside their own line
In a text whose only rule is between neighbours the narrow shuffles also give less than PAGE, because few words can move. That loss R is
measured on planted texts, and so is the value C of a text with crowding only;
S = (LINE / PAGE - C) / (R - C) is the share of order that lives inside lines, OP = (FAKE - OPEN) / PAGE the share that
comes from what is written in first lines of paragraphs.

usage: python3 -I scripts/order_scale.py --gates | --real | --own (after the result: the two ends measured for every text separately)"""
import multiprocessing
import json
import math
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_parts as O
import order_places as P

DRAWS, FAKES = 200, 10
KINDS = ('PAGE', 'OPEN', 'FAKE', 'B8', 'B4', 'B2', 'LINE')


def marks():
    """{page: [is the line a first line of a paragraph]} over the lines of running text that have words, in file order."""
    raw = defaultdict(list)
    for l in open('data/ZL3b-n.txt', encoding='latin-1'):
        m = re.match(r'^<(f\w+)\.(\d+),(.)(P\w*)>\s*(.*)$', l)
        if m:
            raw[m[1]].append(m[3] in '@*' or '<%>' in re.sub(r'<![^>]*>', '', m[5]))
    import voy
    out = {}
    for p in voy.load('data/pages.json'):
        ls = voy.lines([p])
        assert len(ls) == len(raw[p['page']]), p['page']
        pend, f = False, []
        for r, o in zip(ls, raw[p['page']]):
            pend = pend or o or not f        # a lost first line passes its mark to the next readable line
            if r['words']:
                f.append(pend)
                pend = False
        out[p['page']] = (f, [tuple(r['words']) for r in ls if r['words']])
    return out


def book(lang=None):
    rows, mk, n = P.ms_rows(lang), marks(), Counter()
    for r in rows:
        f, ws = mk[r['page']]
        k = n[r['page']]
        assert tuple(r['words']) == ws[k], (r['page'], k)
        r['open'], r['line'] = f[k], k
        n[r['page']] += 1
    return rows


def split(T, key):
    """The cells of T cut by key(line number)."""
    out = defaultdict(list)
    for n, c in enumerate(T.cells):
        for i in c:
            out[n, key(T.line[i])].append(i)
    return [c for c in out.values() if len({T.w[i] for i in c}) > 1]


def mean_mi(T, cells, rng, n):
    keep, T.cells = T.cells, cells
    v = [T.mi(T.shuffle(rng), 1) for _ in range(n)]
    T.cells = keep
    return statistics.mean(v), statistics.pstdev(v)


def measure(rows, seed, letters=False):
    T, rng = O.Text(rows, letters), random.Random(seed)
    o = T.mi(T.ids, 1)
    key = {'PAGE': lambda l: 0, 'OPEN': lambda l: rows[l]['open'], 'LINE': lambda l: l}
    key.update({f'B{b}': lambda l, b=b: rows[l]['line'] // b for b in (8, 4, 2)})
    r, sd = {}, {}
    for k in KINDS:
        if k != 'FAKE':
            m, s = mean_mi(T, split(T, key[k]), rng, DRAWS)
            r[k], sd[k] = o - m, s
    by, v = defaultdict(list), []
    for l, x in enumerate(rows):
        by[x['page']].append(l)
    for _ in range(FAKES):
        f = {}
        for ls in by.values():
            q = [rows[l]['open'] for l in ls]
            rng.shuffle(q)
            f.update(zip(ls, q))
        v.append(o - mean_mi(T, split(T, f.get), rng, DRAWS // FAKES)[0])
    r['FAKE'], sd['FAKE'] = statistics.mean(v), statistics.pstdev(v)
    r['sd'], r['n'] = sd, len(T.w)
    r['move'] = sum(map(len, split(T, key['LINE']))) / len(T.w)
    return r


def show(tag, r):
    print(f'{tag:<34} ' + ' '.join(f'{k} {1000 * r[k]:+.1f}' for k in KINDS) + f' | LINE/PAGE {r["LINE"] / r["PAGE"]:.2f} (шум LINE ±{1000 * r["sd"]["LINE"]:.1f}), '
          f'(FAKE-OPEN)/PAGE {(r["FAKE"] - r["OPEN"]) / r["PAGE"]:+.2f}; подвижны внутри строки {r["move"]:.0%}', flush=True)


# ---------- gates ----------

def plant_open(T, ids, rng, s, rows):
    """A quarter of the word types prefers first lines of paragraphs; no order."""
    g = [rng.random() < .25 for _ in T.types]
    mv = T.moves()
    for _ in range(20 * len(mv) // 2):
        i, c = rng.choice(mv)
        j = rng.choice(c)
        d = s * (rows[T.line[i]]['open'] - rows[T.line[j]]['open']) * (g[ids[j]] - g[ids[i]])
        if d >= 0 or rng.random() < math.exp(d):
            ids[i], ids[j] = ids[j], ids[i]
    return ids


def gate_job(a):
    tag, kinds, seed = a
    rows, rng = book(), random.Random(seed)
    T = O.Text(rows)
    ids = T.shuffle(rng)
    if kinds == 'half':       # half of the pages has only crowding, the other half only a rule of neighbours
        pages = sorted({r['page'] for r in rows})
        a = set(rng.sample(pages, len(pages) // 2))
        x = O.plant_lines(T, ids[:], rng, .9)
        y = O.plant_glyphs(T, ids[:], rng, 1.8)
        ids, kinds = [u if rows[l]['page'] in a else v for u, v, l in zip(x, y, T.line)], ()
    for k, s in kinds:
        if k == 'o':
            ids = plant_open(T, ids, rng, s, rows)
        else:
            f, base = O.PLANTS[k]
            ids = f(T, ids, rng, base * s)
    it = iter(ids)
    rows = [dict(r, words=[T.types[next(it)] for _ in r['words']]) for r in rows]
    return tag, measure(rows, seed + 1)


GATES = (('ничего', ()), ('соседи: знаки у пробела', (('g', 1.4),)), ('соседи: середина', (('m', 1.2),)), ('соседи: пары слов', (('p', 1),)),
         ('соседи: знаки и середина', (('g', .9), ('m', .7))), ('сгущение строки', (('l', 1),)), ('первые строки абзацев', (('o', 3),)),
         ('строка и соседи', (('l', .7), ('g', 1))), ('первые строки и соседи', (('o', 2), ('g', 1))),
         ('первые строки, сильнее', (('o', 9),)), ('половина страниц', 'half'))


def gates():
    res = defaultdict(list)     # the first nine kinds of text were run before the last two were added; the seeds go by place in GATES
    jobs = [(t, k, 163100 + 10 * n + s) for n, (t, k) in enumerate(GATES) for s in range(1, 5)]
    for t, r in O.pool_map(gate_job, jobs):
        res[t].append(r)
        show(t, r)
    print()
    for t, rs in res.items():
        a = [r['LINE'] / r['PAGE'] for r in rs]
        b = [(r['FAKE'] - r['OPEN']) / r['PAGE'] for r in rs]
        print(f'{t}: PAGE {1000 * statistics.mean(r["PAGE"] for r in rs):+.1f}; LINE {1000 * statistics.mean(r["LINE"] for r in rs):+.1f}; '
              f'LINE/PAGE {statistics.mean(a):.2f} ± {statistics.stdev(a):.2f}; OP {statistics.mean(b):+.2f} ± {statistics.stdev(b):.2f}')


# ---------- the run ----------

R, C, SEEDS = .48, -.07, (163001, 163002, 163003)     # LINE / PAGE of the planted texts with a rule of neighbours only and with crowding only
NEAR, CROWD, FIRST = .75, .25, .20
CURVE = dict(B8=.91, B4=.81, B2=.63)


def inside(r):
    return (r['LINE'] / r['PAGE'] - C) / (R - C)


def verdict(r):
    if r['PAGE'] < 3 * r['sd']['PAGE']:
        return 'порядка не видно'
    s = inside(r)
    return 'соседство внутри строки' if s >= NEAR else 'состав строк' if s <= CROWD else 'и то и другое'


def ref(name):
    rows, n = P.ref_rows(name, 33839), Counter()
    for r in rows:
        r['open'], r['line'] = False, n[r['page']]
        n[r['page']] += 1
    return rows


def real_job(a):
    name, seed = a
    if name in O.REFS:
        return name, measure(ref(name), seed, True)
    return name, measure(book(dict(A='A', B='B').get(name[-1])), seed)


def real():
    res = defaultdict(list)
    jobs = [(n, s) for n in ('рукопись', 'язык B', 'язык A') for s in SEEDS] + [(n, SEEDS[0]) for n in O.REFS]
    for n, r in O.pool_map(real_job, jobs):
        res[n].append(r)
    for n, rs in res.items():
        r = {k: statistics.mean(x[k] for x in rs) for k in KINDS + ('move',)}
        r['sd'] = {k: statistics.mean(x['sd'][k] for x in rs) for k in KINDS}
        show(n, r)
        print(f'    S {inside(r):.2f}; OP {(r["FAKE"] - r["OPEN"]) / r["PAGE"]:+.2f}; доля PAGE: ' + ', '.join(f'{k} {r[k] / r["PAGE"]:.2f} (у одного соседства {v:.2f})' for k, v in CURVE.items())
              + f' — {verdict(r)}')
        if n == 'рукопись':
            v, op = verdict(r), (r['FAKE'] - r['OPEN']) / r['PAGE']
    print(f'\nитог (рукопись): {v}; первые строки абзацев {"заметны" if op >= FIRST else "не заметны"}')



def own_job(a):
    """A planted text on the words and lines of one text, shuffled in its cells."""
    name, k, s, seed = a
    letters = name in O.REFS
    rows, rng = ref(name) if letters else book(dict(A='A', B='B').get(name[-1])), random.Random(seed)
    T = O.Text(rows, letters)
    f, base = O.PLANTS[k]
    ids = f(T, T.shuffle(rng), rng, base * s)
    it = iter(ids)
    r = measure([dict(r, words=[T.types[next(it)] for _ in r['words']]) for r in rows], seed + 1, letters)
    return name, k, {x: r[x] / r['PAGE'] for x in KINDS}, r['PAGE']


def own():
    res = defaultdict(list)
    names = ('рукопись', 'язык B', 'язык A') + O.REFS
    jobs = [(n, k, s, 163500 + 100 * i + 10 * j + q) for i, n in enumerate(names) for j, (k, s) in enumerate((('g', 1.4), ('p', 1), ('l', 1))) for q in range(1, 5)]
    for n, k, r, page in O.pool_map(own_job, jobs):
        res[n, k].append((r, page))
    for (n, k), v in res.items():
        x = [r['LINE'] for r, _ in v]
        print(f'{n}, {dict(g="знаки у пробела", p="пары слов", l="сгущение строки")[k]}: PAGE {1000 * statistics.mean(q for _, q in v):+.1f}; '
              + ', '.join(f'{b} {statistics.mean(r[b] for r, _ in v):.2f}' for b in ('B8', 'B4', 'B2')) + f'; LINE/PAGE {statistics.mean(x):+.2f} ± {statistics.stdev(x):.2f}')


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
    elif '--own' in sys.argv:
        own()
