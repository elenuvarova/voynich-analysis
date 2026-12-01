"""Test 20. Function words and content words? How evenly each word is spread over pages.
Spread of a word = pages that contain it / pages expected to contain it if its tokens were dropped at random over the
pages of the same stratum (section + language for the manuscript), drawn without replacement:
expected = Σ_pages 1 − C(N_s − c_s, n_p) / C(N_s, n_p).
1 = even, < 1 = clumped. Reported by frequency bin: median and interquartile range, and the spread of the most frequent words.
Known answers: the manuscript shuffled inside its strata (all ≈ 1); Macer, where herb names must be the most clumped.
usage: burst.py pages.json latin.words macer.raw dante.txt decameron.txt"""
import os, sys, random, math
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb, selfcopy as scp, slotgen as sg, units as un

BINS = [(10, 19), (20, 49), (50, 149), (150, 10 ** 9)]


def spread(pages):
    """pages: list of (stratum, words). Returns word → (count, observed pages, expected pages)."""
    tot = defaultdict(Counter); size = Counter()
    for k, ws in pages: tot[k].update(ws); size[k] += len(ws)
    seen = Counter(); exp = defaultdict(float); cnt = Counter()
    for k, ws in pages:
        n = len(ws)
        for w in set(ws): seen[w] += 1
        N = size[k]
        for w, c in tot[k].items():
            # chance the page gets none of the word's c tokens when its n tokens are drawn without replacement
            none = math.exp(math.lgamma(N - c + 1) - math.lgamma(N - c - n + 1) - math.lgamma(N + 1) + math.lgamma(N - n + 1)) if N - c >= n else 0.
            exp[w] += 1 - none
    for c in tot.values(): cnt.update(c)
    return {w: (cnt[w], seen[w], exp[w]) for w in cnt}


def q(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]


def report(name, pages, show=0):
    s = spread(pages); out = f"  {name:38s}{len(pages):6d}"
    for lo, hi in BINS:
        r = [o / e for w, (c, o, e) in s.items() if lo <= c <= hi and e < .9 * len(pages)]
        out += f"{q(r, .5):6.2f} [{q(r, .25):.2f}–{q(r, .75):.2f}]({len(r):4d})" if len(r) >= 10 else f"{'—':>22s}"
    top = sorted(s, key=lambda w: -s[w][0])[:20]
    rt = [s[w][1] / s[w][2] for w in top]
    out += f"{q(rt, .5):8.2f}{min(rt):6.2f}"
    print(out)
    if show:
        ok = [(w, c, o / e) for w, (c, o, e) in s.items() if c >= 20 and e < .9 * len(pages)]
        ok.sort(key=lambda t: t[2])
        print('     самые кучные: ' + ', '.join(f"{w} {r:.2f}" for w, c, r in ok[:show]))
        print('     самые ровные: ' + ', '.join(f"{w} {r:.2f}" for w, c, r in ok[-show:]))
        print('     20 самых частых: ' + ', '.join(f"{w} {s[w][1] / s[w][2]:.2f}" for w in top[:12]))
    return s


def chop(ws, per=300, key='X'):
    return [(key, ws[i:i + per]) for i in range(0, len(ws), per) if len(ws[i:i + per]) >= per // 2]


if __name__ == '__main__':
    rng = random.Random(20)
    P = voy.load(sys.argv[1]); L = voy.lines(P)
    pg = defaultdict(list); key = {}
    for l in L: pg[l['page']] += l['words']; key[l['page']] = (l['section'], l['lang'])
    V = [(key[p], ws) for p, ws in pg.items() if len(ws) >= 50]
    print(f"  {'текст':38s}{'стр.':>6s}" + ''.join(f"{f'{lo}–{hi}' if hi < 10 ** 8 else f'{lo}+':>22s}" for lo, hi in BINS)
          + f"{'20 частых':>8s}{'мин.':>6s}")
    print("  (в столбцах частот: медиана разброса [межквартильный размах] (слов))")
    report('Войнич', V, show=12)
    report('Войнич, без деления на разделы', [('X', ws) for _, ws in V])
    report('Войнич A', [x for x in V if x[0][1] == 'A'])
    report('Войнич B', [x for x in V if x[0][1] == 'B'])
    # known answer: shuffled inside the strata → everything ≈ 1
    pools = defaultdict(list)
    for k, ws in V: pools[k] += ws
    for v in pools.values(): rng.shuffle(v)
    it = {k: iter(v) for k, v in pools.items()}
    report('Войнич, перемешан внутри раздела', [(k, [next(it[k]) for _ in ws]) for k, ws in V])

    M = [('M', [w for l in p for w in l]) for p in nb.macer(sys.argv[3])[0]]
    report('Макер, главы', M, show=10)
    report('Цезарь, страницы по 300', chop(open(sys.argv[2]).read().split()[:35000]))
    D = [w for l in un.chapters(sys.argv[4], True) for w in l][:35000]
    report('Данте, страницы по 300', chop(D))
    B = [w for l in un.chapters(sys.argv[5]) if len(l) >= 5 for w in l][:35000]
    report('Боккаччо, страницы по 300', chop(B), show=8)

    # generators on the manuscript's page shapes
    shape = [[len(l['words']) for l in L if l['page'] == p] for p in pg if len(pg[p]) >= 50]
    keys = [k for k, _ in V]
    for lam, fresh, seed in [(1.5, .75, 1), (1.5, .75, 2)]:
        g = scp.generate(shape, Counter(w for _, ws in V for w in ws), lam, fresh, random.Random(seed))
        report(f'самокопирование (зерно {seed})', [(k, [w for l in p for w in l]) for k, p in zip(keys, g)])
    _, _, chain = sg.fit([w for _, ws in V for w in ws])
    gc = sg.gen_chain(chain, sum(len(ws) for _, ws in V), rng); it = iter(gc)
    report('цепочка ячеек (слова независимы)', [(k, [next(it) for _ in ws]) for k, ws in V])
