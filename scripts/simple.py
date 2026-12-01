"""Test 24. The simplest hypotheses about the text as a whole, through the measures built so far.
Plain texts (Caesar, Dante, Boccaccio, Dalimil) are transformed by one simple rule each:
  anagram   — the letters of every word sorted (the anagram reading of Hauer & Kondrak, in its strongest form);
  no vowels — vowels dropped (abjad-like writing; words that vanish are dropped);
  abbrev.   — the 20 most frequent words become one sign each, the 15 most frequent 2–3 letter endings of longer words
              become one sign each (crude medieval abbreviation);
and one generator:
  grille    — a Rugg-like table of prefixes / middles / suffixes (drawn with the manuscript's frequencies of these parts)
              read through a card with three holes in different rows; the card slides one row per word and is
              changed at every line. Table size and number of cards are chosen to match the share of distinct words,
              so the grille gets the most favourable setting.
Measures, on 34 857 words: share of distinct words, hapax share, h2, mean length, repeats and one-sign-apart neighbours
per 1000, the letter-chain control of test 10 (distinct words a 3-sign chain trained on even pages invents / real on odd),
the junction coupling over in-line shuffles, and near pairs against the page vocabulary at d = 1, 2, 10 (test 9/22).
usage: simple.py pages.json latin.words dante.txt decameron.txt dalimil.txt"""
import os, sys, re, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import units as un, synth as sy, scales as sc

N = un.N
VOW = set('aeiouy')
SIGNS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
PRE = ['qok', 'qot', 'qop', 'qo', 'ok', 'ot', 'op', 'o', 'ch', 'sh', 'cth', 'ckh', 'd', 's', 'y', 'l', 'k', 't', 'p', 'f', 'q', 'a', 'r']
SUF = ['aiin', 'ain', 'iin', 'in', 'edy', 'eedy', 'dy', 'eey', 'ey', 'hy', 'ky', 'ty', 'y', 'ol', 'or', 'al', 'ar', 'am', 'an',
       'l', 'r', 's', 'm', 'n', 'd', 'o']


# ---------- texts as pages → lines → words ----------

def paged(lines, per_page=33):
    return [lines[i:i + per_page] for i in range(0, len(lines), per_page)]


def take_pages(pages, n=N):
    out, k = [], 0
    for p in pages:
        q = []
        for l in p:
            if k >= n: break
            l = l[:n - k]; q.append(l); k += len(l)
        if q: out.append(q)
        if k >= n: break
    return out


# ---------- transformations ----------

def anagram(pages): return [[[''.join(sorted(w)) for w in l] for l in p] for p in pages]


def novowels(pages):
    return [[[x for x in (''.join(c for c in w if c not in VOW) for w in l) if x] for l in p] for p in pages]


def abbrev(pages):
    ws = [w for p in pages for l in p for w in l]
    top = {w: SIGNS[i] for i, (w, _) in enumerate(Counter(ws).most_common(20))}
    ends = Counter()
    for w in ws:
        if len(w) >= 5 and w not in top:
            ends[w[-2:]] += 1; ends[w[-3:]] += 1
    suf = sorted([e for e, _ in ends.most_common(15)], key=len, reverse=True)
    es = {e: SIGNS[20 + i] for i, e in enumerate(suf)}
    def f(w):
        if w in top: return top[w]
        if len(w) >= 5:
            for e in suf:
                if w.endswith(e): return w[:-len(e)] + es[e]
        return w
    return [[[f(w) for w in l] for l in p] for p in pages]


def split3(w):
    p = next((x for x in PRE if w.startswith(x) and len(x) < len(w)), '')
    rest = w[len(p):]
    s = next((x for x in SUF if rest.endswith(x) and len(x) <= len(rest)), '')
    return p, rest[:len(rest) - len(s)], s


def grille(shape, V, rng, rows=40, cards=6):
    """shape: pages → line lengths. Table cells are drawn from the manuscript's prefix / middle / suffix frequencies."""
    parts = [Counter(), Counter(), Counter()]
    for w in V:
        for i, x in enumerate(split3(w)): parts[i][x] += 1
    table = [[rng.choices(list(c), list(c.values()))[0] for c in parts] for _ in range(rows)]
    card = [(0, rng.randrange(1, rows), rng.randrange(1, rows)) for _ in range(cards)]
    out = []; pos = 0
    for page in shape:
        pg = []
        for n in page:
            a, b, c = rng.choice(card); line = []
            for _ in range(n):
                w = table[(pos + a) % rows][0] + table[(pos + b) % rows][1] + table[(pos + c) % rows][2]
                line.append(w or 'o'); pos += 1
            pg.append(line)
        out.append(pg)
    return out


