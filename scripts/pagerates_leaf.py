"""Section 32, step 1c. Where does the page-to-page correlation of frequent-word rates live: on the two sides of one
leaf, on facing pages of an opening, on the two leaves of one sheet (bifolium), or anywhere in the quire?

Pairs of pages inside a stratum (section + language, pages >= 50 words) are classed by folio names and the IVTFF page
variables Q (quire) and B (bifolio) of data/pages.json:
  'лист'          recto and verso of one leaf (f12r, f12v)
  'разворот'      verso of a leaf and recto of the next folio number (f12v, f13r); a missing leaf breaks it
  'двойной лист'  the other leaf of the same sheet (same Q and B), not facing
  'тетрадь'       other pairs in the same quire;  'тетрадь, то же расстояние' the same, at the reading-order
                  distances of the sheet pairs;   'другие тетради'; foldout panels (f67r1 ...) are left out.
Per word (the 31 most frequent): g1 of the class = sum B1 / sum D1 (pagecov.class_moments, exact null 0); the class
value is the median over words, contrasts are differences of class values; 95 % intervals from a bootstrap over leaves
(a pair of leaves drawn a and b times weighs a*b, the two sides of a leaf drawn a times weigh a).
Known-answer texts (made from the manuscript's own strata and vocabulary): shuffled; a planted leaf effect; a planted
sheet effect; a smooth drift along the book order (AR(1), rho 0.6). The real manuscript runs only with --real.
--sections (section 34): the same classes separately for the parts with and without plant drawings.
usage: python3 -I scripts/pagerates_leaf.py [--sides | --sections] [--real] [--nboot N]"""
import math
import os
import random
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc

ORDER = ['лист', 'разворот', 'двойной лист', 'тетрадь', 'тетрадь, то же расстояние', 'другие тетради']
CONTRASTS = [('лист', 'тетрадь'), ('разворот', 'тетрадь'), ('лист', 'разворот'),
             ('двойной лист', 'тетрадь, то же расстояние')]


def sheet_face(name, pages_by_name, first_leaf):
    """'внешняя' or 'внутренняя' side of the unfolded sheet: front leaf recto and back leaf verso are outer."""
    f = pc.folio(name)
    m = pages_by_name[name]['meta']
    front = first_leaf.get((m.get('Q'), m.get('B'))) == f[0]
    return 'внешняя' if (f[1] == 'r') == front else 'внутренняя'


def first_leaves(pages):
    out = {}
    for p in pages:
        f = pc.folio(p['name'])
        if f and not f[2]:
            k = (p['meta'].get('Q'), p['meta'].get('B'))
            out[k] = min(out.get(k, f[0]), f[0])
    return out


def classifier(pages_by_name, sides=False, first_leaf=None):
    """Returns classify(stratum, i, j) -> list of classes of the pair (a pair can be in a class and in its
    distance-matched control)."""
    def info(name):
        f = pc.folio(name)
        m = pages_by_name[name]['meta']
        return f, m.get('Q'), m.get('B')

    def classify(s, i, j):
        (fa, qa, ba), (fb, qb, bb) = info(s['names'][i]), info(s['names'][j])
        if fa is None or fb is None or fa[2] or fb[2]:
            return None
        if fa[0] == fb[0]:
            return 'лист'
        lo, hi = (fa, fb) if fa[0] < fb[0] else (fb, fa)
        if lo[1] == 'v' and hi[1] == 'r' and hi[0] == lo[0] + 1:
            return 'разворот'
        if qa == qb and ba == bb and ba is not None:
            if sides:
                same = sheet_face(s['names'][i], pages_by_name, first_leaf) == \
                    sheet_face(s['names'][j], pages_by_name, first_leaf)
                return 'двойной лист, одна сторона' if same else 'двойной лист, разные стороны'
            return 'двойной лист'
        if qa == qb:
            return 'тетрадь'
        return 'другие тетради'
    return classify


def leaf_of(name):
    f = pc.folio(name)
    return f[0] if f else name


ORDER_S = ['лист', 'разворот', 'двойной лист, одна сторона', 'двойной лист, разные стороны', 'тетрадь']
CONTRASTS_S = [('двойной лист, одна сторона', 'двойной лист, разные стороны'),
               ('двойной лист, одна сторона', 'тетрадь'), ('двойной лист, разные стороны', 'тетрадь'),
               ('лист', 'двойной лист, разные стороны')]


