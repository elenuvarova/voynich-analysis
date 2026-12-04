"""Section 61. The line as a message: does every line start again with its own key?

(a) Alignment coincidences (Friedman's kappa test, the 'depth' test of Bletchley). Pairs of lines of one page at
    distance 1-5, lines with 3+ words, signs without spaces (EVA glyphs for the manuscript, letters elsewhere). Inner
    region only: from the end of the first word to the start of the last word of each line. Coincidence rate of signs
    at the same place counted from the line start (and, apart, from the line end). Null: inner words shuffled inside
    each line, first and last word kept in place. R = observed / mean of the null.
(b) Indicator. Non-paragraph-first lines with 5+ words. Mutual information between the line's first sign and (i) the
    signs, (ii) the words (200 most frequent of the text, the rest one class) at places 2 .. n-3. The same with the
    line's last sign. Null: the key word permuted among the eligible lines of the same page. Excess = MI - mean null
    MI, in millibits. Control: the second word's first sign (the penultimate word's last sign) as key, same targets —
    any link between words of one line gives it too (in the self-test plain Dante gives +47 mbit for the first word).
(c) The two marks of one line: MI between the first sign and the last sign of the same line; null: last words permuted
    among the eligible lines of the same page. Control: second word's first sign and penultimate word's last sign.
Rule (findings.md, section 61; see there what was seen before the run): 'yes' if the measure is above 95 % of the null
and at least half the effect planted in the manuscript's own lines (planted value minus the manuscript's own value) and, in (b) and (c), at least twice the control;
'no' if not above 95 %, under a quarter of the planted effect, or not above the control; otherwise 'weak'. Planted: (a) the manuscript's glyphs shifted by a key that restarts at every line (depth);
(b) on lines whose first glyph is in one half of the glyph set, 15 % of inner words have four glyph pairs swapped;
(c) on those lines the last glyph of the last word becomes 'm' with probability 0.3.
Known answers (--selftest): the section 60 ciphers in depth / with an indicator / with a running key; plain texts.
Comparisons with --real: plain Caesar and Dante, German verse and prose of 1350-1450 (ReF), Timm, Naibbe.
usage: python3 -I scripts/line_message.py [--selftest] [--real] [--explore] [--nperm N]"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_timm as PT
import voy

KMAX = 5
SEED = 6100
S = 'data/stream/'


# ---------- texts: list of pages; page = list of (signs of each word, paragraph-first flag) ----------

def as_text(pages, glyph):
    return [[([tuple(pc.glyphs(w)) if glyph else tuple(w) for w in l], par) for l, par in p] for p in pages]


def voynich(path='data/pages.json'):
    pages = defaultdict(list)
    for l in voy.lines(voy.load(path)):
        if l['words']: pages[l['page']].append((l['words'], l['par']))
    return as_text(list(pages.values()), True)


def lines_file(path, per=PT.PER_PAGE):
    ls = PT.read_lines(path)
    return as_text([[(l, False) for l in ls[i:i + per]] for i in range(0, len(ls), per)], False)


def german(paths):
    import same_position as SP
    out = []
    for p in paths:
        out += [[(l, False) for l in pg if l] for pg in SP.german_pages(p)]
    return as_text(out, False)


# ---------- (a) alignment coincidences ----------

def flat(ws):
    return [g for w in ws for g in w]


def regions(page):
    """Per line with 3+ words: (signs, inner start, inner end)."""
    out = []
    for ws, _ in page:
        if len(ws) < 3: out.append(None); continue
        s = flat(ws)
        out.append((s, len(ws[0]), len(s) - len(ws[-1])))
    return out


def coinc(text_regions):
    ms = ns = me = ne = 0
    for R in text_regions:
        for i, x in enumerate(R):
            if x is None: continue
            for k in range(1, KMAX + 1):
                if i + k >= len(R) or R[i + k] is None: continue
                y = R[i + k]
                a, b = max(x[1], y[1]), min(x[2], y[2])
                if b > a:
                    ms += sum(p == q for p, q in zip(x[0][a:b], y[0][a:b])); ns += b - a
                lx, ly = len(x[0]), len(y[0])
                a, b = max(lx - x[2], ly - y[2]), min(lx - x[1], ly - y[1])
                if b > a:
                    xr, yr = x[0][::-1], y[0][::-1]
                    me += sum(p == q for p, q in zip(xr[a:b], yr[a:b])); ne += b - a
    return ms / max(ns, 1), me / max(ne, 1), ns


def shuffle_inner(page, rng):
    out = []
    for ws, par in page:
        if len(ws) >= 3:
            mid = ws[1:-1]; rng.shuffle(mid); ws = [ws[0]] + mid + [ws[-1]]
        out.append((ws, par))
    return out


def test_a(text, n_perm, seed=SEED):
    obs = coinc([regions(p) for p in text])
    rng = random.Random(seed)
    null = [coinc([regions(shuffle_inner(p, rng)) for p in text]) for _ in range(n_perm)]
    res = {}
    for j, side in ((0, 'от начала'), (1, 'от конца')):
        nv = [x[j] for x in null]; m = sum(nv) / len(nv)
        res[side] = (obs[j] / m, sum(v >= obs[j] for v in nv) / len(nv), obs[j], m)
    return res, obs[2]


# ---------- (b), (c) indicator and the two marks ----------
# Lines with 5+ words, not paragraph-first. Targets are the words at places 2 .. n-3, so that the key word (first,
# second, penultimate or last) is never a target. Control for (b): the same count with the second word's first sign
# (penultimate word's last sign) as key — any within-line link of words gives it too; an indicator is special to the edge.
# Control for (c): MI between the second word's first sign and the penultimate word's last sign.

MIN_WORDS = 5


def eligible(page):
    return [ws for ws, par in page if len(ws) >= MIN_WORDS and not par]


def top_words(text, k=200):
    c = Counter(w for p in text for ws, _ in p for w in ws[1:-1])
    return {w for w, _ in c.most_common(k)}


def targets(ws):
    return ws[2:-2]


def pairs_b(lines_by_page, key_of, target, top):
    P = []
    for ls in lines_by_page:
        for ws in ls:
            key = key_of(ws)
            if target == 'знаки':
                P += [(key, g) for w in targets(ws) for g in w]
            else:
                P += [(key, w if w in top else '·') for w in targets(ws)]
    return P


def permute_at(ls, j, rng):
    """Permute the word at place j (0, 1, -2, -1) among the lines of one page."""
    e = [ws[j] for ws in ls]; rng.shuffle(e)
    out = []
    for ws, x in zip(ls, e):
        ws = list(ws); ws[j] = x; out.append(ws)
    return out


def mi_test(lines_by_page, make_pairs, j, n_perm, seed):
    obs = voy.mi(make_pairs(lines_by_page))
    rng = random.Random(seed)
    nv = [voy.mi(make_pairs([permute_at(ls, j, rng) for ls in lines_by_page])) for _ in range(n_perm)]
    m = sum(nv) / len(nv)
    return obs - m, sum(v >= obs for v in nv) / len(nv)


KEYS = {'первый знак': (lambda ws: ws[0][0], 0), 'контроль: второе слово': (lambda ws: ws[1][0], 1),
        'последний знак': (lambda ws: ws[-1][-1], -1), 'контроль: предпоследнее': (lambda ws: ws[-2][-1], -2)}


def test_bc(text, n_perm, seed=SEED + 1):
    L = [eligible(p) for p in text]
    L = [ls for ls in L if len(ls) >= 2]
    top = top_words(text)
    res = {}
    for kname, (key, j) in KEYS.items():
        for target in ('знаки', 'слова'):
            res[(kname, target)] = mi_test(L, lambda LL, key=key, target=target: pairs_b(LL, key, target, top),
                                           j, n_perm, seed)
    res[('края', 'начало ↔ конец')] = mi_test(L, lambda LL: [(ws[0][0], ws[-1][-1]) for ls in LL for ws in ls],
                                              -1, n_perm, seed + 2)
    res[('края', 'контроль')] = mi_test(L, lambda LL: [(ws[1][0], ws[-2][-1]) for ls in LL for ws in ls],
                                        -2, n_perm, seed + 3)
    return res, sum(map(len, L))


# ---------- planted effects in the manuscript's own lines ----------

def plant_depth(text, seed=SEED + 10):
    alpha = sorted({g for p in text for ws, _ in p for w in ws for g in w})
    idx = {g: i for i, g in enumerate(alpha)}; n = len(alpha)
    rng = random.Random(seed); key = [rng.randrange(n) for _ in range(400)]
    out = []
    for p in text:
        q = []
        for ws, par in p:
            t, nw = 0, []
            for w in ws:
                nw.append(tuple(alpha[(idx[g] + key[(t + j) % 400]) % n] for j, g in enumerate(w))); t += len(w)
            q.append((nw, par))
        out.append(q)
    return out


SWAP = {'o': 'a', 'a': 'o', 'e': 'y', 'y': 'e', 'k': 't', 't': 'k', 'd': 'l', 'l': 'd'}


def half_a(text):
    firsts = sorted({ws[0][0] for p in text for ws, _ in p if ws})
    return set(firsts[::2])


def plant_indicator(text, p=.15, seed=SEED + 11):
    A = half_a(text); rng = random.Random(seed)
    out = []
    for pg in text:
        q = []
        for ws, par in pg:
            if len(ws) >= 3 and ws[0][0] in A:
                ws = [ws[0]] + [tuple(SWAP.get(g, g) for g in w) if rng.random() < p else w for w in ws[1:-1]] + [ws[-1]]
            q.append((ws, par))
        out.append(q)
    return out


def plant_marks(text, p=.3, seed=SEED + 12):
    A = half_a(text); rng = random.Random(seed)
    out = []
    for pg in text:
        q = []
        for ws, par in pg:
            if len(ws) >= 3 and ws[0][0] in A and rng.random() < p:
                ws = ws[:-1] + [ws[-1][:-1] + ('m',)]
            q.append((ws, par))
        out.append(q)
    return out


# ---------- reports ----------

def verdict(above, eff, planted, control=None):
    if not above or eff < planted / 4 or (control is not None and eff <= control): return 'нет'
    if eff >= planted / 2 and (control is None or eff >= 2 * control): return 'есть'
    return 'слабое'


B_ORDER = [('первый знак', 'знаки'), ('контроль: второе слово', 'знаки'), ('первый знак', 'слова'),
           ('контроль: второе слово', 'слова'), ('последний знак', 'знаки'), ('контроль: предпоследнее', 'знаки'),
           ('последний знак', 'слова'), ('контроль: предпоследнее', 'слова'), ('края', 'начало ↔ конец'),
           ('края', 'контроль')]


def run(name, text, n_perm, planted=None, pre=None):
    (ra, n_a), (rb, n_b) = pre if pre else (test_a(text, n_perm), test_bc(text, n_perm))
    s = f'  {name:42s}'
    for side in ('от начала', 'от конца'):
        R, p, o, m = ra[side]
        s += f' {o:.4f}/{m:.4f} R {R:.3f}{"*" if p < .05 else " "}'
    print(s + f'   (сравнений знаков {n_a})')
    s = ' ' * 44
    for i, k in enumerate(B_ORDER):
        e, p = rb[k]
        s += (' ' if i % 2 == 0 else '/') + f'{1000 * e:+.1f}{"*" if p < .05 else ""}'
    print(s + f'   (строк {n_b})')
    if planted:
        va = [verdict(ra[side][1] < .05, ra[side][0] - 1, planted['a']) for side in ('от начала', 'от конца')]
        vb = []
        for key, ctl in (('первый знак', 'контроль: второе слово'), ('последний знак', 'контроль: предпоследнее')):
            for t in ('знаки', 'слова'):
                vb.append(verdict(rb[(key, t)][1] < .05, rb[(key, t)][0], planted[t], max(rb[(ctl, t)][0], 0)))
        vc = verdict(rb[('края', 'начало ↔ конец')][1] < .05, rb[('края', 'начало ↔ конец')][0], planted['c'],
                     max(rb[('края', 'контроль')][0], 0))
        print(' ' * 44 + f' по правилу: (а) {va[0]} / {va[1]}; (б) первый знак {vb[0]} / {vb[1]}, '
                         f'последний {vb[2]} / {vb[3]}; (в) {vc}')
    return ra, rb, ((ra, n_a), (rb, n_b))


HEAD = ('  текст                                       (а) совпадения: набл./ноль, R; от начала строки | от конца\n'
        '                                             (б) избыток, мбит, «край/контроль»: первый знак → знаки, → слова; '
        'последний знак → знаки, → слова;\n'
        '                                             (в) начало ↔ конец / контроль; * — выше 95 % перестановок')


def planted_effects(V, real, n_perm):
    """Effect of each plant = value on the planted lines minus the value on the manuscript's own lines (real)."""
    print('\n== заложено в строки рукописи (эффект = заложенное − сама рукопись)')
    ra, _, _ = run('рукопись, ключ заново с каждой строки', plant_depth(V), n_perm)
    _, rb, _ = run('рукопись, индикатор (15 % слов)', plant_indicator(V), n_perm)
    _, rc, _ = run('рукопись, связь краёв (p 0,3)', plant_marks(V), n_perm)
    a0, b0 = real[:2]
    eff = {'a': ra['от начала'][0] - a0['от начала'][0],
           'c': rc[('края', 'начало ↔ конец')][0] - b0[('края', 'начало ↔ конец')][0],
           'знаки': rb[('первый знак', 'знаки')][0] - b0[('первый знак', 'знаки')][0],
           'слова': rb[('первый знак', 'слова')][0] - b0[('первый знак', 'слова')][0]}
    print('   эффект заложенного: (а) R {:+.3f}; (б) знаки {:+.1f}, слова {:+.1f} мбит; (в) {:+.1f} мбит'.format(
        eff['a'], 1000 * eff['знаки'], 1000 * eff['слова'], 1000 * eff['c']))
    return eff


