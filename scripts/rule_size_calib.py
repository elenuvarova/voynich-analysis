"""Independent planted calibration. Run: python3 -I scripts/rule_size_calib.py.
Only standard library. Output is deterministic JSON lines; progress goes to stderr.
"""
import multiprocessing
import contextlib
import io
import os
import sys
import math
import random
import json
import hashlib
import statistics
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rule_size as RS
import alphabet_pairs as AP
import sandhi as sd

SEED = 851903
REPS = 3

def fit(el, nsh=50, penalty=1, kmax=400):
    q, starts = RS.null_q(el, nsh=nsh, seed=SEED + 900000)
    c = RS.table(el)
    N = sum(sum(v.values()) for v in c.values())
    stop = penalty * .5 * math.log(N)
    sp = defaultdict(set)
    w = RS.weights(c, q, starts, sp, 15)
    order = []
    while len(order) < kmax:
        best, bg = None, 0.0
        for e in sorted(c):
            n = sum(c[e].values())
            spec = sp[e]
            m = n - sum(c[e][s] for s in spec)
            Zt = sum(q[e][s] * w[s] for s in starts if s not in spec)
            for s in starts:
                if s in spec:
                    continue
                o = c[e][s]
                x = m * q[e][s] * w[s] / Zt
                if x <= 0 or x >= n:
                    continue
                g = (o * math.log(o / x) if o else 0) + ((n - o) * math.log((n - o) / (n - x)) if n - o else 0)
                if g > bg:
                    best, bg = (e, s), g
        if best is None or bg < stop:
            break
        sp[best[0]].add(best[1])
        order.append((best, bg, c[best[0]][best[1]]))
        w = RS.weights(c, q, starts, sp, 5)
    return len(order), order


def prefix(el, n):
    out = []
    for line in el:
        if n <= 0:
            break
        out.append(line[:n])
        n -= len(out[-1])
    return out


