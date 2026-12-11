"""Section 111: is the gallows order of the stars lines (sections 106-107, 110) a rule between neighbours or a shared
gallows over a stretch of the line?

A neighbour rule (each word takes the gallows of the word before it) makes the excess at distance d = 1; a stretch
of the line with one gallows makes it at d = 2 as well. Sections 106-107 measured d = 1 only.
Null: star_fclass.CChain (line make-up, junction table of every line and the class sequence held), as 106-110.
Measures over pairs of words d apart inside a line, both readable and not similar (word_order.similar):
  Gn1, Gn2, Gn3   the G statistic of gallows(left) x gallows(right) at d = 1, 2, 3 (Gn1 is section 107's Gn).
Gates on ZL3b stars lines (before the rule is written; the manuscript's Gn2 and Gn3 are not computed before):
  G0  base (one state of the section-102 chain): |z(Gn2)| <= 2
  G1  planted neighbour rule (star_nocopy.plant_attraction), the ladder step whose Gn1 ratio is nearest the stars'
      1.28: |z(Gn2)| <= 2 (a neighbour rule of the stars' size does not show at d = 2)
  G2  planted stretches: in a share of the lines the internal words are re-dealt inside their class so that each
      half of the line takes, where it can, one gallows value drawn from the line; share picked the same way:
      z(Gn2) > 3
  G4  4 chains on the G2 text: R-hat <= 1.05, ESS >= 100, drift <= 0.6 SD for Gn2
Rule (stars lines of ZL3b, RF1b, IT2a; convergence as section 103):
  'a stretch of the line' if z(Gn2) > 3 on all three; 'neighbours only' if |z(Gn2)| <= 2 on all three;
  otherwise 'undecided'. Gn3 is reported.
usage: python3 -I scripts/star_reach.py --selftest | --gates | --real
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alternation as alt
import alternation_null as AN
import line_class_order as LCO
import star_fclass as SFC
import star_feature as SF
import star_nocopy as SNC
import star_runs as SR
import star_runs_it as SRI

SEED = 111001
DS = (1, 2, 3)
STATS = tuple(f'Gn{d}' for d in DS)
TARGET = 1.28
PLANT_LADDER = SNC.PLANT_LADDER
F = 'gallows'


def measure(rows):
    pairs = {d: [] for d in DS}
    for r in rows:
        ws = r['words']
        for d in DS:
            for a, b in zip(ws, ws[d:]):
                if a and b and not SNC.similar(a, b):
                    pairs[d].append((SF.feature(F, a), SF.feature(F, b)))
    return {f'Gn{d}': SFC.gstat(pairs[d]) for d in DS}


def compare(rows, samples):
    obs = measure(rows)
    return {st: LCO.summary(obs[st], [s[st] for s in samples]) + (obs[st],) for st in STATS}


def plant_stretch(rows, p, rng):
    """In a share p of the lines the internal readable words are re-dealt inside their class, left to right: each half
    of the internal slots gets a gallows value drawn from the line's internal words, and each slot takes, from the words
    of its class still in the pool, one with that value if there is one, otherwise the first. Class sequence and the
    multiset of every line stay."""
    out = []
    for r in rows:
        ws = r['words'][:]
        inn = LCO.internal_slots(r)
        if inn and rng.random() < p:
            pools = {}
            for k in inn:
                pools.setdefault(alt.cls(ws[k]), []).append(ws[k])
            for v in pools.values():
                rng.shuffle(v)
            vals = [SF.feature(F, ws[k]) for k in inn]
            want = (rng.choice(vals), rng.choice(vals))
            for m, k in enumerate(inn):
                pool = pools[alt.cls(ws[k])]
                g = want[m >= len(inn) / 2]
                good = [i for i, w in enumerate(pool) if SF.feature(F, w) == g]
                ws[k] = pool.pop(good[0] if good else 0)
        out.append(dict(r, words=ws))
    return out


TEXTS = {}


def _job(args):
    key, seed, samples = args
    rows = TEXTS[key]
    rng = random.Random(seed)
    ch = SFC.CChain(rows)
    tables = LCO.line_tables(rows)
    cseq = [[alt.cls(w) if w else None for w in r['words']] for r in rows]
    ch.sweep(rng, SR.BURN)
    out = []
    for _ in range(samples):
        ch.sweep(rng, SR.THIN)
        rs = ch.state()
        assert LCO.line_tables(rs) == tables
        assert [[alt.cls(w) if w else None for w in r['words']] for r in rs] == cseq
        out.append(measure(rs))
    return out, ch.accepted / ch.proposed


def run_jobs(jobs):
    with multiprocessing.get_context('fork').Pool(min(SR.WORKERS, len(jobs))) as p:
        return p.map(_job, jobs)


def convergence(chains, stat):
    series = [[s[stat] for s in c] for c in chains]
    r, e, d = AN.split_rhat(series), AN.ess(series), AN.drift(series)
    return r <= SR.RHAT_MAX and e >= SR.ESS_MIN and d <= SR.DRIFT_MAX, r, e, d


def show(tag, c):
    print(f'{tag}: ' + '; '.join(f'{st} {c[st][4]:.1f}/{c[st][0]:.1f} (SD {c[st][1]:.1f}) r {c[st][2]:.3f} '
                                 f'z {c[st][3]:.2f}' for st in STATS), flush=True)


def gates(zl):
    base = SR.chain_state(SR.stars(zl), 103101)
    TEXTS['G0'] = base
    jobs = [('G0', SEED + 100, SR.SAMPLES)]
    for k, p in enumerate(PLANT_LADDER):
        TEXTS['G1', p] = SNC.plant_attraction(base, F, p, random.Random(SEED + 200 + k))
        TEXTS['G2', p] = plant_stretch(base, p, random.Random(SEED + 300 + k))
        jobs += [(('G1', p), SEED + 400 + k, SR.SAMPLES // 2), (('G2', p), SEED + 500 + k, SR.SAMPLES // 2)]
    t0 = time.time()
    res = {j[0]: r for j, r in zip(jobs, run_jobs(jobs))}
    print(f'gates seconds={time.time() - t0:.0f}', file=sys.stderr)
    g0 = compare(base, res['G0'][0])
    show('G0', g0)
    chosen = {}
    for kind in ('G1', 'G2'):
        best = None
        for p in PLANT_LADDER:
            c = compare(TEXTS[kind, p], res[kind, p][0])
            show(f'{kind} share {p}', c)
            if best is None or abs(c['Gn1'][2] - TARGET) < abs(best[1]['Gn1'][2] - TARGET):
                best = (p, c)
        chosen[kind] = best
        print(f'{kind} chosen {best[0]} (Gn1 ratio {best[1]["Gn1"][2]:.3f})')
    res4 = run_jobs([(('G2', chosen['G2'][0]), SEED + 600 + c, SR.SAMPLES) for c in range(SR.CHAINS)])
    ok4, r, e, d = convergence([x[0] for x in res4], 'Gn2')
    print(f'G4 Gn2: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} PASS={ok4}')
    ok0 = abs(g0['Gn2'][3]) <= 2
    ok1 = abs(chosen['G1'][1]['Gn2'][3]) <= 2
    ok2 = chosen['G2'][1]['Gn2'][3] > 3
    ok = ok0 and ok1 and ok2 and ok4
    print(f'GATES: G0 {ok0} (z Gn2 {g0["Gn2"][3]:.2f}) G1 {ok1} (z Gn2 {chosen["G1"][1]["Gn2"][3]:.2f}) '
          f'G2 {ok2} (z Gn2 {chosen["G2"][1]["Gn2"][3]:.2f}) G4 {ok4} ->', 'passed' if ok else 'FAILED')
    return ok


def real(data):
    jobs = []
    for d, (label, rows) in enumerate(data):
        TEXTS[label] = SR.stars(rows)
        jobs += [(label, SEED + 10000 + 100 * d + c, SR.SAMPLES) for c in range(SR.CHAINS)]
    out = run_jobs(jobs)
    res = {}
    for j, r in zip(jobs, out):
        res.setdefault(j[0], []).append(r)
    vs = []
    for label, _ in data:
        chains = [r[0] for r in res[label]]
        c = compare(TEXTS[label], [x for ch in chains for x in ch])
        ok, r, e, dd = convergence(chains, 'Gn2')
        print(f'\n{label}: lines {len(TEXTS[label])} acceptance {statistics.mean(x[1] for x in res[label]):.3f}')
        print(f'CONVERGENCE {label} Gn2: rhat {r:.4f} ess {e:.1f} drift_sd {dd:.3f} PASS={ok}')
        for st in STATS:
            m, sd, ratio, zz, obs = c[st]
            print(f'RES {label} {st}: obs {obs:.1f} chain {m:.2f} (SD {sd:.2f}) ratio {ratio:.3f} z {zz:.2f}')
        vs.append((c['Gn2'][2], c['Gn2'][3], ok))
    print()
    for (label, _), v in zip(data, vs):
        print(f'VERDICT_INPUT {label}: Gn2 ratio {v[0]:.3f} z {v[1]:.2f} converged {v[2]}')
    if not all(v[2] for v in vs):
        out = 'undecided (no convergence)'
    elif all(v[1] > 3 for v in vs):
        out = 'a stretch of the line'
    elif all(abs(v[1]) <= 2 for v in vs):
        out = 'neighbours only'
    else:
        out = 'undecided'
    print(f'VERDICT: {out}')


def selftest():
    rows = [dict(page='f103r', words=['dain', 'qoky', 'chty', 'qoty', 'shky', 'dan', 'qokn', 'chol', 'chedy', 'qokal',
                                      'ol'], section='S', lang='B'),
            dict(page='f103r', words=['ol', 'qoky', 'qoky', 'chy', 'shy', 'otal', 'chky', 'qoty', 'am'],
                 section='S', lang='B')]
    m = measure(rows)
    assert set(m) == set(STATS)
    n1 = sum(1 for r in rows for a, b in zip(r['words'], r['words'][1:]) if not SNC.similar(a, b))
    assert n1 == 10 + 8 - 2
    for p in (0.0, 1.0):
        pl = plant_stretch(rows, p, random.Random(5))
        assert [sorted(r['words']) for r in pl] == [sorted(r['words']) for r in rows]
        assert [[alt.cls(w) for w in r['words']] for r in pl] == [[alt.cls(w) for w in r['words']] for r in rows]
        assert [(r['words'][0], r['words'][-1]) for r in pl] == [(r['words'][0], r['words'][-1]) for r in rows]
    print('SELFTEST passed')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SR.SAMPLES} burn={SR.BURN} thin={SR.THIN} chains={SR.CHAINS} seed={SEED} '
          f'ladder={PLANT_LADDER} target={TARGET}')
    selftest()
    if '--selftest' in args:
        return
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    data = AN.load()
    data.append(('IT2a', SRI.load_it()))
    ok = gates(data[0][1])
    if '--real' in args and ok:
        real(data)


if __name__ == '__main__':
    main()
