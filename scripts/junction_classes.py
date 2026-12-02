"""Section 47. One junction rule or several? Three word-initial choices that depend on the previous word's ending:
q- or none; a gallows k/t/p/f before ch/sh or none; a- or o-. Words with a previous word in the line.
Fixed after the first known-answer run: endings with under 30 q- base tokens are merged into one category in the
glyph predictor too (the share was unstable, 0.38-1.88 where ~1 was due). The endings (last glyph of the previous word, 30+ tokens among q- bases) are split into two classes from q- alone:
'high' if the q- share after it is above the overall share, else 'low'; rare endings go to 'low'.
For each choice: excess of I(choice; last glyph | base, stratum) and of I(choice; class | base, stratum) over
permutations (choice_context.cell_cmi). Fixed after the known-answer runs, before the real run (the ratio of the two
excesses was unstable): the residual I(choice; glyph | base, stratum, class), yardstick = the same with the class
shuffled. Per choice: 'class captures it' if the class excess is significant and the residual is not (or < 1/4 of the
yardstick); 'it does not' if the class excess is not significant or the residual is significant and >= 1/2 of the
yardstick; else partial. One rule if both the gallows and a/o are captured; different rules if neither is.
Known-answer texts: the gallows choice redrawn from the q- class, or from the last glyph with random weights.
usage: python3 -I scripts/junction_classes.py [--real] [--nperm N]"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import pagecov as pc


def ch_q(w):
    return (w[1:], 'q') if w.startswith('q') and len(w) > 1 else (w, '-')


def ch_gallows(w):
    g = pc.glyphs(w)
    if g and g[0] in ('ch', 'sh'):
        return w, '-'
    if len(g) > 1 and g[0] in ('k', 't', 'p', 'f') and g[1] in ('ch', 'sh'):
        return w[1:], g[0]
    return None


def ch_ao(w):
    return (w[1:], w[0]) if len(w) > 1 and w[0] in 'ao' else None


CHOICES = [('q- или без q', ch_q), ('виселица перед ch/sh', ch_gallows), ('a- или o-', ch_ao)]


def items(V, fn):
    out = []
    for t in V:
        if t['p'][2] == '^':
            continue
        r = fn(t['w'])
        if r is not None:
            out.append(dict(base=r[0], w=r[1], s=t['s'], end=t['p'][2]))
    return out


def eligible(X):
    var = defaultdict(Counter)
    for x in X:
        var[x['base']][x['w']] += 1
    return {b: c for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= CC.MIN_GROUP}


def q_classes(V):
    X = items(V, ch_q)
    ok = eligible(X)
    by = defaultdict(Counter)
    for x in X:
        if x['base'] in ok:
            by[x['end']][x['w'] == 'q'] += 1
    tot = sum(c[True] for c in by.values()) / sum(sum(c.values()) for c in by.values())
    high = {e for e, c in by.items() if sum(c.values()) >= 30 and c[True] / sum(c.values()) > tot}
    shares = {e: c[True] / sum(c.values()) for e, c in by.items() if sum(c.values()) >= 30}
    return high, tot, shares


FREQ = set()   # endings with 30+ q- base tokens; the rest merged into 'прочие' (set in main, before any measure)


def measure(X, high, label, n_perm, seed=4701):
    ok = eligible(X)
    T = [dict(w=x['w'], s=x['s'], p=(x['end'] if x['end'] in FREQ else 'прочие', 'высокий' if x['end'] in high else 'низкий'))
         for x in X if x['base'] in ok]
    g = defaultdict(list)
    for i, (x, t) in enumerate(zip([x for x in X if x['base'] in ok], T)):
        g[(x['s'], x['base'])].append(i)
    G = [ix for ix in g.values() if len(ix) >= 2]
    rng = random.Random(seed)
    full = CC.cell_cmi(T, G, (0,), (), n_perm, rng)
    cls = CC.cell_cmi(T, G, (1,), (), n_perm, rng)
    res = CC.cell_cmi(T, G, (0,), (1,), n_perm, rng)
    ref = CC.cell_cmi(T, G, (0,), (1,), n_perm, rng, shuffle_cond=True)
    if cls[1] and (not res[1] or res[0] < .25 * ref[0]):
        v = 'ловит класс'
    elif not cls[1] or (res[1] and res[0] >= .5 * ref[0]):
        v = 'не ловит'
    else:
        v = 'частично'
    # direction: share of each choice after high vs low
    d = defaultdict(Counter)
    for t in T:
        d[t['p'][1]][t['w']] += 1
    dirs = '; '.join(f'{k}: ' + ', '.join(f'{v} {c[v] / sum(c.values()):.0%}' for v in sorted(c)) for k, c in sorted(d.items()))
    print(f'-- {label}: основ {len(ok)}, слов {sum(map(len, G))}')
    f = lambda r: f'{r[0] * 1000:+.1f}{"*" if r[1] else ""}'
    print(f'   избыток, мбит: последний знак {f(full)}, класс {f(cls)}; знак при классе {f(res)} '
          f'(мерило — при перемешанном классе {f(ref)}) -> {v}')
    print(f'   {dirs}')
    return full, cls, res, ref, v


def planted(X, high, mode, sd=1.0, seed=17):
    rng = random.Random(seed)
    ok = eligible(X)
    beta = {}
    out = []
    for x in X:
        if x['base'] not in ok:
            out.append(x); continue
        key = ('высокий' if x['end'] in high else 'низкий') if mode == 'class' else x['end']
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
    high, tot, shares = q_classes(V)
    FREQ.update(shares)
    print(f'классы по q- (общая доля q {tot:.0%}): высокий {sorted(high)}; доли: ' +
          ', '.join(f'{e} {s:.0%}' for e, s in sorted(shares.items(), key=lambda kv: -kv[1])))
    print('\n== проверки на известном ответе (выбор виселицы переписан заново)')
    Xg = items(V, ch_gallows)
    for mode, lab in (('class', 'задан классом по q-'), ('glyph', 'задан последним знаком, случайные веса')):
        for sd in (1.0, 0.5):
            for seed in (17, 18, 19, 20):
                measure(planted(Xg, high, mode, sd, seed), high, f'{lab}, σ {sd}, зерно {seed}', n_perm // 4)
    if '--real' in args:
        print('\n== рукопись')
        res = {name: measure(items(V, fn), high, name, n_perm) for name, fn in CHOICES}
        ok = [res[n][4] == 'ловит класс' for n, _ in CHOICES[1:]]
        no = [res[n][4] == 'не ловит' for n, _ in CHOICES[1:]]
        print('\nпо правилу: ' + ('одно правило' if all(ok) else 'разные правила' if all(no) else 'частично'))


if __name__ == '__main__':
    main()
