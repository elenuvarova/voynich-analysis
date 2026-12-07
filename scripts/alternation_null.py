"""Section 84: does the junction table explain the Q/C alternation runs of section 81?

Null: a Metropolis chain over arrangements of the manuscript's own words.
A move swaps two words of the same page and is accepted only if the junction
table (end glyph of a word, start glyph of the next word, every adjacent pair
of readable words) stays exactly the same. Unreadable words stay where they are.
Proposals are symmetric (i uniform, j uniform on i's page), so the chain is
uniform over the arrangements it reaches.

  line  (main): a word may change line only for a word of the same class
        (Q, C, X), so every line keeps its class counts, as in the
        within-line shuffle of section 81; Q and C trade places inside a line.
  page  (secondary): table only; class counts per line may change.

Measures and controls are those of alternation.py (section 81).
Standard library; python3 -I scripts/alternation_null.py [--selftest | --gates | --real]
"""
import hashlib
import itertools
import math
import os
import random
import statistics
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import junction_table as jt
import alternation as alt

SAMPLES = 200
BURN = 50          # sweeps before the first sample
THIN = 5           # sweeps between samples (G4 doubles it)
SEED = 84001
LADDER = (5, 20, 100)
CHAINS = 4         # G4b and the real run: chains per null, judged on the run count itself (amendment before the run)
RHAT_MAX, ESS_MIN, DRIFT_MAX = 1.05, 100, 0.6

_edges = {}


def edges(w):
    e = _edges.get(w)
    if e is None:
        e = _edges[w] = jt.edge(w, 'glyph')
    return e


class Chain:
    def __init__(self, rows, mode):
        assert mode in ('line', 'page')
        self.rows, self.mode = rows, mode
        self.words, self.line, self.prev, self.next = [], [], [], []
        self.slot = []                       # (row index, index in row)
        page_of = []
        for li, r in enumerate(rows):
            for k, w in enumerate(r['words']):
                if w is None:
                    continue
                p = len(self.words)
                self.words.append(w); self.line.append(li); self.slot.append((li, k))
                page_of.append(r['page'])
                self.prev.append(p - 1 if k and r['words'][k-1] is not None else -1)
                self.next.append(-1)
                if self.prev[p] >= 0:
                    self.next[p-1] = p
        pages = defaultdict(list)
        for p, g in enumerate(page_of):
            pages[g].append(p)
        self.page = [pages[g] for g in page_of]
        self.n = len(self.words)
        self.accepted = self.proposed = 0

    def pairs(self, ks):
        w, pr = self.words, self.prev
        return sorted((edges(w[pr[k]])[1], edges(w[k])[0]) for k in ks)

    def step(self, rng):
        self.proposed += 1
        i = rng.randrange(self.n)
        pg = self.page[i]
        j = pg[rng.randrange(len(pg))]
        w = self.words
        a, b = w[i], w[j]
        if i == j or a == b:
            return
        if self.mode == 'line' and self.line[i] != self.line[j] and alt.cls(a) != alt.cls(b):
            return
        ks = {k for k in (i, self.next[i], j, self.next[j]) if k >= 0 and self.prev[k] >= 0}
        before = self.pairs(ks)
        w[i], w[j] = b, a
        if self.pairs(ks) != before:
            w[i], w[j] = a, b
            return
        self.accepted += 1

    def sweep(self, rng, n=1):
        for _ in range(n * self.n):
            self.step(rng)

    def state(self):
        out = [dict(r, words=list(r['words'])) for r in self.rows]
        for p, (li, k) in enumerate(self.slot):
            out[li]['words'][k] = self.words[p]
        return out


def line_classes(rows):
    return [Counter(alt.cls(w) for w in r['words'] if w) for r in rows]


def null_samples(rows, mode, seed, thin=THIN, samples=SAMPLES):
    rng = random.Random(seed)
    ch = Chain(rows, mode)
    table = alt.junctions(rows)
    classes = line_classes(rows) if mode == 'line' else None
    orig = [alt.cls(w) for w in ch.words]
    ch.sweep(rng, BURN)
    out, moved = [], []
    for _ in range(samples):
        ch.sweep(rng, thin)
        rs = ch.state()
        assert alt.junctions(rs) == table
        if classes is not None:
            assert line_classes(rs) == classes
        moved.append(sum(alt.cls(w) != c for w, c in zip(ch.words, orig) if c in ('Q', 'C')))
        out.append(rs)
    qc = sum(c in ('Q', 'C') for c in orig)
    return out, statistics.mean(moved) / qc, ch.accepted / ch.proposed


