"""Section 98: the scale of recency - over how many lines the similarity of words one sign apart fades, whether it crosses
pages, and whether the section-27 and -28 models fade on the same scale.

Section 97: inside a line and across a line break at the same distance words are equally alike (D = 0.95), so the
line step of section 95 is distance. Left open: the closest pairs (d = 1-2), and the scale of the fading.
All counts use internal words (first and last word of every line left out: their own forms, sections 11, 46, 97).
  W  inside a line: one-sign pairs (voy.near) at d = 1, d = 2 and d = 3-6, each over d = 3-6 (exact counts)
  R  between lines Delta lines apart on the same page, Delta in bins 1, 2, 3-5, 6-10, 11-20, 21+ (all line pairs,
     exact counts), and between pages: the next page of the same language in book order, pages 2-5 ahead, the same
     section further away; each rate over the baseline: 5 random lines of other pages of the same language per line
     (seed SEED + 9801). 95 % intervals by resampling pages (500, SEED + 9820) for the manuscript.
  arm 1  the manuscript, whole book
  arm 2  both halves (as sections 96-97): the manuscript half, the section-27 model and the section-28 model (both
         additions, its fitted points), 10 seeds 200-209; W and R within a page
Rule: the closest pairs carry no similarity beyond the line if W(d = 1) and W(d = 2) are within 0.9-1.1 with intervals
containing 1. The half-fade scale is the first Delta bin where the excess R - 1 falls below half the excess at Delta = 1.
A model fades on the manuscript's scale if, on both halves, its half-fade bin is the manuscript's or a neighbouring one
and its excess at Delta = 1 is within x0.5-2 of the manuscript's.
Gates: G1 the generators are those of section 97 (the full section-27 model generates the text of line_set.generate);
G2 known answer (seed SEED + 9831): a stream with recency over 120 words (each word, with probability .5, one edit
of a fresh word among the last 120, so families cannot travel further by copies of copies) cut into lines of 8 and
pages of 29 lines (250 pages) gives R(Delta = 1) > R(6-10) > 1.1, R(21+) 0.85-1.15 and pages 2-5 ahead 0.9-1.1; the same text with words shuffled inside each page gives every same-page bin within 0.9-1.1 of the page mean;
a stream with recency over 1-3 words gives W(d = 1) > 1.2; G3 baseline sanity: other pages of the same section and
language against the baseline on the manuscript 1.0-1.4 (section 95: section step x1.14).
usage: python3 -I scripts/recency_scale.py data/pages.json --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_or_distance as LOD
import line_set as LS
import narrow_rule as NR
import voy

BINS = [(1, 1), (2, 2), (3, 5), (6, 10), (11, 20), (21, 99)]
BIN_NAMES = ['1', '2', '3–5', '6–10', '11–20', '21+']
PAGE_LV = ['следующая страница', 'через 2–5 страниц', 'тот же раздел, дальше']
PARTNERS = 5
N_BOOT = 500
SEED_BASE = NR.SEED + 9801
SEED_BOOT = NR.SEED + 9820
SEED_PLANT = NR.SEED + 9831
SEEDS_TEST = 10
S28 = LS.S28


# ---------- counting ----------

def inner(l):
    return l[1:-1]


def bin_of(delta):
    for k, (a, b) in enumerate(BINS):
        if a <= delta <= b:
            return k
    return None


def pairs(a, b):
    n = 0
    for x in a:
        for y in b:
            n += voy.near(x, y)
    return n, len(a) * len(b)


def count(pages, keys, cross_pages=False):
    """pages: list of pages (lists of lines); keys: (section, lang) per page.
    -> per page index: Counter-like dict {name: [near, pairs]}."""
    acc = [defaultdict(lambda: [0, 0]) for _ in pages]
    ins = [[inner(l) for l in p] for p in pages]
    for pi, p in enumerate(ins):
        a = acc[pi]
        for l in p:
            for d in range(1, len(l)):
                tag = 'W1' if d == 1 else 'W2' if d == 2 else 'W3' if d <= 6 else None
                if tag is None:
                    continue
                for i in range(len(l) - d):
                    a[tag][1] += 1
                    a[tag][0] += voy.near(l[i], l[i + d])
        for i in range(len(p)):
            for j in range(i + 1, len(p)):
                k = bin_of(j - i)
                if k is None or not p[i] or not p[j]:
                    continue
                n, m = pairs(p[i], p[j])
                a[('R', k)][0] += n
                a[('R', k)][1] += m
    by_lang = defaultdict(list)
    for pi, k in enumerate(keys):
        by_lang[k[1]].append(pi)
    rng = random.Random(SEED_BASE)
    for pi, p in enumerate(ins):
        cand = [q for q in by_lang[keys[pi][1]] if q != pi]
        if not cand:
            continue
        for l in p:
            if not l:
                continue
            for _ in range(PARTNERS):
                for _ in range(50):
                    q = cand[rng.randrange(len(cand))]
                    if ins[q]:
                        break
                ln = ins[q][rng.randrange(len(ins[q]))]
                n, m = pairs(l, ln)
                acc[pi]['base'][0] += n
                acc[pi]['base'][1] += m
    if cross_pages:
        for pi, p in enumerate(ins):
            same = [q for q in by_lang[keys[pi][1]] if q > pi]
            for q in same:
                ahead = sum(1 for r in same if r <= q)
                if ahead == 1:
                    tag = PAGE_LV[0]
                elif ahead <= 5:
                    tag = PAGE_LV[1]
                elif keys[q][0] == keys[pi][0]:
                    tag = PAGE_LV[2]
                else:
                    continue
                if tag == PAGE_LV[2]:
                    lines_q = [ins[q][rng.randrange(len(ins[q]))] for _ in range(3)] if ins[q] else []
                    lines_p = [p[rng.randrange(len(p))] for _ in range(3)] if p else []
                    for a_, b_ in zip(lines_p, lines_q):
                        n, m = pairs(a_, b_)
                        acc[pi][tag][0] += n
                        acc[pi][tag][1] += m
                    continue
                for a_ in p:
                    for b_ in ins[q]:
                        n, m = pairs(a_, b_)
                        acc[pi][tag][0] += n
                        acc[pi][tag][1] += m
    return acc


def rate(acc, key, idx=None):
    idx = range(len(acc)) if idx is None else idx
    n = sum(acc[i][key][0] for i in idx if key in acc[i])
    m = sum(acc[i][key][1] for i in idx if key in acc[i])
    return n / m if m else float('nan')


def ratios(acc, idx=None, cross=False):
    base = rate(acc, 'base', idx)
    w3 = rate(acc, 'W3', idx)
    out = {'W1': rate(acc, 'W1', idx) / w3, 'W2': rate(acc, 'W2', idx) / w3}
    for k in range(len(BINS)):
        out[('R', k)] = rate(acc, ('R', k), idx) / base
    if cross:
        for t in PAGE_LV:
            out[t] = rate(acc, t, idx) / base
    return out


def boot(acc, cross=False):
    rng = random.Random(SEED_BOOT)
    n = len(acc)
    draws = [ratios(acc, [rng.randrange(n) for _ in range(n)], cross) for _ in range(N_BOOT)]
    ci = {}
    for k in draws[0]:
        xs = sorted(d[k] for d in draws)
        ci[k] = (xs[int(.025 * N_BOOT)], xs[int(.975 * N_BOOT) - 1])
    return ci


def half_fade(r):
    ex1 = r[('R', 0)] - 1
    if ex1 <= 0:
        return None
    for k in range(1, len(BINS)):
        if r[('R', k)] - 1 < ex1 / 2:
            return k
    return len(BINS)


# ---------- generation ----------

_H = None


def _job(a):
    kind, fi, seed = a
    H = _H
    if kind == 27:
        pages = LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(seed))
    else:
        q, w = S28[LS.NAMES[fi]]
        pages = LS.gen(H, q, w, (0., 1, .5), seed)
    return ratios(count(pages, H['keys']))


def pmap(H, jobs):
    global _H
    _H = H
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as p:
        return p.map(_job, jobs)


# ---------- gates ----------

def stream_pages(rng, back):
    letters = 'bcdfghjklm'
    vocab = sorted({''.join(rng.choice(letters) for _ in range(rng.choice((4, 5, 6)))) for _ in range(8000)})

    def mutate(w):
        i = rng.randrange(len(w))
        return w[:i] + rng.choice(letters) + w[i + 1:]
    st, fresh = [], []
    for _ in range(250 * 29 * 8):
        src = [k for k in fresh if k >= len(st) - back]
        if src and rng.random() < .5:
            st.append(mutate(st[src[rng.randrange(len(src))]]))     # copies only of fresh words in the window
        else:
            fresh.append(len(st))
            st.append(rng.choice(vocab))
    lines = [st[i:i + 8] for i in range(0, len(st), 8)]
    return [lines[i:i + 29] for i in range(0, len(lines), 29)]


def g2():
    rng = random.Random(SEED_PLANT)
    pg = stream_pages(rng, 120)
    keys = [('s', 'x')] * len(pg)
    r = ratios(count(pg, keys, cross_pages=True), cross=True)
    sh = []
    for p in pg:
        ws = [w for l in p for w in l]
        rng.shuffle(ws)
        it = iter(ws)
        sh.append([[next(it) for _ in l] for l in p])
    rs = ratios(count(sh, keys))
    mean_same = statistics.mean(rs[('R', k)] for k in range(len(BINS)))
    flat = all(0.9 <= rs[('R', k)] / mean_same <= 1.1 for k in range(len(BINS)))
    pw = stream_pages(random.Random(SEED_PLANT + 1), 3)
    rw = ratios(count(pw, [('s', 'x')] * len(pw)))
    ok = (r[('R', 0)] > r[('R', 3)] > 1.1 and 0.85 <= r[('R', 5)] <= 1.15 and 0.9 <= r[PAGE_LV[1]] <= 1.1 and flat
          and rw['W1'] > 1.2)
    print(f'G2 known answer: recency over 120 words R(1) {r[("R", 0)]:.2f} > R(6-10) {r[("R", 3)]:.2f} > 1.1, R(21+) '
          f'{r[("R", 5)]:.2f} (0.85-1.15), pages 2-5 ahead {r[PAGE_LV[1]]:.2f} (0.9-1.1); shuffled inside pages: bins / mean '
          + ' '.join(f'{rs[("R", k)] / mean_same:.2f}' for k in range(len(BINS)))
          + f' (all 0.9-1.1); recency over 1-3 words W(d=1) {rw["W1"]:.2f} (> 1.2): ' + ('passed' if ok else 'FAILED'))
    return ok


def g1(P):
    L, halves = LOD.halves_of(P)
    H = LOD.test_setup(L, halves, 0, 1)
    ok = all(LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(200 + s))
             == LS.gen(H, LS.Q0, LS.W0, (0., 1, .5), 200 + s) for s in range(3))
    print('G1 the section-27 generator = line_set.generate (3 seeds): ' + ('passed' if ok else 'FAILED'))
    return ok


def ms_pages():
    pages, keys = LOD.ms_whole()
    return pages, keys


def g3(acc_keys):
    acc, keys = acc_keys
    r = ratios(acc, cross=True)
    v = r[PAGE_LV[2]]
    ok = 1.0 <= v <= 1.4
    print(f'G3 same section further away / baseline on the manuscript {v:.3f} (1.0-1.4): ' + ('passed' if ok else 'FAILED'))
    return ok


def gates(P, full=True):
    ok = g2()
    if full:
        ok &= g1(P)
        pages, keys = ms_pages()
        ok &= g3((count(pages, keys, cross_pages=True), keys))
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arms ----------

def fmt_row(tag, r, ci=None, cross=False):
    keys = ['W1', 'W2'] + [('R', k) for k in range(len(BINS))] + (PAGE_LV if cross else [])
    s = f'  {tag:<26} ' + ' '.join(f'{r[k]:6.3f}' for k in keys)
    hf = half_fade(r)
    s += f'   половина избытка к Δ = {BIN_NAMES[hf] if hf is not None and hf < len(BINS) else "не гаснет" if hf else "—"}'
    if ci:
        s += '\n  ' + ' ' * 27 + ' '.join(f'[{ci[k][0]:.2f}–{ci[k][1]:.2f}]'[:6].rjust(6) for k in keys)
    return s


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith('--'):
        print(__doc__)
        return
    P = voy.load(args[0])
    if '--selftest' in args:
        sys.exit(0 if gates(P, full=False) else 1)
    if not gates(P, full=True):
        sys.exit(1)
    if '--gates' in args:
        return

    print('\n== Плечо 1. Вся рукопись (внутренние слова)')
    pages, keys = ms_pages()
    acc = count(pages, keys, cross_pages=True)
    r = ratios(acc, cross=True)
    ci = boot(acc, cross=True)
    names = ['W d=1', 'W d=2'] + [f'R Δ={b}' for b in BIN_NAMES] + PAGE_LV
    allk = ['W1', 'W2'] + [('R', k) for k in range(len(BINS))] + PAGE_LV
    for nm, k in zip(names, allk):
        print(f'  {nm:<26} {r[k]:6.3f}  [{ci[k][0]:.3f}–{ci[k][1]:.3f}]')
    hf = half_fade(r)
    print(f'  половина избытка Δ = 1 теряется к Δ = {BIN_NAMES[hf] if hf is not None and hf < len(BINS) else hf}')
    print(f'  пар «±1» внутри строки при d = 1 / 2 / 3–6: {sum(a["W1"][0] for a in acc)} / {sum(a["W2"][0] for a in acc)} / '
          f'{sum(a["W3"][0] for a in acc)}')

    print('\n== Плечо 2. Половины: рукопись и модели (внутри страницы; 10 зёрен)')
    head = '  ' + ' ' * 27 + ' '.join(f'{x:>6}' for x in ['W1', 'W2'] + BIN_NAMES)
    L, halves = LOD.halves_of(P)
    for fi, ti in ((0, 1), (1, 0)):
        H = LOD.test_setup(L, halves, fi, ti)
        print(f'\n  -- параметры и цепочка с «{LS.NAMES[fi]}», проверка на «{LS.NAMES[ti]}»')
        print(head)
        ms = ratios(count(H['real'], H['keys']))
        print(fmt_row('рукопись', ms))
        for kind, tag in ((27, 'модель раздела 27'), (28, 'модель раздела 28')):
            vs = pmap(H, [(kind, fi, 200 + s) for s in range(SEEDS_TEST)])
            v = {k: statistics.mean(x[k] for x in vs) for k in vs[0]}
            sd = statistics.pstdev(x[('R', 0)] for x in vs)
            ok_scale = (half_fade(v) is not None and half_fade(ms) is not None and abs(half_fade(v) - half_fade(ms)) <= 1)
            ex = (v[('R', 0)] - 1) / (ms[('R', 0)] - 1) if ms[('R', 0)] > 1 else float('nan')
            print(fmt_row(tag, v) + f'   (Δ=1: ±{sd:.3f} между зёрнами; избыток ×{ex:.2f} рукописного; '
                  f'масштаб {"тот же" if ok_scale else "другой"})')


if __name__ == '__main__':
    main()
