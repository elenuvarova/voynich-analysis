"""Section 164, part two: medieval European lists, and the measure of 164 with an equal share of frequent words.

Lists (old editions, text recognised from scans by archive.org; read as a stream, cut into lines of 9 words and pages of 300 words):
Alphita, a Latin glossary of medicinal plants (ed. Mowat 1887); the book of names of Durham (Liber vitae, 1841); the tax list of
Worcestershire, about 1280 (1893; sums of money left out); the register of the freemen of York, 1391-1511 (1897).
Headings, editors' notes and numbers are taken out by simple rules (`stream`); errors of recognition stay.
T depends also on how much of a text its 200 frequent words cover (manuscript .56, Sumerian lists .33-.36). T35: the frequent words are
the fewest that cover 35 % of the text, for the text and for the manuscript alike. Everything else is as in order_lists.py.
Gates: known texts, also with a part of the letters spoiled as a scan would.

usage: python3 -I scripts/order_gloss.py --shape | --gates | --real [--cover .45] | --few"""
import multiprocessing
import os
import random
import re
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_lists as L
import order_parts as O
import order_places as P

COVER = float(sys.argv[sys.argv.index('--cover') + 1]) if '--cover' in sys.argv else .35   # other shares: a check made after the result
GRID, LINES, CUTS = (10000, 15000, 20000, 26000, L.SIZE), L.LINES, 8
BOOKS = {'глоссарий Альфита': ('b21463955', r'^Alphita\S*, farina ordei', r'Explicit Alphita'),
         'книга имён, Дарем': ('libervitaeeccles13surtuoft', r'END\s+OF\s+THE\s+APPENDIX', r'EXCERPT\s?A\s+EX\s+OBIT|OBITUARIO'),
         'налоговый список, Вустер': ('laysubsidyrollfo00grea', r'^De\s+Waltero\s+de\s+Clyvelade', r'INDEX\s+OF'),
         'реестр горожан, Йорк': ('registerfreemen01collgoog', r'FREEMEN OF YOKK, 1391', r'FREEMEN OF YORK, 1511')}
NOTE = re.compile(r'[Ͱ-Ͽἀ-῿]|\bMS\b|\b[Ss]ee\b|\b[Cc]f\b|\bed\.|Dios|Sim\. Jan|\bRead\b|\bfor\b|\bthe\b|\band\b|\bthis\b|\bis\b|FREE|YOR|[=\[\]]')

SUM = re.compile(r'\d|^[ivxjlsdVXWI.\'"]+$|^([Mmv]i?arca|[Dd]im|[Ss]umma|xx?d|iij?[id])\b')   # sums of money
DROP = {'col', 'p', 'fol', 'summa', 'marca', 'xxd', 'iji', 'dim'}                              # notes of the editors, sums


def stream(name):
    f, first, last = BOOKS[name]
    ls = open(f'{L.DIR}gloss/{f}.txt', encoding='utf-8').read().split('\n')
    a = next(i for i, l in enumerate(ls) if re.search(first, l))
    b = next(i for i, l in enumerate(ls) if i > a + 500 and re.search(last, l))
    out = ''
    for l in ls[a:b]:
        l = re.sub(r'\s+', ' ', l).strip()
        if not re.search('[a-z]{2}', l) or len(l) > 48 or NOTE.search(l):
            continue
        l = ' '.join(w for w in l.split() if not re.search(r'[\^|\\\]\[}{<>/]', w))
        if 'Вустер' in name:
            l = ' '.join(w for w in l.split() if not SUM.search(w))
        out += l[:-1] if l.endswith('-') else l + ' '
    ws = L.clean(re.sub(r"[0-9*'\"°?§$&]+", '', out))
    return [w for w in ws if w not in DROP and (len(w) > 1 or 'Альфита' in name) and not ('Вустер' in name and re.search('^[ivxjl]+[dsb]?$', w))]


def spoil(rows, share, rng):
    """Every letter is replaced with probability `share` by a letter drawn from the text."""
    pool = [c for r in rows for w in r['words'] for c in w]
    return [dict(r, words=[''.join(rng.choice(pool) if rng.random() < share else c for c in w) for w in r['words']]) for r in rows]


def tops(T):
    f, n, few = Counter(T.w), 0, set()
    for x in sorted(f, key=lambda x: (-f[x], x)):
        if n >= COVER * len(T.w):
            break
        n += f[x]
        few.add(x)
    return dict(T=T.top, T35=[x in few for x in T.types])


def strength(T, ids, rng):
    tp, real, null = tops(T), {}, {'T': [], 'T35': []}

    def both(v):
        r = {}
        for k in tp:
            T.top = tp[k]
            r[k] = T.mi(v, 1)
        return r
    real = both(ids)
    for _ in range(L.DRAWS):
        for k, x in both(T.shuffle(rng)).items():
            null[k].append(x)
    return {k: dict(T=real[k] - statistics.mean(null[k]), sd=statistics.pstdev(null[k]), m=L.mobile(T), n=len(T.w), few=sum(tp[k])) for k in tp}