def subsets_for(rows, groups):
    subsets = [('all', list(range(len(rows))))]
    if groups:
        for key in ('section', 'lang'):
            for value in sorted({r[key] for r in rows if r[key] is not None}):
                subsets.append((f'{key}={value}', [i for i, r in enumerate(rows) if r[key] == value]))
    return subsets


def analyse(label, rows, modes=('line', 'page'), groups=False, thin=THIN, seed=SEED, shuffle_ref=True):
    subsets = subsets_for(rows, groups)
    obs = alt.batch(rows, subsets)
    res = {}
    nulls = (('shuffle',) if shuffle_ref else ()) + tuple(modes)
    for ni, null in enumerate(nulls):
        t0 = time.time()
        if null == 'shuffle':
            rng = random.Random(seed + 50)
            samples = [alt.shuffle(rows, rng) for _ in range(SAMPLES)]
            info = ''
        else:
            samples, moved, acc = null_samples(rows, null, seed + ni, thin)
            info = f' moved_QC_share={moved:.4f} acceptance={acc:.4f}'
        vals = defaultdict(list)
        for rs in samples:
            for key, v in alt.batch(rs, subsets).items():
                vals[key].append(v)
        print(f'NULL {label} {null} thin={thin}{info} seconds={time.time()-t0:.0f}', flush=True)
        for name, _ in subsets:
            for f in (False, True):
                o = obs[name, f]
                for m, metric in enumerate(('runs', 'windows4', 'CMI')):
                    v = alt.summarize(o[m], [x[m] for x in vals[name, f]])
                    res[name, f, null, metric] = (o[m],) + v
                    print(f'RES {label} {name} {"clean" if f else "all"} {null} {metric} '
                          f'obs={o[m]:.6f} mean={v[0]:.6f} sd={v[1]:.6f} ratio={v[3]:.4f} z={v[4]:.3f} p={v[5]:.4f}')
    return res


def runs_of(states):
    """Number of Q/C runs of length 4+ over the whole text, per sampled state (the statistic of the verdict)."""
    out = []
    for rs in states:
        out.append(alt.batch(rs, [('all', list(range(len(rs))))])['all', False][0])
    return out


def split_rhat(chains):
    """Split R-hat (Gelman et al.): every chain cut in two halves, classic between/within variance ratio."""
    halves = []
    for c in chains:
        h = len(c) // 2
        halves += [c[:h], c[h:2 * h]]
    n = len(halves[0])
    means = [statistics.mean(h) for h in halves]
    W = statistics.mean(statistics.variance(h) for h in halves)
    B = n * statistics.variance(means)
    if W == 0:
        return float('inf') if B > 0 else 1.0
    return math.sqrt(((n - 1) / n * W + B / n) / W)


def ess(chains):
    """Effective sample size over all chains, Geyer's initial positive sequence on the mean autocorrelation."""
    m, n = len(chains), min(len(c) for c in chains)
    cs = [c[:n] for c in chains]
    mu = [statistics.mean(c) for c in cs]
    var = statistics.mean(statistics.pvariance(c) for c in cs)
    if var == 0:
        return 0.0
    def rho(t):
        return statistics.mean(sum((c[i] - u) * (c[i + t] - u) for i in range(n - t)) / (n * var)
                               for c, u in zip(cs, mu))
    tau, t = 1.0, 1
    while t + 1 < n:
        pair = rho(t) + rho(t + 1)
        if pair < 0:
            break
        tau += 2 * pair
        t += 2
    return m * n / tau


def drift(chains):
    """Largest |mean of the first quarter - mean of the last quarter| of a chain, in pooled SDs."""
    sd = statistics.pstdev([x for c in chains for x in c]) or 1.0
    q = len(chains[0]) // 4
    return max(abs(statistics.mean(c[:q]) - statistics.mean(c[-q:])) for c in chains) / sd


def convergence(label, rows, mode, seed):
    """CHAINS chains from the same start with different seeds; -> (ok, rhat, ess, drift, pooled run counts)."""
    chains = []
    for k in range(CHAINS):
        states, _, _ = null_samples(rows, mode, seed + 10 * k)
        chains.append(runs_of(states))
    r, e, d = split_rhat(chains), ess(chains), drift(chains)
    ok = r <= RHAT_MAX and e >= ESS_MIN and d <= DRIFT_MAX
    print(f'CONVERGENCE {label} {mode} chains={CHAINS} rhat={r:.4f} ess={e:.1f} drift_sd={d:.3f} '
          f'means={[round(statistics.mean(c), 1) for c in chains]} PASS={ok}', flush=True)
    return ok, r, e, d, [x for c in chains for x in c]


