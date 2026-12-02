"""Section 56. The Timm generator (bifolium source, canFollow=voynich, section 43) with the junction table and the
line-edge forms added as rules; what still tells the manuscript apart?

Rules, probabilities from the manuscript: inside a line from the 2nd word on, (a) q- on words that have a q / no-q
pair in the manuscript, (b) a gallows k/t/p/f before ch/sh, (c) a- or o- at the word start (rest not starting with a
vowel), each drawn from the previous word's last glyph; line start: y/d/p/t/k added to a ch/sh word with the
manuscript's line-start shares; line end: -r/-l/-m ending drawn with the manuscript's line-end share of -m.
Output: data/gibberish/timm_rules_s{19,55,7}.txt (then scripts/pagerates_timm.py for 32g/36).
Measures: built in (junction, q rule, lifts, edge forms) and not built in (h2, hapaxes, word length; ch/sh page
share; likeness of penultimate-word endings of neighbouring lines; copying from the same place).
usage: python3 -I scripts/timm_rules.py"""
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import naibbe as NB
import pagecov as pc
import pagerates_timm as PT
import rhyme as RH
import same_position as SP
import voy

SEEDS = (19, 55, 7)
VOW = set('aoeiy')


def last(w):
    g = pc.glyphs(w)
    return g[-1] if g else ''


def gal_base(w):
    g = pc.glyphs(w)
    if len(g) > 1 and g[0] in ('k', 't', 'p', 'f') and g[1] in ('ch', 'sh'):
        return w[1:], g[0]
    if g and g[0] in ('ch', 'sh'):
        return w, None
    return None


def ao_base(w):
    return (w[1:], w[0]) if len(w) > 1 and w[0] in 'ao' and w[1] not in VOW else None


def estimate(M):
    vocab = set(w for l in M for w in l)
    qpair = {w[1:] for w in vocab if w.startswith('q') and w[1:] in vocab}
    q, gal, ao = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    galw, start, end = Counter(), Counter(), Counter()
    for l in M:
        for i, w in enumerate(l):
            if i > 0:
                e = last(l[i - 1])
                b = w[1:] if w.startswith('q') else w
                if b in qpair:
                    q[e][w.startswith('q')] += 1
                r = gal_base(w)
                if r:
                    gal[e][r[1] is not None] += 1
                    if r[1]:
                        galw[r[1]] += 1
                r = ao_base(w)
                if r:
                    ao[e][r[1] == 'a'] += 1
        if l:
            g = pc.glyphs(l[0])
            if g and g[0] in ('ch', 'sh'):
                start['-'] += 1
            elif len(g) > 1 and g[0] in ('y', 'd', 'p', 't', 'k') and g[1] in ('ch', 'sh'):
                start[g[0]] += 1
            if len(l) > 1 and last(l[-1]) in ('m', 'r', 'l'):
                end[last(l[-1]) == 'm'] += 1
    p = lambda c: {e: v[True] / (v[True] + v[False]) for e, v in c.items() if v[True] + v[False] >= 20}
    return dict(qpair=qpair, q=p(q), gal=p(gal), ao=p(ao), galw=galw, start=start, end=end[True] / sum(end.values()))


def pick(rng, c):
    r = rng.random() * sum(c.values())
    for k, v in c.items():
        r -= v
        if r < 0:
            return k
    return k


def apply(lines, E, seed):
    rng = random.Random(seed)
    out = []
    for l in lines:
        l = list(l)
        for i in range(1, len(l)):
            e = last(l[i - 1]); w = l[i]
            b = w[1:] if w.startswith('q') else w
            if b in E['qpair'] and e in E['q']:
                w = 'q' + b if rng.random() < E['q'][e] else b
            r = gal_base(w)
            if r and e in E['gal']:
                w = pick(rng, E['galw']) + r[0] if rng.random() < E['gal'][e] else r[0]
            r = ao_base(w)
            if r and e in E['ao']:
                w = ('a' if rng.random() < E['ao'][e] else 'o') + r[0]
            l[i] = w
        if l:
            g = pc.glyphs(l[0])
            if g and g[0] in ('ch', 'sh'):
                k = pick(rng, E['start'])
                l[0] = l[0] if k == '-' else k + l[0]
            if len(l) > 1 and last(l[-1]) in ('m', 'r', 'l'):
                stem = l[-1][:-1]
                l[-1] = stem + ('m' if rng.random() < E['end'] else (l[-1][-1] if l[-1][-1] != 'm' else rng.choice('rl')))
        out.append(l)
    return out


