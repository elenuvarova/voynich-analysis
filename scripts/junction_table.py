"""C1: signed pair decomposition, within-line nulls and start-variant ablations.
Run from repository root: python3 -I scripts/junction_table.py [--calibrate]
Standard library only. All output (including complete tables) goes to stdout.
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
import pagecov as pc
import neighbors as nb
import units
import timm_rules as tr
import junction_classes as jc

PERM = 200
SEED = 6101
REPEATS = (6111, 6112, 6113, 6114, 6115)
PLANT = {'y': 'q', 'n': 'sh', 'r': 'a', 'l': 'ch', 'o': 'd'}


@lru_cache(None)
def edge(w, mode):
    g = pc.glyphs(w) if mode == 'glyph' else list(w)
    return g[0], g[-1]


def shuffle(rows, rng):
    out = []
    for r in rows:
        ws = [w for w in r['words'] if w is not None]
        rng.shuffle(ws)
        it = iter(ws)
        out.append(dict(r, words=[next(it) if w is not None else None for w in r['words']]))
    return out


def counts(encoded, sep=None):
    c = Counter()
    for ws, seps in encoded:
        c.update((a[1], b[0]) for i, (a, b) in enumerate(zip(ws, ws[1:]), 1)
                 if a is not None and b is not None and (sep is None or seps[i] == sep))
    return c


def terms(c):
    n = sum(c.values())
    a, b = Counter(), Counter()
    for (x, y), v in c.items():
        a[x] += v
        b[y] += v
    return {p: v / n * math.log2(v * n / (a[p[0]] * b[p[1]])) for p, v in c.items()}


def analyse(rows, mode='glyph', sep=None, seed=SEED):
    encoded = [([edge(w, mode) if w else None for w in r['words']], r['seps']) for r in rows]
    obs = counts(encoded, sep)
    ot = terms(obs)
    ends = {g[1] for ws, _ in encoded for g in ws if g}
    starts = {g[0] for ws, _ in encoded for g in ws if g}
    universe = sorted((e, s) for e in ends for s in starts)
    acc, sq = Counter(), Counter()
    totals = []
    rng = random.Random(seed)
    for _ in range(PERM):
        sh = []
        for ws, seps in encoded:
            vals = [g for g in ws if g]
            rng.shuffle(vals)
            it = iter(vals)
            sh.append(([next(it) if g else None for g in ws], seps))
        t = terms(counts(sh, sep))
        for p, v in t.items():
            acc[p] += v
            sq[p] += v * v
        totals.append(sum(t.values()))
    null = {p: acc[p] / PERM for p in universe}
    delta = {p: ot.get(p, 0) - null[p] for p in universe}
    sd = {p: math.sqrt(max(0, sq[p] / PERM - null[p] ** 2)) for p in universe}
    excess = sum(delta.values())
    assert math.isclose(excess, sum(ot.values()) - statistics.mean(totals), abs_tol=1e-12)
    return dict(c=obs, obs=ot, null=null, d=delta, sd=sd, excess=excess,
                mi=sum(ot.values()), nullmi=statistics.mean(totals), nullsd=statistics.pstdev(totals))


def ordered(r):
    return sorted(r['d'], key=lambda p: (-r['d'][p], p))


def crossing(vals, target):
    if target <= 0:
        return 'NA'
    total = 0
    for i, v in enumerate(vals, 1):
        total += v
        if total >= target:
            return i
    return 'NA'


def summary(label, r):
    vals = [r['d'][p] for p in ordered(r)]
    pos = sum(v for v in vals if v > 0)
    neg = sum(v for v in vals if v < 0)
    print(f'SUMMARY {label}: n={sum(r["c"].values())} pairs={len(vals)} '
          f'MI={r["mi"]:.6f} null={r["nullmi"]:.6f} null_SD={r["nullsd"]:.6f} '
          f'excess={r["excess"]:.6f} positive={pos:.6f} negative={neg:.6f} '
          f'K_net50/80/95={[crossing(vals, q*r["excess"]) for q in (.5,.8,.95)]} '
          f'K_positive50/80/95={[crossing(vals, q*pos) for q in (.5,.8,.95)]}')


def table(label, r):
    summary(label, r)
    print('rank end start count observed_term null_term delta null_SD cumulative_net_fraction')
    cum = 0
    for i, p in enumerate(ordered(r), 1):
        cum += r['d'][p]
        frac = cum / r['excess'] if r['excess'] > 0 else float('nan')
        print(f'{i} {p[0]} {p[1]} {r["c"][p]} {r["obs"].get(p,0):.8f} '
              f'{r["null"][p]:.8f} {r["d"][p]:+.8f} {r["sd"][p]:.8f} {frac:.6f}')


def ranks(v):
    idx = sorted(range(len(v)), key=lambda i: v[i])
    out = [0.] * len(v)
    i = 0
    while i < len(v):
        j = i + 1
        while j < len(v) and v[idx[j]] == v[idx[i]]:
            j += 1
        for k in range(i, j):
            out[idx[k]] = (i + j - 1) / 2
        i = j
    return out


def rho(a, b):
    x, y = ranks(a), ranks(b)
    mx, my = statistics.mean(x), statistics.mean(y)
    den = math.sqrt(sum((v-mx)**2 for v in x) * sum((v-my)**2 for v in y))
    return sum((u-mx)*(v-my) for u, v in zip(x, y)) / den if den else float('nan')


def halves(label, rows, mode, full):
    rs = [analyse([r for r in rows if r['page_index'] % 2 == parity], mode) for parity in (0, 1)]
    for name, r in zip(('even', 'odd'), rs):
        table(f'{label}/{name}', r)
    for source, top in [('full', ordered(full)[:30]), ('even', ordered(rs[0])[:30]), ('odd', ordered(rs[1])[:30])]:
        corr = rho(*[[r['d'].get(p, 0) for p in top] for r in rs])
        print(f'STABILITY {label} selection={source} n={len(top)} rho={corr:.6f}')
    print(f'OVERLAP {label} top30={len(set(ordered(rs[0])[:30]) & set(ordered(rs[1])[:30]))}')


def family(w, kind):
    if kind == 'q':
        b = w[1:] if w.startswith('q') else w
        return b if b else None
    if kind == 'gal':
        r = tr.gal_base(w)
        return r[0] if r else None
    if kind == 'ao47':
        r = jc.ch_ao(w)
        return r[0] if r else None
    if kind == 'ao':
        r = tr.ao_base(w)
        return r[0] if r else None
    g = pc.glyphs(w)
    return ''.join(g[1:]) if len(g) > 1 else None


def pools(rows, kind):
    out = defaultdict(Counter)
    for r in rows:
        for w in r['words']:
            if w:
                b = family(w, kind)
                if b is not None:
                    out[b][w] += 1
    return {b: c for b, c in out.items() if len(c) >= 2}


def redraw(rows, kind, seed, starts=None, plant=False, global_q=False):
    rng = random.Random(seed)
    pool = pools(rows, kind)
    if starts is not None:
        pool = {b: c for b, c in pool.items() if any(edge(w, 'glyph')[0] in starts for w in c)}
    qtot = sum(v for c in pool.values() for w, v in c.items() if w.startswith('q'))
    total = sum(sum(c.values()) for c in pool.values())
    qprob = qtot / total if total else 0
    out, eligible, changed, triggered = [], 0, 0, 0
    for r in rows:
        ws = r['words'][:]
        for i in range(1, len(ws)):
            w = ws[i]
            if not w:
                continue
            b = family(w, kind)
            if b not in pool:
                continue
            c = pool[b]
            vs = sorted(c)
            eligible += 1
            target = PLANT.get(edge(ws[i-1], 'glyph')[1]) if plant and ws[i-1] else None
            preferred = [v for v in vs if edge(v, 'glyph')[0] == target]
            if preferred and rng.random() < .98:
                new = preferred[0]
                triggered += 1
            elif global_q:
                new = 'q' + b if rng.random() < qprob else b
                assert new in c
            else:
                new = rng.choices(vs, [c[v] for v in vs])[0]
            assert edge(new, 'glyph')[1] == edge(w, 'glyph')[1]
            changed += new != w
            ws[i] = new
        out.append(dict(r, words=ws))
    return out, (eligible, changed, triggered, qprob)


def calibrate(rows):
    print(f'CONFIG permutations={PERM} null_seed={SEED} redraw_seeds={REPEATS} plant={PLANT} probability=0.98')
    nullrows = shuffle(rows, random.Random(6100))
    nr = analyse(nullrows)
    summary('calibration/shuffled', nr)
    planted, coverage = redraw(nullrows, 'start', 6102, plant=True)
    print(f'PLANT coverage={coverage}')
    results = []
    for mode in ('glyph', 'eva'):
        r = analyse(planted, mode)
        summary(f'calibration/planted/{mode}', r)
        top = ordered(r)[:5]
        expected = {(e, s if mode == 'glyph' else s[0]) for e, s in PLANT.items()}
        share = sum(r['d'].get(p, 0) for p in expected) / r['excess']
        passed = set(top) == expected and share >= .8
        print(f'CALIBRATION {mode} top5={top} expected_share={share:.6f} PASS={passed}')
        print('PLANTED_RANKS', [(p, ordered(r).index(p)+1, round(r['d'].get(p, 0), 6)) for p in sorted(expected)])
        results.append(passed)
    assert abs(nr['excess']) <= max(.01, 3 * nr['nullsd']), 'Shuffled control failed'
    assert all(results), 'Known-answer gate failed; do not run the manuscript'


def wrap(lines, block=29):
    return [dict(words=ws, seps=['']+['.']*(len(ws)-1), page_index=i//block+1) for i, ws in enumerate(lines)]


def supplement_ao47(rows):
    """Section 47 includes vowel continuations; section 56's ao is narrower."""
    print('METHOD ao=section56 (nonvowel continuation); ao47=section47 (all a/o variants)')
    for mode in ('glyph', 'eva'):
        full = analyse(rows, mode)
        for label, kinds in [('ao47', ['ao47']), ('q+gal+ao47', ['q','gal','ao47'])]:
            vals = []
            for seed in REPEATS:
                out = rows
                coverage = []
                for j, kind in enumerate(kinds):
                    out, cov = redraw(out, kind, seed+j*100)
                    coverage.append(cov)
                r = analyse(out, mode)
                vals.append(r['excess'])
                print(f'ABLATION {mode}/{label} seed={seed} excess={r["excess"]:.6f} coverage={coverage}')
            mean = statistics.mean(vals)
            print(f'ABLATION_SUMMARY {mode}/{label} mean={mean:.6f} min={min(vals):.6f} max={max(vals):.6f} '
                  f'drop={full["excess"]-mean:.6f} retained={mean/full["excess"]:.6f}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--calibrate', action='store_true')
    parser.add_argument('--ao47-only', action='store_true', help='recompute only the section-47 supplement')
    args = parser.parse_args()
    for path in ('data/pages.json', 'data/ref/latin.words', 'data/herbal/macer.raw', 'data/verse/dante.txt'):
        with open(path, 'rb') as f:
            digest = hashlib.sha256(f.read()).hexdigest()
            if not args.ao47_only:
                print('SHA256', path, digest)
    pages = voy.load('data/pages.json')
    indices = {p['page']: i+1 for i, p in enumerate(pages)}
    rows = [dict(r, page_index=indices[r['page']]) for r in voy.lines(pages, keep_bad=True)]
    if args.ao47_only:
        supplement_ao47(rows)
        return
    calibrate(rows)
    if args.calibrate:
        return
    print('METHOD page parity=1-based JSON page order; references=pseudo-pages of 29 lines; Latin lines=9 words')
    full = {}
    for mode in ('glyph', 'eva'):
        full[mode] = analyse(rows, mode)
        table(f'Voynich/{mode}', full[mode])
        for sep in ('.', ','):
            table(f'Voynich/{mode}/sep={sep}', analyse(rows, mode, sep))
        for key, vals in [('lang', ('A', 'B')), ('hand', ('1','2','3','4','5'))]:
            for v in vals:
                sub = [r for r in rows if str(r[key]) == v]
                table(f'Voynich/{mode}/{key}={v}', analyse(sub, mode))
        halves(f'Voynich/{mode}', rows, mode, full[mode])
    # Exact legacy compatibility, including dropped unreadable words and 20 nulls.
    import naibbe
    legacy = [r['words'] for r in voy.lines(pages)]
    print(f'LEGACY naibbe.junction={naibbe.junction(legacy):.6f}')
    for mode in ('glyph', 'eva'):
        targets = {n: {p[1] for p in ordered(full[mode])[:n]} for n in (5,10,20)}
        print(f'ABLATION_TARGETS {mode} { {n: sorted(s) for n,s in targets.items()} }')
        for label, kinds, starts, global_q in [
            ('q', ['q'], None, False), ('q_global', ['q'], None, True),
            ('gal', ['gal'], None, False), ('ao', ['ao'], None, False),
            ('q+gal', ['q','gal'], None, False), ('q+gal+ao', ['q','gal','ao'], None, False),
        ] + [(f'top{n}', ['start'], s, False) for n, s in targets.items()]:
            vals = []
            for seed in REPEATS:
                out = rows
                coverage = []
                for j, kind in enumerate(kinds):
                    # EVA c/s select entire initial glyph families with that first letter.
                    gs = starts
                    if starts is not None and mode == 'eva':
                        gs = {edge(w, 'glyph')[0] for r in rows for w in r['words'] if w and w[0] in starts}
                    out, cov = redraw(out, kind, seed+j*100, gs, global_q=global_q)
                    coverage.append(cov)
                r = analyse(out, mode)
                vals.append(r['excess'])
                print(f'ABLATION {mode}/{label} seed={seed} excess={r["excess"]:.6f} coverage={coverage}')
            mean = statistics.mean(vals)
            print(f'ABLATION_SUMMARY {mode}/{label} mean={mean:.6f} min={min(vals):.6f} max={max(vals):.6f} '
                  f'drop={full[mode]["excess"]-mean:.6f} retained={mean/full[mode]["excess"]:.6f}')
    references = [('Latin', units.chop([open('data/ref/latin.words', encoding='utf-8').read().split()])),
                  ('Macer', [l for p in nb.macer('data/herbal/macer.raw')[0] for l in p]),
                  ('Dante', units.chapters('data/verse/dante.txt', True))]
    for name, lines in references:
        rr = wrap(lines)
        r = analyse(rr, 'eva')
        table(name, r)
        halves(name, rr, 'eva', r)
    supplement_ao47(rows)


if __name__ == '__main__':
    main()
