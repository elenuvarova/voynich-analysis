"""Section 114. Coupling of word halves beyond the boundary signs, against shuffling words inside lines.

Section 113: the author's Delta I_cond (Boundary Collapse Test, run_bct, 'midpoint' split, imported unchanged from
data/bc/repo) gives the manuscript the same value when its word order inside lines is destroyed (+17.4, z 3.6), so its
permutation null (inside strata of boundary signs) does not remove line-level similarity of words. Here the null is
the text itself with words shuffled inside every line, K times (seeds SEED + k):
  excess E = Delta I(text) - mean Delta I(shuffled), z = E / SD of the shuffled values.
Bootstrap of run_bct is off for the shuffled copies (n_sub = 0); everything else is the author's.
Texts as in section 113 (cut to 22,000 words): the manuscript (our paragraph text, all; A and B by the author's
parser), section-64 languages, Dante, Caesar, German prose, Timm, Naibbe, SachekDenis.
Gates: G1 a text with no order inside lines (the manuscript shuffled once inside lines, then measured as a text)
gives |z| <= 2; G2 the coupling planted beyond the boundary signs in section 113 is seen on the manuscript at p = 0.3
with z > 3 (and p = 0.1 is printed); G3 the null is stable: two disjoint sets of K/2 shuffles give means within 3 mbit.
Rule and expectations: findings.md, section 114, written after the gates and before any text number.
usage: python3 -I scripts/bct_line.py --gates | --real"""
import multiprocessing  # noqa: F401
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bct as T

B = T.B
SEED = 11401
K = 20
WORKERS = 12


def di(lines, eva, n_sub=0):
    r = B.run_bct(lines, B.split_midpoint, '', is_eva=eva, n_sub=n_sub)
    return r['delta_I_cond_mbit'] if r.get('status') == 'OK' else float('nan'), r


def shuffled(lines, seed):
    rng = random.Random(seed)
    out = []
    for l in lines:
        l = list(l); rng.shuffle(l); out.append(l)
    return out


def _null(args):
    lines, eva, k = args
    return di(shuffled(lines, SEED + k), eva)[0]


def excess(lines, eva, pool, k0=0, k=K):
    obs, r = di(lines, eva)
    null = list(pool.map(_null, [(lines, eva, k0 + i) for i in range(k)]))
    m, sd = statistics.mean(null), statistics.stdev(null)
    return dict(obs=obs, d1=r.get('net_D1_mbit', float('nan')), null=null, m=m, sd=sd, E=obs - m,
                z=(obs - m) / sd if sd > 0 else float('nan'), ratio=(obs - m) / max(1.0, r.get('net_D1_mbit', 1.0)))


def fmt(tag, x):
    return (f'  {tag:<44} D1 {x["d1"]:+7.1f}  ΔI {x["obs"]:+6.1f}  ноль {x["m"]:+6.1f} ± {x["sd"]:4.1f}  '
            f'избыток {x["E"]:+6.1f}  z {x["z"]:+5.1f}  избыток/D1 {x["ratio"]:+5.2f}')


def gates(pool):
    ok = True
    M = T.cut_lines(T.our_manuscript())
    x = excess(shuffled(M, SEED - 1), True, pool)
    c = abs(x['z']) <= 2
    ok &= c
    print('-- G1: без порядка внутри строк\n' + ('✓' if c else '✗') + fmt('рукопись, перемешанная внутри строк', x))
    print('-- G2: заложенная связь сверх пограничных знаков')
    for p in (0.1, 0.3):
        x = excess(T.plant(M, p), True, pool)
        if p == 0.3:
            c = x['z'] > 3
            ok &= c
        print(('✓' if p == 0.3 and c else ('✗' if p == 0.3 else ' ')) + fmt(f'рукопись, заложено p {p}', x))
    a = [_null((M, True, 100 + i)) for i in range(K // 2)]
    b = [_null((M, True, 200 + i)) for i in range(K // 2)]
    c = abs(statistics.mean(a) - statistics.mean(b)) <= 3
    ok &= c
    print(f'-- G3: устойчивость нуля\n{"✓" if c else "✗"}  два набора по {K // 2}: {statistics.mean(a):+.1f} и '
          f'{statistics.mean(b):+.1f} мбит')
    print(f'\nворота {"пройдены" if ok else "НЕ пройдены"}')
    return ok


def real(pool):
    print('\n== рукопись')
    V = B.parse_ivtff_voynich('data/ZL3b-n.txt')
    res = {}
    for tag, lines in (('рукопись, наш разбор, абзацы', T.cut_lines(T.our_manuscript())),
                       ('рукопись A, разбор автора', V['Voynich_A_T3']), ('рукопись B, разбор автора', V['Voynich_B_T3'])):
        res[tag] = excess(lines, True, pool)
        print(fmt(tag, res[tag]))
    print(f'\n== тексты (по {T.N} слов)')
    for tag, lines, eva in T.texts():
        res[tag] = excess(T.cut_lines([l for l in lines if l]), eva, pool)
        print(fmt(tag, res[tag]))
    verdict = lambda x: 'есть' if x['z'] > 3 else ('нет' if abs(x['z']) <= 2 else 'не решено')
    print('\n== по правилу раздела 114 (есть: z > 3; нет: |z| ≤ 2; иначе не решено)')
    for tag, x in res.items():
        print(f'   {tag:<44} {verdict(x)}')
    ms = [verdict(res[t]) for t in ('рукопись, наш разбор, абзацы', 'рукопись A, разбор автора', 'рукопись B, разбор автора')]
    langs = [verdict(res[t]) for t in T.LANG]
    print(f'\n   рукопись: {", ".join(ms)}; языки с записанным стыком: {", ".join(langs)}')
    sep = ms[0] == 'нет' and all(v == 'есть' for v in langs)
    print('   итог: ' + ('мера с нулём строки отделяет рукопись от языков с записанным стыком' if sep
                         else 'мера с нулём строки НЕ отделяет рукопись от языков с записанным стыком'))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    with ProcessPoolExecutor(WORKERS) as pool:
        ok = gates(pool)
        if '--gates' in args or not ok:
            sys.exit(0 if ok else 1)
        real(pool)


if __name__ == '__main__':
    main()
