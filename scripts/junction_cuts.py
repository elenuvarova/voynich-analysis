"""Section 52. The junction table of section 47: a rule, or words cut by a misplaced space?

Words inside a line with a readable previous word of the same line. For each pair end -> start (-y -> q-;
-o -> gallows k/t/p/f before ch/sh; -s, -r -> a-):
 1. Glue: among the real pairs (previous word with that end, word with that start), share whose concatenation is a
    whole word of the manuscript. Null: the same previous words with words of the same start that follow other ends (200 draws).
 2. Lift: share of the start after that end / share after other ends, after a certain ('.') and an uncertain (',')
    space; shown also for the RF1b transcription and for Davis' scribes.
Rule: "cuts" if the glue is above 95 % of the shuffles and the ratio >= 1.5; "rule" if it is not above 95 % or the
ratio < 1.2, and the lift after a certain space >= 2; else "between".
Known-answer (manuscript lines with the words shuffled inside each line, so the junction is gone): (a) cuts planted — words starting with o / s / r whose rest is a word starting with
gallows+ch or a- are cut after the first glyph with p 0.3; (b) a rule planted without cuts — the gallows-before-ch
variant (after -o 40 %, else 5 %) and the a-/o- variant (after -s/-r 70 % a-, else 25 %) redrawn from the previous end. The manuscript runs only with --real.
usage: python3 -I scripts/junction_cuts.py [--real]"""
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import voy

GAL = ('k', 't', 'p', 'f')


def is_gal(w):
    g = pc.glyphs(w)
    return len(g) > 1 and g[0] in GAL and g[1] in ('ch', 'sh')


PAIRS = [('-y → q-', ('y',), lambda w: w.startswith('q')),
         ('-o → виселица перед ch/sh', ('o',), is_gal),
         ('-s/-r → a-', ('s', 'r'), lambda w: w.startswith('a'))]


def text(path='data/pages.json'):
    """-> list of lines; a line = dict(hand, toks=[(word, sep before it)])."""
    out = []
    for l in voy.lines(voy.load(path)):
        seps = l.get('seps') or [''] + ['.'] * (len(l['words']) - 1)
        out.append(dict(hand=l['hand'], toks=list(zip(l['words'], seps))))
    return out


def vocab(T):
    return Counter(w for l in T for w, _ in l['toks'])


def pairs(T):
    """-> list of (previous word, word, sep, hand) inside lines; '?' separators (after an unreadable word) dropped."""
    out = []
    for l in T:
        t = l['toks']
        for i in range(1, len(t)):
            if t[i][1] in ('.', ','):
                out.append((t[i - 1][0], t[i][0], t[i][1], l['hand']))
    return out


def last(w):
    g = pc.glyphs(w)
    return g[-1] if g else ''


def lift(P, ends, start, sep=None, hand=None):
    a = b = c = d = 0
    for p, w, s, h in P:
        if (sep and s != sep) or (hand is not None and h != hand):
            continue
        if last(p) in ends:
            a += start(w); b += 1
        else:
            c += start(w); d += 1
    if not b or not d or not c:
        return None, b
    return (a / b) / (c / d), b


def glue(P, V, ends, start, n_perm=200, seed=5201):
    """Null (fixed before the run on the manuscript): the same previous words glued to words with the same start
    drawn from the words that follow OTHER ends; a shuffle inside the pairs keeps a short cut piece ('o') with
    every second word and cannot see cuts."""
    X = [(p, w) for p, w, s, h in P if last(p) in ends and start(w)]
    pool = [w for p, w, s, h in P if last(p) not in ends and start(w)]
    if not X or not pool:
        return None
    obs = sum(V[p + w] > 0 for p, w in X) / len(X)
    rng = random.Random(seed)
    null = []
    for _ in range(n_perm):
        null.append(sum(V[p + rng.choice(pool)] > 0 for p, _ in X) / len(X))
    null.sort()
    mean = sum(null) / len(null)
    return obs, mean, obs > null[int(.95 * len(null)) - 1], len(X)


def verdict(g, lift_dot):
    obs, mean, sig, n = g
    ratio = obs / mean if mean else float('inf')
    if sig and ratio >= 1.5:
        return 'разрезы'
    if (not sig or ratio < 1.2) and lift_dot and lift_dot >= 2:
        return 'правило'
    return 'между'