def chsh_page(tokens):
    G = CC.groups(tokens, lambda t: CC.ALT[1][1](t['w']))
    xs = [[tokens[i]['w'] for i in g] for g in G]
    N = sum(map(len, G))
    hx = sum(len(x) * CC.H(Counter(x)) for x in xs) / N
    out = CC.analyse(tokens, lambda t: CC.ALT[1][1](t['w']), 'ch/sh', 200, preds=CC.PRED[:3] + [None] * 3)
    return out['страница'][0] / hx


def neighbour_ends(lines):
    pages = [[RH.entry([pc.glyphs(w) for w in l]) for l in lines[i:i + 29]] for i in range(0, len(lines), 29)]
    r = RH.rates(pages, 2)
    return 100 * (r[1][1] - r['far'][1])


def measures(label, lines, tokens):
    h2, hap, ln, n = NB.basics(lines)
    j = NB.junction(lines)
    lf = NB.lifts(lines)
    e = NB.edges(lines)
    print()
    qx = NB.q_choice(tokens, f'{label}: выбор q-')
    cs = chsh_page(tokens)
    ne = neighbour_ends(lines)
    sp = SP.test([lines[i:i + 29] for i in range(0, len(lines), 29)], 100)
    print(f'== {label}: h2 {h2:.2f}; гапаксов {100 * hap:.1f} %; длина {ln:.2f}; стык {j:.3f}; q- {1000 * qx[0]:+.1f} мбит; '
          f'подъёмы ' + ' / '.join(f'×{x:.2f}' for x in lf) + f'; начало {100 * e[0]:.0f}/{100 * e[1]:.1f} %, '
          f'конец {100 * e[2]:.0f}/{100 * e[3]:.1f} %; ch/sh страница {100 * cs:.1f} %; концы предпоследних {ne:+.1f} п. п.; '
          f'то же место {sp[1][0]:+.2f}{"*" if sp[1][1] else ""} -> {SP.verdict(sp)}')
    return dict(h2=h2, hap=hap, ln=ln, j=j, q=qx[0], lf=lf, e=e, cs=cs, ne=ne, sp=SP.verdict(sp))


def main():
    M = NB.ms_lines()
    E = estimate(M)
    print(f'правила из рукописи: q- после -y {E["q"].get("y", 0):.2f}, после -r {E["q"].get("r", 0):.2f}; виселица после -o '
          f'{E["gal"].get("o", 0):.2f}; a- после -s {E["ao"].get("s", 0):.2f}; начало {dict(E["start"])}; -m на конце {E["end"]:.2f}')
    m = measures('рукопись', M, CC.voynich_tokens())
    res = {}
    for s in SEEDS:
        lines = apply(PT.read_lines(f'data/gibberish/timm_sheet_voynich_4200_s{s}.txt'), E, 5600 + s)
        f = f'data/gibberish/timm_rules_s{s}.txt'
        with open(f, 'w', encoding='utf-8') as fo:
            for l in lines:
                fo.write(' '.join(l) + '\n')
        res[s] = measures(f'генератор + правила, зерно {s}', lines, PT.context_tokens(f))
    print('\n== по правилам раздела 56 (да = как у рукописи)')
    for s, g in res.items():
        built = (g['j'] >= m['j'] / 2, g['q'] >= m['q'] / 2, all(x >= 2 for x in g['lf']),
                 g['e'][0] >= 5 * g['e'][1] and g['e'][2] >= 5 * g['e'][3])
        print(f'   зерно {s}: встроенные {["да" if b else "нет" for b in built]}; '
              f'h2 {"да" if abs(g["h2"] - m["h2"]) <= .15 else "нет"}, гапаксы {"да" if abs(g["hap"] - m["hap"]) <= .05 else "нет"}, '
              f'длина {"да" if abs(g["ln"] - m["ln"]) <= .3 else "нет"}, ch/sh страница {"да" if g["cs"] <= .054 else "нет"}, '
              f'концы соседних строк {"да" if g["ne"] <= 1 else "нет"}, то же место {"да" if g["sp"] == "нет" else "нет"}')


if __name__ == '__main__':
    main()
