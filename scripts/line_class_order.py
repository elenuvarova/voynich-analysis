"""Section 102: is the Q/C alternation of the manuscript the class make-up of its lines plus the junction, or an order
inside the line beyond both?

Two open ends meet here. Section 101 measured the class repulsion of adjacent words against pairs at d = 3-6, where
same-class pairs are 4 % above what the junction expects: classes cluster somewhere, and nothing measured where.
Section 84 found the Q/C alternation runs beyond the junction (x1.79 and x1.71 against the 'page' null), but that null
does not keep the class make-up of the lines, and its 'line' null did not converge.

Rungs (nulls), from weak to strong; in all of them the first and the last readable word of a line, unreadable slots
and line lengths stay in place:
  page    internal words shuffled across the lines of their page
  line    internal words shuffled inside their line (the class make-up of every line kept)
  chain   (main) Metropolis chain over arrangements of the internal words of each line: a move swaps two internal
          words of the same line and is accepted only if the junction table (last glyph of a word x first glyph of
          the next, adjacent readable words, jt.edge 'glyph', as section 84) stays the same in every cell; since moves
          stay inside a line, every line keeps its own table. Proposals are symmetric (i uniform over movable words,
          j uniform over the internal words of i's line), so the chain is uniform over the arrangements it reaches.
Measures, per text and per null sample:
  runs, windows   Q/C alternation runs of length >= 4 and windows (alternation.batch, sections 81 and 84)
  S1, S2, S3      share of same-class pairs at d = 1, 2, 3-6 among pairs of internal words of >= 3 signs that are not
                  one sign apart (the pairs of sections 100-101); K(d) = S(d) / S3
  N1, N2, N3      share of pairs one sign apart (voy.near) among pairs of internal words of >= 3 signs; W(d) = N(d) / N3
Texts: ZL3b and RF1b (alternation_null.load). The rules use the whole text; language and section are description.
Gates (before the rule is written):
  G0  K(1) 0.922 and Kj(1) 0.960 of sections 100-101; runs 170 (ZL3b) and 116 (RF1b) of section 84
  G1  the manuscript shuffled inside lines (section 81, seed 81101): |z(runs)| <= 3, |z(S1)| <= 3 against the chain
  G1b class clustering by line without order: internal words pooled over the whole text, every line gets a preferred
      class (Q or C), each internal slot drawn from that class with probability s, otherwise from the pool; s from the
      ladder 0.1-0.6, the step whose S3 over the pooled-independence expectation is nearest the 1.047 of section 101:
      |z(runs)| <= 3, |z(S1)| <= 3
  G2  alternation planted on the G1 text (alternation.plant, seed 81102, as section 84): z(runs) > 3
  G2b the same planting in a share p of the lines (seed 81102), p from the ladder 0.3-1.0, the step whose K(1) is
      nearest the manuscript's 0.922: z(runs) > 3, z(S1) < -3
      (amended before the record: the first run asked z(S1) < -3 of G2, whose K(1) is 0.979 - against the line
      shuffle its S1 was only z -2.80, the planted pair signal too weak to be a test; the G1b ladder was 0.1-0.6 and
      its nearest step missed the target, 1.005 against 1.047)
  G3  text whose order comes only from the junction table (alternation_null.junction_chain, factor 1 and the first
      step of the ladder 5, 20, 100 where the line shuffle gives z(runs) > 3): |z(runs)| <= 3, |z(S1)| <= 3
  G4  on the G2 text: thinning 5 and 10 sweeps give means within 0.5 SD; 4 chains: split R-hat <= 1.05, ESS >= 100,
      drift <= 0.6 SD for runs and for S1 (section 84 diagnostics)
usage: python3 -I scripts/line_class_order.py --selftest | --timing | --gates | --real
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import itertools
import os
import random
import statistics
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import alternation as alt
import alternation_null as AN
import skip_junction as SJ

SEED = 102001
SAMPLES = 200
BURN = 50
THIN = 5
CHAINS = 4
WORKERS = 12
LADDER = AN.LADDER
CLUSTER_LADDER = (0.1, 0.125, 0.15, 0.175, 0.2, 0.3)
PLANT_LADDER = (0.3, 0.5, 0.7, 0.8, 0.9, 1.0)
PLANT_TARGET = 0.922                      # K(1) of the manuscript, sections 100-101
CLUSTER_TARGET = 1.047                    # section 101: same-class share at d = 3-6, 0.405 / 0.387 under independence
RHAT_MAX, ESS_MIN, DRIFT_MAX = AN.RHAT_MAX, AN.ESS_MIN, AN.DRIFT_MAX
STATS = ('runs', 'windows', 'S1', 'S2', 'S3', 'N1', 'N2', 'N3')
edges = AN.edges


def log(*a):
    print(*a, file=sys.stderr, flush=True)


near = voy.near


# ---------- measures ----------

def readable(r):
    return [k for k, w in enumerate(r['words']) if w is not None]


def pair_counts(inn):
    """-> 12 counts: (same, non-near pairs) for d = 1, 2, 3-6, then (near, all pairs) for d = 1, 2, 3-6."""
    c = [0] * 12
    n = len(inn)
    cl = [alt.cls(w) for w in inn]
    ok = [len(w) >= 3 for w in inn]
    for d in range(1, 7):
        b = 0 if d == 1 else 1 if d == 2 else 2
        for i in range(n - d):
            if not (ok[i] and ok[i + d]):
                continue
            x = near(inn[i], inn[i + d])
            c[6 + 2 * b] += x
            c[7 + 2 * b] += 1
            if not x:
                c[2 * b] += cl[i] == cl[i + d]
                c[2 * b + 1] += 1
    return c


def stats(rows, subsets):
    """-> {subset: {stat: value}}; pairs over the internal readable words of each line, unreadable words dropped
    (as the pages of sections 100-101)."""
    b = alt.batch(rows, subsets)
    member = [[] for _ in rows]
    for name, ix in subsets:
        for i in ix:
            member[i].append(name)
    acc = {name: [0] * 12 for name, _ in subsets}
    for li, r in enumerate(rows):
        if not member[li]:
            continue
        inn = [w for w in r['words'] if w is not None][1:-1]
        if len(inn) < 2:
            continue
        c = pair_counts(inn)
        for name in member[li]:
            a = acc[name]
            for k in range(12):
                a[k] += c[k]
    out = {}
    for name, _ in subsets:
        a = acc[name]
        f = lambda h, m: h / m if m else float('nan')  # noqa: E731
        out[name] = dict(runs=b[name, False][0], windows=b[name, False][1],
                         S1=f(a[0], a[1]), S2=f(a[2], a[3]), S3=f(a[4], a[5]),
                         N1=f(a[6], a[7]), N2=f(a[8], a[9]), N3=f(a[10], a[11]))
    return out


def independence_s3(rows):
    """Section 101's 'under independence' at d = 3-6: pooled left and right class counts of the non-near pairs."""
    nl, nr = Counter(), Counter()
    for r in rows:
        inn = [w for w in r['words'] if w is not None][1:-1]
        n = len(inn)
        for d in range(3, 7):
            for i in range(n - d):
                x, y = inn[i], inn[i + d]
                if len(x) < 3 or len(y) < 3 or near(x, y):
                    continue
                nl[alt.cls(x)] += 1
                nr[alt.cls(y)] += 1
    tot = sum(nl.values())
    return sum(nl[c] * nr[c] for c in 'QCX') / tot / tot


