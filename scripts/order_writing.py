"""Section 165, part A (description, no verdict): which ways of writing weaken the word order of a meaningful text, and what else they change.

One way at a time, its dose from zero up, on three known texts: the German manuscripts F229 and F120 (real lines and pages) and the
Latin Picatrix (cut into lines of 9 words and pages of 33 lines).
  plain text    ABBR  the abbreviation schemes C1-C5 of section 142; zero dose = the text itself
  word code     (the one-to-one code of section 143 into the manuscript's words; zero dose = the code alone)
                HOM   homophones of section 145, the scribe does not look / looks back 10 or 100 words
                NULL  empty words: 10, 25, 50 % of the written words are one of 50 code words that stand for nothing; lines keep their
                      length, so that less of the text is written
                NOTES (added after the first run of the other ways) a student's notes: the 20, 50, 100 most frequent words are left out and
                      the rest closes up into lines of the same lengths; also with words cut to 5 letters (C4 of section 142)
                PERM  25, 50, 75, 100 % of the words of every line change places among themselves
Measures: T and T35 of section 164 (r = against the manuscript brought to the same size and mobility); LINE / PAGE of section 163 (share
of T that a shuffle inside the line destroys; about .48 for a rule of neighbours, about 0 for crowding); exact repeats of section 150
(observed / expected in the line, by class of frequency); READ = V3 of section 156 (a written word seen twice or more is read as what
most often stands behind its other occurrences); KEPT = share of neighbours in the text that are still written side by side, in order.
Gates: G1 zero doses: the code is the quantile map of 143 and repeats are those of the text; G2 without its empty words the writing is
the beginning of the text; permuted lines hold the same words; G3 the code with its words shuffled in the cells of T gives |T| <= 3 sd;
G4 at 100 % PERM the order inside the line is gone, |LINE| <= 3 sd; G5 the schemes written here word by word are those of section 142;
G6 the notes hold every word of the text except the 50 left out, in order.

usage: python3 -I scripts/order_writing.py --gates | --real"""
import multiprocessing
import os
import random
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abbrev_writing as AW
import code_absolute as CA
import homophone_scribe as HS
import order_gloss as G
import order_lists as L
import order_parts as O
import order_scale as S
import simple as SM

SEED, NULLS = 165100, 50
BASES = ('ref-rub/F229', 'ref-mlu/F120', 'Пикатрикс')
ABBR = ('С1', 'С2', 'С3', 'С4 k=6', 'С4 k=5', 'С4 k=4', 'С5')
HOMS = tuple(dict(h=h, b=b, D=D, m=0.0) for h, b, D in ((.1, 0, 0), (.3, 0, 0), (1.0, 0, 0), (1.0, .9, 10), (1.0, .9, 100)))
WAYS = [('текст', None)] + [('сокр', s) for s in ABBR] + [('код', None)] + [('омоф', s) for s in HOMS] + [
    ('пустые', p) for p in (.1, .25, .5)] + [('перест', p) for p in (.25, .5, .75, 1.0)] + [
    ('конспект', x) for x in ((20, 0), (50, 0), (100, 0), (50, 5))]


def name(way):
    k, x = way
    return {'текст': 'текст как есть', 'код': 'код слово в слово'}.get(k) or {
        'сокр': lambda: f'сокращения {x}', 'омоф': lambda: 'омофоны ' + HS.tag(x).replace(', m 0.00', ''),
        'конспект': lambda: f'конспект, без {x[0]} частых' + (f', до {x[1]} букв' if x[1] else ''),
        'пустые': lambda: f'пустые слова {x:.0%}', 'перест': lambda: f'перестановка {x:.0%}'}[k]()


def load(base):
    if base == 'Пикатрикс':
        import arena as A
        ws = [w for x in A.read_source('hist:Picatrix') if (w := re.sub(r'[\W\d_]', '', x.lower()))][:L.SIZE]
        ls = [ws[i:i + 9] for i in range(0, len(ws), 9)]
        return [ls[i:i + 33] for i in range(0, len(ls), 33)]
    pages, _ = HS.OH.load_base(base)
    out, n = [], 0
    for p in pages:
        n += sum(map(len, p))
        if n > L.SIZE:
            break
        out.append([l for l in p if l])
    return out


def abbreviate(pages, s):
    """The scheme of section 142, with a possibly empty word in the place of every word."""
    if s in ('С2', 'С3'):
        src = SM.abbrev(pages) if s == 'С3' else pages
        return [[[''.join(c for c in w if c not in SM.VOW) for w in l] for l in p] for p in src]
    return AW.scheme(pages, s)


