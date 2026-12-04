"""Word order beyond fixed boundary glyphs; standard library, run with python3 -I.

No pairs bridge unreadable tokens or pages. Reference pages have exactly 300
words (last retained); original line positions survive page cuts, so a page cut does
not masquerade as a verse boundary. Nulls preserve page, line position and
boundary tuples at every readable slot. near() deliberately uses EVA characters.
"""
import argparse
import hashlib
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import pagecov
import units
import junction_table as jt

PERM = 200
SEED = 7201
METRICS = ('word_MI', 'repeat_types', 'last_second_MI', 'penult_first_MI')


@lru_cache(None)
def glyph(w, letters=False):
    return tuple(w) if letters else tuple(pagecov.glyphs(w))


@lru_cache(maxsize=500000)
def similar(a, b):
    return a == b or voy.near(a, b)


def boundary(w, k, letters=False):
    g = glyph(w, letters)
    return g[:k], g[-k:]


def position(i, n):
    return 'single' if n == 1 else 'first' if i == 0 else 'last' if i == n-1 else 'middle'


class Corpus:
    def __init__(self, rows, letters=False):
        self.rows, self.letters = rows, letters
        self.words, self.slots, self.links = [], [], defaultdict(list)
        last = None
        for li, r in enumerate(rows):
            start = len(self.words)
            ws = r['words']
            for i, w in enumerate(ws):
                self.words.append(w)
                self.slots.append((r['page'], r.get('positions', [])[i] if 'positions' in r else position(i, len(ws))))
                if i and w and ws[i-1]:
                    pair = (start+i-1, start+i)
                    self.links['inside'].append(pair)
                    self.links['sep'+r['seps'][i]].append(pair)
                    self.links['lang'+str(r.get('lang'))].append(pair)
            if last is not None and ws and self.words[last] and ws[0] and rows[li-1]['page'] == r['page']:
                self.links['cross'].append((last, start))
                self.links['cross'+str(r.get('lang'))].append((last, start))
            last = len(self.words)-1 if ws else None
        freq = Counter(w for w in self.words if w)
        self.top = set(sorted(freq, key=lambda w: (-freq[w], w))[:200])

    def groups(self, k):
        groups = defaultdict(list)
        for i, w in enumerate(self.words):
            if w:
                groups[self.slots[i] + boundary(w, k, self.letters)].append(i)
        return list(groups.values())

    def permute(self, groups, rng):
        out = self.words[:]
        for ix in groups:
            vals = [self.words[i] for i in ix]
            rng.shuffle(vals)
            for i, w in zip(ix, vals):
                out[i] = w
        return out

    def with_words(self, ws):
        out, i = [], 0
        for r in self.rows:
            n = len(r['words'])
            out.append(dict(r, words=ws[i:i+n]))
            i += n
        return Corpus(out, self.letters)


def mi(c):
    n = sum(c.values())
    if not n:
        return float('nan')
    a, b = Counter(), Counter()
    for (x, y), v in c.items():
        a[x] += v
        b[y] += v
    return sum(v/n * math.log2(v*n/(a[x]*b[y])) for (x,y), v in c.items())


def measures(corpus, ws, links):
    counters = [[Counter() for _ in METRICS] for _ in range(2)]
    ns = [0, 0]
    pairs = Counter((ws[i], ws[j]) for i, j in links)
    for (a, b), count in pairs.items():
        ga, gb = glyph(a, corpus.letters), glyph(b, corpus.letters)
        values = [(a if a in corpus.top else '*', b if b in corpus.top else '*'),
                  (a,b), (ga[-1],gb[1]) if len(gb)>1 else None,
                  (ga[-2],gb[0]) if len(ga)>1 else None]
        keep = not similar(a,b)
        for f in range(1+keep):
            ns[f] += count
            for c, v in zip(counters[f], values):
                if v is not None:
                    c[v] += count
    return [(ns[f], [mi(cs[0]), sum(v>=2 for v in cs[1].values()), mi(cs[2]), mi(cs[3])],
             [sum(c.values()) for c in cs]) for f, cs in enumerate(counters)]