def line_tables(rows):
    return [Counter((edges(a)[1], edges(b)[0]) for a, b in zip(r['words'], r['words'][1:]) if a and b) for r in rows]


# ---------- nulls ----------

def internal_slots(r):
    return readable(r)[1:-1]


def shuffle_rows(rows, rng, scope):
    """Internal readable words shuffled inside their line ('line') or across the lines of their page ('page');
    edges, unreadable slots and line lengths stay in place."""
    out = [dict(r, words=list(r['words'])) for r in rows]
    if scope == 'line':
        groups = [[(li, k) for k in internal_slots(r)] for li, r in enumerate(rows)]
    else:
        by_page = {}
        for li, r in enumerate(rows):
            by_page.setdefault(r['page'], []).extend((li, k) for k in internal_slots(r))
        groups = list(by_page.values())
    for g in groups:
        ws = [rows[li]['words'][k] for li, k in g]
        rng.shuffle(ws)
        for (li, k), w in zip(g, ws):
            out[li]['words'][k] = w
    return out


class Chain:
    """Section 84's chain with moves inside a line: i uniform over movable internal words, j uniform over the
    internal words of i's line; accepted only if the junction pairs touched stay the same multiset."""

    def __init__(self, rows):
        self.rows = rows
        self.words, self.prev, self.next, self.slot = [], [], [], []
        self.group = []
        for li, r in enumerate(rows):
            inner = set(internal_slots(r))
            members = []
            for k, w in enumerate(r['words']):
                if w is None:
                    continue
                p = len(self.words)
                self.words.append(w)
                self.slot.append((li, k))
                self.prev.append(p - 1 if k and r['words'][k - 1] is not None else -1)
                self.next.append(-1)
                if self.prev[p] >= 0:
                    self.next[p - 1] = p
                self.group.append(None)
                if k in inner:
                    members.append(p)
            if len(members) >= 2:
                for p in members:
                    self.group[p] = members
        self.movable = [p for p, g in enumerate(self.group) if g is not None]
        self.n = len(self.movable)
        self.accepted = self.proposed = 0

    def pairs(self, ks):
        w, pr = self.words, self.prev
        return sorted((edges(w[pr[k]])[1], edges(w[k])[0]) for k in ks)

    def step(self, rng):
        self.proposed += 1
        i = self.movable[rng.randrange(self.n)]
        g = self.group[i]
        j = g[rng.randrange(len(g))]
        w = self.words
        a, b = w[i], w[j]
        if i == j or a == b:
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