def junction_chain(rows, factor, seed):
    """Text whose order comes only from a junction rule: start glyph drawn from
    the manuscript table T(start | end of previous word), with starts of the
    class opposite to the end glyph's class multiplied by factor; word drawn
    from the words with that start. Line lengths and unreadable slots kept."""
    rng = random.Random(seed)
    words = [w for r in rows for w in r['words'] if w]
    table = alt.junctions(rows)
    by_start = defaultdict(Counter)
    for w in words:
        by_start[edges(w)[0]][w] += 1
    first = Counter(w for r in rows for k, w in enumerate(r['words']) if w and (k == 0 or r['words'][k-1] is None))
    endq = Counter(edges(w)[1] for w in words if alt.cls(w) == 'Q')
    endc = Counter(edges(w)[1] for w in words if alt.cls(w) == 'C')
    nq, nc = sum(endq.values()), sum(endc.values())
    tag = {e: ('Q' if endq[e]/nq > endc[e]/nc else 'C') for e in set(endq) | set(endc)}
    start_cls = {s: ('Q' if s == 'q' else 'C' if s in ('ch', 'sh') else 'X') for s in by_start}
    rows_t = defaultdict(dict)
    for (e, s), v in table.items():
        boost = factor if tag.get(e) and start_cls[s] != 'X' and start_cls[s] != tag[e] else 1
        rows_t[e][s] = v * boost
    choice = {e: (list(d), list(d.values())) for e, d in rows_t.items()}
    wchoice = {s: (list(c), list(c.values())) for s, c in by_start.items()}
    fl, fw = list(first), list(first.values())
    out = []
    for r in rows:
        ws = []
        for k, w in enumerate(r['words']):
            if w is None:
                ws.append(None)
            elif k == 0 or ws[-1] is None or edges(ws[-1])[1] not in choice:
                ws.append(rng.choices(fl, fw)[0])
            else:
                ss, sw = choice[edges(ws[-1])[1]]
                s = rng.choices(ss, sw)[0]
                ws.append(rng.choices(*wchoice[s])[0])
        out.append(dict(r, words=ws))
    return out


def selftest():
    def row(ws, page='p'): return dict(page=page, words=ws, seps=['']+['.']*(len(ws)-1), section='S', lang='B')
    rows = [row(['qoky', 'chy', 'qoky', 'shy', 'dan', 'qokn']), row(['chn', None, 'qoky', 'chedy', 'dy']),
            row(['shy', 'qoky', 'chy'], 'q'), row(['ol', 'qoky', 'ol', 'chy'], 'q')]
    for mode in ('line', 'page'):
        for seed in range(30):
            ch = Chain(rows, mode); rng = random.Random(seed)
            ch.sweep(rng, 50)
            rs = ch.state()
            assert alt.junctions(rs) == alt.junctions(rows)
            assert [w is None for r in rs for w in r['words']] == [w is None for r in rows for w in r['words']]
            assert sorted(w for r in rs for w in r['words'] if w) == sorted(w for r in rows for w in r['words'] if w)
            for p in ('p', 'q'):
                assert sorted(w for r in rs if r['page'] == p for w in r['words'] if w) == \
                       sorted(w for r in rows if r['page'] == p for w in r['words'] if w)
            if mode == 'line':
                assert line_classes(rs) == line_classes(rows)
    # Uniformity on a tiny case: every reachable arrangement equally often.
    tiny = [row(['ay', 'qoy', 'chy', 'by', 'qoy', 'shy'])]
    seen = Counter()
    ch = Chain(tiny, 'line'); rng = random.Random(1)
    for _ in range(600000):
        ch.step(rng); seen[tuple(ch.words)] += 1
    lo, hi = min(seen.values()), max(seen.values())
    valid = {p for p in itertools.permutations(tiny[0]['words'])
             if alt.junctions([dict(tiny[0], words=list(p))]) == alt.junctions(tiny)}
    assert set(seen) <= valid and len(seen) > 1 and hi / lo < 1.15, (len(seen), len(valid), lo, hi)
    print(f'SELFTEST passed; tiny case: {len(seen)} of {len(valid)} valid arrangements reached, counts {lo}..{hi}')


def load():
    data = []
    for label, path in (('ZL3b', 'data/pages.json'), ('RF1b', 'data/pages_rf.json')):
        with open(path, 'rb') as f:
            print('SHA256', path, hashlib.sha256(f.read()).hexdigest())
        data.append((label, voy.lines(voy.load(path), keep_bad=True)))
    return data