def analyse(label, corpus, k, subsets=('inside',), seed=SEED):
    groups = corpus.groups(k)
    movable = sum(len(ix) for ix in groups if len({corpus.words[i] for i in ix})>1)
    expected = sum(len(ix)-sum(v*v for v in Counter(corpus.words[i] for i in ix).values())/len(ix) for ix in groups)
    print(f'COVER {label} k={k} words={sum(w is not None for w in corpus.words)} cells={len(groups)} movable={movable} expected_changed={expected:.3f}', flush=True)
    obs = {s: measures(corpus, corpus.words, corpus.links[s]) for s in subsets}
    dist = {(s,f,m): [] for s in subsets for f in range(2) for m in range(4)}
    rng = random.Random(seed)
    for p in range(PERM):
        ws = corpus.permute(groups, rng)
        # Every permutation preserves the multiset in every cell: therefore
        # page vocabulary, position vocabulary and all boundary links are exact.
        for ix in groups:
            assert Counter(ws[i] for i in ix) == Counter(corpus.words[i] for i in ix)
        for s in subsets:
            got = measures(corpus, ws, corpus.links[s])
            if k == 2:
                for m in (2,3):
                    assert got[0][1][m] == obs[s][0][1][m] or math.isnan(got[0][1][m])
            for f in range(2):
                for m in range(4):
                    dist[s,f,m].append(got[f][1][m])
    result = {}
    for s in subsets:
        for f in range(2):
            for m, metric in enumerate(METRICS):
                o = obs[s][f][1][m]
                vals = dist[s,f,m]
                if any(not math.isfinite(v) for v in vals):
                    mean = sd = delta = z = p = float('nan')
                else:
                    mean, sd = statistics.mean(vals), statistics.pstdev(vals)
                    delta = o-mean
                    z = delta/sd if sd>1e-14 else float('nan')
                    p = (1+sum(v >= o-1e-14 for v in vals))/(PERM+1)
                result[s,f,m] = (delta,z)
                print(f'RESULT {label} k={k} subset={s} filter={"clean" if f else "all"} metric={metric} '
                      f'n={obs[s][f][2][m]} observed={o:.8f} null={mean:.8f} sd={sd:.8f} excess={delta:+.8f} z={z:.4f} p_upper={p:.6f}', flush=True)
    return result


def redraw_control(rows):
    """Shuffle within lines, redraw first glyph within existing stem variants.
    Weights P(start|previous end) / P(start) correct the variant prior,
    analogous to jt.redraw but using the full empirical junction table.
    """
    table, starts = Counter(), Counter()
    for r in rows:
        for a,b in zip(r['words'],r['words'][1:]):
            if a and b:
                e,s = glyph(a)[-1],glyph(b)[0]
                table[e,s] += 1
                starts[s] += 1
    pool = jt.pools(rows, 'start')
    out = jt.shuffle(rows, random.Random(7210))
    rng = random.Random(7211)
    changed = 0
    for r in out:
        ws = r['words']
        for i in range(1,len(ws)):
            if not ws[i] or not ws[i-1]:
                continue
            base = jt.family(ws[i], 'start')
            if base not in pool:
                continue
            choices = sorted(pool[base])
            e = glyph(ws[i-1])[-1]
            weights = [pool[base][w] * table[e,glyph(w)[0]] / starts[glyph(w)[0]] if starts[glyph(w)[0]] else 0 for w in choices]
            if sum(weights):
                w = rng.choices(choices, weights)[0]
                changed += w != ws[i]
                ws[i] = w
    print(f'REDRAW seed_shuffle=7210 seed_redraw=7211 changed={changed}')
    return Corpus(out)


def plant(corpus, k=2, scope="line"):
    """Fixed Y(X) chosen by opportunities, never by test scores; copy a donor.
    Preserve k glyphs at both ends (default two); main controls use same line.
    """
    freq = Counter(w for w in corpus.words if w)
    xs = sorted(freq, key=lambda w:(-freq[w],w))[:20]
    opportunities = {x:Counter() for x in xs}
    banks = defaultdict(set)
    for r in corpus.rows:
        banks[r["page"]].update(r["words"])
    for r in corpus.rows:
        ws = r['words']
        available = set(ws) if scope == 'line' else banks[r['page']]
        for a,b in zip(ws,ws[1:]):
            if a in opportunities and b:
                for y in available-{None,b}:
                    if y in corpus.top and not similar(a,y) and boundary(y,k)==boundary(b,k):
                        opportunities[a][y] += 1
    mapping = {x: min(c, key=lambda y:(-c[y],y)) for x,c in opportunities.items() if c}
    rng = random.Random(7213)
    out, eligible, changed = [], 0, 0
    for r in corpus.rows:
        ws = r['words'][:]
        available = set(ws) if scope == 'line' else banks[r['page']]
        for i in range(1,len(ws)):
            y = mapping.get(ws[i-1])
            if y and y in available and ws[i] and y != ws[i] and boundary(y,k)==boundary(ws[i],k):
                eligible += 1
                if rng.random()<.3:
                    ws[i] = y
                    changed += 1
        out.append(dict(r,words=ws))
    assert len(mapping)==20
    print(f'PLANT scope={scope} boundary={k} seed=7213 probability=0.3 mappings={sorted(mapping.items())} eligible={eligible} changed={changed}')
    planted = Corpus(out)
    # Hold the top-200 fixed across paired controls, not just permutations.
    planted.top = corpus.top
    for s in (('inside',) if k == 2 else ()):
        assert measures(corpus,corpus.words,corpus.links[s])[0][1][2:] == measures(planted,planted.words,planted.links[s])[0][1][2:]
    return planted