# ---------- jobs (forked workers read TEXTS) ----------

TEXTS = {}


def _job(args):
    key, kind, seed, thin, samples, groups = args
    rows = TEXTS[key]
    subsets = AN.subsets_for(rows, groups)
    rng = random.Random(seed)
    out = []
    if kind in ('line', 'page'):
        for _ in range(samples):
            out.append(stats(shuffle_rows(rows, rng, kind), subsets))
        return out, None, None
    ch = Chain(rows)
    tables = line_tables(rows)
    edge_words = [(r['words'][s[0]], r['words'][s[-1]]) if s else None for r in rows for s in [readable(r)]]
    orig = {p: alt.cls(ch.words[p]) for p in ch.movable if alt.cls(ch.words[p]) in ('Q', 'C')}
    ch.sweep(rng, BURN)
    moved = []
    for _ in range(samples):
        ch.sweep(rng, thin)
        rs = ch.state()
        assert line_tables(rs) == tables
        assert [(r['words'][s[0]], r['words'][s[-1]]) if s else None for r in rs for s in [readable(r)]] == edge_words
        assert [sorted(w for w in r['words'] if w) for r in rs] == [sorted(w for w in r['words'] if w) for r in rows]
        moved.append(sum(alt.cls(ch.words[p]) != c for p, c in orig.items()) / len(orig))
        out.append(stats(rs, subsets))
    return out, statistics.mean(moved), ch.accepted / ch.proposed


def run_jobs(jobs):
    with multiprocessing.get_context('fork').Pool(min(WORKERS, len(jobs))) as p:
        return p.map(_job, jobs)


def summary(obs, vals):
    if not all(v == v for v in vals + [obs]):
        return (float('nan'),) * 4
    mean = statistics.mean(vals)
    sd = statistics.pstdev(vals)
    return mean, sd, obs / mean if mean else float('nan'), (obs - mean) / sd if sd else float('nan')


def convergence(chains, stat):
    series = [[s['all'][stat] for s in c] for c in chains]
    r, e, d = AN.split_rhat(series), AN.ess(series), AN.drift(series)
    return r <= RHAT_MAX and e >= ESS_MIN and d <= DRIFT_MAX, r, e, d, [round(statistics.mean(c), 4) for c in series]


# ---------- gates ----------

def g0(data):
    ok = True
    zl = data[0][1]
    pages, last = [], None
    for r in zl:
        if r['page'] != last:
            pages.append([]); last = r['page']
        ws = [w for w in r['words'] if w is not None]
        if ws:
            pages[-1].append(ws)
    r = SJ.ratios(SJ.count(pages))
    got = (f'{r["K1"]:.3f}', f'{r["Kj1"]:.3f}')
    s = stats(zl, [('all', range(len(zl)))])['all']
    got2 = f'{s["S1"] / s["S3"]:.3f}'
    ok &= got == ('0.922', '0.960') and got2 == '0.922'
    print(f'G0 K(1), Kj(1) as sections 100-101: {got}, K(1) by this script {got2} (need 0.922, 0.960)')
    for (label, rows), need in zip(data, (170, 116)):
        runs = stats(rows, [('all', range(len(rows)))])['all']['runs']
        ok &= runs == need
        print(f'G0 runs {label}: {runs} (need {need}, section 84)')
    print('G0', 'passed' if ok else 'FAILED', flush=True)
    return ok