def analyse(pages, n_boot=300, seed=3204, label='', sides=False, want_boot=False):
    global ORDER, CONTRASTS
    if sides:
        ORDER, CONTRASTS = ORDER_S, CONTRASTS_S
    T = pc.Text(pages)
    words = T.top(31)
    byname = {p['name']: p for p in T.pages}
    cls_f = classifier(byname, sides, first_leaves(T.pages))
    # all classified pairs per stratum, with reading-order distance (positions inside the stratum)
    pairs = []
    for si, s in enumerate(T.strata):
        for i in range(s['m']):
            for j in range(i + 1, s['m']):
                c = cls_f(s, i, j)
                if c is not None:
                    pairs.append((si, i, j, c, j - i))
    sheet_d = set(d for _, _, _, c, d in pairs if c.startswith('двойной лист'))
    pairs += [(si, i, j, 'тетрадь, то же расстояние', d) for si, i, j, c, d in pairs if c == 'тетрадь' and d in sheet_d]
    n_by = defaultdict(int)
    for p in pairs:
        n_by[p[3]] += 1

    # per word, per pair: B1 and D1 terms
    terms = {}
    for w in words:
        tw = []
        for s, (C, ys, ds) in zip(T.strata, T.vec(w)):
            tw.append((C, ds, s))
        terms[w] = tw

    def class_values(weight):
        """weight(si, i, j) -> pair weight; returns class -> median over words of sum wB1 / sum wD1."""
        vals = defaultdict(list)
        for w in words:
            acc = defaultdict(lambda: [0.0, 0.0])
            tw = terms[w]
            for si, i, j, c, _ in pairs:
                C, ds, s = tw[si]
                if C < 2:
                    continue
                wt = weight(si, i, j)
                if wt == 0:
                    continue
                N, ps = s['N'], s['ps']; fpc = (N - C) / (N - 1.0)
                acc[c][0] += wt * (ds[i] * ds[j] + C * ps[i] * ps[j] * fpc)
                acc[c][1] += wt * C * (C - 1) * ps[i] * ps[j]
            for c, (b, d) in acc.items():
                if d > 0:
                    vals[c].append(b / d)
        return {c: statistics.median(v) for c, v in vals.items() if v}

    obs = class_values(lambda si, i, j: 1)
    # bootstrap over leaves within strata
    leaves = [[leaf_of(n) for n in s['names']] for s in T.strata]
    rng = random.Random(seed)
    boot = defaultdict(list)
    for _ in range(n_boot):
        mult = []
        for lv in leaves:
            uniq = sorted(set(lv), key=str)
            cnt = defaultdict(int)
            for _k in range(len(uniq)):
                cnt[uniq[rng.randrange(len(uniq))]] += 1
            mult.append(cnt)

        def wt(si, i, j, mult=mult):
            a, b = leaves[si][i], leaves[si][j]
            return mult[si][a] if a == b else mult[si][a] * mult[si][b]
        cv = class_values(wt)
        for c in ORDER:
            if c in cv:
                boot[c].append(cv[c])
        for a, b in CONTRASTS:
            if a in cv and b in cv:
                boot[(a, b)].append(cv[a] - cv[b])
    q = lambda xs, p: sorted(xs)[min(len(xs) - 1, max(0, int(p * len(xs))))] if xs else float('nan')
    print(f'\n-- {label}: слов {len(words)}, слоёв {len(T.strata)}, страниц {sum(s["m"] for s in T.strata)}')
    print(f"  {'класс пар страниц':30s} {'пар':>6s} {'g1 (медиана по словам)':>24s} {'95 % ДИ':>17s}")
    for c in ORDER:
        if c in obs:
            print(f'  {c:30s} {n_by[c]:6d} {obs[c]:+24.3f}   [{q(boot[c], .025):+.3f}…{q(boot[c], .975):+.3f}]')
    print(f"  {'разность':45s} {'':>9s} {'95 % ДИ':>17s}")
    out = {}
    for a, b in CONTRASTS:
        if a in obs and b in obs:
            xs = boot[(a, b)]
            print(f'  {a + " − " + b:45s} {obs[a] - obs[b]:+9.3f}   [{q(xs, .025):+.3f}…{q(xs, .975):+.3f}]')
            out[(a, b)] = (obs[a] - obs[b], q(xs, .025), q(xs, .975))
    if want_boot:
        return obs, out, boot
    return obs, out


# ---------- known-answer texts ----------

def planted(pages, unit, sd=0.5, rho=None, seed=1):
    """Resample every page from its stratum's vocabulary with weights c_w exp(X_{w,g}), where g = unit(page) groups
    pages (leaf, sheet) and X ~ N(0, sd^2) per word and group; with rho, X follows an AR(1) along the stratum's pages."""
    rng = random.Random(seed)
    by = defaultdict(list)
    for p in pages:
        by[p['key']].append(p)
    out = {}
    for k in sorted(by, key=str):
        ps_ = by[k]
        cnt = defaultdict(int)
        for p in ps_:
            for t in p['toks']:
                cnt[t] += 1
        vocab = sorted(cnt, key=lambda w: (-cnt[w], w))
        base = [math.log(cnt[w]) for w in vocab]
        X = {}
        prev = None
        for p in ps_:
            g = unit(p) if rho is None else p['name']
            if g not in X:
                if rho is None or prev is None:
                    X[g] = [rng.gauss(0, sd) for _ in vocab]
                else:
                    X[g] = [rho * x + math.sqrt(1 - rho * rho) * rng.gauss(0, sd) for x in prev]
                prev = X[g]
            wts = [math.exp(b + x) for b, x in zip(base, X[g])]
            out[p['name']] = dict(p, toks=rng.choices(vocab, weights=wts, k=len(p['toks'])))
    return [out[p['name']] for p in pages]