def calibration(rows):
    raw = redraw_control(rows)
    rawresults = [analyse('control_raw',raw,k) for k in (1,2)]
    rawpass = all(abs(z)<=3 or (math.isnan(z) and abs(d)<1e-12) for r in rawresults for (s,f,m),(d,z) in r.items() if f==0)
    print(f'RAW_GATE pass={rawpass} (line vocabulary and stem-conditioned redraw need not satisfy page exchangeability)')
    # Exact null draw removes residual local ordering while retaining the
    # generated junction skeleton and page/position vocabulary.
    base = raw.with_words(raw.permute(raw.groups(1), random.Random(7212)))
    print('EXACT_CONTROL seed=7212 one independent k=1 null draw after redraw')
    literal = plant(base, 1, 'line')
    scarce = plant(base, 2, 'line')
    for k in (1,2):
        nr = analyse('control_exact',base,k)
        lr = analyse('control_literal',literal,k)
        sr = analyse('control_sparse2',scarce,k)
        n_ok = all(abs(z)<=3 or (math.isnan(z) and abs(d)<1e-12) for (s,f,m),(d,z) in nr.items() if f==0)
        print(f'EXACT_GATE k={k} null={n_ok}; literal_word_z={lr["inside",0,0][1]:.4f}; sparse2_word_z={sr["inside",0,0][1]:.4f}')
        assert n_ok, 'Exact null calibration failed'
    # Power check: the literal line-local plant is too sparse. A separate
    # synthetic corpus makes eligible same-line alternatives common. It is
    # not substituted for the reported literal experiment.
    families = defaultdict(Counter)
    for w in base.words:
        if w:
            families[boundary(w,2)][w] += 1
    keys = sorted((key for key,c in families.items() if len(c)>=20),
                  key=lambda key:(-sum(families[key].values()),key))[:2]
    vocab = [sorted(families[key], key=lambda w:(-families[key][w],w))[:20] for key in keys]
    rng = random.Random(7214)
    synthetic = base.with_words([rng.choice(vocab[0 if rng.random()<.8 else 1]) if w else None for w in base.words])
    print(f'POWER_CONTROL seed=7214 family_weights=0.8,0.2 vocab={vocab}')
    positive = plant(synthetic,2,'line')
    for k in (1,2):
        nr = analyse('power_null',synthetic,k)
        pr = analyse('power_planted',positive,k)
        n_ok = all(abs(z)<=3 or (math.isnan(z) and abs(d)<1e-12) for (s,f,m),(d,z) in nr.items() if f==0)
        p_ok = pr['inside',0,0][1]>3 and all(abs(pr['inside',0,m][1])<=3 or (math.isnan(pr['inside',0,m][1]) and abs(pr['inside',0,m][0])<1e-12) for m in (2,3))
        print(f'POWER_GATE k={k} null={n_ok} planted={p_ok}',flush=True)
        assert n_ok and p_ok, 'Power calibration failed: do not run main analysis'


def reference(lines):
    rows, offset = [], 0
    for ws in lines:
        i = 0
        while i<len(ws):
            take = min(len(ws)-i, 300-offset%300)
            chunk = ws[i:i+take]
            rows.append(dict(page=offset//300, words=chunk,
                             positions=[position(j,len(ws)) for j in range(i,i+take)],
                             seps=['']+['.']*(take-1)))
            i += take
            offset += take
    return Corpus(rows, letters=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--calibrate', action='store_true')
    args = ap.parse_args()
    print(f'CONFIG permutations={PERM} null_seed={SEED} top=200 page_words=300 prose_line_words=9')
    print('METHOD filters=all,clean(exclude equality or voy.near); short words excluded only from unavailable internal-glyph measure; null SD=population; z=nan if invariant; p_upper=(1+ge)/(201)')
    for path in ('data/pages.json','data/ref/latin.words','data/verse/dante.txt','data/verse/decameron.txt'):
        with open(path,'rb') as f:
            print('SHA256',path,hashlib.sha256(f.read()).hexdigest())
    rows = voy.lines(voy.load('data/pages.json'),keep_bad=True)
    calibration(rows)
    if args.calibrate:
        return
    corpus = Corpus(rows)
    for k in (1,2):
        analyse('Voynich',corpus,k,('inside','langA','langB','sep.','sep,','cross','crossA','crossB'))
    refs = [('Latin',units.chop([open('data/ref/latin.words',encoding='utf-8').read().split()])),
            ('Dante',units.chapters('data/verse/dante.txt',True)),
            ('Decameron',units.chop(units.chapters('data/verse/decameron.txt',True)))]
    for name, lines in refs:
        corpus = reference(lines)
        for k in (1,2):
            analyse(name,corpus,k,('inside','cross'))
    print('DONE all invariant assertions and calibration gates passed')


if __name__ == '__main__':
    main()
