"""Section 103: the Q/C runs left in the stars section beyond the line make-up and the junction (section 102) -
a class-order rule, or the 'A x A'' figure (a word repeated or changed by one sign two places later) that makes
QCQC as a by-product?

Section 102 found, as description, that its chain (swaps inside a line keeping every line's junction table)
reproduces the runs of the bathing section in full, while the stars section keeps 1.5 times more (z 5.2 and 3.3).
A pair copied two places later, A B A' B', is a run of four by itself whenever A and B are of different classes;
section 99-100 found an excess of one-sign pairs exactly at d = 2. A class rule makes runs of different words.

Text: the lines of section S (stars, f58 and f103-f116), ZL3b and RF1b. The chain of section 102 moves words only
inside a line, so it is run on these lines alone (line_class_order.Chain, unchanged).
Measures (the manuscript against the chain; ratio = manuscript / chain mean, z by the SD of the chain samples):
  runs      Q/C alternation runs of length >= 4, counted as alternation.batch (the 81 and 54 of section 102)
  free      copy-free runs: the same, but a run is cut where a word equals or is one sign from (word_order.similar)
            the word two places before it; the run goes on from the last two words
  N2        share of one-sign pairs at d = 2 among internal words (section 102), description
Halves: f58r-f107v and f108r-f116r (page order, cut fixed before the run).
Gates (before the rule is written), on ZL3b stars lines:
  G0  runs 81 (ZL3b) and 54 (RF1b) as section 102; runs here equal alternation.batch on every page
  G1  one state of the chain on the manuscript's stars lines after the burn-in (seed 103101): the base of G2-G4, with
      the manuscript's line make-up and junction and no order beyond them: |z| <= 3 for runs and free
      (amended before the record: the first run took the lines shuffled whole as base, as sections 84 and 102; its
      chain had about 25 runs against the manuscript's 54, and a class rule of the manuscript's size, runs x1.47,
      gave free only x1.27, z 1.35 - G2 failed; the threshold 1.3 is unchanged)
  G2  class alternation planted (alternation.plant's rearrangement) in a share p of the base lines, p from the
      ladder 0.1-0.5, the step whose runs ratio against the chain is nearest 1.5: z(free) > 3, ratio(free) >= 1.3,
      and ratio(free) >= 1.15 in each half
  G3  pair copies planted in a share q of the base lines (A B -> A B A' B', A' and B' the same word or a
      one-sign variant of the same class from the stars vocabulary, written over the next two internal words), q
      from the ladder 0.05-0.3, the step whose runs ratio is nearest 1.5: z(runs) > 3 and |z(free)| <= 2
  G4  4 chains on the G2 text: split R-hat <= 1.05, ESS >= 100, drift <= 0.6 SD for runs and free
usage: python3 -I scripts/star_runs.py --selftest | --timing | --gates | --real
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import alternation as alt
import alternation_null as AN
import line_class_order as LCO
import word_order as wo

SEED = 103001
SAMPLES = 400
BURN = 100
THIN = 5
CHAINS = 4
WORKERS = 12
SECTION = 'S'
CUT = 'f108r'                       # first page of the second half
PLANT_LADDER = (0.1, 0.15, 0.2, 0.3, 0.4, 0.5)
COPY_LADDER = (0.05, 0.1, 0.15, 0.2, 0.3)
FREE_MIN = 1.3                      # ratio of copy-free runs the rule asks
HALF_MIN = 1.15                     # and in each half
TARGET = 1.5                        # section 102, stars runs against the chain (1.50 and 1.34)
RHAT_MAX, ESS_MIN, DRIFT_MAX = AN.RHAT_MAX, AN.ESS_MIN, AN.DRIFT_MAX
STATS = ('runs', 'free', 'N2')


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------- measures ----------

def line_runs(ws):
    """-> (runs, copy-free runs) of one line; a run is counted when it reaches length 4 (alternation.batch)."""
    cs = [alt.cls(w) for w in ws]
    full = free = 0
    lf = lc = 0
    for i, c in enumerate(cs):
        qc = c in ('Q', 'C')
        alternating = i > 0 and qc and cs[i - 1] in ('Q', 'C') and c != cs[i - 1]
        lf = lf + 1 if alternating else int(qc)
        full += lf == 4
        if alternating:
            copy = lc >= 2 and ws[i - 2] is not None and wo.similar(ws[i - 2], ws[i])
            lc = 2 if copy else lc + 1
        else:
            lc = int(qc)
        free += lc == 4
    return full, free


def subsets_of(rows):
    first = [i for i, r in enumerate(rows) if voy_page_key(r['page']) < voy_page_key(CUT)]
    second = [i for i, r in enumerate(rows) if voy_page_key(r['page']) >= voy_page_key(CUT)]
    return [('all', list(range(len(rows)))), ('half1', first), ('half2', second),
            ('lang=B', [i for i, r in enumerate(rows) if r['lang'] == 'B'])]


def voy_page_key(p):
    """f58r < f103v < f108r: folio number, then r before v."""
    return int(p[1:-1]), p[-1]


def stats(rows, subsets):
    out = {}
    lc = LCO.stats(rows, subsets)
    per = [line_runs(r['words']) for r in rows]
    for name, ix in subsets:
        out[name] = dict(runs=sum(per[i][0] for i in ix), free=sum(per[i][1] for i in ix), N2=lc[name]['N2'])
    return out


# ---------- planted texts ----------

def plant_share(rows, p, rng):
    return LCO.plant_share(rows, p, rng)


def variants(rows):
    """word -> sorted list of words of the same class that are equal or one sign apart, from the text itself."""
    vocab = sorted({w for r in rows for w in r['words'] if w is not None})
    by_len = {}
    for w in vocab:
        by_len.setdefault(len(w), []).append(w)
    out = {}
    for w in vocab:
        cand = [w]
        for n in (len(w) - 1, len(w), len(w) + 1):
            cand += [v for v in by_len.get(n, ()) if v != w and alt.cls(v) == alt.cls(w) and voy.near(w, v)]
        out[w] = cand
    return out


def plant_copies(rows, q, rng):
    """In a share q of the lines: one internal pair A B of different classes Q/C, followed by two internal readable
    words, gets those two overwritten by A' B' (each the same word or a one-sign variant of the same class)."""
    var = variants(rows)
    out = []
    for r in rows:
        ws = r['words'][:]
        if rng.random() < q:
            inn = LCO.internal_slots(r)
            spots = [inn[k] for k in range(len(inn) - 3)
                     if inn[k + 3] == inn[k] + 3
                     and {alt.cls(ws[inn[k]]), alt.cls(ws[inn[k] + 1])} == {'Q', 'C'}]
            if spots:
                i = rng.choice(spots)
                ws[i + 2] = rng.choice(var[ws[i]])
                ws[i + 3] = rng.choice(var[ws[i + 1]])
        out.append(dict(r, words=ws))
    return out


# ---------- chain jobs ----------

TEXTS = {}


def _job(args):
    key, seed, samples = args
    rows = TEXTS[key]
    subsets = subsets_of(rows)
    rng = random.Random(seed)
    ch = LCO.Chain(rows)
    tables = LCO.line_tables(rows)
    ch.sweep(rng, BURN)
    out = []
    for _ in range(samples):
        ch.sweep(rng, THIN)
        rs = ch.state()
        assert LCO.line_tables(rs) == tables
        out.append(stats(rs, subsets))
    return out, ch.accepted / ch.proposed


def run_jobs(jobs):
    with multiprocessing.get_context('fork').Pool(min(WORKERS, len(jobs))) as p:
        return p.map(_job, jobs)


def convergence(chains, stat, name='all'):
    series = [[s[name][stat] for s in c] for c in chains]
    r, e, d = AN.split_rhat(series), AN.ess(series), AN.drift(series)
    return r <= RHAT_MAX and e >= ESS_MIN and d <= DRIFT_MAX, r, e, d, [round(statistics.mean(c), 3) for c in series]


def compare(rows, samples, name='all'):
    obs = stats(rows, subsets_of(rows))[name]
    return {st: LCO.summary(obs[st], [s[name][st] for s in samples]) + (obs[st],) for st in STATS}


# ---------- gates ----------

def stars(rows):
    return [r for r in rows if r['section'] == SECTION]


def g0(data):
    ok = True
    for (label, rows), need in zip(data, (81, 54)):
        s = stars(rows)
        got = stats(s, [('all', range(len(s)))])['all']['runs']
        ref = alt.batch(s, [('all', range(len(s)))])['all', False][0]
        pages = sorted({r['page'] for r in s})
        same = all(stats([r for r in s if r['page'] == p], [('all', range(sum(r['page'] == p for r in s)))])['all']
                   ['runs'] == alt.batch([r for r in s if r['page'] == p],
                                         [('all', range(sum(r['page'] == p for r in s)))])['all', False][0]
                   for p in pages)
        ok &= got == need == ref and same
        print(f'G0 {label}: stars runs {got} (alternation.batch {ref}, need {need}); per page equal {same}; '
              f'lines {len(s)}, pages {len(pages)}')
    print('G0', 'passed' if ok else 'FAILED', flush=True)
    return ok


def ladder_pick(name, make, ladder, seed):
    """Run one chain per ladder step and pick the step whose runs ratio is nearest TARGET."""
    keys = []
    for k, v in enumerate(ladder):
        key = f'{name}_{v}'
        TEXTS[key] = make(v)
        keys.append(key)
    res = run_jobs([(key, seed + k, SAMPLES // 2) for k, key in enumerate(keys)])
    best = None
    for key, v, (samples, acc) in zip(keys, ladder, res):
        c = compare(TEXTS[key], samples)
        m, sd, ratio, z, obs = c['runs']
        print(f'{name} ladder {v}: runs {obs} chain {m:.1f} (SD {sd:.1f}) ratio {ratio:.3f} z {z:.2f}; '
              f'free ratio {c["free"][2]:.3f} z {c["free"][3]:.2f}')
        if best is None or abs(ratio - TARGET) < abs(best[1] - TARGET):
            best = (v, ratio, key)
    print(f'{name} chosen {best[0]} (runs ratio {best[1]:.3f})', flush=True)
    return best[2]


def chain_state(rows, seed):
    """One state of the chain on the manuscript's lines: their make-up and junction, no order beyond them."""
    ch = LCO.Chain(rows)
    ch.sweep(random.Random(seed), BURN)
    return ch.state()