def selftest(n_perm):
    print(HEAD)
    for t in ('Цезарь', 'Данте'):
        print()
        for f, what in (('plain', 'открытый текст'), ('Pad_глубина', 'блокнот, глубина'), ('Rotor_глубина', 'ротор, глубина'),
                        ('Pad_подряд', 'блокнот, подряд'), ('Rotor_подряд', 'ротор, подряд'),
                        ('Rotor_индикатор', 'ротор, индикатор'), ('Alberti_индикатор', 'Альберти, индикатор')):
            run(f'{t}: {what}', lines_file(f'{S}{t}_{f}.txt'), n_perm)


GALLOWS = {'p', 't', 'k', 'f', 'cth', 'ckh', 'cph', 'cfh'}


def explore(n_perm=100):
    """After the run: where the first-sign link of (b) lives. Lines split by the first glyph (gallows or not); for
    lines starting with p/f, t/k and others, how long the previous line is (share of the page median)."""
    import statistics as st
    V = voynich()
    print('== (б) после запуска: строки с виселицей в начале и без неё')
    for label, keep in (('все строки', lambda ws: True), ('без виселицы в начале', lambda ws: ws[0][0] not in GALLOWS),
                        ('только с виселицей в начале', lambda ws: ws[0][0] in GALLOWS)):
        T = [[(ws, par) for ws, par in p if par or len(ws) < MIN_WORDS or keep(ws)] for p in V]
        rb, n = test_bc(T, n_perm)
        print(f'  {label:30s} строк {n:5d}  первый знак → знаки {1000 * rb[("первый знак", "знаки")][0]:+.1f} '
              f'(контроль {1000 * rb[("контроль: второе слово", "знаки")][0]:+.1f}), → слова '
              f'{1000 * rb[("первый знак", "слова")][0]:+.1f} (контроль {1000 * rb[("контроль: второе слово", "слова")][0]:+.1f})')
    L = [[ws for ws, par in p if len(ws) >= MIN_WORDS and not par] for p in V]
    P = pairs_b(L, lambda ws: ws[0][0], 'знаки', None)
    cc = Counter(P); a = Counter(k for k, _ in P); b = Counter(g for _, g in P); n = len(P)
    print('  внутренние знаки строки по её первому глифу, во сколько раз чаще, чем в среднем:')
    for k in ('p', 'f', 't', 'k', 'y', 'd', 'o', 'q', 's'):
        if a[k]:
            print(f'    первый {k}: ' + ' '.join(f'{g} ×{cc[(k, g)] / a[k] / (b[g] / n):.2f}' for g in ('p', 'f', 't', 'k')))
    rows = defaultdict(list)
    for pg in V:
        lens = [len(ws) for ws, _ in pg]
        med = st.median(lens)
        for i, (ws, par) in enumerate(pg):
            if i == 0 or par: continue
            g = ws[0][0]
            cls = 'p/f' if g in ('p', 'f') else 't/k' if g in ('t', 'k') else 'прочие'
            rows[cls].append(lens[i - 1] / med)
    print('  длина предыдущей строки (доля медианы страницы), строки не первые в абзаце:')
    for cls, v in rows.items():
        print(f'    первый глиф {cls:7s} строк {len(v):5d}: в среднем {st.mean(v):.2f}; короче 0,75 — {100 * sum(x < .75 for x in v) / len(v):.0f} %')