# ---------- measures ----------

def chain_ratio(pages, rng):
    """Trained on even pages, compared with odd ones (alternating pages keep both halves alike, as in test 10)."""
    train = [w for p in pages[0::2] for l in p for w in l]; test = [w for p in pages[1::2] for l in p for w in l]
    gen = sy.letters_gen(sy.letters_fit(train), len(test), rng)
    known = set(train) | set(test)
    return len(set(gen)) / len(set(test)), sum(w in known for w in gen) / len(gen)


def row(name, pages, rng):
    ls = [l for p in pages for l in p if l]; ws = [w for l in ls for w in l]
    f = voy.fingerprint(ws); cr, ck = chain_ratio(pages, rng)
    e, h = un.excess([l for l in ls if len(l) >= 2], lambda a, b: (a[-1], b[0]), rng)
    T = sc.tokens([dict(page=i, section='X', lang='X', par=j == 0, words=l) for i, p in enumerate(pages) for j, l in enumerate(p)])
    L = sc.ladder(T, d_list=[1, 2, 10])
    pr = [sc.ratio(L[('страница', d)][0], 1, 3) for d in (1, 2, 10)]
    print(f"  {name:36s}{f['n']:7d}{f['ttr']:7.1%}{f['hapax']:7.0%}{f['h2']:6.2f}{f['mean']:6.2f}{f['reps']:6.1f}{f['near']:6.1f}"
          f"{cr:7.2f}{ck:6.0%}{e:7.3f}" + ''.join(f"{x:6.2f}" for x in pr))


if __name__ == '__main__':
    rng = random.Random(24)
    P = voy.load(sys.argv[1])
    VL = voy.lines(P); V = [w for l in VL for w in l['words']]
    vp = []; last = None
    for l in VL:
        if l['page'] != last: vp.append([]); last = l['page']
        vp[-1].append(l['words'])
    caesar = open(sys.argv[2]).read().split()
    texts = [('Цезарь', paged(un.chop([caesar]))),
             ('Данте', paged(un.chapters(sys.argv[3], True))),
             ('Боккаччо', paged(un.chop([l for l in un.chapters(sys.argv[4]) if len(l) >= 5]))),
             ('Далимил', paged(un.chapters(sys.argv[5])))]
    print(f"  {'текст':36s}{'слов':>7s}{'разных':>7s}{'гапакс':>7s}{'h2':>6s}{'длина':>6s}{'повт':>6s}{'±1':>6s}"
          f"{'цепь×':>7s}{'есть':>6s}{'стык':>7s}{'d=1':>6s}{'d=2':>6s}{'d=10':>6s}")
    row('Войнич', take_pages(vp), rng)
    for name, pages in texts:
        print()
        base = take_pages(pages)
        row(name, base, rng)
        row(f'{name}: анаграммы', anagram(base), rng)
        row(f'{name}: без гласных', take_pages(novowels(pages)), rng)
        row(f'{name}: сокращения', abbrev(base), rng)
        row(f'{name}: сокращения + без гласных', take_pages(novowels(abbrev(pages))), rng)
    print()
    shape = [[len(l) for l in p] for p in take_pages(vp)]
    # the most favourable grille: table size and number of cards chosen so that the share of distinct words matches
    target = len(set(V)) / len(V); best = None
    for rows in (100, 300, 1000, 3000):
        for cards in (10, 30, 100):
            g = [w for p in grille(shape, V, random.Random(1), rows, cards) for l in p for w in l]
            d = abs(len(set(g)) / len(g) - target)
            if best is None or d < best[0]: best = (d, rows, cards)
    print(f"  решётка: таблица {best[1]} строк, карт {best[2]} (подобрано по доле разных слов {target:.1%})")
    for seed in (1, 2):
        row(f'решётка Рагга (зерно {seed})', grille(shape, V, random.Random(seed), best[1], best[2]), rng)
    print("\n(«цепь×» — во сколько раз больше разных слов придумывает буквенная цепочка с памятью на 3 знака, чем есть на"
          " нечётных страницах (обучение на чётных), «есть» — доля её слов, которые встречаются в тексте (тест 10); «стык» — избыток связи"
          " последнего знака слова с первым знаком следующего, бит; «d=…» — пары «±1 знак» против словаря страницы)")