def write(pages, way, rng):
    """-> pages of (written word, position in the text or None), is one letter one glyph"""
    k, x = way
    at, n = [], 0
    for p in pages:
        at.append([])
        for l in p:
            at[-1].append(list(range(n, n + len(l))))
            n += len(l)
    if k in ('текст', 'сокр'):
        out = abbreviate(pages, x) if k == 'сокр' else pages
        z = [[[(w, i) for w, i in zip(l, a) if w] for l, a in zip(p, b)] for p, b in zip(out, at)]
        return [q for p in z if (q := [l for l in p if l])], True
    if k == 'конспект':
        out = {w for w in HS.OH.ranked(pages)[0][:x[0]]}
        src = [(w, i) for p, b in zip(pages, at) for l, a in zip(p, b) for w, i in zip(l, a) if w not in out]
        new, j = [], 0
        for p in pages:
            new.append([])
            for l in p:
                if j < len(src):
                    new[-1].append(src[j:j + len(l)])
                    j += len(l)
        new = [p for p in new if p]
        pages, at = [[[w for w, _ in l] for l in p] for p in new], [[[i for _, i in l] for l in p] for p in new]
        if x[1]:
            pages = AW.trunc(pages, x[1])
    types, counts = HS.OH.ranked(pages)
    book = HS.build_book(types, counts, x['h'] if k == 'омоф' else 0.0)
    coded, _, _ = HS.write(pages, book, x if k == 'омоф' else HS.NONE, rng)
    z = [[[(w, i) for w, i in zip(l, a)] for l, a in zip(p, b)] for p, b in zip(coded, at)]
    if k == 'пустые':
        used = {w for H in book.values() for w in H}
        mt, mc, _ = HS.ms()
        empty = [w for w in mt if w not in used][:NULLS]
        src = iter([t for p in z for l in p for t in l])
        z = [[[(rng.choices(empty, weights=[mc[w] for w in empty])[0], None) if rng.random() < x else next(src) for _ in l] for l in p] for p in z]
    if k == 'перест':
        for p in z:
            for l in p:
                ix = [i for i in range(len(l)) if rng.random() < x] if x < 1 else list(range(len(l)))
                v = [l[i] for i in ix]
                rng.shuffle(v)
                for i, t in zip(ix, v):
                    l[i] = t
    return z, False


def rows_of(z):
    return [dict(page=k, line=n, words=[w for w, _ in l]) for k, p in enumerate(z) for n, l in enumerate(p)]


def read(z, ws):
    """V3 of section 156 with the text word as the reading."""
    by, ts = defaultdict(Counter), [(w, ws[i] if i is not None else None) for p in z for l in p for w, i in l]
    for w, v in ts:
        by[w][v] += 1
    ok = n = 0
    for w, v in ts:
        c = by[w]
        if sum(c.values()) >= 2:
            n += 1
            own = c[v] - 1
            ok += own > 0 and all(own > k for x, k in c.items() if x != v)
    return ok / n


def kept(z):
    """Neighbours of the text written side by side in one line, over all neighbours of written lines."""
    good = n = 0
    for p in z:
        for l in p:
            n += len(l) - 1
            good += sum(b is not None and a is not None and b == a + 1 for (_, a), (_, b) in zip(l, l[1:]))
    return good / n


def inside(T, rng):
    o, r = T.mi(T.ids, 1), {}
    for k, key in (('PAGE', lambda l: 0), ('LINE', lambda l: l)):
        m, sd = S.mean_mi(T, S.split(T, key), rng, 100)
        r[k] = (o - m, sd)
    return r


def job(a):
    base, n, seed = a
    pages, rng = load(base), random.Random(seed)
    z, letters = write(pages, WAYS[n], rng)
    T = O.Text(rows_of(z), letters)
    r = dict(G=G.strength(T, T.ids, rng), I=inside(T, rng), rep=CA.repeats([[[w for w, _ in l] for l in p] for p in z]),
             read=read(z, [w for p in pages for l in p for w in l]), kept=kept(z), n=len(T.w), types=len(T.types))
    return base, n, r


def ms_row(seed):
    rows = O.ms_rows()
    T, rng = O.Text(rows), random.Random(seed)
    pages = defaultdict(list)
    for r in rows:
        pages[r['page']].append(r['words'])
    return dict(G=G.strength(T, T.ids, rng), I=inside(T, rng), rep=CA.repeats(list(pages.values())), n=len(T.w), types=len(T.types))