def gates(rows):
    s = stars(rows)
    base = chain_state(s, 103101)
    TEXTS['G1'] = base
    g2 = ladder_pick('G2', lambda p: plant_share(base, p, random.Random(103102)), PLANT_LADDER, SEED + 200)
    g3 = ladder_pick('G3', lambda q: plant_copies(base, q, random.Random(103103)), COPY_LADDER, SEED + 300)
    jobs = [('G1', SEED + 100, SAMPLES), (g2, SEED + 110, SAMPLES), (g3, SEED + 120, SAMPLES)]
    jobs += [(g2, SEED + 400 + 10 * c, SAMPLES) for c in range(CHAINS)]
    t0 = time.time()
    res = run_jobs(jobs)
    log(f'gates seconds={time.time() - t0:.0f}')
    z = {}
    for (key, _, _), (samples, acc) in zip(jobs[:3], res[:3]):
        c = compare(TEXTS[key], samples)
        for st in STATS:
            m, sd, ratio, zz, obs = c[st]
            z[key, st] = (ratio, zz)
            print(f'GATE {key} {st}: obs {obs:.4f} chain {m:.4f} (SD {sd:.4f}) ratio {ratio:.3f} z {zz:.2f} '
                  f'acceptance {acc:.3f}')
    ok1 = abs(z['G1', 'runs'][1]) <= 3 and abs(z['G1', 'free'][1]) <= 3
    halves = [compare(TEXTS[g2], res[1][0], h)['free'][2] for h in ('half1', 'half2')]
    print(f'GATE {g2} free by halves: ratio {halves[0]:.3f} {halves[1]:.3f} (need >= {HALF_MIN})')
    ok2 = z[g2, 'free'][1] > 3 and z[g2, 'free'][0] >= FREE_MIN and min(halves) >= HALF_MIN
    ok3 = z[g3, 'runs'][1] > 3 and abs(z[g3, 'free'][1]) <= 2
    chains = [r[0] for r in res[3:]]
    ok4 = True
    for st in ('runs', 'free'):
        ok, r, e, d, means = convergence(chains, st)
        ok4 &= ok
        print(f'G4 convergence on {g2}, {st}: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok}')
    for name, v in (('G1', ok1), ('G2', ok2), ('G3', ok3), ('G4', ok4)):
        print(f'GATE {name}', 'passed' if v else 'FAILED')
    ok = ok1 and ok2 and ok3 and ok4
    print('GATES', 'passed' if ok else 'FAILED', flush=True)
    return ok


