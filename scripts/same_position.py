"""Section 54. Is a word copied from the same place of a line above (Timm's 'position' mechanism)?

Pairs of lines of one page at distance k = 1, 2, both lines with 5+ words. Inner places: 2nd and 3rd word from the
start (s1, s2) and from the end (e2 = penultimate, e3); first and last words are left out (own forms). Likeness: the
two words equal or one sign apart (voy.ed1), both 3+ signs. Place excess = likeness at the same place minus likeness
at the neighbouring place (s1-s2, e2-e3), percentage points. Null: inner words (all but first and last) shuffled
inside each line, 200 times. Rule: copying from the same place if the excess at k = 1 is above 95 % of the
permutations and >= 1 point; none if not above 95 % or < 0.5; between: weak.
Known-answer: Timm generator with sourceChooser=position; manuscript lines with a planted copy (p 0.15 of
neighbouring line pairs); manuscript lines with inner words shuffled. Comparisons: other generator modes, German
prose. The manuscript runs only with --real.
usage: python3 -I scripts/same_position.py [--real]"""
import os
import random
import sys
import unicodedata
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagerates_timm as PT
import period_ms as pm
import voy

LABELS = ('s1', 's2', 'e3', 'e2')
NEIGH = [('s1', 's2'), ('s2', 's1'), ('e2', 'e3'), ('e3', 'e2')]
G = 'data/gibberish/'


def like(a, b):
    return len(a) >= 3 and len(b) >= 3 and (a == b or voy.ed1(a, b))


def labels(ws):
    n = len(ws)
    return {'s1': ws[1], 's2': ws[2], 'e3': ws[n - 3], 'e2': ws[n - 2]} if n >= 5 else None


def voynich_pages():
    pages = defaultdict(list)
    for l in voy.lines(voy.load('data/pages.json')):
        pages[l['page']].append(l['words'])
    return list(pages.values())


def timm_pages(path):
    ls = PT.read_lines(G + path)
    return [ls[i:i + PT.PER_PAGE] for i in range(0, len(ls), PT.PER_PAGE)]


def german_pages(path):
    head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    def norm(u):
        u = unicodedata.normalize('NFD', u.lower().replace('ſ', 's'))
        return ''.join(c for c in u if c.isalpha() and not unicodedata.combining(c))
    return [[[w for w in (norm(u) for u, _ in l) if w] for l in p['lines']] for p in pages]


def excess(pages, k):
    same = [0, 0]
    nb = [0, 0]
    for pg in pages:
        L = [labels(ws) for ws in pg]
        for i in range(len(L) - k):
            a, b = L[i], L[i + k]
            if not a or not b:
                continue
            for x in LABELS:
                same[0] += like(a[x], b[x]); same[1] += 1
            for x, y in NEIGH:
                nb[0] += like(a[x], b[y]); nb[1] += 1
    if not same[1]:
        return None, 0, 0, 0
    s, c = same[0] / same[1], nb[0] / nb[1]
    return 100 * (s - c), 100 * s, 100 * c, same[1] // 4


def shuffle_inner(pages, rng):
    out = []
    for pg in pages:
        npg = []
        for ws in pg:
            ws = list(ws)
            if len(ws) > 3:
                mid = ws[1:-1]
                rng.shuffle(mid)
                ws = [ws[0]] + mid + [ws[-1]]
            npg.append(ws)
        out.append(npg)
    return out


def test(pages, n_perm=200, seed=5401):
    rng = random.Random(seed)
    res = {}
    for k in (1, 2):
        obs = excess(pages, k)
        null = sorted(excess(shuffle_inner(pages, rng), k)[0] for _ in range(n_perm))
        ex = obs[0] - sum(null) / len(null)
        res[k] = (ex, obs[0] > null[int(.95 * len(null)) - 1], obs[1], obs[2], obs[3])
    return res


def verdict(r):
    ex, sig = r[1][0], r[1][1]
    if sig and ex >= 1:
        return 'копирование с того же места есть'
    if not sig or ex < .5:
        return 'нет'
    return 'слабое'


def show(label, pages, n_perm):
    r = test(pages, n_perm)
    print(f'   {label:40s} ' + '  '.join(
        f'k={k}: {r[k][0]:+5.2f}{"*" if r[k][1] else " "} (то же место {r[k][2]:4.1f} %, соседнее {r[k][3]:4.1f} %, '
        f'пар {r[k][4]})' for k in (1, 2)) + f'  -> {verdict(r)}')


def planted(pages, p=.15, seed=5402):
    rng = random.Random(seed)
    vocab = sorted({w for pg in pages for ws in pg for w in ws if len(w) >= 3})
    by_len = defaultdict(list)
    for w in vocab:
        by_len[len(w)].append(w)
    out = []
    for pg in pages:
        pg = [list(ws) for ws in pg]
        for i in range(len(pg) - 1):
            a, b = labels(pg[i]), labels(pg[i + 1])
            if a and b and rng.random() < p:
                x = rng.choice(LABELS)
                w = a[x]
                cand = [v for n in (len(w) - 1, len(w), len(w) + 1) for v in by_len[n] if voy.ed1(w, v)]
                if cand:
                    n = len(pg[i + 1])
                    j = {'s1': 1, 's2': 2, 'e3': n - 3, 'e2': n - 2}[x]
                    pg[i + 1][j] = rng.choice(cand)
        out.append(pg)
    return out


def main():
    args = sys.argv[1:]
    print('избыток места, п. п. (* — выше 95 % перестановок): похожих пар на том же месте минус на соседнем')
    V = voynich_pages()
    print('\n== проверка на известном ответе')
    for s in (19, 55, 7):
        show(f'Тимм, sourceChooser=position, зерно {s}', timm_pages(f'timm_pos_4200_s{s}.txt'), 100)
    show('рукопись, заложено копирование 0,15', planted(V), 100)
    show('рукопись, внутренние слова перемешаны', shuffle_inner(V, random.Random(5403)), 100)
    print('\n== для сравнения')
    for f in ('timm_4200_s19', 'timm_sheet_4200_s19', 'timm_sheet_voynich_4200_s19'):
        show(f, timm_pages(f + '.txt'), 100)
    for path in pm.POOL[:6]:
        show(path, german_pages(path), 100)
    if '--real' in args:
        print('\n== рукопись')
        show('рукопись Войнича', V, 200)


if __name__ == '__main__':
    main()
