"""Section 110: is the order of gallows beyond the class (sections 106-107) a property of the stars, of language B, or
of the whole manuscript?

Sections 106-107 found, in the stars lines only, that neighbours share their gallows more often than a chain that
holds every line's make-up, junction table and class sequence gives, and that this is not adjacent copies (Gn, z 4.23
/ 3.31 / 4.58 on ZL3b, RF1b, IT2a). No other section was measured. Here the same chain and the same measure run on
other sections, unchanged; only the set of lines differs.
Units (section and Currier language of the page, as voy.lines gives them):
  stars    section S, all lines (as sections 103-107: a check, must give the section-107 Gn of the manuscript)
  bathing  section B, language B
  herbalA  section H, language A
  herbalB  section H, language B
  pharma   section P, language A
Null: star_fclass.CChain (line make-up, junction table of every line and the class sequence held).
Measure: star_nocopy.stats - Gn, the G statistic of gallows(left) x gallows(right) over adjacent pairs inside the
lines that are not similar (equal or one sign apart dropped). Length and ending are reported, not in the rule
(length failed the section-107 gates, ending carries no order beyond the class there).
Gates on ZL3b, per unit (before the rule is written; the manuscript's Gn outside the stars is not computed before):
  G0  base (one state of the section-102 chain on the unit's lines, star_runs.chain_state): |z(Gn)| <= 2
  G1  planted adjacent copies (star_nocopy.plant_adjacent_copies), the smallest dose on the ladder with z(G) > 3:
      |z(Gn)| <= 2 at that dose (the filter removes copies the unfiltered measure sees); no dose with z(G) > 3 fails
  G2  planted attraction without copies (star_nocopy.plant_attraction), the ladder step whose G ratio is nearest the
      stars' 1.28 (section 106): z(Gn) > 3 (an order of the stars' size is seen in this unit)
  G4  4 class chains on the G2 text: R-hat <= 1.05, ESS >= 100, drift <= 0.6 SD for Gn
  a unit failing a gate is left out of the rule and reported only.
Rule, per unit that passed (ZL3b, RF1b, IT2a; convergence as section 103):
  'order' if z(Gn) > 3 on all three; 'no order' if |z(Gn)| <= 2 on all three; otherwise 'undecided'.
Summary over the units that passed (amended after the gates, before any number of the manuscript outside the stars:
only stars and herbalA passed, so the first wording, which needed bathing, cannot be met; bathing, herbalB and pharma
miss an order of the stars' size even planted, z(Gn) 1.04, 2.05, 0.72):
  'stars only'            stars 'order', herbalA 'no order';
  'also in language A'    stars 'order', herbalA 'order';
  otherwise 'undecided'.
usage: python3 -I scripts/section_order.py --selftest | --gates | --real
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
import star_nocopy as SNC
import star_runs as SR
import star_runs_it as SRI

SEED = 110001
UNITS = (('stars', 'S', None), ('bathing', 'B', 'B'), ('herbalA', 'H', 'A'), ('herbalB', 'H', 'B'),
         ('pharma', 'P', 'A'))
RULE = 'gallows'
FEATURES = SNC.FEATURES
TARGET = 1.28                       # section 106, stars ZL3b, gallows G ratio against the chain
COPY_LADDER = SNC.COPY_LADDER
PLANT_LADDER = SNC.PLANT_LADDER
STATS = SNC.STATS
ALL = 'all'


def unit_rows(rows, sec, lang):
    return [r for r in rows if r['section'] == sec and (lang is None or r['lang'] == lang)]


def measure(rows):
    return SNC.stats(rows, [(ALL, list(range(len(rows))))])[ALL]


def compare(rows, samples):
    obs = measure(rows)
    return {st: LCO.summary(obs[st], [s[st] for s in samples]) + (obs[st],) for st in STATS}


# ---------- chain jobs ----------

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
    ok = r <= SR.RHAT_MAX and e >= SR.ESS_MIN and d <= SR.DRIFT_MAX
    return ok, r, e, d, [round(statistics.mean(c), 3) for c in series]


def show(tag, c, f=RULE):
    parts = []
    for st in (f'G_{f}', f'Gn_{f}'):
        m, sd, ratio, z, obs = c[st]
        parts.append(f'{st} {obs:.1f}/{m:.1f} (SD {sd:.1f}) r {ratio:.3f} z {z:.2f}')
    print(f'{tag}: ' + '; '.join(parts))


# ---------- gates ----------

def gates(zl):
    jobs, keys = [], {}
    for ui, (u, sec, lang) in enumerate(UNITS):
        rows = unit_rows(zl, sec, lang)
        base = SR.chain_state(rows, SEED + 10 * ui)
        var = SR.variants(base)
        TEXTS[u, 'G0'] = base
        jobs.append(((u, 'G0'), SEED + 1000 * ui + 100, SR.SAMPLES))
        for k, d in enumerate(COPY_LADDER):
            TEXTS[u, 'G1', d] = SNC.plant_adjacent_copies(base, d, random.Random(SEED + 1000 * ui + 200 + k), var)
            jobs.append(((u, 'G1', d), SEED + 1000 * ui + 300 + k, SR.SAMPLES // 2))
        for k, p in enumerate(PLANT_LADDER):
            TEXTS[u, 'G2', p] = SNC.plant_attraction(base, RULE, p, random.Random(SEED + 1000 * ui + 400 + k))
            jobs.append(((u, 'G2', p), SEED + 1000 * ui + 500 + k, SR.SAMPLES // 2))
        print(f'UNIT {u}: lines {len(rows)}, words {sum(1 for r in rows for w in r["words"] if w)}')
    t0 = time.time()
    res = {j[0]: r for j, r in zip(jobs, run_jobs(jobs))}
    print(f'gates seconds={time.time() - t0:.0f}', file=sys.stderr)
    chosen = {}
    for u, _, _ in UNITS:
        print()
        samples, acc = res[u, 'G0']
        g0 = compare(TEXTS[u, 'G0'], samples)
        show(f'G0 {u} (acceptance {acc:.3f})', g0)
        g1 = None
        for d in COPY_LADDER:
            c = compare(TEXTS[u, 'G1', d], res[u, 'G1', d][0])
            show(f'G1 {u} dose {d}', c)
            if g1 is None and c[f'G_{RULE}'][3] > 3:
                g1 = (d, c)
        g2 = None
        for p in PLANT_LADDER:
            c = compare(TEXTS[u, 'G2', p], res[u, 'G2', p][0])
            show(f'G2 {u} share {p}', c)
            if g2 is None or abs(c[f'G_{RULE}'][2] - TARGET) < abs(g2[1][f'G_{RULE}'][2] - TARGET):
                g2 = (p, c)
        print(f'G1 {u} chosen {g1[0] if g1 else None}; G2 {u} chosen {g2[0]} '
              f'(G ratio {g2[1][f"G_{RULE}"][2]:.3f}, target {TARGET})', flush=True)
        chosen[u] = (g0, g1, g2)
    jobs4 = [((u, 'G2', chosen[u][2][0]), SEED + 1000 * ui + 600 + c, SR.SAMPLES)
             for ui, (u, _, _) in enumerate(UNITS) for c in range(SR.CHAINS)]
    res4 = run_jobs(jobs4)
    passed = []
    print()
    for ui, (u, _, _) in enumerate(UNITS):
        g0, g1, g2 = chosen[u]
        chains = [res4[ui * SR.CHAINS + c][0] for c in range(SR.CHAINS)]
        ok4, r, e, d, means = convergence(chains, f'Gn_{RULE}')
        print(f'G4 {u} on G2, Gn: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok4}')
        z0 = g0[f'Gn_{RULE}'][3]
        ok0 = abs(z0) <= 2
        ok1 = g1 is not None and abs(g1[1][f'Gn_{RULE}'][3]) <= 2
        z2 = g2[1][f'Gn_{RULE}'][3]
        ok2 = z2 > 3
        ok = ok0 and ok1 and ok2 and ok4
        g1s = (f'dose {g1[0]}, z G {g1[1][f"G_{RULE}"][3]:.2f}, z Gn {g1[1][f"Gn_{RULE}"][3]:.2f}'
               if g1 else 'no dose with z(G) > 3')
        print(f'GATES {u}: G0 {ok0} (z Gn {z0:.2f}) G1 {ok1} ({g1s}) G2 {ok2} (share {g2[0]}, z Gn {z2:.2f}) '
              f'G4 {ok4} ->', 'passed' if ok else 'FAILED', flush=True)
        if ok:
            passed.append(u)
    print(f'UNITS PASSED {passed}')
    return passed


# ---------- the manuscript ----------

def verdict_unit(vs):
    if not all(v[2] for v in vs):
        return 'undecided'
    if all(v[1] > 3 for v in vs):
        return 'order'
    if all(abs(v[1]) <= 2 for v in vs):
        return 'no order'
    return 'undecided'


def summary_verdict(v):
    """v: unit -> verdict, for the units that passed."""
    if v.get('stars') == 'order' and v.get('herbalA') == 'no order':
        return 'stars only'
    if v.get('stars') == 'order' and v.get('herbalA') == 'order':
        return 'also in language A'
    return 'undecided'


def real(data, passed):
    jobs = []
    for d, (label, rows) in enumerate(data):
        for ui, (u, sec, lang) in enumerate(UNITS):
            TEXTS[label, u] = unit_rows(rows, sec, lang)
            jobs += [((label, u), SEED + 20000 + 1000 * d + 100 * ui + c, SR.SAMPLES) for c in range(SR.CHAINS)]
    t0 = time.time()
    out = run_jobs(jobs)
    print(f'real seconds={time.time() - t0:.0f}', file=sys.stderr)
    res = {}
    for j, r in zip(jobs, out):
        res.setdefault(j[0], []).append(r)
    verdict = {}
    for u, _, _ in UNITS:
        print(f'\n== {u}' + ('' if u in passed else ' (failed the gates: reported only)'))
        for label, _ in data:
            rows = TEXTS[label, u]
            runs = res[label, u]
            chains = [r[0] for r in runs]
            pooled = [x for c in chains for x in c]
            c = compare(rows, pooled)
            print(f'{u} {label}: lines {len(rows)} acceptance {statistics.mean(r[1] for r in runs):.3f}')
            for f in FEATURES:
                ok, rh, e, dd, means = convergence(chains, f'Gn_{f}')
                print(f'CONVERGENCE {u} {label} {f} Gn: rhat {rh:.4f} ess {e:.1f} drift_sd {dd:.3f} PASS={ok}')
                for st in (f'G_{f}', f'Gn_{f}', f'Gw_{f}', f'same_{f}') + (('copies',) if f == RULE else ()):
                    m, sd, ratio, zz, obs = c[st]
                    print(f'RES {u} {label} {st}: obs {obs:.1f} chain {m:.2f} (SD {sd:.2f}) ratio {ratio:.3f} '
                          f'z {zz:.2f}')
                if f == RULE:
                    verdict[u, label] = (c[f'Gn_{f}'][2], c[f'Gn_{f}'][3], ok)
    print()
    v = {}
    for u, _, _ in UNITS:
        vs = [verdict[u, label] for label, _ in data]
        for (label, _), x in zip(data, vs):
            print(f'VERDICT_INPUT {u} {label}: Gn ratio {x[0]:.3f} z {x[1]:.2f} converged {x[2]}')
        out = verdict_unit(vs)
        print(f'VERDICT {u}: {out}' + ('' if u in passed else ' (not in the rule: gates failed)'))
        if u in passed:
            v[u] = out
    print(f'SUMMARY VERDICT: {summary_verdict(v)} ({v})')


def selftest():
    rows = [dict(page='f103r', words=['dain', 'qoky', 'chy'], section='S', lang='B'),
            dict(page='f78r', words=['ol', 'qoky', 'am'], section='B', lang='B'),
            dict(page='f1r', words=['ol', 'chol', 'am'], section='H', lang='A'),
            dict(page='f26r', words=['ol', 'chol', 'am'], section='H', lang='B'),
            dict(page='f58r', words=['ol', 'chol', 'am'], section='S', lang='A')]
    assert len(unit_rows(rows, 'S', None)) == 2 and len(unit_rows(rows, 'H', 'A')) == 1
    assert len(unit_rows(rows, 'B', 'B')) == 1 and len(unit_rows(rows, 'P', 'A')) == 0
    assert verdict_unit([(1.3, 4, True)] * 3) == 'order'
    assert verdict_unit([(1.3, 4, True), (1.2, 2.9, True), (1.3, 4, True)]) == 'undecided'
    assert verdict_unit([(1.0, 0.5, True)] * 3) == 'no order'
    assert verdict_unit([(1.3, 4, False)] + [(1.3, 4, True)] * 2) == 'undecided'
    O, N, U = 'order', 'no order', 'undecided'
    assert summary_verdict(dict(stars=O, herbalA=N)) == 'stars only'
    assert summary_verdict(dict(stars=O, herbalA=O)) == 'also in language A'
    assert summary_verdict(dict(stars=O, herbalA=U)) == 'undecided'
    assert summary_verdict(dict(stars=U, herbalA=O)) == 'undecided'
    m = measure([dict(page='f103r', words=['dain', 'qoky', 'qoky', 'chy', 'shy', 'otal'], section='S', lang='B')])
    assert set(m) == set(STATS) and m['copies'] == 2
    print('SELFTEST passed')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SR.SAMPLES} burn={SR.BURN} thin={SR.THIN} chains={SR.CHAINS} seed={SEED} '
          f'units={UNITS} copy_ladder={COPY_LADDER} plant_ladder={PLANT_LADDER} target={TARGET}')
    selftest()
    if '--selftest' in args:
        return
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    data = AN.load()
    data.append(('IT2a', SRI.load_it()))
    passed = gates(data[0][1])
    if '--real' in args:
        real(data, passed)


if __name__ == '__main__':
    main()
