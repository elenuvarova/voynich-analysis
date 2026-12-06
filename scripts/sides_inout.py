"""Section 69. Inner side against outer side of the folded bifolium, separately for language A and language B.

Same measure as section 33 (pagerates_leaf.py --sides): the 31 most frequent words, median over words of g1, strata
section + language, 95 % intervals from a bootstrap over leaves. The class 'двойной лист, одна сторона' is split into
the inner side (verso of the front leaf, recto of the back leaf, as the sheet is folded now) and the outer side.
Pairs of the centre bifolium of a quire that are also an opening stay in 'разворот', as in section 33.
Contrasts: inner - outer (pre-registered rule: lower bound > 0 -> inner stronger; upper < 0 -> outer stronger),
inner - leaf (Koen G's question), and the section 33 contrasts for reference.
Known answers: shuffled text; a planted inner side only (sigma 0.5); a planted whole sheet.
usage: python3 -I scripts/sides_inout.py [--real] [--nboot N]"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_leaf as pl

IN, OUT, DIFF = 'внутренняя сторона', 'внешняя сторона', 'двойной лист, разные стороны'
pl.ORDER_S = ['лист', 'разворот', IN, OUT, DIFF, 'тетрадь']
pl.CONTRASTS_S = [(IN, OUT), (IN, 'лист'), (OUT, 'лист'), (IN, 'тетрадь'), (OUT, 'тетрадь'), (DIFF, 'тетрадь')]

_base_classifier = pl.classifier


def classifier(pages_by_name, sides=False, first_leaf=None):
    base = _base_classifier(pages_by_name, sides, first_leaf)

    def classify(s, i, j):
        c = base(s, i, j)
        if c == 'двойной лист, одна сторона':
            face = pl.sheet_face(s['names'][i], pages_by_name, first_leaf)
            return IN if face == 'внутренняя' else OUT
        return c
    return classify


pl.classifier = classifier


def lang(p):
    return p['key'][1]


def run(pages, n_boot, label):
    out = {}
    for name, sel in (('язык A', 'A'), ('язык B', 'B'), ('вся рукопись', None)):
        ps = [p for p in pages if sel is None or lang(p) == sel]
        _, res = pl.analyse(ps, n_boot, label=f'{label}: {name}', sides=True)
        out[name] = res
    return out


def main():
    args = sys.argv[1:]
    n_boot = int(args[args.index('--nboot') + 1]) if '--nboot' in args else 300
    V = pc.voynich_pages()
    meta = {p['name']: p['meta'] for p in V}
    byname = {p['name']: p for p in V}
    fl = pl.first_leaves(V)
    sheet = lambda p: (meta[p['name']].get('Q'), meta[p['name']].get('B'))

    def inner_only(p):
        """Group: the inner side of a sheet is one group; every other page is its own group."""
        f = pc.folio(p['name'])
        if f and not f[2] and sheet(p)[1] is not None and pl.sheet_face(p['name'], byname, fl) == 'внутренняя':
            return sheet(p) + ('внутренняя',)
        return p['name']

    print('== проверки на известном ответе (тексты из слоёв и словаря рукописи)')
    run(pc.shuffled(V, random.Random(5)), n_boot, 'перемешано (ожидание: всё 0)')
    run(pl.planted(V, inner_only), n_boot, 'заложена внутренняя сторона, σ 0,5 (ожидание: внутренняя − внешняя > 0)')
    run(pl.planted(V, sheet), n_boot, 'заложен двойной лист целиком (ожидание: внутренняя ≈ внешняя)')
    if '--real' in args:
        print('\n== рукопись')
        run(V, n_boot, 'рукопись, раздел + язык')
        run(pc.voynich_pages(key='slh'), n_boot, 'рукопись, раздел + язык + писец')


if __name__ == '__main__':
    main()
