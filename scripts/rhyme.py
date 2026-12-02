"""Section 50. Do neighbouring line ends rhyme, beyond the general likeness of neighbouring words?

Pairs of lines of one page (Dante: one canto) at distance k, both lines with 2+ words. A match = the last n units of
two words are equal (n = 2 main; 1 and 3 shown). Units: Voynich — EVA glyphs (pagecov.glyphs); German and Dante —
letters, lower case, without combining marks, long s = s. Two corrections:
  (a) the same rate for far pairs (k = 5..10) removes the page's set of endings (including line-final -m);
  (b) the same for the penultimate words of the lines removes the general likeness of neighbouring words.
R_k = [last(k) - last(far)] - [penultimate(k) - penultimate(far)], percentage points. Null: line order permuted
inside each page; excess = R_k - mean of the null. Rule: rhyme if the excess at k = 1 or 2 is above 95 % of the
permutations and >= 3 points; no rhyme if at no k it is above 95 % or it is < 1.5 points; between: weak.
Known-answer texts: German verse manuscripts (section 49), Dante (terza rima: k = 2), German prose, the Timm
generator (section 38), manuscript lines with a planted rhyme. The manuscript runs only with --real.
usage: python3 -I scripts/rhyme.py [--real] [--nperm N]"""
import os
import random
import sys
import unicodedata
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dante_junction as DJ
import line_forms_de as LFD
import pagecov as pc
import pagerates_timm as PT
import period_ms as pm
import voy

NEAR = (1, 2)
FAR = range(5, 11)
N_MAIN = 2
TIMM = ['data/gibberish/timm_4200_s19.txt', 'data/gibberish/timm_4200_s55.txt', 'data/gibberish/timm_4200_s7.txt']


def letters(w):
    w = unicodedata.normalize('NFD', w.lower().replace('ſ', 's'))
    return [c for c in w if c.isalpha() and not unicodedata.combining(c)]


def entry(words):
    """A line -> (last word, penultimate word) as unit lists, or None if the line has fewer than two words."""
    ws = [w for w in words if w]
    return (ws[-1], ws[-2]) if len(ws) >= 2 else None


# ---------- texts: list of pages, a page = list of line entries ----------

def voynich_pages(path='data/pages.json', by=None):
    pages = defaultdict(list)
    keys = {}
    for l in voy.lines(voy.load(path)):
        pages[l['page']].append(entry([pc.glyphs(w) for w in l['words']]))
        keys[l['page']] = l
    if by is None:
        return list(pages.values())
    groups = defaultdict(list)
    for p, ls in pages.items():
        groups[keys[p][by]].append(ls)
    return groups


def german_pages(path):
    head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    return [[entry([letters(u) for u, _ in l]) for l in p['lines']] for p in pages]


def dante_pages(path='data/verse/dante.txt'):
    cantos = defaultdict(list)
    for cantica, canto, ws in DJ.verses(path):
        cantos[(cantica, canto)].append(entry([letters(w) for w in ws]))
    return list(cantos.values())


def timm_pages(path):
    ls = PT.read_lines(path)
    return [[entry([pc.glyphs(w) for w in l]) for l in ls[i:i + PT.PER_PAGE]] for i in range(0, len(ls), PT.PER_PAGE)]


def planted(pages, p, seed=5001, n=N_MAIN):
    """Manuscript lines: with probability p the last word of line i+1 is replaced by a manuscript word whose last n
    glyphs equal those of the last word of line i."""
    rng = random.Random(seed)
    pool = defaultdict(list)
    for pg in pages:
        for e in pg:
            if e:
                for w in e:
                    if len(w) >= n:
                        pool[tuple(w[-n:])].append(w)
    out = []
    for pg in pages:
        pg = list(pg)
        for i in range(len(pg) - 1):
            a, b = pg[i], pg[i + 1]
            if a and b and len(a[0]) >= n and rng.random() < p:
                cand = pool.get(tuple(a[0][-n:]))
                if cand:
                    pg[i + 1] = (rng.choice(cand), b[1])
        out.append(pg)
    return out


# ---------- measure ----------

