"""Section 107: is the order of length and gallows in the stars lines beyond the class (section 106) the adjacent copies?

Section 106 held the class sequence of every stars line and found that neighbours still share length and gallows more
often than the chain gives (z 3.7-5.1 on ZL3b, RF1b, IT2a). Part of that may be neighbours that are copies: a word and
next to it the same word or a word one sign away (qokeedy qokeedy). Copies one word apart were left out in section 103,
adjacent copies were not.
Null: the section-106 chain unchanged (star_fclass.CChain: line make-up, junction table of every line and the class
sequence held).
Measures, for a feature F (star_feature.feature), over adjacent word pairs inside the lines:
  G      the section-106 G statistic on all pairs (a check: must give the section-106 numbers);
  Gn     the same G on the pairs that are not similar (word_order.similar: equal or one sign apart are dropped), the
         same filter on the manuscript and on every chain sample;
  Gw     the same with a wider filter (edit distance <= 2; reported, not in the rule);
  same   neighbours with the same F among the kept pairs (reported);
  copies the number of similar adjacent pairs (reported: is there an excess of adjacent copies at all).
Gates on ZL3b (before the rule is written; the manuscript's own value of Gn is not computed before):
  G0  base (one state of the section-102 chain, as sections 103-106): |z(Gn)| <= 2
  G1  planted adjacent copies (star_runs.variants: the next word overwritten by the same word or a one-sign variant
      of the same class), dose picked on a ladder so that G gives the section-106 ratio of the manuscript:
      z(G) > 3 (the section-106 measure sees them) and |z(Gn)| <= 2 (the filter removes them)
  G2a planted alternation of the two commonest F values (star_fclass.plant_feature), share picked the same way:
      z(Gn) > 3
  G2b planted attraction without copies: in a share of the lines each word is chosen, inside its class, with the
      F of the word before it and not similar to it; share picked the same way: z(Gn) > 3
  G4  4 class chains on the G2a text: R-hat <= 1.05, ESS >= 100, drift <= 0.6 SD for Gn
  a feature failing a gate is left out of the rule.
Rule, for length and gallows (stars lines of ZL3b, RF1b and IT2a; convergence as section 103):
  'order beyond the class and the copies' if z(Gn) > 3 on all three;
  'the adjacent copies can carry the order' if |z(Gn)| <= 2 on all three; otherwise 'undecided'.
usage: python3 -I scripts/star_nocopy.py --selftest | --gates | --real
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import functools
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
import star_fclass as SFC
import star_feature as SF
import star_runs as SR
import star_runs_it as SRI
import word_order as wo

SEED = 107001
FEATURES = SF.FEATURES                     # all three measured; the rule is on RULE_FEATURES
RULE_FEATURES = ('length', 'gallows')
TARGET = {'length': 1.41, 'gallows': 1.28, 'ending': 1.09}   # section 106, ZL3b, G ratio against the chain
COPY_LADDER = (0.25, 0.5, 1.0, 1.5, 2.0, 3.0)
PLANT_LADDER = (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7)
STATS = ('copies',) + tuple(f'{s}_{f}' for f in FEATURES for s in ('G', 'Gn', 'Gw', 'same'))


# ---------- measures ----------

@functools.lru_cache(maxsize=None)
def similar(a, b):
    return wo.similar(a, b)


@functools.lru_cache(maxsize=None)
def within2(a, b):
    """Edit distance <= 2 (Levenshtein, banded)."""
    if abs(len(a) - len(b)) > 2:
        return False
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
        if min(cur) > 2:
            return False
        prev = cur
    return prev[-1] <= 2


def stats(rows, subsets):
    per = []
    for r in rows:
        ws = r['words']
        pairs = [(a, b) for a, b in zip(ws, ws[1:]) if a and b]
        d = {'copies': sum(similar(a, b) for a, b in pairs)}
        for f in FEATURES:
            fv = [(SF.feature(f, a), SF.feature(f, b), similar(a, b), within2(a, b)) for a, b in pairs]
            d[f] = fv
        per.append(d)
    out = {}
    for name, ix in subsets:
        s = {'copies': sum(per[i]['copies'] for i in ix)}
        for f in FEATURES:
            allp = [p for i in ix for p in per[i][f]]
            kept = [(x, y) for x, y, sim, _ in allp if not sim]
            s[f'G_{f}'] = SFC.gstat([(x, y) for x, y, _, _ in allp])
            s[f'Gn_{f}'] = SFC.gstat(kept)
            s[f'Gw_{f}'] = SFC.gstat([(x, y) for x, y, _, w2 in allp if not w2])
            s[f'same_{f}'] = sum(x == y for x, y in kept)
        out[name] = s
    return out


def compare(rows, samples, name='all'):
    obs = stats(rows, SR.subsets_of(rows))[name]
    return {st: LCO.summary(obs[st], [s[name][st] for s in samples]) + (obs[st],) for st in STATS}


# ---------- planted texts ----------

def plant_adjacent_copies(rows, dose, rng, var):
    """In every line int(dose) copies, one more with probability frac(dose): at an internal pair of readable slots
    i, i + 1 the word at i + 1 is overwritten by a word of var[word at i] (the same word or a one-sign variant of the
    same class)."""
    out = []
    for r in rows:
        ws = r['words'][:]
        n = int(dose) + (rng.random() < dose - int(dose))
        inn = LCO.internal_slots(r)
        spots = [inn[k] for k in range(len(inn) - 1) if inn[k + 1] == inn[k] + 1]
        for _ in range(n):
            if not spots:
                break
            i = rng.choice(spots)
            ws[i + 1] = rng.choice(var[ws[i]])
        out.append(dict(r, words=ws))
    return out


def plant_attraction(rows, fname, p, rng):
    """In a share p of the lines the internal readable words are re-dealt inside their class, left to right: each
    takes, from the words of its class still in the pool, one with the F of the word before it that is not similar to
    it, if there is one, otherwise any. The class sequence and the multiset of every line stay."""
    out = []
    for r in rows:
        ws = r['words'][:]
        if rng.random() < p:
            inn = LCO.internal_slots(r)
            pools = {}
            for k in inn:
                pools.setdefault(alt.cls(ws[k]), []).append(ws[k])
            for v in pools.values():
                rng.shuffle(v)
            for k in inn:
                pool = pools[alt.cls(ws[k])]
                prev = ws[k - 1]
                good = [m for m, w in enumerate(pool) if prev and SF.feature(fname, w) == SF.feature(fname, prev)
                        and not similar(prev, w)]
                ws[k] = pool.pop(good[0] if good else 0)
        out.append(dict(r, words=ws))
    return out


# ---------- chain jobs ----------

TEXTS = {}


def _job(args):
    key, seed, samples = args
    rows = TEXTS[key]
    subsets = SR.subsets_of(rows)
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
        out.append(stats(rs, subsets))
    return out, ch.accepted / ch.proposed


def run_jobs(jobs):
    with multiprocessing.get_context('fork').Pool(min(SR.WORKERS, len(jobs))) as p:
        return p.map(_job, jobs)


def line(tag, rows, samples, f):
    c = compare(rows, samples)
    parts = []
    for st in (f'G_{f}', f'Gn_{f}', f'Gw_{f}', f'same_{f}', 'copies'):
        m, sd, ratio, z, obs = c[st]
        parts.append(f'{st} {obs:.1f}/{m:.1f} r {ratio:.3f} z {z:.2f}')
    print(f'{tag}: ' + '; '.join(parts))
    return c


def pick(name, keys, results, f):
    """Ladder step whose G ratio is nearest the section-106 ratio of the manuscript for feature f."""
    best = None
    for key, (samples, _) in zip(keys, results):
        c = line(f'{name} {f} {key[-1]}', TEXTS[key], samples, f)
        ratio = c[f'G_{f}'][2]
        if best is None or abs(ratio - TARGET[f]) < abs(best[0] - TARGET[f]):
            best = (ratio, key, c)
    print(f'{name} {f} chosen {best[1][-1]} (G ratio {best[0]:.3f}, target {TARGET[f]})', flush=True)
    return best[1], best[2]


def gates(zl):
    s = SR.stars(zl)
    base = SR.chain_state(s, 103101)
    var = SR.variants(base)
    TEXTS['G0'] = base
    jobs = [('G0', SEED + 100, SR.SAMPLES)]
    for k, d in enumerate(COPY_LADDER):
        TEXTS['G1', d] = plant_adjacent_copies(base, d, random.Random(SEED + 10 + k), var)
        jobs.append((('G1', d), SEED + 300 + k, SR.SAMPLES // 2))
    for fi, f in enumerate(RULE_FEATURES):
        for k, p in enumerate(PLANT_LADDER):
            TEXTS['G2a', f, p] = SFC.plant_feature(base, f, p, random.Random(SEED + 1000 + 100 * fi + k))
            TEXTS['G2b', f, p] = plant_attraction(base, f, p, random.Random(SEED + 2000 + 100 * fi + k))
            jobs.append((('G2a', f, p), SEED + 3000 + 100 * fi + k, SR.SAMPLES // 2))
            jobs.append((('G2b', f, p), SEED + 4000 + 100 * fi + k, SR.SAMPLES // 2))
    t0 = time.time()
    res = dict(((j[0], j[1]), r) for j, r in zip(jobs, run_jobs(jobs)))
    print(f'gates seconds={time.time() - t0:.0f}', file=sys.stderr)
    print(f'acceptance G0 {res["G0", SEED + 100][1]:.3f}')
    picked = {}
    for f in RULE_FEATURES:
        print()
        g0 = line(f'G0 {f}', base, res['G0', SEED + 100][0], f)
        keys = [('G1', d) for d in COPY_LADDER]
        k1, c1 = pick('G1', keys, [res[key, SEED + 300 + k] for k, key in enumerate(keys)], f)
        fi = RULE_FEATURES.index(f)
        out = {}
        for kind, off in (('G2a', 3000), ('G2b', 4000)):
            keys = [(kind, f, p) for p in PLANT_LADDER]
            out[kind] = pick(kind, keys, [res[key, SEED + off + 100 * fi + k] for k, key in enumerate(keys)], f)
        picked[f] = (g0, c1, out)
    # G4 on the chosen G2a texts, full length
    jobs4 = [(picked[f][2]['G2a'][0], SEED + 5000 + 10 * fi + c, SR.SAMPLES)
             for fi, f in enumerate(RULE_FEATURES) for c in range(SR.CHAINS)]
    res4 = run_jobs(jobs4)
    passed = []
    print()
    for fi, f in enumerate(RULE_FEATURES):
        g0, c1, out = picked[f]
        chains = [res4[fi * SR.CHAINS + c][0] for c in range(SR.CHAINS)]
        ok4, r, e, d, means = SR.convergence(chains, f'Gn_{f}')
        print(f'G4 {f} on G2a, Gn: rhat {r:.4f} ess {e:.1f} drift_sd {d:.3f} means {means} PASS={ok4}')
        ok0 = abs(g0[f'Gn_{f}'][3]) <= 2
        ok1 = c1[f'G_{f}'][3] > 3 and abs(c1[f'Gn_{f}'][3]) <= 2
        ok2a = out['G2a'][1][f'Gn_{f}'][3] > 3
        ok2b = out['G2b'][1][f'Gn_{f}'][3] > 3
        ok = ok0 and ok1 and ok2a and ok2b and ok4
        print(f'GATES {f}: G0 {ok0} (z Gn {g0[f"Gn_{f}"][3]:.2f}) G1 {ok1} (z G {c1[f"G_{f}"][3]:.2f}, '
              f'z Gn {c1[f"Gn_{f}"][3]:.2f}) G2a {ok2a} (z Gn {out["G2a"][1][f"Gn_{f}"][3]:.2f}) '
              f'G2b {ok2b} (z Gn {out["G2b"][1][f"Gn_{f}"][3]:.2f}) G4 {ok4} ->', 'passed' if ok else 'FAILED',
              flush=True)
        if ok:
            passed.append(f)
    print(f'FEATURES PASSED {passed}')
    return passed


def real(data, passed):
    jobs = []
    for d, (label, rows) in enumerate(data):
        TEXTS[label] = SR.stars(rows)
        jobs += [(label, SEED + 10000 + 100 * d + c, SR.SAMPLES) for c in range(SR.CHAINS)]
    t0 = time.time()
    res = dict(((j[0], j[1]), r) for j, r in zip(jobs, run_jobs(jobs)))
    print(f'real seconds={time.time() - t0:.0f}', file=sys.stderr)
    verdict = {}
    for d, (label, _) in enumerate(data):
        rows = TEXTS[label]
        runs = [res[label, SEED + 10000 + 100 * d + c] for c in range(SR.CHAINS)]
        chains = [r[0] for r in runs]
        pooled = [x for c in chains for x in c]
        print(f'\n{label}: lines {len(rows)} acceptance {statistics.mean(r[1] for r in runs):.3f}')
        for f in FEATURES:
            ok, r, e, dd, means = SR.convergence(chains, f'Gn_{f}')
            print(f'CONVERGENCE {f} {label} Gn: rhat {r:.4f} ess {e:.1f} drift_sd {dd:.3f} means {means} PASS={ok}')
            for name in ('all', 'half1', 'half2'):
                c = compare(rows, pooled, name)
                for st in (f'G_{f}', f'Gn_{f}', f'Gw_{f}', f'same_{f}') + (('copies',) if f == FEATURES[0] else ()):
                    m, sd, ratio, zz, obs = c[st]
                    print(f'RES {f} {label} {name} {st}: obs {obs:.1f} chain {m:.2f} (SD {sd:.2f}) '
                          f'ratio {ratio:.3f} z {zz:.2f}')
            c = compare(rows, pooled)[f'Gn_{f}']
            verdict[f, label] = (c[2], c[3], ok)
    print()
    for f in passed:
        vs = [verdict[f, label] for label, _ in data]
        for (label, _), v in zip(data, vs):
            print(f'VERDICT_INPUT {f} {label}: Gn ratio {v[0]:.3f} z {v[1]:.2f} converged {v[2]}')
        if not all(v[2] for v in vs):
            out = 'undecided (no convergence)'
        elif all(v[1] > 3 for v in vs):
            out = f'{f}: order beyond the class and the copies'
        elif all(abs(v[1]) <= 2 for v in vs):
            out = f'{f}: the adjacent copies can carry the order'
        else:
            out = 'undecided'
        print(f'VERDICT {f}: {out}')


def selftest():
    assert within2('qokeedy', 'qokedy') and within2('chedy', 'shey') and not within2('chedy', 'qokain')
    assert within2('ab', 'ab') and not within2('a', 'abcd')

    def row(ws):
        return dict(page='f103r', words=ws, section='S', lang='B')
    rows = [row(['dain', 'qoky', 'chy', 'qoty', 'shy', 'dan', 'qokn', 'chol', 'chedy', 'qokal', 'ol']),
            row(['ol', 'qoky', 'qoky', 'chy', 'shy', 'otal', 'chy', 'qoty', 'am'])]
    st = stats(rows, [('all', [0, 1])])['all']
    assert set(st) == set(STATS)
    # similar pairs: qoky qoky (equal), chy shy (one sign): two; neither chy/qoty nor chol/chedy
    assert st['copies'] == 2, st['copies']
    allp = [(a, b) for r in rows for a, b in zip(r['words'], r['words'][1:])]
    kept = [(SF.feature('length', a), SF.feature('length', b)) for a, b in allp if not wo.similar(a, b)]
    assert abs(st['Gn_length'] - SFC.gstat(kept)) < 1e-12 and len(kept) == len(allp) - 2
    var = SR.variants(rows)
    cp = plant_adjacent_copies(rows, 1.0, random.Random(3), var)
    assert stats(cp, [('all', [0, 1])])['all']['copies'] >= 3
    for f in RULE_FEATURES:
        at = plant_attraction(rows, f, 1.0, random.Random(4))
        assert [sorted(r['words']) for r in at] == [sorted(r['words']) for r in rows]
        assert [[alt.cls(w) for w in r['words']] for r in at] == [[alt.cls(w) for w in r['words']] for r in rows]
        assert [r['words'][0] for r in at] == [r['words'][0] for r in rows]
        assert [r['words'][-1] for r in at] == [r['words'][-1] for r in rows]
    print('SELFTEST passed')


def main():
    args = sys.argv[1:]
    print(f'CONFIG samples={SR.SAMPLES} burn={SR.BURN} thin={SR.THIN} chains={SR.CHAINS} seed={SEED} '
          f'copy_ladder={COPY_LADDER} plant_ladder={PLANT_LADDER} target={TARGET}')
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