PARTS = [('бани + рецепты (без растений)', {'B', 'S'}), ('бани (тетрадь 13)', {'B'}), ('рецепты (тетрадь 20)', {'S'}),
         ('гербарий, оба языка', {'H'}), ('гербарий A', {('H', 'A')}), ('гербарий B', {('H', 'B')})]
SHEET_C = ('двойной лист', 'тетрадь, то же расстояние')


def in_part(p, sel):
    return p['key'][0] in sel or p['key'][:2] in sel


def sections_run(V, sheet, n_boot, real):
    q = lambda xs, p: sorted(xs)[min(len(xs) - 1, max(0, int(p * len(xs))))]
    print('== части рукописи: проверка на известном ответе (заложен двойной лист, σ 0,5) и перемешанный текст')
    P = planted(V, sheet)
    S = pc.shuffled(V, random.Random(5))
    for name, sel in PARTS:
        analyse([p for p in S if in_part(p, sel)], n_boot, label=f'{name}: перемешано (ожидание: 0)')
        analyse([p for p in P if in_part(p, sel)], n_boot, label=f'{name}: заложен двойной лист')
    if not real:
        return
    for key in ('sl', 'slh'):
        print(f'\n== рукопись, слои {"раздел + язык" if key == "sl" else "раздел + язык + писец"}')
        R = V if key == 'sl' else pc.voynich_pages(key='slh')
        boots = {}
        for name, sel in PARTS:
            obs, out, boot = analyse([p for p in R if in_part(p, sel)], n_boot, label=f'рукопись: {name}',
                                     want_boot=True)
            boots[name] = (obs, boot)
        (oh, bh), (on, bn) = boots['гербарий, оба языка'], boots['бани + рецепты (без растений)']
        for c in (('лист', 'тетрадь'), SHEET_C):
            d = (oh[c[0]] - oh[c[1]]) - (on[c[0]] - on[c[1]])
            xs = [a - b for a, b in zip(bh[c], bn[c])]
            print(f'  гербарий − бани и рецепты, «{c[0]} − {c[1]}»: {d:+.3f} [{q(xs, .025):+.3f}…{q(xs, .975):+.3f}]')


def main():
    args = sys.argv[1:]
    n_boot = int(args[args.index('--nboot') + 1]) if '--nboot' in args else 300
    V = pc.voynich_pages()
    meta = {p['name']: p['meta'] for p in V}
    sheet = lambda p: (meta[p['name']].get('Q'), meta[p['name']].get('B'))
    if '--sections' in args:
        sections_run(V, sheet, n_boot, '--real' in args)
        return
    print('== проверки на известном ответе (тексты из слоёв и словаря рукописи)')
    analyse(pc.shuffled(V, random.Random(5)), n_boot, label='перемешано внутри слоёв (ожидание: всё 0)')
    analyse(planted(V, lambda p: leaf_of(p['name'])), n_boot,
            label='заложен лист, σ 0,5 (ожидание: лист > остальных)')
    analyse(planted(V, sheet), n_boot, label='заложен двойной лист, σ 0,5 (ожидание: лист и двойной лист > тетрадь)')
    analyse(planted(V, None, rho=0.6), n_boot,
            label='дрейф по порядку страниц, ρ 0,6 (ожидание: лист ≈ разворот > тетрадь)')
    if '--sides' in args:
        fl = first_leaves(V)
        face = lambda p: (meta[p['name']].get('Q'), meta[p['name']].get('B'),
                          sheet_face(p['name'], {q['name']: q for q in V}, fl) if pc.folio(p['name']) else p['name'])
        print('== стороны развёрнутого листа: проверки на известном ответе')
        analyse(pc.shuffled(V, random.Random(5)), n_boot, label='перемешано (ожидание: всё 0)', sides=True)
        analyse(planted(V, face), n_boot, label='заложена сторона двойного листа (ожидание: одна сторона > разные)',
                sides=True)
        analyse(planted(V, sheet), n_boot, label='заложен двойной лист целиком (ожидание: одна ≈ разные)', sides=True)
        if '--real' in args:
            print('\n== рукопись')
            analyse(V, n_boot, label='рукопись, раздел + язык', sides=True)
            analyse(pc.voynich_pages(key='slh'), n_boot, label='рукопись, раздел + язык + писец', sides=True)
        return
    if '--real' in args:
        print('\n== рукопись')
        analyse(V, n_boot, label='рукопись, раздел + язык')
        analyse(pc.voynich_pages(key='slh'), n_boot, label='рукопись, раздел + язык + писец')


if __name__ == '__main__':
    main()
