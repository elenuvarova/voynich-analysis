"""Test 17. A self-citation generator in the spirit of Timm & Schinner: each word is a recent word (recency-weighted)
with 0..k small edits from a substitution table; now and then a fresh word from the book's vocabulary.
Two parameters (edit rate, fresh-word rate) are tuned on the first half of the pages to match the share of distinct
words and adjacent repeats; scored on the second half on what was NOT tuned: hapax share, edge coupling, the distance
profile and the vertical test of test 9.
usage: selfcopy.py pages.json"""
import os, sys, math, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb
import edges as ed

SUBS = [('ch', 'sh'), ('k', 't'), ('p', 'f'), ('ee', 'e'), ('o', 'a'), ('dy', 'y'), ('aiin', 'ain'), ('ol', 'or'),
        ('al', 'ar'), ('qo', 'o'), ('ey', 'y'), ('d', 's'), ('l', 'r'), ('ckh', 'cth'), ('in', 'iin'), ('od', 'ot')]


def edit(w, rng):
    opts = [(a, b) for a, b in SUBS if a in w] + [(b, a) for a, b in SUBS if b in w]
    r = rng.random()
    if r < .15 and not w.startswith('q'): return 'q' + w if w.startswith('o') else 'o' + w
    if r < .25 and len(w) > 3 and w[0] in 'qoy': return w[1:]
    if not opts: return w
    a, b = rng.choice(opts); i = [j for j in range(len(w)) if w.startswith(a, j)]
    j = rng.choice(i); return w[:j] + b + w[j + len(a):]


def generate(shape, vocab, lam, fresh, rng, window=30):
    """shape: pages → lines → word count. Returns pages → lines → words."""
    words, wts = zip(*vocab.items()); out = []
    for page in shape:
        hist = []; pg = []
        for n in page:
            line = []
            for _ in range(n):
                if not hist or rng.random() < fresh:
                    w = rng.choices(words, wts)[0]
                else:
                    k = min(len(hist), window); d = rng.randint(1, k)
                    w = hist[-d]
                    for _ in range(sum(1 for _ in range(8) if rng.random() < lam / 8)): w = edit(w, rng)
                line.append(w); hist.append(w)
            pg.append(line)
        out.append(pg)
    return out


def flat(pages): return [w for p in pages for l in p for w in l if w is not None]


def summary(pages, rng):
    ws = flat(pages); f = voy.fingerprint(ws)
    n, m, m0, sd, h = ed.edge([l for p in pages for l in p if len(l) >= 2 and None not in l], rng, k=5)
    pe = nb.page_expect(pages); prof = {}
    for d in (1, 2, 10, 30):
        a = nb.along(pages, d)
        prof[d] = (sum(x[0] for x in a) / max(1e-9, sum(x[2] * q[0] for x, q in zip(a, pe))),
                   sum(x[1] for x in a) / max(1e-9, sum(x[2] * q[1] for x, q in zip(a, pe))))
    v = nb.vertical(pages, 1, True); A = [sum(x[i] for x in v) for i in range(6)]
    vert = (A[1] / A[2]) / (A[4] / A[5]) if A[2] and A[5] and A[4] else float('nan')
    return f, (m - m0), prof, vert


def show(name, s):
    f, e, prof, vert = s
    print(f"  {name:30s}{f['ttr']:7.1%}{f['reps']:7.1f}{f['hapax']:8.0%}{e:8.3f}"
          + ''.join(f"{prof[d][0]:6.2f}{prof[d][1]:6.2f}" for d in (1, 2, 10, 30)) + f"{vert:8.2f}")


if __name__ == '__main__':
    rng = random.Random(17)
    V, sec = nb.voynich(sys.argv[1])
    clean = [[[w for w in l if w is not None] for l in p] for p in V]
    half = len(clean) // 2; train, test = clean[:half], clean[half:]
    shape_tr = [[len(l) for l in p] for p in train]; shape_te = [[len(l) for l in p] for p in test]
    vocab = Counter(flat(train))
    tf = voy.fingerprint(flat(train)); target = (tf['ttr'], tf['reps'])
    best = None
    for lam in (.5, 1.0, 1.5, 2.0, 3.0, 4.0):
        for fresh in (.05, .1, .2, .3, .45, .6, .75):
            g = flat(generate(shape_tr, vocab, lam, fresh, random.Random(1)))
            f = voy.fingerprint(g)
            loss = ((f['ttr'] - target[0]) / target[0]) ** 2 + ((f['reps'] - target[1]) / target[1]) ** 2
            if best is None or loss < best[0]: best = (loss, lam, fresh, f['ttr'], f['reps'])
    print(f"подбор на первой половине: правок на слово λ={best[1]}, свежих слов {best[2]:.0%};"
          f" доля разных {best[3]:.1%} (цель {target[0]:.1%}), повторы {best[4]:.1f} (цель {target[1]:.1f})")
    print(f"\nпроверка на второй половине ({sum(map(len, test))} строк)")
    print(f"  {'текст':30s}{'разных':>7s}{'повт':>7s}{'гапакс':>8s}{'стык':>8s}" + ''.join(f"{'d=' + str(d) + ' =':>6s}{'±1':>6s}" for d in (1, 2, 10, 30)) + f"{'сверху':>8s}")
    show('Войнич, вторая половина', summary(test, rng))
    for seed in (2, 3):
        show(f'самокопирование (зерно {seed})', summary(generate(shape_te, Counter(flat(test)), best[1], best[2], random.Random(seed)), rng))
    print("\n(«d=… =» и «±1» — одинаковые и «±1 знак» пары относительно словаря страницы, как в тесте 9; «стык» — избыток связи"
          " конца слова с началом следующего, бит; «сверху» — ±1 со словом сверху против остальных слов строки выше)")