def run(T, label, n_perm=200, detail=True):
    P, V = pairs(T), vocab(T)
    print(f'-- {label}')
    res = {}
    for name, ends, start in PAIRS:
        g = glue(P, V, ends, start, n_perm)
        ld, nd = lift(P, ends, start, '.')
        lc, nc = lift(P, ends, start, ',')
        v = verdict(g, ld)
        res[name] = v
        obs, mean, sig, n = g
        print(f'   {name:28s} склейка {100 * obs:5.1f} % против {100 * mean:5.1f} % (×{obs / mean if mean else 0:.2f}'
              f'{"*" if sig else ""}, пар {n}); подъём после «.» ×{ld or 0:.2f} ({nd}), после «,» ×{lc or 0:.2f} ({nc})'
              f'  -> {v}')
        if detail:
            ex = Counter((p, w) for p, w, s, h in P if last(p) in ends and start(w) and V[p + w] > 0).most_common(6)
            print('      частые склеиваемые пары: ' + ', '.join(f'{p}|{w}→{p + w} ({c})' for (p, w), c in ex))
    return res


def shuffled_lines(T, seed=5204):
    """Known-answer base: words shuffled inside each line (separators stay in place), so no junction is left."""
    rng = random.Random(seed)
    out = []
    for l in T:
        ws = [w for w, _ in l['toks']]
        rng.shuffle(ws)
        out.append(dict(hand=l['hand'], toks=list(zip(ws, [s for _, s in l['toks']]))))
    return out


def plant_cuts(T, p=.3, seed=5202):
    rng = random.Random(seed)
    V = vocab(T)
    out = []
    for l in T:
        toks = []
        for w, s in l['toks']:
            g = pc.glyphs(w)
            rest = w[len(g[0]):] if g else ''
            if g and g[0] in ('o', 's', 'r') and V[rest] >= 5 and (is_gal(rest) or rest.startswith('a')) \
                    and rng.random() < p:
                toks += [(g[0], s), (rest, '.')]
            else:
                toks.append((w, s))
        out.append(dict(hand=l['hand'], toks=toks))
    return out


def plant_rule(T, seed=5203):
    """A junction made by a rule, without cuts: the gallows-before-ch variant (after -o 40 %, else 5 %) and the a-/o-
    variant (after -s/-r a- 70 %, else 25 %) redrawn from the previous word's end."""
    rng = random.Random(seed)
    gals = Counter(pc.glyphs(w)[0] for l in T for w, _ in l['toks'] if is_gal(w))
    pool = [g for g, c in gals.items() for _ in range(c)]
    out = []
    for l in T:
        toks = []
        for i, (w, s) in enumerate(l['toks']):
            if i > 0:
                e = last(toks[-1][0])
                g = pc.glyphs(w)
                base = w[len(g[0]):] if is_gal(w) else w if g and g[0] in ('ch', 'sh') else None
                if base is not None:
                    w = rng.choice(pool) + base if rng.random() < (.4 if e == 'o' else .05) else base
                elif len(w) > 1 and w[0] in 'ao':
                    w = ('a' if rng.random() < (.7 if e in ('s', 'r') else .25) else 'o') + w[1:]
            toks.append((w, s))
        out.append(dict(hand=l['hand'], toks=toks))
    return out


def main():
    args = sys.argv[1:]
    T = text()
    print('склейка — доля пар, у которых «предыдущее + слово» есть в рукописи целым словом, против перемешанных '
          '(* — выше 95 %); подъём — доля начала после этого конца / после других концов')
    print('\n== проверка на известном ответе')
    S = shuffled_lines(T)
    run(S, 'основа проверки: слова перемешаны внутри строк (стыка нет)', 100, detail=False)
    run(plant_cuts(S), 'на ней заложены разрезы (o/s/r + слово на виселицу+ch или a-, p 0,3)', 100, detail=False)
    run(plant_rule(S), 'на ней заложено правило без разрезов (виселица и a-/o- по концу предыдущего)', 100,
        detail=False)
    if '--real' in args:
        print('\n== рукопись')
        run(T, 'рукопись Войнича (ZL)')
        print('\n== подъём в транскрипции RF1b и по писцам (для наглядности)')
        R = text('data/pages_rf.json')
        PR, PZ = pairs(R), pairs(T)
        for name, ends, start in PAIRS:
            lz = lift(PZ, ends, start)[0]
            lr = lift(PR, ends, start)[0]
            hs = '; '.join(f'писец {h} ×{(lift(PZ, ends, start, hand=h)[0] or 0):.1f} ({lift(PZ, ends, start, hand=h)[1]})'
                           for h in ('1', '2', '3', '4', '5'))
            print(f'   {name:28s} ZL ×{lz:.2f}, RF1b ×{lr:.2f}; {hs}')


if __name__ == '__main__':
    main()
