"""Section 55. The Naibbe cipher (Greshko 2025) on the checks of this work.

Text: the author's own ciphertext (Pliny, Natural History 16; data/naibbe/repo/encrypted/nathist_output_ciphertext.txt);
the author's code is not run. An author line = a paragraph; lines are filled with words up to the manuscript's median
line length in glyphs; a page = 29 lines (as for the Timm generator, sections 38 and 42). The laid-out text is written
to data/naibbe/nathist_lines.txt for scripts/pagerates_timm.py (32g, 36, 37).
Measures, each computed for the manuscript by the same code: h2, share of hapaxes among types, mean word length;
junction mutual information (last sign of a word, first sign of the next) over shuffling words inside lines; the q-
choice against the previous word's last glyph and the page (section 40); lifts of the junction table (section 52);
line-edge forms y-/d- before ch/sh and -m (section 46).
usage: python3 -I scripts/naibbe.py"""
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import junction_cuts as JC
import pagecov as pc
import pagerates_timm as PT
import voy

SRC = 'data/naibbe/repo/encrypted/nathist_output_ciphertext.txt'
OUT = 'data/naibbe/nathist_lines.txt'


def ms_lines():
    return [l['words'] for l in voy.lines(voy.load('data/pages.json'))]


def layout(width):
    lines = []
    for par in open(SRC, encoding='utf-8'):
        ws = par.split()
        cur, n = [], 0
        for w in ws:
            g = len(pc.glyphs(w))
            if cur and n + g > width:
                lines.append(cur); cur, n = [], 0
            cur.append(w); n += g
        if cur:
            lines.append(cur)
    with open(OUT, 'w', encoding='utf-8') as f:
        for l in lines:
            f.write(' '.join(l) + '\n')
    return lines


def basics(lines):
    ws = [w for l in lines for w in l]
    c = Counter(ws)
    return voy.h2(ws), sum(v == 1 for v in c.values()) / len(c), statistics.mean(len(pc.glyphs(w)) for w in ws), len(ws)


def junction(lines, n_shuf=20, seed=5501):
    def pairs(ls):
        return [(a[-1], b[0]) for l in ls for a, b in zip(l, l[1:])]
    obs = voy.mi(pairs(lines))
    rng = random.Random(seed)
    null = []
    for _ in range(n_shuf):
        sh = []
        for l in lines:
            l = list(l); rng.shuffle(l); sh.append(l)
        null.append(voy.mi(pairs(sh)))
    return obs - sum(null) / len(null)


def lifts(lines):
    P = [(a, b, '.', None) for l in lines for a, b in zip(l, l[1:])]
    return [JC.lift(P, ends, start)[0] for _, ends, start in JC.PAIRS]


def edges(lines):
    st, en = Counter(), Counter()
    for l in lines:
        for i, w in enumerate(l):
            g = pc.glyphs(w)
            where = 'край' if i == 0 else 'сер' if 0 < i < len(l) - 1 else None
            if where and len(g) > 1 and (g[0] in ('ch', 'sh') or (g[0] in ('y', 'd') and g[1] in ('ch', 'sh'))):
                st[(where, g[0] in ('y', 'd'))] += 1
            where = 'край' if i == len(l) - 1 and len(l) > 1 else 'сер' if 0 < i < len(l) - 1 else None
            if where and len(g) > 1 and g[-1] in ('m', 'r', 'l'):
                en[(where, g[-1] == 'm')] += 1
    f = lambda c, k: c[(k, True)] / max(1, c[(k, True)] + c[(k, False)])
    return f(st, 'край'), f(st, 'сер'), f(en, 'край'), f(en, 'сер')


def q_choice(tokens, label):
    out = CC.analyse(tokens, lambda t: CC.ALT[0][1](t['w']), label, 200, preds=CC.PRED[:3] + [None, None, None])
    return out['предыдущее слово: последний знак'][0], max(out['страница'][0], out['лист'][0])


def main():
    M = ms_lines()
    width = statistics.median(sum(len(pc.glyphs(w)) for w in l) for l in M if l)
    N = layout(width)
    print(f'ширина строки — медиана рукописи {width} знаков; у шифротекста строк {len(N)}, страниц {len(N) // 29 + 1}')
    rows = {}
    for name, L in (('рукопись', M), ('Naibbe', N)):
        h2, hap, ln, n = basics(L)
        j = junction(L)
        lf = lifts(L)
        e = edges(L)
        rows[name] = (h2, hap, ln, j, lf, e)
        print(f'\n== {name}: слов {n}; h2 {h2:.2f}; гапаксов {100 * hap:.1f} %; длина слова {ln:.2f}; стык {j:.3f} бит; '
              f'подъём -y q- ×{lf[0]:.2f}, -o виселица ×{lf[1]:.2f}, -s/-r a- ×{lf[2]:.2f}; '
              f'y-/d- перед ch/sh: край {100 * e[0]:.1f} %, середина {100 * e[1]:.1f} %; '
              f'-m: край {100 * e[2]:.1f} %, середина {100 * e[3]:.1f} %')
    print()
    qm = q_choice(CC.voynich_tokens(), 'рукопись: выбор q-')
    qn = q_choice(PT.context_tokens(OUT), 'Naibbe: выбор q-')
    m, n = rows['рукопись'], rows['Naibbe']
    print('\n== по правилам раздела 55')
    print(f'   1. h2 {"да" if abs(m[0] - n[0]) <= .15 else "нет"}; гапаксы {"да" if abs(m[1] - n[1]) <= .05 else "нет"}; '
          f'длина слова {"да" if abs(m[2] - n[2]) <= .3 else "нет"}')
    print(f'   2. стык {"да" if n[3] >= m[3] / 2 else "нет"} ({n[3]:.3f} против {m[3]:.3f})')
    print(f'   3. правило q- {"да" if qn[0] >= qm[0] / 2 and qn[0] >= 2 * max(qn[1], 0) else "нет"} '
          f'(предыдущее {1000 * qn[0]:+.1f} мбит против {1000 * qm[0]:+.1f}; страница {1000 * qn[1]:+.1f})')
    print(f'   4. таблица пар {"да" if all(x and x >= 2 for x in n[4]) else "нет"} '
          f'({", ".join(f"×{x:.2f}" for x in n[4])})')
    print(f'   5. края строки: начало {"да" if n[5][0] >= 5 * n[5][1] and n[5][0] > 0 else "нет"}, '
          f'конец {"да" if n[5][2] >= 5 * n[5][3] and n[5][2] > 0 else "нет"}')


if __name__ == '__main__':
    main()
