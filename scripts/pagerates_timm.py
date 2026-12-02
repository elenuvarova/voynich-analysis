"""Section 38. Output of Timm's self-citation generator run through the measures of sections 32g, 36 and 37.

The generator's pages (29 lines each, in writing order) are bound into a book: four consecutive pages = one bifolium
written in one session (recto and verso of its first leaf, then of its second leaf); four bifolia = one quire of
eight leaves, nested as in the manuscript, with the bifolia placed at random nesting positions. So, as in the
manuscript, the two pages of an opening come from different sessions. One stratum. Measures unchanged.
Section 42 (--context): also the measure of section 40 on the generator's lines (page = 29 lines, leaf = two pages
in writing order): is the choice of each variant predicted by the neighbours or by the page.
Section 43 (--dilute SHEET PAGE [SHEET PAGE ...]): each line is taken with probability f from the bifolium-source text
SHEET, otherwise the line at the same place from the page-source text PAGE; f from a grid, the one whose bifolium
link (32g, bifolium - quire at the same distance) is closest to the manuscript's +0.145; then the measures at that f.
usage: python3 -I scripts/pagerates_timm.py [--context] [--nboot N] [--nshuf N] FILE [FILE ...]
       python3 -I scripts/pagerates_timm.py --dilute SHEET PAGE [SHEET PAGE ...]
       (default FILE: data/gibberish/timm_generated.txt, the generator's sample output, 1200 lines)"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagerates_family as PF
import pagerates_leaf as L
import pagerates_modes as PM

PER_PAGE = 29


def read_lines(path):
    return [l.split() for l in open(path, encoding='utf-8') if not l.startswith('#') and l.strip()]


def gen_pages(path):
    ls = read_lines(path) if isinstance(path, str) else path
    pages = [sum(ls[i:i + PER_PAGE], []) for i in range(0, len(ls), PER_PAGE)]
    return [p for p in pages if len(ls) and len(p) >= 50]


def context_tokens(path):
    """Generator lines -> section 40 tokens: one stratum, page = 29 lines, leaf = two consecutive pages."""
    import pagecov as pc
    ls = read_lines(path) if isinstance(path, str) else path
    out = []
    for n, ws in enumerate(ls):
        pg = n // PER_PAGE
        for i, w in enumerate(ws):
            prev = pc.glyphs(ws[i - 1])[-1] if i > 0 and pc.glyphs(ws[i - 1]) else '^'
            nxt = pc.glyphs(ws[i + 1])[0] if i + 1 < len(ws) and pc.glyphs(ws[i + 1]) else '$'
            pos = 'первое' if i == 0 else ('последнее' if i == len(ws) - 1 else 'середина')
            out.append(dict(w=w, s='G', p=(pg, pg // 2, prev, nxt, pos, False)))
    return out


def bind(pages, seed=3801):
    """Writing-order pages -> manuscript-like pages with folio names and meta Q (quire), B (bifolium)."""
    rng = random.Random(seed)
    n_sheets = len(pages) // 4
    out = []
    for qi in range(n_sheets // 4):
        pos = list(range(4)); rng.shuffle(pos)
        base = 8 * qi
        for s in range(4):
            k = pos[s]
            ps = pages[(4 * qi + s) * 4:(4 * qi + s) * 4 + 4]
            left, right = base + k + 1, base + 8 - k
            for (leaf, side), toks in zip([(left, 'r'), (left, 'v'), (right, 'r'), (right, 'v')], ps):
                out.append(dict(key=('G', 'X'), toks=toks, name=f'f{leaf}{side}',
                                meta={'Q': f'q{qi}', 'B': str(k)}))
    out.sort(key=lambda p: (int(p['name'][1:-1]), p['name'][-1]))
    return out


GRID = (0.3, 0.4, 0.5, 0.6, 0.7)
TARGET = 0.145
SHEET_CONTRAST = ('двойной лист', 'тетрадь, то же расстояние')


def mixed(sheet, page, f, seed=4301):
    rng = random.Random(seed)
    a, b = read_lines(sheet), read_lines(page)
    return [x if rng.random() < f else y for x, y in zip(a, b)]


def dilute(pairs, n_boot):
    import choice_context as CC
    for sheet, page in pairs:
        print(f'\n######## разбавление: {sheet} + {page}')
        link = {}
        for f in GRID:
            _, out = L.analyse(bind(gen_pages(mixed(sheet, page, f))), 100, label=f'f {f}')
            link[f] = out[SHEET_CONTRAST][0]
        best = min(GRID, key=lambda f: abs(link[f] - TARGET))
        print('\n   связь по двойному листу по сетке: ' + ', '.join(f'f {f}: {link[f]:+.3f}' for f in GRID) +
              f'; выбрано f {best}')
        ls = mixed(sheet, page, best)
        P = bind(gen_pages(ls))
        L.analyse(P, n_boot, label=f'f {best}: лист, разворот, двойной лист (32г)')
        res = PF.analyse(P, PF.narrow, n_boot, f'f {best}: семьи (36), узкие')
        a = res[('выбор внутри семьи', 'двойной лист', 'тетрадь')]
        b = res[('частота семьи', 'двойной лист', 'тетрадь')][0]
        print(f'   выбор по двойному листу {a[0]:+.3f} [{a[1]:+.3f}…{a[2]:+.3f}] (ДИ рукописи +0,003…+0,028); '
              f'«выбор / частота» {a[0] / b if b else float("nan"):.2f}')
        toks = context_tokens(ls)
        name, fn = CC.ALT[1]
        CC.analyse(toks, lambda t, fn=fn: fn(t['w']), f'f {best}: выбор (40): {name}', 200,
                   preds=CC.PRED[:5] + [None])


def main():
    args = sys.argv[1:]
    if '--dilute' in args:
        fs = args[args.index('--dilute') + 1:]
        dilute(list(zip(fs[::2], fs[1::2])), 300)
        return
    n_boot = int(args[args.index('--nboot') + 1]) if '--nboot' in args else 300
    n_shuf = int(args[args.index('--nshuf') + 1]) if '--nshuf' in args else 200
    files = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] not in
                                                                           ('--nboot', '--nshuf'))]
    files = files or ['data/gibberish/timm_generated.txt']
    for f in files:
        P = bind(gen_pages(f))
        meta = {p['name']: p['meta'] for p in P}
        print(f'\n######## {f}: страниц {len(P)}, двойных листов {len(P) // 4}, слов {sum(len(p["toks"]) for p in P)}')
        L.analyse(P, n_boot, label='лист, разворот, двойной лист (32г)')
        res = PF.analyse(P, PF.narrow, n_boot, 'семьи (36), узкие')
        a = res[('выбор внутри семьи', 'двойной лист', 'тетрадь')][0]
        b = res[('частота семьи', 'двойной лист', 'тетрадь')][0]
        print(f'   отношение «выбор / частота» по двойному листу: {a:+.3f} / {b:+.3f} = '
              f'{a / b if b else float("nan"):.2f} (рукопись 0,10; порог 0,25)')
        PM.analyse(P, P, meta, 'sheet', n_shuf, 'режимы (37)', fams=PM.families(P))
        if '--context' in args:
            import choice_context as CC
            toks = context_tokens(f)
            for name, fn in CC.ALT:
                CC.analyse(toks, lambda t, fn=fn: fn(t['w']), f'выбор (40): {name}', 200, preds=CC.PRED[:5] + [None])


if __name__ == '__main__':
    main()