def clustered(rows, s, rng):
    """G1b: internal words pooled over the whole text; every line gets a preferred class Q or C; each internal slot
    takes a word of that class with probability s (if any is left), otherwise a word drawn from the whole pool."""
    out = [dict(r, words=list(r['words'])) for r in rows]
    slots = [(li, k) for li, r in enumerate(rows) for k in internal_slots(r)]
    pool = [rows[li]['words'][k] for li, k in slots]
    rng.shuffle(pool)
    by = {c: [w for w in pool if alt.cls(w) == c] for c in 'QCX'}
    alive = {c: len(v) for c, v in by.items()}
    prefer = {}
    for li, k in slots:
        c = prefer.setdefault(li, rng.choice('QC'))
        if not (rng.random() < s and alive[c]):
            tot = sum(alive.values())
            x = rng.randrange(tot)
            c = 'Q' if x < alive['Q'] else 'C' if x < alive['Q'] + alive['C'] else 'X'
        alive[c] -= 1
        out[li]['words'][k] = by[c][alive[c]]
    assert not any(alive.values())
    return out


def plant_share(rows, p, rng):
    """alternation.plant with the share of planted lines p instead of 0.3."""
    out = []
    for r in rows:
        ws = r['words'][:]
        if rng.random() < p:
            pools = {c: [w for w in ws if alt.cls(w) == c] for c in ('Q', 'C')}
            c = max(('Q', 'C'), key=lambda c: len(pools[c]))
            for i, w in enumerate(ws):
                if alt.cls(w) not in pools:
                    continue
                if not pools[c]:
                    c = 'C' if c == 'Q' else 'Q'
                ws[i] = pools[c].pop()
                c = 'C' if c == 'Q' else 'Q'
        out.append(dict(r, words=ws))
    return out