def rule(el, r, kind, seed):
    rng = random.Random(seed)
    _, _, _, _, ends, starts = AP.alphabet(el)
    es = sorted(ends)
    rng.shuffle(es)
    if kind == 'one':
        sizes = [1] * r
    else:
        count = min(len(es), r // 2)
        sizes = [2] * count
        for _ in range(r - 2 * count):
            candidates = [i for i, size in enumerate(sizes) if size < 4]
            sizes[rng.choice(candidates)] += 1
    assert len(sizes) <= len(es)
    out = {}
    for e, size in zip(es, sizes):
        ss = rng.sample(sorted(starts), size)
        ws = [rng.uniform(.2, 1) for _ in ss]
        out[e] = [(s, w / sum(ws)) for s, w in zip(ss, ws)]
    assert sum(map(len, out.values())) == r
    return out


def cells(rule):
    return {(e, s) for e, ss in rule.items() for s, _ in ss}


def plant(el, rule, seed, p, ban=False):
    """Sequential replacement from the original empirical word pool, without reshuffling.

    Previous end is that of the already emitted word. Bans sample the empirical
    pool conditional on an allowed start, so all forbidden output pairs vanish.
    """
    rng = random.Random(seed)
    pool = defaultdict(list)
    for line in el:
        for word in line:
            pool[word[0]].append(word)
    allowed = {e: [w for s in sorted(pool) if s not in {a for a, _ in ss}
                   for w in pool[s]] for e, ss in rule.items()} if ban else {}
    out = []
    for line in el:
        row = [line[0]]
        for word in line[1:]:
            e = row[-1][1]
            if e in rule:
                ss = rule[e]
                if ban:
                    if word[0] in {s for s, _ in ss}:
                        word = rng.choice(allowed[e])
                elif rng.random() < p:
                    s = rng.choices([s for s, _ in ss], [w for _, w in ss])[0]
                    word = rng.choice(pool[s])
            row.append(word)
        out.append(row)
    if ban:
        assert not any((a[1], b[0]) in cells(rule) for row in out for a, b in zip(row, row[1:]))
    return out


def worker(task):
    meta, el, truth, bits = task
    k, order = fit(el, meta.get('nsh', 50), meta.get('penalty', 1))
    selected = {c for c, _, _ in order}
    result = dict(meta, K=k, words=sum(map(len, el)), pairs=sum(len(l)-1 for l in el),
                  grid=list(AP.alphabet(el)[:2]))
    if truth is not None:
        result.update(hit=len(selected & truth), other=len(selected - truth), mapped=len(truth))
    if bits:
        with contextlib.redirect_stdout(io.StringIO()):
            result['bits'] = round(AP.measure(el, seed=SEED + 800000)['excess'], 8)
    return result


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        s, u, _, _ = sd.ramayana()
        original = {'M': AP.edges(AP.manuscript()), 'R': AP.edges(sd.flat(s))}
        ordinary = {'Caesar': AP.edges(sd.flat(sd.caesar())),
                    'German': AP.edges(sd.flat(sd.german())), 'Unsandhi': AP.edges(sd.flat(u))}
    assert AP.alphabet(original['M'])[:2] == (23, 22)
    assert AP.alphabet(original['R'])[:2] == (29, 37)
    print(json.dumps({'type': 'protocol', 'seed': SEED, 'reps': REPS,
                      'input_sha256': {name: hashlib.sha256(json.dumps(el).encode()).hexdigest()
                                       for name, el in {**original, **ordinary}.items()}}, sort_keys=True), flush=True)
    tasks = []
    def add(meta, el, truth=None, bits=False):
        tasks.append((meta, el, truth, bits))
    for bi, (name, raw) in enumerate(original.items()):
        base = AP.shuffled(raw, SEED + bi)
        for kind in ('one', 'multi'):
            for r in (5, 10, 20, 40, 60, 100):
                if r > (1 if kind == 'one' else 4) * AP.alphabet(base)[0]:
                    print(json.dumps(dict(type='unavailable', base=name, kind=kind, R=r), sort_keys=True))
                    continue
                for rep in range(REPS):
                    rs = SEED + 10000 * bi + 1000 * (kind == 'multi') + r * 10 + rep
                    ru = rule(base, r, kind, rs)
                    print(json.dumps(dict(type='rule', base=name, kind=kind, R=r, rep=rep,
                                          seed=rs, rule=ru), sort_keys=True))
                    for p in (.98, .3, .1):
                        el = plant(base, ru, rs + 100000, p)
                        common = dict(base=name, kind=kind, R=r, rep=rep, p=p)
                        for n in (10000, 20000, 35000):
                            add(dict(common, type='curve', volume=n), prefix(el, n), cells(ru))
                        for nsh in (50, 200):
                            for penalty in (.5, 1, 2):
                                if nsh == 50 and penalty == 1:
                                    continue  # identical full-volume curve result
                                add(dict(common, type='sensitivity', nsh=nsh, penalty=penalty), el, cells(ru))
                        if name == 'R' and kind == 'multi' and r in (40, 60) and p == .98:
                            for merge in range(20):
                                seed = SEED + 500000 + merge
                                rng = random.Random(seed)
                                _, _, _, _, ec, sc = AP.alphabet(el)
                                me = AP.merge_map(ec, 23, rng)
                                ms = AP.merge_map(sc, 22, rng)
                                supported = {(e, a) for e, a in cells(ru) if e in me and a in ms}
                                truth = {('E'+me[e], 'S'+ms[a]) for e, a in supported}
                                reduced = AP.reduce(el, (23, 22), seed)
                                assert reduced == [[('S'+ms[a], 'E'+me[b]) for a,b in l] for l in el]
                                add(dict(common, type='merge', merge=merge, vanished=r-len(supported),
                                         collisions=len(supported)-len(truth)), reduced, truth)
        for r in (5, 20):
            for rep in range(REPS):
                rs = SEED + 600000 + bi * 1000 + r * 10 + rep
                ru = rule(base, r, 'multi', rs)
                add(dict(type='ban', base=name, R=r, rep=rep), plant(base, ru, rs+100, 1, True), cells(ru))
        for rep in range(20):
            el = AP.shuffled(raw, SEED + 700000 + bi*100 + rep)
            for nsh in (50, 200):
                for penalty in (.5, 1, 2):
                    add(dict(type='noise', base=name, rep=rep, nsh=nsh, penalty=penalty), el)
    for bi, (name, el) in enumerate(ordinary.items()):
        add(dict(type='order_base', base=name), el, bits=True)
        for r in (5, 20):
            for rep in range(REPS):
                rs = SEED + 300000 + bi*1000 + r*10 + rep
                ru = rule(el, r, 'multi', rs)
                add(dict(type='order', base=name, R=r, rep=rep, p=.98),
                    plant(el, ru, rs+100, .98), cells(ru), True)
    print(json.dumps(dict(type='tasks', count=len(tasks)), sort_keys=True), flush=True)
    results = []
    with multiprocessing.Pool(AP.PROCS) as pool:
        for i, result in enumerate(pool.imap(worker, tasks, chunksize=1)):
            results.append(result)
            print(json.dumps(result, sort_keys=True), flush=True)
            if i % 20 == 0:
                print(f'{i+1}/{len(tasks)}', file=sys.stderr, flush=True)

    for result in summaries(results):
        print(json.dumps(result, sort_keys=True), flush=True)


def summaries(results):
    """All report aggregates are part of stdout, including paired merge losses."""
    bases = {r['base']: r for r in results if r['type'] == 'order_base'}
    full = {(r['base'], r['kind'], r['R'], r['rep'], r['p']): r
            for r in results if r['type'] == 'curve' and r['volume'] == 35000}
    groups = defaultdict(list)
    for raw in results:
        r = dict(raw)
        if r['type'] == 'order':
            b = bases[r['base']]
            r.update(delta_K=r['K']-b['K'], additive_error=r['K']-b['K']-r['R'])
        if r['type'] == 'merge':
            b = full[(r['base'], r['kind'], r['R'], r['rep'], r['p'])]
            r.update(K_before=b['K'], K_drop=b['K']-r['K'])
        keys = ('type', 'base', 'kind', 'R', 'p', 'volume', 'nsh', 'penalty')
        meta = {k: r[k] for k in keys if k in r}
        groups[json.dumps(meta, sort_keys=True)].append(r)
    for key in sorted(groups):
        rows = groups[key]
        meta = json.loads(key)
        result = dict(type='summary', group=meta, n=len(rows))
        for field in ('K', 'hit', 'other', 'mapped', 'bits', 'vanished', 'collisions',
                      'K_before', 'K_drop', 'delta_K', 'additive_error'):
            if field in rows[0]:
                values = [r[field] for r in rows]
                result[field] = dict(mean=round(statistics.mean(values), 8),
                                     min=min(values), max=max(values))
        if meta['type'] == 'merge':
            drop = sum(r['K_drop'] for r in rows)
            result['collision_to_K_drop'] = round(sum(r['collisions'] for r in rows)/drop, 8) if drop else None
        yield result


if __name__ == '__main__':
    main()
