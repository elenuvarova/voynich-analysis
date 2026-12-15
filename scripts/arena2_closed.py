"""Section 156, the sealed closed score: kept outside the repository until the finalists are fixed; its sha256 is in the
pre-registration.
  N1 recency (98): internal words; R(Delta = 1) - 1 within x0.5-2 of the manuscript and the half-fade bin the same or a
     neighbouring one
  N2 size of the page's help (151): G at r = 0 within x0.5-2 of the manuscript in all four cells
  N3 word order beyond the edge glyph (59a): the excess of word MI (one glyph kept on each side, similar pairs out)
     within x0.5-2 of the manuscript
  N4 entropy of a sign given two previous signs, within 0.15 bit of the manuscript
usage: PYTHONPATH unused; python3 -I arena2_closed.py REPO --gates | REPO FILE [--enc] [--seed N]"""
import multiprocessing  # noqa: F401
import contextlib
import io
import math
import os
import random
import sys
from collections import Counter

REPO = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
sys.path.insert(0, os.path.join(REPO, 'scripts'))
import arena as A
import recency_scale as RS
import word_order as WO


def h3(ws):
    seq = []
    for w in ws:
        seq += ['#'] + list(w)
    c3 = Counter(zip(seq, seq[1:], seq[2:]))
    c2 = Counter(zip(seq, seq[1:-1]))
    n = len(seq) - 2
    return -sum(v / n * math.log2(v / c2[a, b]) for (a, b, _), v in c3.items())


def closed(text, shape):
    _, pages, langs, secs, L = A.views(text, shape)
    flat = [[w for l in p for w in l] for p in pages]
    r = RS.ratios(RS.count(pages, list(zip(secs, langs))))
    rows = A.PS.score_text(flat, langs, groups=secs)
    with contextlib.redirect_stdout(io.StringIO()):
        o = WO.analyse('x', WO.Corpus([dict(words=l['words'], page=l['page'], lang=l['lang'], seps=['.'] * len(l['words']))
                                       for l in L]), 1)
    return dict(N1=(r[('R', 0)], RS.half_fade(r)), N2={k: A.PS.summarise(v, A.PS.SEED)[1][0][0] for k, v in rows.items()},
                N3=o['inside', 1, 0][0], N4=h3([w for p in flat for w in p]))


def inside(x, m):
    return m > 0 and 0.5 <= x / m <= 2


def misses(c, m):
    out = []
    if c['N1'][1] is None or not inside(c['N1'][0] - 1, m['N1'][0] - 1) or abs(c['N1'][1] - m['N1'][1]) > 1:
        out.append('N1 давность')
    if sorted(c['N2']) != sorted(m['N2']) or not all(inside(c['N2'][k], m['N2'][k]) for k in m['N2']):
        out.append('N2 величина помощи страницы')
    if not inside(c['N3'], m['N3']):
        out.append('N3 порядок слов сверх крайнего знака')
    if not abs(c['N4'] - m['N4']) <= 0.15:
        out.append('N4 h3')
    return out


def show(tag, c, m):
    ms = misses(c, m)
    print(f'{tag}: закрытый {4 - len(ms)} из 4' + (f'; не выполнено: {", ".join(ms)}' if ms else ''))
    print(f'  N1 R(1) {c["N1"][0]:.3f}, полугашение {c["N1"][1]}; N2 ' + ', '.join(
        f'{k[0]} {k[1]} {v:+.2f}' for k, v in sorted(c['N2'].items())) + f'; N3 {c["N3"]:+.4f}; N4 {c["N4"]:.3f}', flush=True)
    return ms


def gates():
    shape, text = A.manuscript()
    m = closed(text, shape)
    show('G1 рукопись', m, m)
    rng = random.Random(156001)
    a = []   # words shuffled inside every line
    for p in text:
        a.append([[rng.sample(l, len(l)) for l in par] for par in p])
    show('G2 слова перемешаны внутри строк (ждём провал N3)', closed(a, shape), m)
    b = []   # words shuffled inside every page
    for p in text:
        ws = [w for par in p for l in par for w in l]
        rng.shuffle(ws)
        it = iter(ws)
        b.append([[[next(it) for _ in l] for l in par] for par in p])
    show('G3 слова перемешаны внутри страниц (ждём провал N3)', closed(b, shape), m)
    by = {}
    for p, s in zip(text, shape):
        by.setdefault(s['lang'], []).extend(w for par in p for l in par for w in l)
    for v in by.values():
        rng.shuffle(v)
    its = {k: iter(v) for k, v in by.items()}
    c = [[[[next(its[s['lang']]) for _ in l] for l in par] for par in p] for p, s in zip(text, shape)]
    show('G4 слова перемешаны по языку (ждём провал N1, N2, N3)', closed(c, shape), m)


if __name__ == '__main__':
    os.chdir(REPO)
    if '--gates' in sys.argv:
        gates()
    else:
        shape, text = A.manuscript()
        m = closed(text, shape)
        seed = int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 1
        for fp in [a for a in sys.argv[2:] if a.endswith('.py')]:
            t, err = A.run_candidate(fp, seed, '--enc' in sys.argv)
            if err:
                print(f'{fp}: {err}')
            else:
                show(f'{fp}, зерно {seed}', closed(t, shape), m)