def gates(rows):
    """rows: ZL3b. -> True if every gate passes."""
    base = alt.shuffle(rows, random.Random(81101))          # the section 81 / 84 controls
    planted = alt.plant(base, random.Random(81102))
    TEXTS['G1'] = base
    TEXTS['G2'] = planted
    best = None
    for s in CLUSTER_LADDER:
        t = clustered(rows, s, random.Random(SEED + 30))
        st = stats(t, [('all', range(len(t)))])['all']
        ratio = st['S3'] / independence_s3(t)
        print(f'G1b ladder s={s}: S3 / independence {ratio:.4f} (target {CLUSTER_TARGET})')
        if best is None or abs(ratio - CLUSTER_TARGET) < abs(best[1] - CLUSTER_TARGET):
            best = (s, ratio, t)
    TEXTS['G1b'] = best[2]
    print(f'G1b chosen s={best[0]} ratio {best[1]:.4f}')
    best = None
    for p in PLANT_LADDER:
        t = plant_share(base, p, random.Random(81102))
        st = stats(t, [('all', range(len(t)))])['all']
        k1 = st['S1'] / st['S3']
        print(f'G2b ladder p={p}: K(1) {k1:.4f} (target {PLANT_TARGET})')
        if best is None or abs(k1 - PLANT_TARGET) < abs(best[1] - PLANT_TARGET):
            best = (p, k1, t)
    TEXTS['G2b'] = best[2]
    print(f'G2b chosen p={best[0]} K(1) {best[1]:.4f}')
    for f in (1,) + LADDER:
        TEXTS[f'G3_{f}'] = AN.junction_chain(rows, f, 84301 + (f if f > 1 else 0))
    keys = ['G1', 'G1b', 'G2', 'G2b'] + [f'G3_{f}' for f in (1,) + LADDER]
    jobs = []
    for i, k in enumerate(keys):
        jobs.append((k, 'chain', SEED + 100 + i, THIN, SAMPLES, False))
        jobs.append((k, 'line', SEED + 200 + i, THIN, SAMPLES, False))
    jobs.append(('G2', 'chain', SEED + 300, 2 * THIN, SAMPLES, False))
    jobs += [('G2', 'chain', SEED + 400 + 10 * c, THIN, SAMPLES, False) for c in range(CHAINS)]
    t0 = time.time()
    res = run_jobs(jobs)
    log(f'gates seconds={time.time() - t0:.0f}')
    by = dict(zip([(j[0], j[1], j[3], j[2]) for j in jobs], res))
    z = {}
    for i, k in enumerate(keys):
        obs = stats(TEXTS[k], [('all', range(len(TEXTS[k])))])['all']
        for kind in ('chain', 'line'):
            vals, mv, acc = by[k, kind, THIN, SEED + (100 if kind == 'chain' else 200) + i]
            for st in ('runs', 'S1'):
                m, sd, ratio, zz = summary(obs[st], [v['all'][st] for v in vals])
                z[k, kind, st] = zz
                print(f'GATE {k} {kind} {st}: obs {obs[st]:.4f} null {m:.4f} (SD {sd:.4f}) ratio {ratio:.3f} z {zz:.2f}'
                      + (f' moved_QC {mv:.3f} acceptance {acc:.3f}' if kind == 'chain' else ''))
    strong = next((f for f in LADDER if z[f'G3_{f}', 'line', 'runs'] > 3), None)
    print(f'G3 first ladder factor with line-shuffle z(runs) > 3: {strong}')
    g1 = abs(z['G1', 'chain', 'runs']) <= 3 and abs(z['G1', 'chain', 'S1']) <= 3
    g1b = abs(z['G1b', 'chain', 'runs']) <= 3 and abs(z['G1b', 'chain', 'S1']) <= 3
    g2 = z['G2', 'chain', 'runs'] > 3
    g2b = z['G2b', 'chain', 'runs'] > 3 and z['G2b', 'chain', 'S1'] < -3
    g3 = all(abs(z[f'G3_{f}', 'chain', st]) <= 3 for f in ((1, strong) if strong else (1,)) for st in ('runs', 'S1'))
    a = [v['all']['runs'] for v in by['G2', 'chain', THIN, SEED + 102][0]]
    b = [v['all']['runs'] for v in by['G2', 'chain', 2 * THIN, SEED + 300][0]]
    g4a = abs(statistics.mean(a) - statistics.mean(b)) <= 0.5 * statistics.pstdev(a)
    print(f'G4 thinning: runs mean thin{THIN} {statistics.mean(a):.2f} thin{2 * THIN} {statistics.mean(b):.2f} '
          f'SD {statistics.pstdev(a):.2f}')
    chains = [by['G2', 'chain', THIN, SEED + 400 + 10 * c][0] for c in range(CHAINS)]
    g4b = True
    for st in ('runs', 'S1'):
        ok, r, e, d, means = convergence(chains, st)
        g4b &= ok
        print(f'G4 convergence on G2, {st}: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok}')
    for name, v in (('G1', g1), ('G1b', g1b), ('G2', g2), ('G2b', g2b), ('G3', g3), ('G4', g4a and g4b)):
        print(f'GATE {name}', 'passed' if v else 'FAILED')
    ok = g1 and g1b and g2 and g2b and g3 and g4a and g4b
    print('GATES', 'passed' if ok else 'FAILED', flush=True)
    return ok


# ---------- selftest ----------