def gates(rows):
    z = lambda r, null: r['all', False, null, 'runs'][5]
    base = alt.shuffle(rows, random.Random(81101))          # the section 81 controls
    planted = alt.plant(base, random.Random(81102))
    res = {}
    res['G1'] = analyse('G1_shuffled', base, seed=SEED + 100)
    res['G2'] = analyse('G2_planted', planted, seed=SEED + 200)
    res['G3_1'] = analyse('G3_chain_f1', junction_chain(rows, 1, 84301), seed=SEED + 300)
    strong = None
    for f in LADDER:
        r = analyse(f'G3_chain_f{f}', junction_chain(rows, f, 84301 + f), seed=SEED + 300 + f)
        res[f'G3_{f}'] = r
        print(f'LADDER factor={f} shuffle_z={z(r, "shuffle"):.3f}')
        if z(r, 'shuffle') > 3:
            strong = f
            break
    res['G4'] = analyse(f'G4_planted_thin{2*THIN}', planted, modes=('line', 'page'), thin=2 * THIN,
                        seed=SEED + 200, shuffle_ref=False)
    conv = {mode: convergence('G4b_planted', planted, mode, SEED + 400) for mode in ('line', 'page')}
    verdict = {}
    for mode in ('line', 'page'):
        g1 = abs(z(res['G1'], mode)) <= 3
        g2 = z(res['G2'], mode) > 3
        g3 = abs(z(res['G3_1'], mode)) <= 3 and (strong is None or abs(z(res[f'G3_{strong}'], mode)) <= 3)
        m2, m4 = res['G2']['all', False, mode, 'runs'], res['G4']['all', False, mode, 'runs']
        g4 = abs(m2[1] - m4[1]) <= 0.5 * m2[2] and conv[mode][0]
        verdict[mode] = g1 and g2 and g3 and g4
        print(f'GATES {mode} G1={g1} G2={g2} G3={g3} (strong factor {strong}) G4={g4} '
              f'(mean thin{THIN} {m2[1]:.2f} thin{2*THIN} {m4[1]:.2f} sd {m2[2]:.2f}) PASS={verdict[mode]}', flush=True)
    return verdict


def main():
    print(f'CONFIG samples={SAMPLES} burn={BURN} thin={THIN} seed={SEED} ladder={LADDER}')
    selftest()
    if '--selftest' in sys.argv:
        return
    data = load()
    if '--timing' in sys.argv:
        for mode in ('line', 'page'):
            rng = random.Random(1); ch = Chain(data[0][1], mode); t0 = time.time()
            ch.sweep(rng, 1)
            print(f'TIMING {mode} words={ch.n} one_sweep_seconds={time.time()-t0:.1f} acceptance={ch.accepted/ch.proposed:.4f}')
        return
    verdict = gates(data[0][1])
    main_null = 'line' if verdict['line'] else 'page' if verdict['page'] else None
    print(f'MAIN_NULL {main_null}', flush=True)
    if '--real' not in sys.argv or main_null is None:
        print('STOP: no real run' if main_null is None else 'STOP: gates only')
        return
    out = {}
    for label, rows in data:
        out[label] = analyse(label, rows, groups=True, seed=SEED + 1000)
    for label, r in out.items():
        for null in ('line', 'page'):
            o, mean, sd, delta, ratio, zz, p = r['all', False, null, 'runs']
            sh = r['all', False, 'shuffle', 'runs']
            kept = (o - mean) / (o - sh[1]) if o != sh[1] else float('nan')
            print(f'SUMMARY {label} {null} runs={o:.0f} null={mean:.1f} ratio={ratio:.3f} z={zz:.2f} '
                  f'excess_kept_vs_shuffle={kept:.3f}')
    zs = []
    converged = True
    for label, rows in data:
        ok, r, e, d, pooled = convergence(f'REAL_{label}', rows, main_null, SEED + 2000)
        converged &= ok
        o = out[label]['all', False, main_null, 'runs'][0]
        mean, sd = statistics.mean(pooled), statistics.stdev(pooled)
        zz = (o - mean) / sd if sd else float('inf')
        print(f'POOLED {label} {main_null} runs={o:.0f} null_mean={mean:.1f} sd={sd:.2f} ratio={o / mean:.3f} z={zz:.2f}')
        zs.append((None, None, None, None, o / mean, zz))
    if not converged:
        v = 'undecided (no convergence of the run count)'
    elif all(v[5] <= 2 for v in zs):
        v = 'junction explains the runs'
    elif all(v[5] > 3 and v[4] >= 1.3 for v in zs):
        v = 'runs beyond the junction'
    else:
        v = 'undecided'
    print(f'VERDICT main_null={main_null}: {v}')


if __name__ == '__main__':
    main()
