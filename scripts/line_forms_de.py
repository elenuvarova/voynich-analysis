"""Section 48. Line-edge forms in German manuscripts of 1400-1450 (ReF, diplomatic layer), compared with the manuscript.

Twelve manuscripts (period_ms.POOL). Words split by a line break are dropped. Base = word form (lemma + POS + morph,
section 39). Start feature = first grapheme of the diplomatic spelling, case kept; end feature = last grapheme with its
combining marks; punctuation removed. Bases with 2+ feature values and 20+ tokens in the manuscript.
For each feature value v: E = share among line-edge words (first words for the start, last for the end), M = share
among mid-line words, inside the eligible bases. Rule: a line-edge form like the manuscript's if the edge has 30+
words of eligible bases, E >= 15 % and E >= 5 M. Counted per manuscript, start and end.
Known-answer: (a) a form planted at the edges (feature replaced by a dummy sign with p 0.3 at the edge, 0.01
mid-line); (b) positions shuffled inside each base. The real texts run only with --real.
Section 49 (--verse): the thirteen verse manuscripts of 1350-1450 (genre V), with the count fixed after section 48:
E and M of a value v only inside the eligible bases where v occurs at least once, and v at the line edge in 3+ bases.
The same count is repeated on the prose pool for comparison.
usage: python3 -I scripts/line_forms_de.py [--verse] [--real]"""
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
MIN_EDGE_BASES = 3
VERSE = ['ref-mlu/F021', 'ref-mlu/F240', 'ref-rub/F216', 'ref-mlu/F306', 'ref-rub/F219', 'ref-mlu/F024',
         'ref-rub/F201', 'ref-mlu/F069', 'ref-rub/F159', 'ref-mlu/F045', 'ref-mlu/F264', 'ref-mlu/F309',
         'ref-mlu/F243']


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


def find_in_bases(R, kind, min_base=MIN_BASE):
    """Section 49 count: for each value v, E and M only inside the eligible bases where v occurs at least once.
    -> rows (v, bases with v, edge bases with v, edge words, E, M, E/M) and the rows that pass the rule."""
    var = defaultdict(Counter)
    for r in R:
        var[r['base']][r[kind]] += 1
    ok = {b for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= min_base}
    edge, mid = defaultdict(Counter), defaultdict(Counter)
    for r in R:
        if r['base'] in ok:
            if r['where'] == EDGE[kind]:
                edge[r['base']][r[kind]] += 1
            elif r['where'] == 'mid':
                mid[r['base']][r[kind]] += 1
    rows = []
    for v in {v for b in ok for v in var[b]}:
        bs = [b for b in ok if var[b][v]]
        ne = sum(sum(edge[b].values()) for b in bs)
        nm = sum(sum(mid[b].values()) for b in bs)
        if not ne:
            continue
        E = sum(edge[b][v] for b in bs) / ne
        M = sum(mid[b][v] for b in bs) / nm if nm else 0
        rows.append((v, len(bs), sum(1 for b in bs if edge[b][v]), ne, E, M, E / M if M else float('inf')))
    rows.sort(key=lambda r: -r[6] if r[4] >= .05 and r[3] >= MIN_EDGE else 0)
    hits = [r for r in rows if r[3] >= MIN_EDGE and r[4] >= E_MIN and r[4] >= RATIO * r[5] and r[2] >= MIN_EDGE_BASES]
    return rows, hits


def report_in_bases(R, label):
    res = {}
    for kind, name in (('start', 'начало'), ('end', 'конец')):
        rows, hits = find_in_bases(R, kind)
        top = [r for r in rows if r[4] >= .05 and r[3] >= MIN_EDGE][:3]
        print(f'   {label:40s} {name:6s}: ' + '; '.join(
            f'{v} осн {nb}/{nbe} край {E:.0%} ({ne}) серед {M:.1%} ×{x:.1f}' for v, nb, nbe, ne, E, M, x in top) +
              (f'  -> ФОРМА КРАЯ: {", ".join(r[0] for r in hits)}' if hits else ''))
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


def verse_main(args):
    print('Раздел 49. Счёт в основах, где значение встречается: осн — основ со значением / из них на краю строки; '
          'край — E (слов края в этих основах); серед — M; ×E/M')
    print('проверка регистра: первая графема «Vnd» =', pm.graphemes('Vnd')[0])
    data = [(path,) + records(path) for path in VERSE]
    print('\n== проверки на известном ответе (стихотворные рукописи)')
    for path, head, R in data[:4]:
        report_in_bases(planted(R), f'{path}: заложена форма края')
        report_in_bases(shuffled(R), f'{path}: положение перемешано')
    if '--real' in args:
        print('\n== рукопись Войнича (как в разделе 48)')
        voynich()
        for group, items_ in (('стихи', data), ('проза', [(p,) + records(p) for p in pm.POOL])):
            print(f'\n== {group}')
            n = Counter()
            for path, head, R in items_:
                res = report_in_bases(R, f'{path} ({head.get("date", "")[:12]})')
                for k, h in res.items():
                    n[k] += bool(h)
            print(f'   {group}: рукописей с формой края — в начале строки {n["start"]} из {len(items_)}, '
                  f'в конце {n["end"]} из {len(items_)}')


def main():
    args = sys.argv[1:]
    if '--verse' in args:
        return verse_main(args)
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