def main():
    args = sys.argv[1:]
    n_perm = int(args[args.index('--nperm') + 1]) if '--nperm' in args else 200
    if '--selftest' in args:
        selftest(min(n_perm, 100)); return
    if '--explore' in args:
        explore(); return
    if '--real' not in args:
        print(__doc__); return
    V = voynich()
    print(HEAD)
    print('\n== рукопись')
    real = run('рукопись Войнича', V, n_perm)
    eff = planted_effects(V, real, n_perm)
    print('\n== рукопись по правилу')
    run('рукопись Войнича', V, n_perm, eff, pre=real[2])
    import line_forms_de as LF
    import period_ms as pm
    print('\n== сравнение')
    for name, text in (('Цезарь (строки по 9 слов)', lines_file(S + 'Цезарь_plain.txt')),
                       ('Данте', lines_file(S + 'Данте_plain.txt')),
                       ('немецкие стихи 1350–1450, 6 рукописей', german(LF.VERSE[:6])),
                       ('немецкая проза 1400–1450, 6 рукописей', german(pm.POOL[:6])),
                       ('генератор Тимма, зерно 19', lines_file('data/gibberish/timm_4200_s19.txt')),
                       ('шифр Naibbe', lines_file('data/naibbe/nathist_lines.txt'))):
        run(name, text, min(n_perm, 100))


if __name__ == '__main__':
    main()
