"""Section 106: has a feature that goes with the class (word length, ending, gallows) an order of its own in the stars
lines, beyond the order of the classes?

Section 105 could not ask whether the class runs of the stars (sections 103-104) come from an order of length, ending
or gallows: a chain that holds a feature's sequence also holds most of a planted class rule. Here the question is
turned round.
Null: the section-102 chain (line make-up and the junction table of every line held) with one more condition - two
words swap only if they are of the same class (Q = qo-, C = ch-/sh-, X = the rest), so every line keeps its sequence
of classes. One chain serves all three features.
Measures, for a feature F (as star_feature.feature), over adjacent word pairs inside the lines:
  G     the G statistic (2 * sum O ln(O / E)) of the table F(left) x F(right): any dependence of neighbours' F;
  same  the number of neighbours with the same F (reported, not in the rule).
Gates on ZL3b, per feature (before the rule is written):
  G0  the section-103 base (one state of the section-102 chain on the manuscript): |z(G)| <= 2
  G1  the section-105 planted class rule (LCO.plant_share, p = 0.5, on that base): |z(G)| <= 2
  G2  a planted F rule of the same make (in a share p = 0.5 of the lines the words of the two commonest F values
      alternate, the other words stay; on that base): z(G) > 3
  G4  4 class chains on the G2 text: R-hat <= 1.05, ESS >= 100, drift <= 0.6 SD for G
  a feature failing a gate is left out of the rule.
Rule, per feature that passed (stars lines of ZL3b, RF1b and IT2a; convergence as section 103):
  'F has an order beyond the class' if z(G) > 3 on all three;
  'the class can carry the order of F' if |z(G)| <= 2 on all three; otherwise 'undecided'.
usage: python3 -I scripts/star_fclass.py --selftest | --gates | --real
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import math
import os
import random
import statistics
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alternation as alt
import alternation_null as AN
import line_class_order as LCO
import star_feature as SF
import star_runs as SR
import star_runs_it as SRI

SEED = 106001
FEATURES = SF.FEATURES
PLANT_P = 0.5
STATS = tuple(f'{s}_{f}' for f in FEATURES for s in ('G', 'same'))


def gstat(pairs):
    t = Counter(pairs)
    n = sum(t.values())
    if not n:
        return 0.0
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    return 2 * sum(o * math.log(o * n / (left[a] * right[b])) for (a, b), o in t.items())


def stats(rows, subsets):
    out = {}
    per = []
    for r in rows:
        ws = r['words']
        d = {}
        for f in FEATURES:
            d[f] = [(SF.feature(f, a), SF.feature(f, b)) for a, b in zip(ws, ws[1:]) if a and b]
        per.append(d)
    for name, ix in subsets:
        s = {}
        for f in FEATURES:
            pairs = [p for i in ix for p in per[i][f]]
            s[f'G_{f}'] = gstat(pairs)
            s[f'same_{f}'] = sum(a == b for a, b in pairs)
        out[name] = s
    return out


def compare(rows, samples, name='all'):
    obs = stats(rows, SR.subsets_of(rows))[name]
    return {st: LCO.summary(obs[st], [s[name][st] for s in samples]) + (obs[st],) for st in STATS}


class CChain(LCO.Chain):
    """line_class_order.Chain; a swap is made only between words of the same class."""

    def __init__(self, rows):
        super().__init__(rows)
        self.c = [alt.cls(w) for w in self.words]

    def step(self, rng):
        self.proposed += 1
        i = self.movable[rng.randrange(self.n)]
        g = self.group[i]
        j = g[rng.randrange(len(g))]
        if self.c[i] != self.c[j]:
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
        self.accepted += 1


def plant_feature(rows, fname, p, rng):
    """plant_share with the two commonest values of the feature in place of Q and C."""
    common = Counter(SF.feature(fname, w) for r in rows for w in r['words'] if w)
    va, vb = [v for v, _ in common.most_common(2)]
    other = {va: vb, vb: va}
    out = []
    for r in rows:
        ws = r['words'][:]
        if rng.random() < p:
            pools = {v: [w for w in ws if w and SF.feature(fname, w) == v] for v in (va, vb)}
            for v in pools.values():
                rng.shuffle(v)
            c = max((va, vb), key=lambda v: len(pools[v]))
            for i, w in enumerate(ws):
                if not w or SF.feature(fname, w) not in pools:
                    continue
                if not pools[c]:
                    c = other[c]
                ws[i] = pools[c].pop()
                c = other[c]
        out.append(dict(r, words=ws))
    return out


TEXTS = {}


def _job(args):
    key, seed = args
    rows = TEXTS[key]
    subsets = SR.subsets_of(rows)
    rng = random.Random(seed)
    ch = CChain(rows)
    tables = LCO.line_tables(rows)
    cseq = [[alt.cls(w) if w else None for w in r['words']] for r in rows]
    ch.sweep(rng, SR.BURN)
    out = []
    for _ in range(SR.SAMPLES):
        ch.sweep(rng, SR.THIN)
        rs = ch.state()
        assert LCO.line_tables(rs) == tables
        assert [[alt.cls(w) if w else None for w in r['words']] for r in rs] == cseq
        out.append(stats(rs, subsets))
    return out, ch.accepted / ch.proposed


def run_jobs(jobs):
    with multiprocessing.get_context('fork').Pool(min(SR.WORKERS, len(jobs))) as p:
        return p.map(_job, jobs)


def gates(zl):
    s = SR.stars(zl)
    base = SR.chain_state(s, 103101)
    TEXTS['G0'] = base
    TEXTS['G1'] = LCO.plant_share(base, 0.5, random.Random(103102))
    for k, f in enumerate(FEATURES):
        TEXTS['G2', f] = plant_feature(base, f, PLANT_P, random.Random(SEED + 10 + k))
    jobs = [('G0', SEED + 100), ('G1', SEED + 101)]
    for k, f in enumerate(FEATURES):
        jobs += [(('G2', f), SEED + 200 + 10 * k + c) for c in range(SR.CHAINS)]
    t0 = time.time()
    res = dict(zip(jobs, run_jobs(jobs)))
    print(f'gates seconds={time.time() - t0:.0f}', file=sys.stderr)
    for key in ('G0', 'G1'):
        print(f'acceptance {key} {res[key, SEED + 100 + (key == "G1")][1]:.3f}')
    passed = []
    for k, f in enumerate(FEATURES):
        z = {}
        for key, samples in (('G0', res['G0', SEED + 100][0]), ('G1', res['G1', SEED + 101][0]),
                             (('G2', f), res[('G2', f), SEED + 200 + 10 * k][0])):
            c = compare(TEXTS[key], samples)
            for st in (f'G_{f}', f'same_{f}'):
                m, sd, ratio, zz, obs = c[st]
                z[key if isinstance(key, str) else 'G2', st] = zz
                print(f'GATE {f} {key if isinstance(key, str) else "G2"} {st}: obs {obs:.1f} chain {m:.2f} '
                      f'(SD {sd:.2f}) ratio {ratio:.3f} z {zz:.2f}')
        chains = [res[('G2', f), SEED + 200 + 10 * k + c][0] for c in range(SR.CHAINS)]
        ok4, r, e, d, means = SR.convergence(chains, f'G_{f}')
        print(f'G4 {f} on G2, G: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok4}')
        ok0 = abs(z['G0', f'G_{f}']) <= 2
        ok1 = abs(z['G1', f'G_{f}']) <= 2
        ok2 = z['G2', f'G_{f}'] > 3
        ok = ok0 and ok1 and ok2 and ok4
        print(f'GATES {f}: G0 {ok0} G1 {ok1} G2 {ok2} G4 {ok4} ->', 'passed' if ok else 'FAILED', flush=True)
        if ok:
            passed.append(f)
    print(f'FEATURES PASSED {passed}')
    return passed


def real(data, passed):
    jobs = []
    for d, (label, rows) in enumerate(data):
        TEXTS[label] = SR.stars(rows)
        jobs += [(label, SEED + 1000 + 100 * d + c) for c in range(SR.CHAINS)]
    t0 = time.time()
    res = dict(zip(jobs, run_jobs(jobs)))
    print(f'real seconds={time.time() - t0:.0f}', file=sys.stderr)
    verdict = {}
    for d, (label, _) in enumerate(data):
        rows = TEXTS[label]
        runs = [res[label, SEED + 1000 + 100 * d + c] for c in range(SR.CHAINS)]
        chains = [r[0] for r in runs]
        pooled = [x for c in chains for x in c]
        acc = statistics.mean(r[1] for r in runs)
        print(f'\n{label}: lines {len(rows)} acceptance {acc:.3f}')
        for f in passed:
            ok, r, e, dd, means = SR.convergence(chains, f'G_{f}')
            print(f'CONVERGENCE {f} {label} G: rhat {r:.4f} ess {e:.1f} drift_sd {dd:.3f} means {means} PASS={ok}')
            for name in ('all', 'half1', 'half2'):
                c = compare(rows, pooled, name)
                for st in (f'G_{f}', f'same_{f}'):
                    m, sd, ratio, zz, obs = c[st]
                    print(f'RES {f} {label} {name} {st}: obs {obs:.1f} chain {m:.2f} (SD {sd:.2f}) ratio {ratio:.3f} '
                          f'z {zz:.2f}')
            c = compare(rows, pooled)[f'G_{f}']
            verdict[f, label] = (c[2], c[3], ok)
    print()
    for f in passed:
        vs = [verdict[f, label] for label, _ in data]
        for (label, _), v in zip(data, vs):
            print(f'VERDICT_INPUT {f} {label}: G ratio {v[0]:.3f} z {v[1]:.2f} converged {v[2]}')
        if not all(v[2] for v in vs):
            out = 'undecided (no convergence)'
        elif all(v[1] > 3 for v in vs):
            out = f'{f} has an order beyond the class'
        elif all(abs(v[1]) <= 2 for v in vs):
            out = f'the class can carry the order of {f}'
        else:
            out = 'undecided'
        print(f'VERDICT {f}: {out}')


def selftest():
    assert abs(gstat([(0, 0), (1, 1), (0, 1), (1, 0)])) < 1e-12
    assert gstat([(0, 0), (1, 1)] * 5) > 13
    assert gstat([]) == 0.0

    def row(ws):
        return dict(page='f103r', words=ws, section='S', lang='B')
    rows = [row(['dain', 'qoky', 'chy', 'qoty', 'shy', 'dan', 'qokn', 'chol', 'chedy', 'qokal', 'ol']),
            row(['ol', 'qoky', 'chy', 'qol', 'shy', 'otal', 'chy', 'qoty', 'am'])]
    ch = CChain(rows)
    ch.sweep(random.Random(1), 200)
    rs = ch.state()
    assert ch.accepted > 0
    assert LCO.line_tables(rs) == LCO.line_tables(rows)
    assert [[alt.cls(w) for w in r['words']] for r in rs] == [[alt.cls(w) for w in r['words']] for r in rows]
    for f in FEATURES:
        pl = plant_feature(rows, f, 1.0, random.Random(2))
        assert [sorted(r['words']) for r in pl] == [sorted(r['words']) for r in rows]
    st = stats(rows, SR.subsets_of(rows))['all']
    assert set(st) == set(STATS) and st['same_length'] >= 0
    print('SELFTEST passed')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SR.SAMPLES} burn={SR.BURN} thin={SR.THIN} chains={SR.CHAINS} seed={SEED} plant_p={PLANT_P}')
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
