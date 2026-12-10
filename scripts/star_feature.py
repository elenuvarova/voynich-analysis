"""Section 105: is the order by class in the stars (sections 103-104) carried by the class itself, or by a feature
that goes with it - word length, word ending, gallows?

Section 104 confirmed, on an independent reading, that the stars keep more copy-free Q/C runs than the section-102
chain (line make-up and the junction table of every line held). Q words (qo-) and C words (ch-/sh-) differ in more
than their first signs, so the order may be by something else.
Null for a feature F: the section-102 chain with one more condition - two words swap only if F is the same for both,
so every line keeps also its sequence of F. If the class runs come from an order of F, this chain keeps them.
Features (glyphs as word_order.glyph):
  length   glyph count: <= 4, 5, >= 6 (44 %, 23 %, 33 % of the ZL3b stars words)
  ending   last glyph: y, n, r, l, other
  gallows  first of k, t, p/f in the word, or none
Measure: copy-free runs (star_runs.line_runs), the stars lines of ZL3b, RF1b and IT2a; chain sampling as section 103.
Gates, per feature, on ZL3b (before the rule is written):
  G1  the section-103 base (one chain state of the manuscript): |z(free)| <= 3 against the F-chain
  G2  the section-103 planted class rule (p = 0.5 on that base): z(free) > 3 and ratio >= 1.15 against the F-chain
  G4  4 F-chains on the G2 text: R-hat <= 1.05, ESS >= 100, drift <= 0.6 SD for free
  a feature failing a gate is left out of the rule.
Rule, per feature that passed (all three transcriptions; convergence as section 103):
  'the order goes beyond F' if z(free) > 3 and ratio >= 1.15 against the F-chain on all three;
  'F can carry the order' if |z(free)| <= 2 on all three; otherwise 'undecided'.
usage: python3 -I scripts/star_feature.py --selftest | --gates | --real
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alternation_null as AN
import line_class_order as LCO
import star_runs as SR
import star_runs_it as SRI
import word_order as wo

SEED = 105001
FEATURES = ('length', 'ending', 'gallows')
RATIO_MIN = 1.15
STATS = ('runs', 'free')


def feature(name, w):
    g = wo.glyph(w)
    if name == 'length':
        n = len(g)
        return 0 if n <= 4 else 1 if n == 5 else 2
    if name == 'ending':
        return g[-1] if g[-1] in ('y', 'n', 'r', 'l') else '-'
    for ch in w:
        if ch in 'ktpf':
            return 'p' if ch == 'f' else ch
    return '-'


class FChain(LCO.Chain):
    """line_class_order.Chain; a swap is proposed only between words with the same feature value."""

    def __init__(self, rows, fname):
        super().__init__(rows)
        self.f = [feature(fname, w) for w in self.words]

    def step(self, rng):
        self.proposed += 1
        i = self.movable[rng.randrange(self.n)]
        g = self.group[i]
        j = g[rng.randrange(len(g))]
        if self.f[i] != self.f[j]:
            return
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
        self.f[i], self.f[j] = self.f[j], self.f[i]
        self.accepted += 1


TEXTS = {}


def _job(args):
    key, fname, seed = args
    rows = TEXTS[key]
    subsets = SR.subsets_of(rows)
    rng = random.Random(seed)
    ch = FChain(rows, fname)
    tables = LCO.line_tables(rows)
    fseq = [[feature(fname, w) if w else None for w in r['words']] for r in rows]
    ch.sweep(rng, SR.BURN)
    out = []
    for _ in range(SR.SAMPLES):
        ch.sweep(rng, SR.THIN)
        rs = ch.state()
        assert LCO.line_tables(rs) == tables
        assert [[feature(fname, w) if w else None for w in r['words']] for r in rs] == fseq
        out.append(SR.stats(rs, subsets))
    return out, ch.accepted / ch.proposed


def run_jobs(jobs):
    with multiprocessing.get_context('fork').Pool(min(SR.WORKERS, len(jobs))) as p:
        return p.map(_job, jobs)


def gates(zl):
    s = SR.stars(zl)
    base = SR.chain_state(s, 103101)
    TEXTS['G1'] = base
    TEXTS['G2'] = LCO.plant_share(base, 0.5, random.Random(103102))
    jobs = []
    for k, f in enumerate(FEATURES):
        jobs += [('G1', f, SEED + 100 + k), ('G2', f, SEED + 110 + k)]
        jobs += [('G2', f, SEED + 200 + 10 * k + c) for c in range(SR.CHAINS)]
    t0 = time.time()
    res = dict(zip(jobs, run_jobs(jobs)))
    print(f'gates seconds={time.time() - t0:.0f}', file=sys.stderr)
    passed = []
    for k, f in enumerate(FEATURES):
        z = {}
        for key, seed in (('G1', SEED + 100 + k), ('G2', SEED + 110 + k)):
            samples, acc = res[key, f, seed]
            c = SR.compare(TEXTS[key], samples)
            for st in STATS:
                m, sd, ratio, zz, obs = c[st]
                z[key, st] = (ratio, zz)
                print(f'GATE {f} {key} {st}: obs {obs:.0f} chain {m:.2f} (SD {sd:.2f}) ratio {ratio:.3f} z {zz:.2f} '
                      f'acceptance {acc:.3f}')
        chains = [res['G2', f, SEED + 200 + 10 * k + c][0] for c in range(SR.CHAINS)]
        ok4, r, e, d, means = SR.convergence(chains, 'free')
        print(f'G4 {f} on G2, free: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok4}')
        ok1 = abs(z['G1', 'free'][1]) <= 3
        ok2 = z['G2', 'free'][1] > 3 and z['G2', 'free'][0] >= RATIO_MIN
        ok = ok1 and ok2 and ok4
        print(f'GATES {f}: G1 {ok1} G2 {ok2} G4 {ok4} ->', 'passed' if ok else 'FAILED', flush=True)
        if ok:
            passed.append(f)
    print(f'FEATURES PASSED {passed}')
    return passed


def real(data, passed):
    jobs = []
    for d, (label, rows) in enumerate(data):
        TEXTS[label] = SR.stars(rows)
        for k, f in enumerate(passed):
            jobs += [(label, f, SEED + 1000 + 100 * d + 10 * k + c) for c in range(SR.CHAINS)]
    t0 = time.time()
    res = dict(zip(jobs, run_jobs(jobs)))
    print(f'real seconds={time.time() - t0:.0f}', file=sys.stderr)
    verdict = {}
    for k, f in enumerate(passed):
        for d, (label, _) in enumerate(data):
            rows = TEXTS[label]
            runs = [res[label, f, SEED + 1000 + 100 * d + 10 * k + c] for c in range(SR.CHAINS)]
            chains = [r[0] for r in runs]
            pooled = [x for c in chains for x in c]
            ok, r, e, dd, means = SR.convergence(chains, 'free')
            acc = statistics.mean(r[1] for r in runs)
            print(f'\nCONVERGENCE {f} {label} free: rhat {r:.4f} ess {e:.1f} drift_sd {dd:.3f} means {means} PASS={ok}; '
                  f'acceptance {acc:.3f}')
            for name in ('all', 'half1', 'half2'):
                c = SR.compare(rows, pooled, name)
                for st in STATS:
                    m, sd, ratio, zz, obs = c[st]
                    print(f'RES {f} {label} {name} {st}: obs {obs:.0f} chain {m:.2f} (SD {sd:.2f}) ratio {ratio:.3f} '
                          f'z {zz:.2f}')
            c = SR.compare(rows, pooled)['free']
            verdict[f, label] = (c[2], c[3], ok)
    print()
    for f in passed:
        vs = [verdict[f, label] for label, _ in data]
        for (label, _), v in zip(data, vs):
            print(f'VERDICT_INPUT {f} {label}: free ratio {v[0]:.3f} z {v[1]:.2f} converged {v[2]}')
        if not all(v[2] for v in vs):
            out = 'undecided (no convergence)'
        elif all(v[1] > 3 and v[0] >= RATIO_MIN for v in vs):
            out = f'the order goes beyond {f}'
        elif all(abs(v[1]) <= 2 for v in vs):
            out = f'{f} can carry the order'
        else:
            out = 'undecided'
        print(f'VERDICT {f}: {out}')


def selftest():
    assert feature('length', 'qokeedy') == 2 and feature('length', 'chy') == 0
    assert feature('ending', 'qokeedy') == 'y' and feature('ending', 'chedal') == 'l' and feature('ending', 'qokam') == '-'
    assert feature('gallows', 'qokeedy') == 'k' and feature('gallows', 'chedy') == '-' and feature('gallows', 'cfhy') == 'p'

    def row(ws):
        return dict(page='f103r', words=ws, section='S', lang='B')
    rows = [row(['dain', 'qoky', 'chy', 'qoty', 'shy', 'dan', 'qokn', 'chol', 'chedy', 'qokal', 'ol']),
            row(['ol', 'qoky', 'chy', 'qol', 'shy', 'otal', 'chy', 'qoty', 'am'])]
    for f in FEATURES:
        ch = FChain(rows, f)
        ch.sweep(random.Random(1), 200)
        rs = ch.state()
        assert LCO.line_tables(rs) == LCO.line_tables(rows)
        assert [[feature(f, w) for w in r['words']] for r in rs] == [[feature(f, w) for w in r['words']] for r in rows]
    print('SELFTEST passed')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SR.SAMPLES} burn={SR.BURN} thin={SR.THIN} chains={SR.CHAINS} seed={SEED}')
    selftest()
    if '--selftest' in args:
        return
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    data = AN.load()
    data.append(('IT2a', SRI.load_it()))
    passed = gates(data[0][1])
    if not passed:
        sys.exit(1)
    if '--real' in args:
        real(data, passed)


if __name__ == '__main__':
    main()
