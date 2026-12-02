"""Section 46. Line-edge forms of the manuscript: position or context?

(A) line start: a word whose first glyph y/d/p/t/k is followed by ch/sh; base = the word without that glyph, choice =
which glyph was added or none ('-'). (B) line end: a word ending in m, r or l; base = the word without the last glyph,
choice = the last glyph. Bases with 2+ variants and 50+ tokens (section 40).
Measure on mid-line words only: excess of I(choice; previous word's last glyph | base, stratum) (A) or of the next
word's first glyph (B) over permutations (choice_context.cell_cmi). Shares of the edge form after each ending (before
each beginning) in mid-line and at the line edge (line start not paragraph start; line end).
Rule: like a context (Dante) if (1) the excess is above 95 % of the permutations and >= 5 % of H(choice | base) and
(2) after the ending (before the beginning) where the edge form is most frequent mid-line (30+ words) its share is at
least half the edge share; purely positional if (1) fails or the share is under a quarter; else partial.
Known-answer texts: the choice redrawn with weights depending on the neighbour (mid-line) and on the edge; or on the
position only. The real text runs only with --real.
usage: python3 -I scripts/line_forms.py [--real] [--nperm N]"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import pagecov as pc

ADD = ('y', 'd', 'p', 't', 'k')


def choice_start(w):
    g = pc.glyphs(w)
    if g and g[0] in ('ch', 'sh'):
        return w, '-'
    if len(g) > 1 and g[0] in ADD and g[1] in ('ch', 'sh'):
        return w[len(g[0]):], g[0]
    return None


def choice_end(w):
    g = pc.glyphs(w)
    if len(g) > 1 and g[-1] in ('m', 'r', 'l'):
        return ''.join(g[:-1]), g[-1]
    return None


KIND = {'start': (choice_start, 2, 'первое', 'конец предыдущего слова', lambda c: c != '-'),
        'end': (choice_end, 3, 'последнее', 'начало следующего слова', lambda c: c == 'm')}


def items(V, kind):
    """-> list of dicts: base, w (choice), s, ctx (neighbour glyph), where ('mid', 'edge' or None)."""
    fn, k, edge, _, _ = KIND[kind]
    out = []
    for t in V:
        r = fn(t['w'])
        if r is None:
            continue
        pos = t['p'][4]
        where = 'mid' if pos == 'середина' else ('edge' if pos == edge and not (kind == 'start' and t['p'][5]) else None)
        out.append(dict(base=r[0], w=r[1], s=t['s'], ctx=t['p'][k], where=where))
    return out


def eligible(X):
    var = defaultdict(Counter)
    for x in X:
        var[x['base']][x['w']] += 1
    return {b: c for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= CC.MIN_GROUP}


def analyse(X, kind, label, n_perm, seed=4601):
    _, _, _, ctx_name, is_edge_form = KIND[kind]
    ok = eligible(X)
    mid = [dict(w=x['w'], p=(x['ctx'],), s=x['s'], base=x['base']) for x in X if x['base'] in ok and x['where'] == 'mid']
    g = defaultdict(list)
    for i, x in enumerate(mid):
        g[(x['s'], x['base'])].append(i)
    G = [ix for ix in g.values() if len(ix) >= 2]
    N = sum(map(len, G))
    hx = sum(len(ix) * CC.H(Counter(mid[i]['w'] for i in ix)) for ix in G) / N
    ex, sig = CC.cell_cmi(mid, G, (0,), (), n_perm, random.Random(seed))
    c1 = sig and ex >= .05 * hx
    # shares of the edge form
    by = defaultdict(Counter)
    edge = Counter()
    for x in X:
        if x['base'] not in ok:
            continue
        if x['where'] == 'mid':
            by[x['ctx']][is_edge_form(x['w'])] += 1
        elif x['where'] == 'edge':
            edge[is_edge_form(x['w'])] += 1
    e_share = edge[True] / max(1, sum(edge.values()))
    shares = {c: v[True] / sum(v.values()) for c, v in by.items() if sum(v.values()) >= 30}
    best = max(shares, key=shares.get)
    ratio = shares[best] / e_share if e_share else float('nan')
    verdict = ('как окружение' if c1 and ratio >= .5 else
               'чисто позиционная' if not c1 or ratio < .25 else 'частично')
    print(f'-- {label}: основ {len(ok)}, слов в середине строки {N}, на краю {sum(edge.values())}; H(выбор | основа) {hx:.3f} бит')
    print(f'   {ctx_name}: избыток {ex * 1000:+.1f} мбит{"*" if sig else ""} ({ex / hx * 100:.1f} % от H) -> (1) {"да" if c1 else "нет"}')
    top = sorted(shares, key=shares.get, reverse=True)[:6]
    print('   доля формы края в середине строки: ' + ', '.join(f'{c} {shares[c]:.1%} (n {sum(by[c].values())})' for c in top) +
          f'; на краю строки {e_share:.1%} (n {sum(edge.values())})')
    print(f'   лучшее окружение {best}: {shares[best]:.1%} = {ratio:.2f} доли края -> (2) '
          f'{"да" if ratio >= .5 else "нет" if ratio < .25 else "между"}; по правилу: {verdict}')
    return dict(ex=ex, sig=sig, hx=hx, ratio=ratio, verdict=verdict)


def planted(X, mode, sd=1.0, seed=17):
    """mode 'context': mid-line key = neighbour glyph, edge key = 'EDGE'; mode 'position': key = where only.
    Weights c_v exp(beta[v, key]) inside each eligible base."""
    rng = random.Random(seed)
    ok = eligible(X)
    beta = {}
    out = []
    for x in X:
        if x['base'] not in ok or x['where'] is None:
            out.append(x); continue
        key = ('EDGE' if x['where'] == 'edge' else (x['ctx'] if mode == 'context' else 'MID'))
        vs = sorted(ok[x['base']])
        wts = []
        for v in vs:
            if (v, key) not in beta:
                beta[(v, key)] = rng.gauss(0, sd)
            wts.append(ok[x['base']][v] * math.exp(beta[(v, key)]))
        out.append(dict(x, w=rng.choices(vs, weights=wts)[0]))
    return out


def main():
    args = sys.argv[1:]
    n_perm = int(args[args.index('--nperm') + 1]) if '--nperm' in args else 200
    V = CC.voynich_tokens()
    lab = {'start': '(А) знак в начале слова на ch/sh', 'end': '(Б) -m / -r / -l в конце слова'}
    print('== проверки на известном ответе (текст рукописи, выбор переписан заново)')
    for kind in ('start', 'end'):
        X = items(V, kind)
        for mode, ml in (('context', 'задан соседом и краем'), ('position', 'задан только краем')):
            for sd in (1.0, 0.5):
                analyse(planted(X, mode, sd), kind, f'{lab[kind]}: {ml}, σ {sd}', n_perm // 4)
    if '--real' in args:
        print('\n== рукопись')
        for kind in ('start', 'end'):
            analyse(items(V, kind), kind, lab[kind], n_perm)


if __name__ == '__main__':
    main()