def selftest():
    def row(ws, page='p'):
        return dict(page=page, words=ws, section='S', lang='B')
    rows = [row(['dain', 'qoky', 'chy', 'qoky', 'shy', 'dan', 'qokn', 'chol']), row(['chn', None, 'qoky', 'chedy', 'dy']),
            row(['shy', 'qoky', 'chy', 'qol', 'ol'], 'q'), row(['ol', 'qoky', 'ol', 'chy', 'qoky', 'am'], 'q')]
    for seed in range(30):
        ch = Chain(rows)
        rng = random.Random(seed)
        ch.sweep(rng, 50)
        rs = ch.state()
        assert line_tables(rs) == line_tables(rows)
        assert [[w is None for w in r['words']] for r in rs] == [[w is None for w in r['words']] for r in rows]
        for r, q in zip(rs, rows):
            s = readable(q)
            assert sorted(w for w in r['words'] if w) == sorted(w for w in q['words'] if w)
            assert (r['words'][s[0]], r['words'][s[-1]]) == (q['words'][s[0]], q['words'][s[-1]])
        for scope in ('line', 'page'):
            sh = shuffle_rows(rows, random.Random(seed), scope)
            for r, q in zip(sh, rows):
                s = readable(q)
                assert (r['words'][s[0]], r['words'][s[-1]]) == (q['words'][s[0]], q['words'][s[-1]])
                if scope == 'line':
                    assert sorted(w for w in r['words'] if w) == sorted(w for w in q['words'] if w)
    # Uniformity on a tiny case: every reachable arrangement of the internal words equally often.
    tiny = [row(['dy', 'ay', 'qoy', 'chy', 'by', 'qoy', 'shy', 'dal'])]
    seen = Counter()
    ch = Chain(tiny)
    rng = random.Random(1)
    for _ in range(3000000):
        ch.step(rng)
        seen[tuple(ch.words)] += 1
    lo, hi = min(seen.values()), max(seen.values())
    w = tiny[0]['words']
    valid = {(w[0],) + p + (w[-1],) for p in itertools.permutations(w[1:-1])
             if line_tables([dict(tiny[0], words=[w[0], *p, w[-1]])]) == line_tables(tiny)}
    assert set(seen) == valid and hi / lo < 1.15, (len(seen), len(valid), lo, hi)
    # A binding case: mixed ends and starts, so the table forbids part of the permutations.
    tight = [row(['dy', 'qol', 'chy', 'or', 'qoy', 'shol', 'okal', 'dal'])]
    seen2 = Counter()
    ch = Chain(tight)
    rng = random.Random(2)
    for _ in range(3000000):
        ch.step(rng)
        seen2[tuple(ch.words)] += 1
    w = tight[0]['words']
    perms = set(itertools.permutations(w[1:-1]))
    valid2 = {(w[0],) + p + (w[-1],) for p in perms
              if line_tables([dict(tight[0], words=[w[0], *p, w[-1]])]) == line_tables(tight)}
    lo2, hi2 = min(seen2.values()), max(seen2.values())
    assert set(seen2) <= valid2 and len(valid2) < len(perms) and len(seen2) > 1 and hi2 / lo2 < 1.15, \
        (len(seen2), len(valid2), len(perms), lo2, hi2)
    # Measures on a hand-checked line: internal words qoky chy qoky shy dan qokn.
    st = stats([rows[0]], [('all', [0])])['all']
    # d = 1 pairs: qoky-chy, chy-qoky, qoky-shy, shy-dan, dan-qokn: none of one class, none one sign apart
    assert st['S1'] == 0 and st['N1'] == 0, st
    print(f'SELFTEST passed; tiny case: {len(seen)} of {len(valid)} valid arrangements reached, counts {lo}..{hi}; '
          f'binding case: {len(seen2)} reached of {len(valid2)} valid ({len(perms)} permutations), '
          f'counts {lo2}..{hi2}')


# ---------- main ----------

def timing(data):
    rows = data[0][1]
    ch = Chain(rows)
    rng = random.Random(1)
    t0 = time.time()
    ch.sweep(rng, 1)
    t1 = time.time()
    stats(ch.state(), AN.subsets_for(rows, True))
    t2 = time.time()
    print(f'TIMING movable={ch.n} words={len(ch.words)} one_sweep_seconds={t1 - t0:.2f} '
          f'stats_seconds={t2 - t1:.2f} acceptance={ch.accepted / ch.proposed:.4f}')
    per_chain = (BURN + SAMPLES * THIN) * (t1 - t0) + SAMPLES * (t2 - t1)
    print(f'TIMING one chain of {SAMPLES} samples about {per_chain / 60:.0f} minutes')


