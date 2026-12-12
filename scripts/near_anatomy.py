"""Section 118: what the similarity of nearby words is made of - inflection-like families or edits of recent words.

Section 117: every ordinary Wikipedia language has the page excess of one-sign pairs (1.25-4.26, highest where
inflection is richest), the short-word languages do not, the manuscript has 1.28. Two mechanisms give the excess:
  inflection  a page repeats its topic words in several forms: the pair differs at an edge of the word (the ending,
              or a prefix), and both words are ordinary repeated words;
  edits       a new word is made by changing one sign of a recent word (section 27 model, Timm): the change falls
              anywhere in the word, and the child is usually a rare word.
Counts (types, exact): one-sign pairs (voy.near) of word tokens on the same page against tokens of 5 random other
pages of the same language (seed SEED + 11801). The excess of the page, same rate - other rate, is split by
  place   where the pair differs: first sign, last sign, inside (substitution or one sign added / dropped; the
          first position that explains the pair is taken);
  freq    the two words' counts in the whole text: R (<= 2), M (3-19), F (>= 20); classes RR, RM, RF, MM, MF, FF.
Shares of the excess with 95 % intervals by resampling pages (300, SEED + 11802).
Arms: 1 the manuscript in the 9/29 cut inside each language (as section 117) against Latin, Italian, French, German,
English Wikipedia and Dante, same cut and filter (near_lb); 2 both halves (as sections 96-98): the manuscript's
half on its true pages against the section-27 model (line_or_distance.generate, 10 seeds 200-209, counts pooled).
Gates: G1 planted edits (recency_scale.stream_pages, window 120) give an edge share (first + last) below 0.5 and most
of the excess in pairs with a rare word; G2 planted inflection (each page uses 15 topic stems with one-letter endings
for 60 % of its words, background stems for the rest) gives an edge share of at least 0.7 and most of the excess in
pairs without a rare word; G3 Dante shuffled across the text has a page excess within +-10 % of its other-page rate.
Rule (findings.md, section 118, before the run): the section-27 model 'has the manuscript's composition' if on both
halves its edge share and its share in pairs with a rare word lie inside the manuscript's 95 % intervals.
usage: python3 -I scripts/near_anatomy.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import string
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_or_distance as LOD
import line_set as LS
import narrow_rule as NR
import near_lb as NL
import recency_scale as RS
import voy

PARTNERS = 5
N_BOOT = 300
SEED_OTHER = NR.SEED + 11801
SEED_BOOT = NR.SEED + 11802
SEED_PLANT = NR.SEED + 11803
PLACES = ('первый', 'последний', 'внутри')
FCLS = ('RR', 'RM', 'RF', 'MM', 'MF', 'FF')
LANGS = ['Latin', 'Italian', 'French', 'German', 'English']


def fclass(c):
    return 'R' if c <= 2 else 'M' if c < 20 else 'F'


def place(a, b):
    if len(a) == len(b):
        i = next(k for k in range(len(a)) if a[k] != b[k])
        n = len(a)
    else:
        if len(a) < len(b):
            a, b = b, a
        i = next(k for k in range(len(a)) if a[:k] + a[k + 1:] == b)
        n = len(a)
    return 0 if i == 0 else 1 if i == n - 1 else 2


def neighbours(types):
    """type -> list of (other type, place) for one-sign pairs, both at least 3 signs (voy.near)."""
    keys = defaultdict(list)
    ts = [t for t in types if len(t) >= 3]
    tset = set(ts)
    for t in ts:
        for i in range(len(t)):
            keys[(t[:i] + t[i + 1:], i)].append(t)
    nb = defaultdict(set)
    for (k, i), ws in keys.items():
        for x in ws:
            for y in ws:
                if x < y:
                    nb[x].add(y)
                    nb[y].add(x)
        if k in tset:
            for x in ws:
                nb[x].add(k)
                nb[k].add(x)
    return {t: [(u, place(t, u)) for u in s if voy.ed1(t, u)] for t, s in nb.items()}


def count(pages, langs):
    """pages: lists of words. -> per page: dict key -> [same, other] counts and totals."""
    ws = [w for p in pages for w in p]
    freq = Counter(ws)
    nb = neighbours(freq)
    cnt = [Counter(p) for p in pages]
    rng = random.Random(SEED_OTHER)
    by = defaultdict(list)
    for i, g in enumerate(langs):
        by[g].append(i)
    out = []
    for pi, c in enumerate(cnt):
        acc = defaultdict(lambda: [0, 0])
        n = len(pages[pi])
        tot_s = n * (n - 1) / 2
        for a, ca in c.items():
            for b, pl in nb.get(a, ()):
                if a < b and b in c:
                    k = ca * c[b]
                    acc[('p', pl)][0] += k
                    acc[('f', ''.join(sorted(fclass(freq[a]) + fclass(freq[b]), key='RMF'.index)))][0] += k
        cand = [q for q in by[langs[pi]] if q != pi]
        tot_o = 0
        for _ in range(PARTNERS):
            q = cand[rng.randrange(len(cand))]
            cq = cnt[q]
            tot_o += n * len(pages[q])
            for a, ca in c.items():
                for b, pl in nb.get(a, ()):
                    if b in cq:
                        k = ca * cq[b]
                        acc[('p', pl)][1] += k
                        acc[('f', ''.join(sorted(fclass(freq[a]) + fclass(freq[b]), key='RMF'.index)))][1] += k
        out.append((dict(acc), tot_s, tot_o))
    return out


def shares(C, idx=None):
    idx = range(len(C)) if idx is None else idx
    S = sum(C[i][1] for i in idx)
    O = sum(C[i][2] for i in idx)
    ex = {}
    for kind, names in (('p', range(3)), ('f', FCLS)):
        for k in names:
            s = sum(C[i][0][(kind, k)][0] for i in idx if (kind, k) in C[i][0])
            o = sum(C[i][0][(kind, k)][1] for i in idx if (kind, k) in C[i][0])
            ex[(kind, k)] = (s / S, o / O)
    same = sum(ex[('p', k)][0] for k in range(3))
    other = sum(ex[('p', k)][1] for k in range(3))
    tot = same - other
    out = {'ratio': same / other if other else float('nan')}
    for key, (s, o) in ex.items():
        out[key] = (s - o) / tot if tot > 0 else float('nan')
    out['edge'] = out[('p', 0)] + out[('p', 1)]
    out['rare'] = out[('f', 'RR')] + out[('f', 'RM')] + out[('f', 'RF')]
    return out


def boot(C):
    rng = random.Random(SEED_BOOT)
    n = len(C)
    ds = [shares(C, [rng.randrange(n) for _ in range(n)]) for _ in range(N_BOOT)]
    ci = {}
    for k in ('edge', 'rare', 'ratio'):
        xs = sorted(d[k] for d in ds)
        ci[k] = (xs[int(.025 * N_BOOT)], xs[int(.975 * N_BOOT) - 1])
    return ci


def merge(Cs):
    """Pool the counts of several texts with the same pages (model seeds): page i of every seed together."""
    out = []
    for parts in zip(*Cs):
        acc = defaultdict(lambda: [0, 0])
        for a, _, _ in parts:
            for k, v in a.items():
                acc[k][0] += v[0]
                acc[k][1] += v[1]
        out.append((acc, sum(p[1] for p in parts), sum(p[2] for p in parts)))
    return out


HEAD = (f'  {"текст":<30} {"стр./др.":>8}  {"первый":>7} {"послед.":>7} {"внутри":>7}  {"край [95 %]":>18}  '
        + ' '.join(f'{x:>6}' for x in FCLS) + f'  {"с редким [95 %]":>20}')


def row(tag, C, ci=True):
    s = shares(C)
    c = boot(C) if ci else None
    e = f'{s["edge"]:.2f} [{c["edge"][0]:.2f}–{c["edge"][1]:.2f}]' if c else f'{s["edge"]:.2f}'
    r = f'{s["rare"]:.2f} [{c["rare"][0]:.2f}–{c["rare"][1]:.2f}]' if c else f'{s["rare"]:.2f}'
    return (f'  {tag:<30} {s["ratio"]:8.3f}  ' + ' '.join(f'{s[("p", k)]:7.2f}' for k in range(3)) + f'  {e:>18}  '
            + ' '.join(f'{s[("f", k)]:6.2f}' for k in FCLS) + f'  {r:>20}'), s, c


def from_lines(L):
    pages, keys = NL.pages_of(L)
    return [[w for l in p for w in l] for p in pages], [k[1] for k in keys]


# ---------- gates ----------

def plant_inflection(rng):
    letters = 'bcdfghjklmnprst'
    stems = sorted({''.join(rng.choice(letters) for _ in range(rng.choice((3, 4, 5)))) for _ in range(3000)})
    ends = 'aeiou'
    pages = []
    for _ in range(130):
        topic = rng.sample(stems, 15)
        pages.append([(rng.choice(topic) if rng.random() < .6 else rng.choice(stems)) + rng.choice(ends)
                      for _ in range(261)])
    return pages


def gates():
    rng = random.Random(SEED_PLANT)
    ed = [[w for l in p for w in l] for p in RS.stream_pages(rng, 120)]
    s1 = shares(count(ed, ['-'] * len(ed)))
    inf = plant_inflection(rng)
    s2 = shares(count(inf, ['-'] * len(inf)))
    d = NL.dante_words()
    random.Random(SEED_PLANT + 1).shuffle(d)
    sh = [d[i:i + 261] for i in range(0, len(d), 261)]
    s3 = shares(count(sh, ['-'] * len(sh)))
    print(HEAD)
    for tag, s in (('G1 заложенные правки', s1), ('G2 заложенное словоизменение', s2), ('G3 Данте перемешанный', s3)):
        print(f'  {tag:<30} {s["ratio"]:8.3f}  ' + ' '.join(f'{s[("p", k)]:7.2f}' for k in range(3))
              + f'  {s["edge"]:18.2f}  ' + ' '.join(f'{s[("f", k)]:6.2f}' for k in FCLS) + f'  {s["rare"]:20.2f}')
    g1 = s1['edge'] < 0.5 and s1['rare'] > 0.5
    g2 = s2['edge'] >= 0.7 and s2['rare'] < 0.5
    g3 = abs(s3['ratio'] - 1) <= 0.1
    print(f'G1 правки: край < 0,5 и больше половины с редким словом {"✓" if g1 else "✗"}; '
          f'G2 словоизменение: край ≥ 0,7 и меньше половины с редким {"✓" if g2 else "✗"}; '
          f'G3 перемешанный Данте: страница / другая в 0,9–1,1 {"✓" if g3 else "✗"}')
    ok = g1 and g2 and g3
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


# ---------- main ----------

_H = None


def _gen(seed):
    H = _H
    pages = LOD.generate(H['shape'], H['keys'], H['M'], H['pool'], H['ops'], H['av'], random.Random(seed))
    return count([[w for l in p for w in l] for p in pages], [k[1] for k in H['keys']])


def real():
    global _H
    if not gates():
        sys.exit(1)
    print('\n== Плечо 1. Нарезка 9/29 (как в разделе 117); доли избытка страницы')
    print(HEAD)
    texts = [('рукопись 9/29', NL.ms_cut())]
    for n in LANGS:
        texts.append((n, NL.cut(NL.template_filter(NL.sample(n)))))
    texts.append(('Данте 9/29', NL.cut(NL.template_filter(NL.dante_words()))))
    for tag, L in texts:
        print(row(tag, count(*from_lines(L)))[0])
    print('\n== Плечо 2. Половины на настоящих страницах: рукопись и модель раздела 27 (10 зёрен)')
    P = voy.load('data/pages.json')
    L, halves = LOD.halves_of(P)
    verdict = []
    for fi, ti in ((0, 1), (1, 0)):
        H = LOD.test_setup(L, halves, fi, ti)
        _H = H
        print(f'  -- параметры с «{LS.NAMES[fi]}», страницы «{LS.NAMES[ti]}»')
        print(HEAD)
        lr, ms, mc = row('рукопись', count([[w for l in p for w in l] for p in H['real']], [k[1] for k in H['keys']]))
        print(lr)
        with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
            Cs = pool.map(_gen, [200 + s for s in range(10)])
        lm, m, _ = row('модель раздела 27', merge(Cs), ci=False)
        print(lm)
        ok = mc['edge'][0] <= m['edge'] <= mc['edge'][1] and mc['rare'][0] <= m['rare'] <= mc['rare'][1]
        verdict.append(ok)
        print(f'     состав {"как у рукописи" if ok else "другой"}')
    print(f'\nИТОГ по правилу: модель раздела 27 {"имеет состав рукописи" if all(verdict) else "не имеет состава рукописи"}'
          f' ({sum(verdict)} из 2 половин)')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates() else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
