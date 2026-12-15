#!/usr/bin/env python3
"""Independent, standard-library recheck of findings section 164: is the word order of recipes and lists as weak as the manuscript's?

    python3 -I recheck/recheck_lists.py
Nothing under scripts/ is imported. The manuscript is read by recheck_codex3.book(), the recipes by an XML parser (not by patterns),
the Sumerian lists from the source files again; the Antidotarium is not recounted. T is written anew: mutual information of neighbours in a line (200
frequent words, the rest one class; equal words and words one sign apart left out) minus its mean over shuffles in cells of
page x place in line x first and last sign. No correction for mobility: the manuscript is only cut into pieces of 2 and 3 lines."""
from collections import Counter, defaultdict
from math import log2
from pathlib import Path
import json
import multiprocessing
import random
import re
import statistics
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recheck_codex3 as B

D = B.R.ROOT / 'data/lists'
TEI = '{http://www.tei-c.org/ns/1.0}'
NAMES = ('b4', 'bs1', 'er2', 'gr1', 'k1', 'w1', 'wo1', 'wo3', 'wo7', 'wo8', 'wo9')


def letters(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))
    return re.findall(r'[^\W_]+', s)


def recipes(name):
    """Lines [(page, words)]: the text is walked as a tree; a word that goes over a line end is put on its first line."""
    out, page, buf, word, wait = [], [0], [], [0], []

    def flush():
        ws = letters(''.join(buf))
        if ws:
            out.append((page[0], ws))
        buf.clear()

    def brk(t):
        flush()
        page[0] += t == 'pb'

    def walk(e):
        t = e.tag.replace(TEI, '') if isinstance(e.tag, str) else '#'
        if t in ('lb', 'pb'):
            wait.append(t) if word[0] else brk(t)
        elif t in ('note', 'am', 'del', 'fw', '#') or t == 'supplied' and e.get('reason') == 'list' or t == 'g' and 'hyph' in (e.get('ref') or ''):
            pass
        else:
            word[0] += t == 'w'
            one = t == 'w'
            if e.text:
                buf.append(re.sub(r'\s+', '', e.text) if word[0] else e.text)
            for k in e:
                walk(k)
            word[0] -= one
            if one and not word[0] and wait:
                buf.append(' ')
                for x in wait:
                    brk(x)
                wait.clear()
        if e.tail:
            buf.append(re.sub(r'\s+', '', e.tail) if word[0] else e.tail)
    root = ET.parse(D / f'corema/{name}.xml').getroot()
    walk(next(root.iter(TEI + 'body')))
    flush()
    return out


def sumerian():
    """Every tablet with 60 or more readable Sumerian words; a third of them at random."""
    z, tabs = zipfile.ZipFile(D / 'dcclt/dcclt.zip'), []
    for n in sorted(z.namelist()):
        if 'corpusjson' not in n or not n.endswith('.json'):
            continue
        try:
            d = json.loads(z.read(n))
        except ValueError:
            continue
        lines, stack = [], [d]
        while stack:
            x = stack.pop()
            if x.get('node') == 'd' and x.get('type') == 'line-start':
                lines.append([])
            elif x.get('node') == 'l' and lines:
                lines[-1].append((x['f'].get('lang'), x['f'].get('form', '')))
            stack += reversed(x.get('cdl', []))
        ls = [[w for _, w in l if w and not re.search(r'[xX…]|\.\.\.', w)] for l in lines if all(g == 'sux' for g, _ in l)]
        if sum(map(len, ls)) >= 60:
            tabs.append([(n, l) for l in ls if l])
    random.Random(5).shuffle(tabs)
    return [r for t in tabs[::3] for r in t]


def cut(rows, n=33839):
    out, k = [], 0
    for r in rows:
        if k + len(r[1]) > n:
            break
        k += len(r[1])
        out.append(r)
    return out


def strength(rows, signs, seed, draws=60):
    rng, w, cell, nb = random.Random(seed), [], defaultdict(list), []
    for pg, ws in rows:
        for i, x in enumerate(ws):
            s = signs(x)
            cell[pg, i == 0, i == len(ws) - 1, s[0], s[-1]].append(len(w))
            if i:
                nb.append(len(w))
            w.append(x)
    f = Counter(w)
    top = set(sorted(f, key=lambda x: (-f[x], x))[:200])
    memo = {}

    def info(v):
        c = Counter()
        for (a, b), n in Counter((v[j - 1], v[j]) for j in nb).items():
            if (a, b) not in memo:
                memo[a, b] = B.alike(a, b)
            if not memo[a, b]:
                c[a if a in top else '', b if b in top else ''] += n
        n, x, y = sum(c.values()), Counter(), Counter()
        for (a, b), k in c.items():
            x[a] += k
            y[b] += k
        return sum(k / n * log2(k * n / x[a] / y[b]) for (a, b), k in c.items())
    null = []
    for _ in range(draws):
        v = w[:]
        for c in cell.values():
            t = [w[i] for i in c]
            rng.shuffle(t)
            for i, x in zip(c, t):
                v[i] = x
        null.append(info(v))
    return len(w), 1000 * (info(w) - statistics.mean(null)), 1000 * statistics.pstdev(null)


def job(k):
    if k.startswith('ms'):
        n, rows, seen = int(k[2:]), [], Counter()
        for r in B.book():
            rows.append(((r[0], seen[r[0]] // n if n else 0), r[6]))
            seen[r[0]] += 1
        return f'manuscript, pieces of {n or "all"} lines', strength(rows, B.gl, 1)
    if k == 'sux':
        return 'Sumerian lists, a third at random', strength(cut(sumerian()), tuple, 2)
    return 'recipes ' + k, strength(cut(recipes(k)), tuple, 3)


if __name__ == '__main__':
    with multiprocessing.get_context('spawn').Pool(8) as p:
        for name, (n, t, sd) in p.imap(job, ('ms0', 'ms3', 'ms2', 'sux') + NAMES):
            print(f'{name}: {n} words, T x 1000 = {t:+.1f} (noise {sd:.1f})', flush=True)