def real(data):
    for label, rows in data:
        TEXTS[label] = rows
    jobs = []
    for d, (label, rows) in enumerate(data):
        jobs += [(label, 'chain', SEED + 1000 + 100 * d + 10 * c, THIN, SAMPLES, True) for c in range(CHAINS)]
        jobs += [(label, kind, SEED + 1050 + 100 * d + i, THIN, SAMPLES, True) for i, kind in enumerate(('line', 'page'))]
    t0 = time.time()
    res = run_jobs(jobs)
    log(f'real seconds={time.time() - t0:.0f}')
    by = {}
    for j, r in zip(jobs, res):
        by.setdefault((j[0], j[1]), []).append(r)
    verdict = {}
    for label, rows in data:
        subsets = AN.subsets_for(rows, True)
        obs = stats(rows, subsets)
        chains = [r[0] for r in by[label, 'chain']]
        pooled = [s for c in chains for s in c]
        moved = statistics.mean(r[1] for r in by[label, 'chain'])
        acc = statistics.mean(r[2] for r in by[label, 'chain'])
        print(f'\n== {label}: chain moved_QC {moved:.3f} acceptance {acc:.3f}; independence S3 '
              f'{independence_s3(rows):.4f}')
        conv = {}
        for st in ('runs', 'S1'):
            conv[st] = convergence(chains, st)
            ok, r, e, d, means = conv[st]
            print(f'CONVERGENCE {label} {st}: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok}')
        nulls = {'page': by[label, 'page'][0][0], 'line': by[label, 'line'][0][0], 'chain': pooled}
        for name, _ in subsets:
            for st in STATS:
                o = obs[name][st]
                parts = []
                for kind in ('page', 'line', 'chain'):
                    m, sd, ratio, zz = summary(o, [v[name][st] for v in nulls[kind]])
                    parts.append(f'{kind} {m:.4f} sd {sd:.4f} ratio {ratio:.3f} z {zz:.2f}')
                print(f'RES {label} {name} {st} obs {o:.4f} | ' + ' | '.join(parts))
            q = lambda x, y: x / y if y else float('nan')  # noqa: E731  (a small subset may have no pairs)
            k = {kind: (statistics.mean(q(v[name]['S1'], v[name]['S3']) for v in nulls[kind]),
                        statistics.mean(q(v[name]['N2'], v[name]['N3']) for v in nulls[kind])) for kind in nulls}
            print(f'RATIO {label} {name} K1 obs {q(obs[name]["S1"], obs[name]["S3"]):.3f} '
                  f'W2 obs {q(obs[name]["N2"], obs[name]["N3"]):.3f} | '
                  + ' | '.join(f'{kind} K1 {k[kind][0]:.3f} W2 {k[kind][1]:.3f}' for kind in nulls))
        a = obs['all']
        verdict[label] = {st: summary(a[st], [v['all'][st] for v in pooled]) + (conv.get(st, (True,))[0],)
                          for st in ('runs', 'S1')}
    print()
    for label in verdict:
        for st in ('runs', 'S1'):
            m, sd, ratio, zz, ok = verdict[label][st]
            print(f'VERDICT_INPUT {label} {st}: ratio {ratio:.3f} z {zz:.2f} converged {ok}')
    labels = list(verdict)
    if not all(verdict[l]['runs'][4] for l in labels):
        v1 = 'undecided (no convergence)'
    elif all(verdict[l]['runs'][3] > 3 and verdict[l]['runs'][2] >= 1.3 for l in labels):
        v1 = 'order inside the line beyond the line make-up and the junction'
    elif all(verdict[l]['runs'][3] <= 2 for l in labels):
        v1 = 'the line make-up and the junction explain the runs'
    else:
        v1 = 'undecided'
    if not all(verdict[l]['S1'][4] for l in labels):
        v2 = 'undecided (no convergence)'
    elif all(verdict[l]['S1'][3] < -3 for l in labels):
        v2 = 'adjacent repulsion beyond the junction and the line make-up'
    elif all(abs(verdict[l]['S1'][3]) <= 2 for l in labels):
        v2 = 'the line make-up and the junction explain the adjacent repulsion'
    else:
        v2 = 'undecided'
    print(f'VERDICT runs: {v1}')
    print(f'VERDICT adjacent S1: {v2}')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SAMPLES} burn={BURN} thin={THIN} chains={CHAINS} seed={SEED}')
    selftest()
    if '--selftest' in args:
        return
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    data = AN.load()
    if '--timing' in args:
        timing(data)
        return
    if not g0(data):
        sys.exit(1)
    if not gates(data[0][1]):
        sys.exit(1)
    if '--real' not in args:
        return
    real(data)


if __name__ == '__main__':
    main()
