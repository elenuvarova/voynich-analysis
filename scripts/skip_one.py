"""Section 99: the excess one word apart inside a line (section 98: W(d = 2) = 1.17, W(d = 1) = 1.07) - is it adjacent
long words with a short word between them?

voy.near needs both words of >= 3 signs, so two similar long words with a short word (ol, or, dy, s ...) between them
count at d = 2, not d = 1. Internal words only (first and last word of every line left out, as sections 97-98).
  W(d)      one-sign pairs at d over pairs at d = 3-6, counting only pairs of two words of >= 3 signs (section 98 counted
            all pairs; its form is kept for gate G1)
  W2 split  d = 2 pairs by the middle word: short (< 3 signs) or long, each over d = 3-6
  W'(d)     the same after deleting words of < 3 signs from every line (d counted in long words)
  E(d)      identical pairs at d over identical pairs at d = 3-6 (section 23: repeats one word apart are more frequent
            than adjacent), with the same split and the same long-word version
  kinds     the kinds of one-sign edit (scales.kind, as section 29) at d = 1 and at d = 2 (printed, not judged)
  arm 1  the manuscript, all, language A, language B; 95 % intervals by resampling pages (500, SEED + 9920)
  arm 2  control: the section-27 model on both halves (as sections 96-98, 10 seeds), every measure
Rule: the excess is adjacent long words with a short word between them if W'(1) has its 95 % interval above 1 and
W2 with a long middle word has its interval containing 1. It is not, if W2 with a long middle word has its interval
above 1. Otherwise undecided.
Gates: G1 W(1) and W(2) as section 98 (1.067, 1.166); G2 known answer (seed SEED + 9931; dense vocabulary of 3-4 signs
over 5 letters, so chance one-sign pairs are common): lines where a long word is often followed by a one-sign
variant (pairs, never chains) and short words are put between words with probability .3 give W'(1) > 1.3, W2 short
middle > 1.3 and W2 long middle 0.85-1.15; the same lines without the similarity give every measure 0.85-1.15;
G3 the section-27 generator is that of section 97.
usage: python3 -I scripts/skip_one.py data/pages.json --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_or_distance as LOD
import line_set as LS
import narrow_rule as NR
import voy
from scales import kind

N_BOOT = 500
SEED_BOOT = NR.SEED + 9920
SEED_PLANT = NR.SEED + 9931
SEEDS_TEST = 10
KEYS = ['W1', 'W2', 'W2s', 'W2l', "W'1", "W'2", 'E1', 'E2', 'E2s', 'E2l', "E'1", "E'2"]


def count_line(l, a, tag_sfx=''):
    """Add counts of one (internal) word list into a: key -> [hits, pairs]. Only pairs of two words of >= 3 signs
    (the only ones voy.near can count), so the split by the middle word does not change the make-up of the pairs."""
    n = len(l)
    for d in range(1, 7):
        for i in range(n - d):
            x, y = l[i], l[i + d]
            if d <= 2 and not tag_sfx:
                a['all' + str(d)][0] += voy.near(x, y)
                a['all' + str(d)][1] += 1
            elif d >= 3 and not tag_sfx:
                a['all3'][0] += voy.near(x, y)
                a['all3'][1] += 1
            if len(x) < 3 or len(y) < 3:
                continue
            near, same = voy.near(x, y), x == y
            if d <= 2:
                ks = [str(d)]
                if d == 2 and not tag_sfx:
                    ks.append('2s' if len(l[i + 1]) < 3 else '2l')
            else:
                ks = ['3']
            for k in ks:
                a['W' + tag_sfx + k][0] += near
                a['W' + tag_sfx + k][1] += 1
                a['E' + tag_sfx + k][0] += same
                a['E' + tag_sfx + k][1] += 1


def count(pages):
    acc = []
    for p in pages:
        a = defaultdict(lambda: [0, 0])
        for l in p:
            inn = l[1:-1]
            count_line(inn, a)
            count_line([w for w in inn if len(w) >= 3], a, "'")
        acc.append(a)
    return acc


def ratios(acc, idx=None):
    idx = range(len(acc)) if idx is None else idx

    def r(k):
        h = sum(acc[i][k][0] for i in idx)
        m = sum(acc[i][k][1] for i in idx)
        return h / m if m else float('nan')
    out = {'S1': r('all1') / r('all3'), 'S2': r('all2') / r('all3')}   # section-98 form (all pairs), for G1
    for f in ('W', 'E'):
        b, bl = r(f + '3'), r(f + "'3")
        out[f + '1'], out[f + '2'] = r(f + '1') / b, r(f + '2') / b
        out[f + '2s'], out[f + '2l'] = r(f + '2s') / b, r(f + '2l') / b
        out[f + "'1"], out[f + "'2"] = r(f + "'1") / bl, r(f + "'2") / bl
    return out


def boot(acc):
    rng = random.Random(SEED_BOOT)
    n = len(acc)
    ds = [ratios(acc, [rng.randrange(n) for _ in range(n)]) for _ in range(N_BOOT)]
    return {k: (sorted(d[k] for d in ds)[int(.025 * N_BOOT)], sorted(d[k] for d in ds)[int(.975 * N_BOOT) - 1])
            for k in KEYS}


def kinds(pages):
    out = {1: Counter(), 2: Counter()}
    for p in pages:
        for l in p:
            inn = l[1:-1]
            for d in (1, 2):
                for i in range(len(inn) - d):
                    if voy.near(inn[i], inn[i + d]):
                        out[d][kind(inn[i], inn[i + d])] += 1
    return out


# ---------- model control ----------

_H = None


def _job(seed):
    H = _H
    pages = LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(seed))
    return ratios(count(pages))


def pmap(H, jobs):
    global _H
    _H = H
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as p:
        return p.map(_job, jobs)


# ---------- gates ----------

def planted(rng, similar):
    letters = 'bcdfg'                         # a dense vocabulary: chance one-sign pairs are common
    vocab = sorted({''.join(rng.choice(letters) for _ in range(rng.choice((3, 4)))) for _ in range(3000)})
    shorts = ['a', 'o', 'ol', 'or', 'dy', 's']

    def mutate(w):
        i = rng.randrange(len(w))
        return w[:i] + rng.choice(letters) + w[i + 1:]
    pages = []
    for _ in range(200):
        pg = []
        for _ in range(20):
            longs, last_fresh = [], False
            for _ in range(7):
                if similar and last_fresh and rng.random() < .3:
                    longs.append(mutate(longs[-1]))      # a pair, never a chain: after a copy comes a fresh word
                    last_fresh = False
                else:
                    longs.append(rng.choice(vocab))
                    last_fresh = True
            line = []
            for w in longs:
                line.append(w)
                if rng.random() < .3:
                    line.append(rng.choice(shorts))
            pg.append(line)
        pages.append(pg)
    return pages


def g2():
    r1 = ratios(count(planted(random.Random(SEED_PLANT), True)))
    r0 = ratios(count(planted(random.Random(SEED_PLANT + 1), False)))
    ok1 = r1["W'1"] > 1.3 and r1['W2s'] > 1.3 and 0.85 <= r1['W2l'] <= 1.15
    ok0 = all(0.85 <= r0[k] <= 1.15 for k in ('W1', 'W2', 'W2s', 'W2l', "W'1", "W'2"))
    w1 = r1["W'1"]
    print(f"G2 known answer: planted W'(1) {w1:.2f} (> 1.3), W2 short middle "
          f"{r1['W2s']:.2f} (> 1.3), W2 long middle {r1['W2l']:.2f} (0.85-1.15); without similarity "
          + ' '.join(f'{k} {r0[k]:.2f}' for k in ('W1', 'W2', 'W2s', 'W2l', "W'1", "W'2"))
          + ' (all 0.85-1.15): ' + ('passed' if ok1 and ok0 else 'FAILED'))
    return ok1 and ok0


def g1():
    pages, _ = LOD.ms_whole()
    r = ratios(count(pages))
    got = (f'{r["S1"]:.3f}', f'{r["S2"]:.3f}')
    ok = got == ('1.067', '1.166')
    print(f'G1 W(1), W(2) as section 98: {got} (need 1.067, 1.166): ' + ('passed' if ok else 'FAILED'))
    return ok


def g3(P):
    L, halves = LOD.halves_of(P)
    H = LOD.test_setup(L, halves, 0, 1)
    ok = all(LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(200 + s))
             == LS.gen(H, LS.Q0, LS.W0, (0., 1, .5), 200 + s) for s in range(2))
    print('G3 the section-27 generator = that of section 97: ' + ('passed' if ok else 'FAILED'))
    return ok


def gates(P, full=True):
    ok = g2()
    if full:
        ok &= g1()
        ok &= g3(P)
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arms ----------

NAMES = {'W1': 'W d=1', 'W2': 'W d=2', 'W2s': 'W d=2, в середине короткое', 'W2l': 'W d=2, в середине длинное',
         "W'1": "W' d=1 (только длинные)", "W'2": "W' d=2 (только длинные)", 'E1': 'E d=1 (одинаковые)',
         'E2': 'E d=2', 'E2s': 'E d=2, в середине короткое', 'E2l': 'E d=2, в середине длинное',
         "E'1": "E' d=1 (только длинные)", "E'2": "E' d=2 (только длинные)"}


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
    pages, keys = LOD.ms_whole()
    print('\n== Плечо 1. Рукопись (внутренние слова строки)')
    sets = {'все': pages, 'язык A': [p for p, k in zip(pages, keys) if k[1] == 'A'],
            'язык B': [p for p, k in zip(pages, keys) if k[1] == 'B']}
    res = {}
    for tag, pg in sets.items():
        acc = count(pg)
        res[tag] = (ratios(acc), boot(acc), acc)
    print(f'  {"мера":<30} ' + ' '.join(f'{t:>22}' for t in sets))
    for k in KEYS:
        print(f'  {NAMES[k]:<30} ' + ' '.join(f'{res[t][0][k]:6.3f} [{res[t][1][k][0]:.2f}–{res[t][1][k][1]:.2f}]'.rjust(22)
                                             for t in sets))
    acc = res['все'][2]
    tot = lambda k: sum(a[k][1] for a in acc)  # noqa: E731
    hit = lambda k: sum(a[k][0] for a in acc)  # noqa: E731
    print(f'\n  пар при d = 2: в середине короткое {tot("W2s")} ({tot("W2s") / tot("W2"):.1%}), длинное {tot("W2l")}; '
          f'пар «±1» при d = 2: с коротким в середине {hit("W2s")} ({hit("W2s") / max(1, hit("W2")):.1%}), '
          f'с длинным {hit("W2l")}')
    ws = [w for p in pages for l in p for w in l[1:-1]]
    sh = Counter(w for w in ws if len(w) < 3)
    print(f'  коротких слов (< 3 знаков) среди внутренних: {sum(sh.values()) / len(ws):.1%}; самые частые: '
          + ', '.join(f'{w} {c}' for w, c in sh.most_common(8)))
    kd = kinds(pages)
    for d in (1, 2):
        n = sum(kd[d].values())
        print(f'  виды правок при d = {d} ({n} пар): ' + ', '.join(f'{k} {v / n:.0%}' for k, v in kd[d].most_common(6)))

    print('\n== Плечо 2. Контроль: модель раздела 27 (10 зёрен)')
    L, halves = LOD.halves_of(P)
    for fi, ti in ((0, 1), (1, 0)):
        H = LOD.test_setup(L, halves, fi, ti)
        ms = ratios(count(H['real']))
        vs = pmap(H, [200 + s for s in range(SEEDS_TEST)])
        v = {k: statistics.mean(x[k] for x in vs) for k in KEYS}
        print(f'  -- {LS.NAMES[fi]} -> {LS.NAMES[ti]}')
        print('     ' + ' '.join(f'{k:>6}' for k in KEYS))
        print('  рук.' + ' '.join(f'{ms[k]:6.3f}' for k in KEYS))
        print('  мод.' + ' '.join(f'{v[k]:6.3f}' for k in KEYS))


if __name__ == '__main__':
    main()
