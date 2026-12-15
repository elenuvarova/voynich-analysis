"""Section 164: do meaningful lists and recipes have a word order as weak as the manuscript's?

T as in 157: MI of neighbours in a line (200 frequent words, similar pairs left out) minus its mean over shuffles that keep page, place in
line, first and last letter. T depends on the number of words and on the share m of neighbour pairs with a movable word, so every text is
compared with the manuscript brought to the same size (random whole pages) and the same m (pages cut into pieces of a few lines):
r = T(text) / T(manuscript at the same size and m). with e the noise of r, r + 2e <= NEAR: as weak as the manuscript; r - 2e >= FAR: stronger; else undecided.
Lists: cookery recipes of the 14th-16th c. (CoReMA, Graz; manuscripts of MIN words or more, real lines and pages), the Antidotarium Nicolai
in Middle Dutch and in Latin (DBNL; edition of 1917, cut into lines of 9 words), Sumerian word lists (DCCLT; tablet = page, real lines).
Known answers: Caesar, Dante, Decameron. Description: German manuscripts of ReF, whose spelling is as unsteady as that of the recipes.

usage: python3 -I scripts/order_lists.py --shape | --gates | --real"""
import multiprocessing
import json
import os
import random
import re
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import order_parts as O
import order_places as P
import word_order as WO

SIZE, MIN, DRAWS, CUTS, NEAR, FAR = 33839, 15000, 100, 8, 1.5, 2.0
LINES = (0, 16, 10, 7, 5, 4, 3, 2, 1)
GRID = (15000, 20000, 26000, SIZE)
DIR = 'data/lists/'


# ---------- loading ----------

def clean(s):
    """Small letters without marks above them; long s = s."""
    s = unicodedata.normalize('NFKD', s.lower())
    return re.findall(r'[^\W_]+', ''.join(c for c in s if not unicodedata.combining(c)))


def cut(rows, size=SIZE):
    out, n = [], 0
    for r in rows:
        if n + len(r['words']) > size:
            break
        n += len(r['words'])
        out.append(r)
    return out


def corema(name):
    """Expanded abbreviations; deletions, notes and words supplied by the editors left out; a word broken by a line end goes to its first line."""
    t = open(f'{DIR}corema/{name}.xml', encoding='utf-8').read()
    t = t[t.find('<body'):]
    for tag in ('note', 'am', 'del', 'fw'):
        t = re.sub(rf'<{tag}\b[^>]*/>|<{tag}\b[^>]*>.*?</{tag}>', '', t, flags=re.S)
    t = re.sub(r'<supplied\b[^>]*reason="list"[^>]*>.*?</supplied>', '', t, flags=re.S)
    t = re.sub(r'<g ref="#\w*hyph"[^>]*>.*?</g>', '\x02', t, flags=re.S)

    def whole(m):
        n = len(re.findall(r'<lb\b|<pb\b', m[0]))
        return re.sub(r'\s+', '', re.sub(r'<[^>]+>|\x02', '', m[0])) + ' ' + ''.join(re.findall(r'<[lp]b\b[^>]*>', m[0])) if n else m[0]
    t = re.sub(r'<w\b[^>]*>.*?</w>', whole, t, flags=re.S)
    rows, page = [], 0
    for x in re.split(r'(?=<[lp]b\b)', re.sub(r'\s+', ' ', t)):
        page += x.startswith('<pb')
        ws = clean(re.sub(r'<[^>]+>|\x02', '', x))
        if ws:
            rows.append(dict(page=page, words=ws))
    return cut(rows)


def chopped(ws):
    import units
    return cut(WO.reference(units.chop([ws])).rows)


def antidotary(lang):
    """Facing pages: even = Dutch, odd = Latin, as long as the edition goes on."""
    d = open(DIR + 'dbnl/ant.xml', encoding='utf-8').read()
    d = re.sub(r'<note\b.*?</note>|<head\b.*?</head>|<interpGrp\b.*?</interpGrp>', ' ', d, flags=re.S)
    p = re.split(r'<pb n="([^"]+)"/>', d)
    pages = {int(a): clean(re.sub(r'<[^>]+>', ' ', b)) for a, b in zip(p[1::2], p[2::2]) if a.isdigit()}
    mark, other = ('ende', 'et') if lang == 'nl' else ('et', 'ende')
    out = []
    for k in sorted(pages):
        c = Counter(pages[k])
        if k % 2 == (lang == 'la') and 2 <= k <= 200 and c[mark] >= 3 and c[mark] > 3 * c[other]:
            out += pages[k]
    return chopped(out)


