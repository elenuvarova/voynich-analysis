"""Section 104: the section-103 test of the stars runs on a third, independent transcription - Takahashi's (IT2a-n,
voynich.nu, IVTFF 2.0, version 2a of 02/02/2023 modified 25/06/2025).

Section 103 ended 'undecided' by 0.01 z: copy-free Q/C runs in the stars against the section-102 chain were x1.53,
z 4.65 on ZL3b and x1.36, z 2.99 on RF1b (threshold z > 3). RF1b is not independent of ZL3b (it is built from ZL and
GC), so a second look at the same rule on an unseen, independently made reading is the test; the threshold is not
moved. Code, measures, chain, sampling and the rule are those of star_runs.py, unchanged; only the text is new.
Gates (before the rule is written):
  G0  star_runs.py on ZL3b gives the section-103 numbers: runs 81, copy-free 59 (the chain is not rerun)
  G0b the IT2a stars text is structurally the same section: 1100-1250 lines on the same 25 pages, both halves
      non-empty, unreadable words under 1 %
  the method gates G1-G4 of section 103 are not repeated: the code is the same.
Rule (written before the run; convergence as section 103, otherwise 'undecided'):
  'class-order rule in the stars' if copy-free runs against the chain give z > 3, ratio >= 1.3, and ratio >= 1.15 in
  each half; 'copies two places back' if |z| <= 2; otherwise 'undecided'.
usage: python3 -I scripts/star_runs_it.py --gates | --real   (data/pages_it.json from scripts/fetch_data.sh)
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import hashlib
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import alternation_null as AN
import star_runs as SR

PATH = 'data/pages_it.json'
SEED = 104001
STAR_PAGES = 25


def load_it():
    with open(PATH, 'rb') as f:
        print('SHA256', PATH, hashlib.sha256(f.read()).hexdigest())
    return voy.lines(voy.load(PATH), keep_bad=True)


def gates(zl, it):
    s = SR.stars(zl)
    st = SR.stats(s, [('all', range(len(s)))])['all']
    ok0 = (st['runs'], st['free']) == (81, 59)
    print(f'G0 ZL3b stars: runs {st["runs"]} copy-free {st["free"]} (need 81, 59)')
    t = SR.stars(it)
    sub = dict(SR.subsets_of(t))
    pages = {r['page'] for r in t}
    zl_pages = {r['page'] for r in s}
    words = sum(len(r['words']) for r in t)
    bad = sum(w is None for r in t for w in r['words'])
    ok0b = 1100 <= len(t) <= 1250 and pages == zl_pages and len(pages) == STAR_PAGES and sub['half1'] \
        and sub['half2'] and bad / words < 0.01
    print(f'G0b IT2a stars: lines {len(t)}, pages {len(pages)} (same as ZL3b: {pages == zl_pages}), halves '
          f'{len(sub["half1"])} / {len(sub["half2"])} lines, unreadable {bad} of {words}')
    for name, v in (('G0', ok0), ('G0b', ok0b)):
        print(f'GATE {name}', 'passed' if v else 'FAILED')
    print('GATES', 'passed' if ok0 and ok0b else 'FAILED', flush=True)
    return ok0 and ok0b


def real(it):
    rows = SR.stars(it)
    SR.TEXTS['IT2a'] = rows
    jobs = [('IT2a', SEED + 10 * c, SR.SAMPLES) for c in range(SR.CHAINS)]
    t0 = time.time()
    res = SR.run_jobs(jobs)
    print(f'real seconds={time.time() - t0:.0f}', file=sys.stderr)
    chains = [r[0] for r in res]
    pooled = [x for c in chains for x in c]
    print(f'\n== IT2a stars: lines {len(rows)}, acceptance {statistics.mean(r[1] for r in res):.3f}')
    conv = {}
    for st in ('runs', 'free'):
        conv[st] = SR.convergence(chains, st)
        ok, r, e, d, means = conv[st]
        print(f'CONVERGENCE IT2a {st}: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok}')
    v = {}
    for name, _ in SR.subsets_of(rows):
        c = SR.compare(rows, pooled, name)
        v[name] = c
        for st in SR.STATS:
            m, sd, ratio, zz, obs = c[st]
            print(f'RES IT2a {name} {st}: obs {obs:.4f} chain {m:.4f} (SD {sd:.4f}) ratio {ratio:.3f} z {zz:.2f}')
    ratio, z = v['all']['free'][2], v['all']['free'][3]
    halves = (v['half1']['free'][2], v['half2']['free'][2])
    print(f'\nVERDICT_INPUT IT2a: free ratio {ratio:.3f} z {z:.2f} converged {conv["free"][0]}; '
          f'halves ratio {halves[0]:.3f} {halves[1]:.3f}')
    if not conv['free'][0]:
        out = 'undecided (no convergence)'
    elif z > 3 and ratio >= SR.FREE_MIN and min(halves) >= SR.HALF_MIN:
        out = 'a class-order rule in the stars beyond the line make-up, the junction and copies two places back'
    elif abs(z) <= 2:
        out = 'copies two places back explain the stars runs left by the chain'
    else:
        out = 'undecided'
    print(f'VERDICT stars runs, IT2a: {out}')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SR.SAMPLES} burn={SR.BURN} thin={SR.THIN} chains={SR.CHAINS} seed={SEED} cut={SR.CUT}')
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    zl = AN.load()[0][1]
    it = load_it()
    if not gates(zl, it):
        sys.exit(1)
    if '--real' in args:
        real(it)


if __name__ == '__main__':
    main()
