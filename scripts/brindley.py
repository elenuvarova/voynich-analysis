"""Section 115. Brindley's four-layer grammar (Zenodo 19372575, v5.0, 1 April 2026) against texts without meaning.

Claim: a four-layer grammar classifies 91-97 % of tokens in six holdout blocks (five sections, three or more hands,
both languages) with zero stacking-order violations and Layer B terminal in 100 %; read as evidence of a formal system.
Published definition (paper, section 2.2): Layer B (18.0 %) suffixes -edy, -eedy, -dy, -ody, terminal; Layer A
(64.2 %) suffixes -ni, -ei, -ol, -ar, -al, -or, -am, -ir, -y (the paper's dotless i; read here as -in, -ey, which
gives B exactly 18.0 % on our text); Layer P (6.3 %, 'particles mirroring the suffix inventory') and Z (5.1 %, 'bare
known stems') are not listed in the paper, so they are not reimplemented. The grammar was built on the full corpus.
Measures, the same for every text (paragraph text; words as voy.lines):
  cover   share of tokens ending in a Layer B suffix, or else in a Layer A suffix;
  blocks  cover in 6 contiguous blocks of equal size (the paper's invariance: all blocks within 5 pp);
  order   the paper's one named stacking constraint, '-ol always precedes -ni': words containing both 'ol' and 'in',
          share with 'in' before 'ol' (a reversal);
  term    share of words containing 'dy' not at the end (Layer B not terminal).
Texts: the manuscript; the manuscript with signs (glyphs) shuffled inside every word (seed SEED; a text with the
same signs and no word structure); Timm (3 seeds), Naibbe, SachekDenis (3 seeds); each cut to 34,857 words.
Gates: G1 Layer B on the manuscript = 18.0 % (+-0.5) and A + B within 6 pp of the paper's 82.2 %; G2 the shuffled-
sign control falls by more than 20 pp in cover and has reversals > 20 % (the measures can fail).
usage: python3 -I scripts/brindley.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_timm as PT
import sachek as SK
import sandhi as sd
import voy

SEED = 11501
LB = ('eedy', 'edy', 'ody', 'dy')
LA = ('in', 'ey', 'ol', 'ar', 'al', 'or', 'am', 'ir', 'y')
TIMM = [f'data/gibberish/timm_4200_s{s}.txt' for s in (19, 55, 7)]


def words_of(lines, n=sd.N):
    ws = [w for l in lines for w in l]
    return ws[:n]


def cover(ws):
    b = sum(w.endswith(LB) for w in ws)
    a = sum(not w.endswith(LB) and w.endswith(LA) for w in ws)
    return b / len(ws), a / len(ws)


def measures(ws):
    b, a = cover(ws)
    k = len(ws) // 6
    blocks = [sum(cover(ws[i * k:(i + 1) * k])) for i in range(6)]
    both = [w for w in ws if 'ol' in w and 'in' in w]
    rev = sum(w.index('in') < w.index('ol') for w in both)
    dy = [w for w in ws if 'dy' in w]
    nonterm = sum(not w.endswith('dy') for w in dy)
    return dict(B=b, A=a, cover=a + b, blocks=blocks, spread=max(blocks) - min(blocks), n_both=len(both),
                rev=rev / len(both) if both else float('nan'), n_dy=len(dy), nonterm=nonterm / len(dy) if dy else float('nan'))


def shuffle_signs(ws, seed=SEED):
    rng = random.Random(seed)
    out = []
    for w in ws:
        g = pc.glyphs(w); rng.shuffle(g); out.append(''.join(g))
    return out


def fmt(tag, m):
    return (f'  {tag:<34} B {100 * m["B"]:5.1f} %  A {100 * m["A"]:5.1f} %  A+B {100 * m["cover"]:5.1f} %  '
            f'блоки {min(m["blocks"]) * 100:5.1f}–{max(m["blocks"]) * 100:5.1f} % (разброс {100 * m["spread"]:4.1f} п. п.)  '
            f'in раньше ol {100 * m["rev"]:5.1f} % из {m["n_both"]}  dy не в конце {100 * m["nonterm"]:4.1f} % из {m["n_dy"]}')


def ms_words():
    return words_of([l['words'] for l in voy.lines(voy.load('data/pages.json'))])


def gates():
    ok = True
    M = measures(ms_words())
    c = abs(100 * M['B'] - 18.0) <= .5 and abs(100 * M['cover'] - 82.2) <= 6
    ok &= c
    print('-- G1: прочтение слоёв\n' + ('✓' if c else '✗') + fmt('рукопись', M))
    S = measures(shuffle_signs(ms_words()))
    c = M['cover'] - S['cover'] > .20 and S['rev'] > .20
    ok &= c
    print('-- G2: мера может не пройти\n' + ('✓' if c else '✗') + fmt('рукопись, знаки перемешаны в слове', S))
    print(f'\nворота {"пройдены" if ok else "НЕ пройдены"}')
    return ok, M


def real(M):
    texts = [(f'Тимм, {os.path.basename(p)[10:-4]}', words_of(PT.read_lines(p))) for p in TIMM]
    texts.append(('Naibbe (Плиний)', words_of(PT.read_lines('data/naibbe/nathist_lines.txt'))))
    texts += [(f'SachekDenis, {os.path.basename(p)[:-4]}', words_of(sd.flat(SK.read_chapters(p)))) for p in SK.GEN]
    print('\n== тексты')
    print(fmt('рукопись', M))
    res = {}
    for tag, ws in texts:
        res[tag] = measures(ws)
        print(fmt(tag, res[tag]))
    print('\n== по правилу раздела 115 (как у рукописи: A+B не ниже рукописи на 10 п. п., разброс блоков не больше рукописного, '
          'in раньше ol ≤ 2 × рукописи + 1 п. п., dy не в конце ≤ 2 × рукописи + 1 п. п.)')
    like = {}
    for tag, m in res.items():
        v = (m['cover'] >= M['cover'] - .10 and m['spread'] <= M['spread'] and m['rev'] <= 2 * M['rev'] + .01
             and m['nonterm'] <= 2 * M['nonterm'] + .01)
        like[tag] = v
        print(f'   {tag:<34} {"проходит грамматику как рукопись" if v else "не проходит"}')
    gens = [t for t in like if not t.startswith('Naibbe')]
    n = sum(like[t] for t in gens)
    print(f'\n   итог: генераторов Тимма и SachekDenis, проходящих как рукопись, — {n} из {len(gens)}; '
          + ('покрытие грамматикой рукопись от бессмыслицы НЕ отличает' if n >= 4 else
             'покрытие грамматикой отличает рукопись от этих генераторов' if n == 0 else 'частично'))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    ok, M = gates()
    if '--gates' in args or not ok:
        sys.exit(0 if ok else 1)
    real(M)


if __name__ == '__main__':
    main()