HEAD = (f'  {"способ":<32} {"слов":>6} {"разных":>6} {"T":>6} {"r(T)":>6} {"T35":>6} {"r(T35)":>7} {"LINE/PAGE":>9} {"повт/ож":>8} '
        f'{"по классам":>16} {"чит.":>5} {"соседи":>6}')


def line(tag, r, ms):
    v = {k: G.verdict(r['G'][k], ms[k]) for k in ('T', 'T35')}
    p, l = r['I']['PAGE'][0], r['I']['LINE'][0]
    sh = f'{l / p:.2f}' if p >= 3 * r['I']['PAGE'][1] else '—'
    return (f'  {tag:<32} {r["n"]:>6} {r["types"]:>6} {1000 * r["G"]["T"]["T"]:>6.1f} {v["T"][0]:>6.2f} {1000 * r["G"]["T35"]["T"]:>6.1f} {v["T35"][0]:>7.2f} '
            f'{sh:>9} {r["rep"]["ratio"]:>8.2f} ' + f'{" / ".join(f"{x:.2f}" for x in r["rep"]["cratio"]):>16}'
            + (f' {r["read"]:>5.2f} {r["kept"]:>6.2f}' if 'read' in r else ''))


def real():
    ms = G.manuscript()
    jobs = [(b, n, SEED + 100 * i + n) for i, b in enumerate(BASES) for n in range(len(WAYS))]
    res = {(b, n): r for b, n, r in O.pool_map(job, jobs)}
    print(HEAD)
    print(line('рукопись', ms_row(SEED + 999), ms))
    for b in BASES:
        print(f'\n{b}')
        print(HEAD)
        for n, w in enumerate(WAYS):
            print(line(name(w), res[b, n], ms))


def gate_job(base):
    pages, rng = load(base), random.Random(SEED + 50)
    ws = [w for p in pages for l in p for w in l]
    flat = lambda z: [t for p in z for l in p for t in l]
    z, _ = write(pages, ('код', None), rng)
    types, _ = HS.OH.ranked(pages)
    q = dict(zip(types, HS.OH.quantile_map(len(types), HS.ms()[0])))
    a, b = CA.repeats(pages), CA.repeats([[[w for w, _ in l] for l in p] for p in z])
    ok = dict(G1=[w for w, _ in flat(z)] == [q[w] for w in ws] and a['obs'] == b['obs'] and abs(a['exp'] - b['exp']) < 1e-9)
    code = [w for w, _ in flat(z)]
    ok['G2'] = True
    for p in (.1, .25, .5):
        y = [t for t in flat(write(pages, ('пустые', p), rng)[0]) if t[1] is not None]
        ok['G2'] &= [i for _, i in y] == list(range(len(y))) and [w for w, _ in y] == code[:len(y)]
    y, _ = write(pages, ('перест', 1.0), rng)
    ok['G2'] &= all(sorted(m) == sorted(l) for p, o in zip(y, z) for m, l in zip(p, o))
    U = O.Text(rows_of(y))
    e, sd = inside(U, rng)['LINE']
    ok['G4'] = abs(e) <= 3 * sd
    T = O.Text(rows_of(z))
    s = G.strength(T, T.shuffle(rng), rng)
    ok['G3'] = all(abs(x['T']) <= 3 * x['sd'] for x in s.values())
    top = set(types[:50])
    y = flat(write(pages, ('конспект', (50, 0)), rng)[0])
    ok['G6'] = [ws[i] for _, i in y] == [w for w in ws if w not in top]
    ok['G5'] = all([[[w for w, _ in l] for l in p] for p in write(pages, ('сокр', k), rng)[0]] == [q for p in AW.scheme(pages, k) if (q := [l for l in p if l])]
                   for k in ABBR)
    return base, ok, f'перемешанный код T {1000 * s["T"]["T"]:+.2f} ± {1000 * s["T"]["sd"]:.2f}, T35 {1000 * s["T35"]["T"]:+.2f} ± {1000 * s["T35"]["sd"]:.2f}; ' \
        f'перестановка 100 %: LINE {1000 * e:+.2f} ± {1000 * sd:.2f}; слов {len(ws)}, разных {len(types)}'


def gates():
    good = True
    for b, ok, t in O.pool_map(gate_job, BASES):
        good &= all(ok.values())
        print(f'{b}: ' + ', '.join(f'{k} {"✓" if v else "✗"}' for k, v in sorted(ok.items())) + f'; {t}')
    print('ворота ' + ('пройдены' if good else 'НЕ ПРОЙДЕНЫ'))
    return good


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in sys.argv:
        sys.exit(0 if gates() else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
