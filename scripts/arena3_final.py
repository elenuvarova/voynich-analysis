"""Section 165, final of round 3: three writings on fresh seeds. Open score (27) on seeds 11-15, the sealed closed score (4) on seeds 11-13.

A finalist REACHES if it has 27 of 27 on at least 4 of the 5 seeds and at least 3 of 4 closed on at least 2 of the 3.
ORDER: N3, S1 and S2 together on at least 4 seeds; SIZE: N3 alone on at least 4. READABLE: mean V3 >= .8 and mean KEPT >= .5.
The verdict is the first that holds for one of the finalists:
  REACHES and READABLE  'есть читаемая запись с порядком слов рукописи'     REACHES  'только ценой читаемости'
  ORDER  'порядок есть, остальное нет'      SIZE  'величина есть, устройство нет'      none  'порядок не даётся'

usage: python3 -I scripts/arena3_final.py ID1 ID2 ID3      (arena/enc/ID/cand.py)"""
import multiprocessing  # noqa: F401
import hashlib
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SHA = 'acb9738afb2687b1a50128d422728ea507962419357b460e719dc751bf268987'
SEEDS, CLOSED = (11, 12, 13, 14, 15), (11, 12, 13)
ORDER = ('N3', 'S1', 'S2')


def job(a):
    cid, seed = a
    import arena as A
    import arena2 as B
    import arena3 as R
    argv, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, '..')]
    import arena3_closed as Z
    sys.argv = argv
    S = B.ms()
    if cid == 'рукопись':
        return a, [], '', None, Z.closed(S['text'], S['shape'])
    info = {}
    text, err = A.run_candidate(f'arena/enc/{cid}/cand.py', seed, True, info)
    if err:
        return a, [err], err, None, None
    miss, rep = R.judge(text, info, True, True)
    return a, miss, rep, R.faith(text, info)[0], Z.closed(text, S['shape']) if seed in CLOSED else None


def main(ids):
    with open(os.path.join(HERE, 'arena3_closed.py'), 'rb') as f:
        assert hashlib.sha256(f.read()).hexdigest() == SHA, 'закрытый счёт не тот, что в предрегистрации'
    import order_parts as O
    jobs = [('рукопись', 0)] + [(c, s) for c in ids for s in SEEDS]
    res = {a: r for a, *r in O.pool_map(job, jobs)}
    argv, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, '..')]
    import arena3_closed as Z
    sys.argv = argv
    m = res[jobs[0]][3]
    Z.show('рукопись', m)
    table = {}
    for c in ids:
        print(f'\n=== {c} ===')
        full = good = order = size = 0
        v3, kept = [], []
        for s in SEEDS:
            miss, rep, f, z = res[c, s]
            print(f'зерно {s}\n{rep}')
            ran = f is not None
            full += not miss
            order += ran and not any(x[:2] in ORDER for x in miss)
            size += ran and not any(x[:2] == 'N3' for x in miss)
            v3.append(f['read'] if f else 0)
            kept.append(f['kept'] if f else 0)
            if z:
                bad = Z.misses(z, m)
                good += len(bad) <= 1
                Z.show(f'  закрытый {4 - len(bad)} из 4' + (f' (не выполнено: {", ".join(bad)})' if bad else ''), z)
        v, k = statistics.mean(v3), statistics.mean(kept)
        table[c] = dict(reach=full >= 4 and good >= 2, order=order >= 4, size=size >= 4, readable=v >= .8 and k >= .5)
        print(f'{c}: полный открытый {full} из 5, закрытый ≥ 3 из 4 на {good} из 3, N3+S1+S2 {order} из 5, N3 {size} из 5, V3 {v:.2f}, соседей {k:.2f}')
    t = table.values()
    print('\nитог: ' + ('есть читаемая запись с порядком слов рукописи' if any(x['reach'] and x['readable'] for x in t) else
                        'только ценой читаемости' if any(x['reach'] for x in t) else 'порядок есть, остальное нет' if any(x['order'] for x in t) else
                        'величина есть, устройство нет' if any(x['size'] for x in t) else 'порядок не даётся'))


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    main(sys.argv[1:4])