# ---------- selftest ----------

def selftest():
    # Hand-checked lines.
    assert line_runs(['qoky', 'chy', 'qol', 'shol']) == (1, 1)
    # A B A B: the third word equals the first, the run is cut at it and goes on from (chy, qoky): never reaches 4.
    assert line_runs(['qoky', 'chy', 'qoky', 'chy']) == (1, 0)
    # one-sign variants two places later cut too; then a fresh stretch of four different words counts
    assert line_runs(['qoky', 'chy', 'qokl', 'chey', 'dal', 'qol', 'shy', 'qoty', 'cho']) == (2, 1)
    # X breaks both
    assert line_runs(['qoky', 'chy', 'dal', 'qol', 'shy']) == (0, 0)
    # a copy four places back does not cut; chy / shy two places apart would (one sign)
    assert line_runs(['qoky', 'chy', 'qol', 'shol', 'qoky']) == (1, 1)
    assert line_runs(['qoky', 'chy', 'qol', 'shy']) == (1, 0)

    def row(ws, page='f103r'):
        return dict(page=page, words=ws, section='S', lang='B')
    rows = [row(['dain', 'qoky', 'chy', 'qol', 'shy', 'dan', 'qokn', 'chol']), row(['chn', 'qoky', 'chedy', 'dy']),
            row(['ol', 'qoky', 'chy', 'qol', 'shy', 'otal', 'chy', 'am'], 'f108r')]
    sub = subsets_of(rows)
    assert dict(sub)['half1'] == [0, 1] and dict(sub)['half2'] == [2]
    assert voy_page_key('f58v') < voy_page_key('f103r') < voy_page_key('f107v') < voy_page_key('f108r')
    rng = random.Random(1)
    out = plant_copies(rows, 1.0, rng)
    for r, q in zip(out, rows):
        assert len(r['words']) == len(q['words'])
        changed = [k for k, (a, b) in enumerate(zip(r['words'], q['words'])) if a != b]
        assert len(changed) <= 2
        for k in changed:
            assert wo.similar(r['words'][k], r['words'][k - 2]) and alt.cls(r['words'][k]) == alt.cls(r['words'][k - 2])
    print('SELFTEST passed')