def rates(pages, n):
    """-> dict k-class -> (last-word match rate, penultimate match rate); classes 1, 2, 'far'."""
    s = defaultdict(lambda: [0, 0, 0])
    for pg in pages:
        ends = [(tuple(e[0][-n:]) if len(e[0]) >= n else None, tuple(e[1][-n:]) if len(e[1]) >= n else None)
                if e else None for e in pg]
        L = len(ends)
        for i in range(L):
            a = ends[i]
            if not a:
                continue
            for k in NEAR + tuple(FAR):
                j = i + k
                if j >= L or not ends[j]:
                    continue
                b = ends[j]
                c = s[k if k in NEAR else 'far']
                c[0] += a[0] is not None and a[0] == b[0]
                c[1] += a[1] is not None and a[1] == b[1]
                c[2] += 1
    return {k: (v[0] / v[2], v[1] / v[2], v[2]) for k, v in s.items() if v[2]}


def R(r, k):
    return 100 * ((r[k][0] - r['far'][0]) - (r[k][1] - r['far'][1]))


def test(pages, n=N_MAIN, n_perm=200, seed=5002):
    obs = rates(pages, n)
    rng = random.Random(seed)
    null = {k: [] for k in NEAR}
    for _ in range(n_perm):
        sh = []
        for pg in pages:
            pg = list(pg)
            rng.shuffle(pg)
            sh.append(pg)
        r = rates(sh, n)
        for k in NEAR:
            null[k].append(R(r, k))
    out = {}
    for k in NEAR:
        nl = sorted(null[k])
        ex = R(obs, k) - sum(nl) / len(nl)
        out[k] = (ex, R(obs, k) > nl[int(.95 * len(nl)) - 1], obs[k][0], obs['far'][0], obs[k][1], obs['far'][1], obs[k][2])
    return out


def verdict(res):
    ok = [k for k in NEAR if res[k][1] and res[k][0] >= 3]
    if ok:
        return 'рифма есть (k = ' + ', '.join(map(str, ok)) + ')'
    if all(not res[k][1] or res[k][0] < 1.5 for k in NEAR):
        return 'рифмы нет'
    return 'слабая'


def show(label, pages, n_perm, extra_n=True):
    res = test(pages, N_MAIN, n_perm)
    parts = []
    for k in NEAR:
        ex, sig, lf, lfar, pk, pfar, npairs = res[k]
        parts.append(f'k={k}: {ex:+5.1f}{"*" if sig else " "} (посл {100 * lf:4.1f}/{100 * lfar:4.1f}, '
                     f'предп {100 * pk:4.1f}/{100 * pfar:4.1f}, пар {npairs})')
    line = f'   {label:34s} ' + '  '.join(parts) + f'  -> {verdict(res)}'
    if extra_n:
        rr = {m: rates(pages, m) for m in (1, 3)}
        line += '   [n=1: ' + ', '.join(f'{R(rr[1], k):+.1f}' for k in NEAR) + '; n=3: ' + \
                ', '.join(f'{R(rr[3], k):+.1f}' for k in NEAR) + ']'
    print(line)
    return res


def main():
    args = sys.argv[1:]
    n_perm = int(args[args.index('--nperm') + 1]) if '--nperm' in args else 200
    kn = min(n_perm, 100)
    print('избыток рифмы R_k, п. п. (* — выше 95 % перестановок); в скобках — доля совпадений последних слов '
          'при k / далеко и предпоследних при k / далеко, %; n = 2 последних знака')
    print('\n== проверка на известном ответе')
    print(' немецкие стихотворные рукописи (раздел 49)')
    for path in LFD.VERSE:
        show(path, german_pages(path), kn)
    print(' Данте, терцины (песнь = страница)')
    show('Данте', dante_pages(), kn)
    print(' немецкая проза (раздел 48)')
    for path in pm.POOL:
        show(path, german_pages(path), kn)
    print(' генератор Тимма (раздел 38)')
    for path in TIMM:
        show(os.path.basename(path), timm_pages(path), kn)
    print(' строки рукописи с заложенной рифмой')
    V = voynich_pages()
    for p in (.15, .3):
        show(f'заложено {p}', planted(V, p), kn, extra_n=False)
    if '--real' in args:
        print('\n== рукопись')
        show('рукопись Войнича', V, n_perm)
        print(' по писцам (Дэвис)')
        for h, pg in sorted(voynich_pages(by='hand').items(), key=lambda x: str(x[0])):
            show(f'писец {h}', pg, n_perm)
        print(' по разделам')
        for s_, pg in sorted(voynich_pages(by='section').items(), key=lambda x: str(x[0])):
            show(f'раздел {voy.SECTIONS.get(s_, s_)}', pg, n_perm)


if __name__ == '__main__':
    main()