def tablets(part, parts=3):
    """Sumerian lists: tablets with 60 or more readable words, dealt into `parts` disjoint sets in the order of their names."""
    z, good = zipfile.ZipFile(DIR + 'dcclt/dcclt.zip'), []

    def walk(n, o):
        if n.get('node') == 'd' and n.get('type') == 'line-start':
            o.append([])
        if n.get('node') == 'l' and o:
            o[-1].append((n['f'].get('lang'), n['f'].get('form', '')))
        for k in n.get('cdl', []):
            walk(k, o)
    for n in sorted(n for n in z.namelist() if 'corpusjson' in n and n.endswith('.json')):
        try:
            d = json.loads(z.read(n))
        except ValueError:
            continue
        o = []
        walk(d, o)
        o = [[w for _, w in l if w and not re.search(r'x|X|…|\.\.\.', w)] for l in o if all(g == 'sux' for g, _ in l)]
        o = [l for l in o if l]
        if sum(map(len, o)) >= 60:
            good.append((n, o))
    rows = [dict(page=n, words=l) for n, o in good[part::parts] for l in o]
    return cut(rows)


def ref_de(path):
    import ref_bases_code as RB
    import sandhi
    sandhi.N = 40000
    try:
        pages, _ = RB.load(path)
    except AttributeError:      # a file without a header
        return []
    return cut([dict(page=k, words=w) for k, p in enumerate(pages) for l in p if (w := [y for x in l for y in clean(x)])])


def names():
    ks = sorted(f[:-4] for f in os.listdir(DIR + 'corema') if f.endswith('.xml'))
    return [('рецепты ' + k, corema, k) for k in ks] + [('антидотарий, голландский', antidotary, 'nl'), ('антидотарий, латынь', antidotary, 'la')] \
        + [(f'шумерские списки {k + 1}', tablets, k) for k in range(3)]


def prose():
    import ref_bases_code as RB
    return [('ReF ' + f.split('/')[-1], ref_de, f) for f in RB.files()]


# ---------- measure ----------

def part(rows, size, rng):
    """Random whole pages with about `size` words."""
    by = {}
    for r in rows:
        by.setdefault(r['page'], []).append(r)
    ks, out, n = list(by), [], 0
    rng.shuffle(ks)
    for k in ks:
        w = sum(len(r['words']) for r in by[k])
        if n + w <= size * 1.01:
            out += by[k]
            n += w
    return out