# ---------- main ----------

def timing(data):
    s = stars(data[0][1])
    ch = LCO.Chain(s)
    rng = random.Random(1)
    t0 = time.time()
    ch.sweep(rng, 1)
    t1 = time.time()
    stats(ch.state(), subsets_of(s))
    t2 = time.time()
    per = (BURN + SAMPLES * THIN) * (t1 - t0) + SAMPLES * (t2 - t1)
    print(f'TIMING movable={ch.n} sweep {t1 - t0:.3f}s stats {t2 - t1:.3f}s acceptance '
          f'{ch.accepted / ch.proposed:.3f}; one chain about {per / 60:.1f} minutes')


def real(data):
    jobs = []
    for d, (label, rows) in enumerate(data):
        TEXTS[label] = stars(rows)
        jobs += [(label, SEED + 1000 + 100 * d + 10 * c, SAMPLES) for c in range(CHAINS)]
    t0 = time.time()
    res = run_jobs(jobs)
    log(f'real seconds={time.time() - t0:.0f}')
    verdict = {}
    for d, (label, _) in enumerate(data):
        rows = TEXTS[label]
        chains = [r[0] for r in res[CHAINS * d:CHAINS * (d + 1)]]
        acc = statistics.mean(r[1] for r in res[CHAINS * d:CHAINS * (d + 1)])
        pooled = [s for c in chains for s in c]
        print(f'\n== {label} stars: lines {len(rows)}, acceptance {acc:.3f}')
        conv = {}
        for st in ('runs', 'free'):
            conv[st] = convergence(chains, st)
            ok, r, e, dd, means = conv[st]
            print(f'CONVERGENCE {label} {st}: rhat {r:.4f} ess {e:.1f} drift_sd {dd:.3f} means {means} PASS={ok}')
        for name, _ in subsets_of(rows):
            c = compare(rows, pooled, name)
            for st in STATS:
                m, sd, ratio, zz, obs = c[st]
                print(f'RES {label} {name} {st}: obs {obs:.4f} chain {m:.4f} (SD {sd:.4f}) ratio {ratio:.3f} z {zz:.2f}')
        verdict[label] = {name: compare(rows, pooled, name) for name in ('all', 'half1', 'half2')}
        verdict[label]['conv'] = conv['free'][0]
    print()
    labels = list(verdict)
    for label in labels:
        v = verdict[label]
        print(f'VERDICT_INPUT {label}: free ratio {v["all"]["free"][2]:.3f} z {v["all"]["free"][3]:.2f} '
              f'converged {v["conv"]}; halves ratio {v["half1"]["free"][2]:.3f} {v["half2"]["free"][2]:.3f}')
    if not all(verdict[l]['conv'] for l in labels):
        out = 'undecided (no convergence)'
    elif all(verdict[l]['all']['free'][3] > 3 and verdict[l]['all']['free'][2] >= FREE_MIN
             and min(verdict[l]['half1']['free'][2], verdict[l]['half2']['free'][2]) >= HALF_MIN for l in labels):
        out = 'a class-order rule in the stars beyond the line make-up, the junction and copies two places back'
    elif all(abs(verdict[l]['all']['free'][3]) <= 2 for l in labels):
        out = 'copies two places back explain the stars runs left by the chain'
    else:
        out = 'undecided'
    print(f'VERDICT stars runs: {out}')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SAMPLES} burn={BURN} thin={THIN} chains={CHAINS} seed={SEED} cut={CUT}')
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
