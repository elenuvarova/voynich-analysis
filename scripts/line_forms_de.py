"""Section 48. Line-edge forms in German manuscripts of 1400-1450 (ReF, diplomatic layer), compared with the manuscript.

Twelve manuscripts (period_ms.POOL). Words split by a line break are dropped. Base = word form (lemma + POS + morph,
section 39). Start feature = first grapheme of the diplomatic spelling, case kept; end feature = last grapheme with its
combining marks; punctuation removed. Bases with 2+ feature values and 20+ tokens in the manuscript.
For each feature value v: E = share among line-edge words (first words for the start, last for the end), M = share
among mid-line words, inside the eligible bases. Rule: a line-edge form like the manuscript's if the edge has 30+
words of eligible bases, E >= 15 % and E >= 5 M. Counted per manuscript, start and end.
Known-answer: (a) a form planted at the edges (feature replaced by a dummy sign with p 0.3 at the edge, 0.01
mid-line); (b) positions shuffled inside each base. The real texts run only with --real.
usage: python3 -I scripts/line_forms_de.py [--real]"""
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import period_ms as pm

STRIP = re.compile(r'[\s·.,:;!?/()\[\]=\-–—‍"“”„\'’|¶]+')
EDGE = {'start': 'first', 'end': 'last'}
MIN_BASE, MIN_EDGE, E_MIN, RATIO = 20, 30, .15, 5


def records(path):
    head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    nlines = Counter()
    for p in pages:
        for l in p['lines']:
            for ti in {ti for _, ti in l}:
                nlines[ti] += 1
    out = []
    for p in pages:
        for l in p['lines']:
            if not l:
                continue
            first_split, last_split = nlines[l[0][1]] > 1, nlines[l[-1][1]] > 1
            n = len(l)
            for k, (utf, ti) in enumerate(l):
                if nlines[ti] > 1 or len(annos[ti]) != 1:
                    continue
                _, lem, pos_, morph = annos[ti][0]
                form = STRIP.sub('', unicodedata.normalize('NFC', utf))
                g = pm.graphemes(form)
                if not lem or not g or not re.search(r'[^\W\d_]', form):
                    continue
                where = ('first' if k == 0 and not first_split and n > 1 else
                         'last' if k == n - 1 and not last_split and n > 1 else
                         'mid' if 0 < k < n - 1 else None)
                if where:
                    out.append(dict(base=f'{lem.lower()}|{pos_}|{morph}', start=g[0], end=g[-1], where=where))
    return head, out


def find(R, kind, min_base=MIN_BASE):
    var = defaultdict(Counter)
    for r in R:
        var[r['base']][r[kind]] += 1
    ok = {b for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= min_base}
    edge, mid = Counter(), Counter()
    for r in R:
        if r['base'] not in ok:
            continue
        if r['where'] == EDGE[kind]:
            edge[r[kind]] += 1
        elif r['where'] == 'mid':
            mid[r[kind]] += 1
    ne, nm = sum(edge.values()), sum(mid.values())
    rows = []
    for v in edge:
        E, M = edge[v] / ne, mid[v] / nm if nm else 0
        rows.append((v, E, M, E / M if M else float('inf')))
    rows.sort(key=lambda r: -r[3] if r[1] >= .05 else 0)
    hits = [r for r in rows if ne >= MIN_EDGE and r[1] >= E_MIN and r[1] >= RATIO * r[2]]
    return ne, nm, rows, hits


def report(R, label):
    res = {}
    for kind, name in (('start', 'начало'), ('end', 'конец')):
        ne, nm, rows, hits = find(R, kind)
        top = [r for r in rows if r[1] >= .05][:4]
        print(f'   {label:42s} {name:6s}: края {ne:4d}, середины {nm:5d}; ' +
              ', '.join(f'{v} {E:.0%}/{M:.1%}' for v, E, M, _ in top) +
              (f'  -> ФОРМА КРАЯ: {", ".join(v for v, *_ in hits)}' if hits else ''))
        res[kind] = hits
    return res


def planted(R, seed=4801):
    rng = random.Random(seed)
    out = []
    for r in R:
        r = dict(r)
        for kind in ('start', 'end'):
            p = .3 if r['where'] == EDGE[kind] else .01 if r['where'] == 'mid' else 0
            if rng.random() < p:
                r[kind] = '⁂'
        out.append(r)
    return out


def shuffled(R, seed=4802):
    rng = random.Random(seed)
    by = defaultdict(list)
    for i, r in enumerate(R):
        by[r['base']].append(i)
    out = [dict(r) for r in R]
    for ix in by.values():
        ws = [R[i]['where'] for i in ix]
        rng.shuffle(ws)
        for i, w in zip(ix, ws):
            out[i]['where'] = w
    return out


def voynich():
    import choice_context as CC
    import line_forms as LF
    V = CC.voynich_tokens()
    for kind, name in (('start', 'начало'), ('end', 'конец')):
        X = LF.items(V, kind)
        ok = LF.eligible(X)
        edge = Counter(x['w'] for x in X if x['base'] in ok and x['where'] == 'edge')
        mid = Counter(x['w'] for x in X if x['base'] in ok and x['where'] == 'mid')
        ne, nm = sum(edge.values()), sum(mid.values())
        print(f'   {"рукопись Войнича":42s} {name:6s}: края {ne:4d}, середины {nm:5d}; ' + ', '.join(
            f'{v} {edge[v] / ne:.0%}/{mid[v] / nm:.1%}' for v in sorted(edge, key=lambda v: -edge[v]) if v not in ('-', 'r', 'l'))
              )


def main():
    args = sys.argv[1:]
    print('доли E/M: E — среди слов края строки, M — среди слов середины, в пределах подходящих основ')
    data = [(path,) + records(path) for path in pm.POOL]
    print('\n== проверки на известном ответе')
    for path, head, R in data[:4]:
        report(planted(R), f'{path}: заложена форма края')
        report(shuffled(R), f'{path}: положение перемешано')
    if '--real' in args:
        print('\n== рукописи')
        voynich()
        n = Counter()
        for path, head, R in data:
            res = report(R, f'{path} ({head.get("date", "")[:12]})')
            for k, h in res.items():
                n[k] += bool(h)
        print(f'\nрукописей с формой края: в начале строки {n["start"]} из {len(data)}, в конце {n["end"]} из {len(data)}')


if __name__ == '__main__':
    main()