def chunks(rows, lines):
    """Pages cut into pieces of `lines` lines (0 = whole): fewer words in a piece, fewer words a shuffle can move."""
    if not lines:
        return rows
    out, k, n = [], None, 0
    for r in rows:
        n = n + 1 if r['page'] == k else 0
        k = r['page']
        out.append(dict(r, page=(k, n // lines)))
    return out


def mobile(T):
    mv = {i for c in T.cells for i in c}
    return sum(i in mv or j in mv for i, j in T.links[1]) / max(1, len(T.links[1]))


def strength(T, ids, rng):
    v = [T.mi(T.shuffle(rng), 1) for _ in range(DRAWS)]
    return dict(T=T.mi(ids, 1) - statistics.mean(v), sd=statistics.pstdev(v), m=mobile(T), n=len(T.w))


def ms_job(a):
    size, lines, seed = a
    rng = random.Random(seed)
    rows = P.ms_rows()
    T = O.Text(chunks(rows if size == SIZE else part(rows, size, rng), lines))
    return size, lines, strength(T, T.ids, rng)


def manuscript():
    """{size: [(m, T, spread of T over the cuts)]}, m falling."""
    jobs = [(s, l, 164000 + 1000 * i + 10 * j + q) for i, s in enumerate(GRID) for j, l in enumerate(LINES) for q in range(CUTS if s < SIZE else 1)]
    res = {}
    for s, l, r in O.pool_map(ms_job, jobs):
        res.setdefault((s, l), []).append(r)
    return {s: sorted((statistics.mean(x['m'] for x in res[s, l]), statistics.mean(x['T'] for x in res[s, l]),
                       statistics.stdev(x['T'] for x in res[s, l]) if s < SIZE else 0.0) for l in LINES) for s in GRID}


def line(xs, x):
    """Linear interpolation over [(x, y, ...)], flat outside."""
    if x <= xs[0][0]:
        return xs[0][1]
    for a, b in zip(xs, xs[1:]):
        if x <= b[0]:
            return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0] or 1)
    return xs[-1][1]


def at(ms, n, m):
    """T of the manuscript at n words and mobility m."""
    return line([(s, line(ms[s], m)) for s in GRID], n)


def verdict(r, ms):
    a = at(ms, r['n'], r['m'])
    q = r['T'] / a
    e = r['sd'] / a
    return q, e, 'как у рукописи' if q + 2 * e <= NEAR else 'сильнее' if q - 2 * e >= FAR else 'не решено'


# ---------- runs ----------

def shape_job(a):
    tag, f, x = a
    try:
        rows = f(x)
    except Exception as e:  # noqa: BLE001
        return tag, str(e)[:80]
    n = sum(len(r['words']) for r in rows)
    if n < MIN:
        return tag, n
    T = O.Text(rows, True)
    top = Counter(T.w).most_common(200)
    return tag, dict(n=n, pages=len({r['page'] for r in rows}), lines=len(rows), types=len(T.types), top=sum(v for _, v in top) / n, m=mobile(T), ex=rows[len(rows) // 2]['words'][:8])


def shape():
    rows = P.ms_rows()
    T = O.Text(rows)
    print(f'рукопись: слов {len(T.w)}, строк {len(rows)}, подвижно пар {mobile(T):.2f}, доля 200 частых слов {sum(v for _, v in Counter(T.w).most_common(200)) / len(T.w):.2f}')
    for tag, r in O.pool_map(shape_job, names() + prose()):
        if isinstance(r, dict):
            print(f'{tag}: слов {r["n"]}, страниц {r["pages"]}, строк {r["lines"]}, разных {r["types"]}, 200 частых {r["top"]:.2f}, подвижно пар {r["m"]:.2f}; {" ".join(r["ex"])}', flush=True)


def gate_job(a):
    """A text with a known answer: cut to `size` words and to pieces of `lines` lines; kind 'shuffled' = its own shuffle."""
    tag, name, size, lines, kind, seed = a
    rng = random.Random(seed)
    rows = P.ms_rows() if name == 'рукопись' else P.ref_rows(name, 33839)
    T = O.Text(chunks(rows if size == SIZE else part(rows, size, rng), lines), name != 'рукопись')
    return tag, strength(T, T.shuffle(rng) if kind == 'shuffled' else T.ids, rng)


def gates():
    ms = manuscript()
    for s in GRID:
        print(f'рукопись, {s} слов (подвижность: T): ' + '; '.join(f'{m:.2f}: {1000 * t:.1f} ± {1000 * d:.1f}' for m, t, d in ms[s]))
    print()
    jobs, k = [], 0
    for name in ('рукопись',) + O.REFS:
        for size in (16000, 22000, SIZE):
            for lines in (0, 8, 4):
                for kind in ('', 'shuffled'):
                    k += 1
                    jobs.append((f'{name}, {size}, строк в куске {lines or "все"}{", перемешано" if kind else ""}', name, size, lines, kind, 164500000 + k))
    for tag, r in O.pool_map(gate_job, jobs):
        q, e, v = verdict(r, ms)
        print(f'{tag}: слов {r["n"]}, подвижность {r["m"]:.2f}, T {1000 * r["T"]:+.1f} ± {1000 * r["sd"]:.1f}, к рукописи {q:+.2f} ± {e:.2f}: {v}', flush=True)


def real_job(a):
    tag, f, x, seed = a
    rows = f(x)
    if sum(len(r['words']) for r in rows) < MIN:
        return tag, None
    T = O.Text(rows, True)
    return tag, strength(T, T.ids, random.Random(seed))


def real():
    ms = manuscript()
    groups, jobs = {}, []
    for i, (t, f, x) in enumerate(names() + prose()):
        jobs += [(t, f, x, 164800000 + 10 * i + q) for q in ((1, 2) if not t.startswith('ReF') else (1,))]
    res = {}
    for t, r in O.pool_map(real_job, jobs):
        if r:
            res.setdefault(t, []).append(r)
    for t, rs in res.items():
        vs = [verdict(r, ms) for r in rs]
        v = vs[0][2] if len({x[2] for x in vs}) == 1 else 'не решено'
        groups.setdefault(t.split()[0], []).append((statistics.mean(x[0] for x in vs), v))
        print(f'{t}: слов {rs[0]["n"]}, подвижность {rs[0]["m"]:.2f}, T ' + ' / '.join(f'{1000 * r["T"]:+.1f}' for r in rs)
              + f' (шум {1000 * rs[0]["sd"]:.1f}), к рукописи ' + ' / '.join(f'{x[0]:+.2f}' for x in vs) + f' ± {vs[0][1]:.2f}: {v}')
    print()
    for g, xs in groups.items():
        q = sorted(x for x, _ in xs)
        print(f'{g}: текстов {len(xs)}; к рукописи от {q[0]:.2f} до {q[-1]:.2f}, медиана {statistics.median(q):.2f}; ' + ', '.join(f'{v} {n}' for v, n in Counter(v for _, v in xs).items()))
    c, n = Counter(v for _, v in groups['рецепты']), len(groups['рецепты'])
    a, b = c['как у рукописи'], c['сильнее']
    print('итог (рецепты): ' + ('доходят до уровня рукописи' if 2 * a >= n else 'отдельные доходят' if a else 'не доходят' if b >= .8 * n else 'не решено'))


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    if '--shape' in sys.argv:
        shape()
    elif '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