def ms_job(a):
    size, lines, seed = a
    rng, rows = random.Random(seed), P.ms_rows()
    T = O.Text(L.chunks(rows if size == L.SIZE else L.part(rows, size, rng), lines))
    return size, lines, strength(T, T.ids, rng)


def manuscript():
    res = {}
    for s, l, r in O.pool_map(ms_job, [(s, l, 164100000 + 1000 * i + 10 * j + q) for i, s in enumerate(GRID) for j, l in enumerate(LINES)
                                       for q in range(CUTS if s < L.SIZE else 1)]):
        res.setdefault((s, l), []).append(r)
    return {k: {s: sorted((statistics.mean(x[k]['m'] for x in res[s, l]), statistics.mean(x[k]['T'] for x in res[s, l])) for l in LINES) for s in GRID}
            for k in ('T', 'T35')}


def verdict(r, ms):
    a = L.line([(s, L.line(ms[s], r['m'])) for s in GRID], r['n'])
    q, e = r['T'] / a, r['sd'] / a
    return q, e, 'как у рукописи' if q + 2 * e <= L.NEAR else 'сильнее' if q - 2 * e >= L.FAR else 'не решено'


def show(tag, r, ms):
    v = {k: verdict(r[k], ms[k]) for k in r}
    print(f'{tag}: слов {r["T"]["n"]}, подвижность {r["T"]["m"]:.2f}; ' + '; '.join(
        f'{k} {1000 * r[k]["T"]:+.1f} ± {1000 * r[k]["sd"]:.1f}, к рукописи {v[k][0]:+.2f} ± {v[k][1]:.2f}: {v[k][2]}' for k in r), flush=True)
    return v


def gate_job(a):
    tag, name, size, lines, bad, mixed, seed = a
    rng = random.Random(seed)
    rows = P.ms_rows() if name == 'рукопись' else P.ref_rows(name, 33839)
    rows = L.chunks(rows if size == L.SIZE else L.part(rows, size, rng), lines)
    T = O.Text(spoil(rows, bad, rng) if bad else rows, name != 'рукопись')
    return tag, strength(T, T.shuffle(rng) if mixed else T.ids, rng)


def gates():
    ms, jobs = manuscript(), []
    for name in ('рукопись',) + O.REFS:
        for size in (11000, 18000, L.SIZE):
            for lines in (0, 4):
                for bad, mixed in ((0, 0), (0, 1)) + (((.05, 0), (.1, 0), (.2, 0)) if name != 'рукопись' else ()):
                    jobs.append((f'{name}, {size}, строк в куске {lines or "все"}' + (f', испорчено букв {bad:.0%}' if bad else '') + (', перемешано' if mixed else ''),
                                 name, size, lines, bad, mixed, 164600000 + len(jobs)))
    for tag, r in O.pool_map(gate_job, jobs):
        show(tag, r, ms)


def list_rows(tag):
    if tag in BOOKS:
        return L.chopped(stream(tag))
    return next(f(x) for t, f, x in L.names() if t == tag)


def real_job(a):
    tag, seed = a
    T = O.Text(list_rows(tag), True)
    return tag, strength(T, T.ids, random.Random(seed))


def real():
    ms = manuscript()
    tags = list(BOOKS) + [t for t, _, _ in L.names() if 'голланд' not in t]
    tags = [t for t in tags if t in BOOKS or not t.startswith('рецепты') or t.split()[1] in ('b4', 'bs1', 'er2', 'gr1', 'k1', 'w1', 'wo1', 'wo3', 'wo7', 'wo8', 'wo9')]
    for tag, r in O.pool_map(real_job, [(t, 164900000 + 10 * i + q) for i, t in enumerate(tags) for q in (1, 2)]):
        show(tag, r, ms)


def shape():
    for tag in BOOKS:
        w = stream(tag)
        c, T = Counter(w), O.Text(L.chopped(w), True)
        print(f'{tag}: всего слов {len(w)}, взято {len(T.w)}, разных {len(T.types)}, 200 частых {sum(v for _, v in Counter(T.w).most_common(200)) / len(T.w):.2f}, '
              f'подвижно пар {L.mobile(T):.2f}\n   {c.most_common(14)}\n   {" ".join(w[4000:4030])}\n   {" ".join(w[len(w) // 2:len(w) // 2 + 30])}')


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--shape' in sys.argv:
        shape()
    elif '--few' in sys.argv:
        for t in ['рукопись'] + list(BOOKS) + [t for t, _, _ in L.names() if 'шумер' in t or t in ('рецепты b4', 'рецепты wo8')]:
            T = O.Text(P.ms_rows() if t == 'рукопись' else list_rows(t), t != 'рукопись')
            f = Counter(T.w).most_common(1)[0]
            print(f'{t}: частых слов при доле {COVER:.0%} — {sum(tops(T)["T35"])}, самое частое {f[0]} {f[1] / len(T.w):.1%}')
    elif '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
