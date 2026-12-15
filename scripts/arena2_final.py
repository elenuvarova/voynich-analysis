"""Section 156, final of round 2: three finalists per arena on fresh seeds. Open score (18 conditions; 21 for enc) on seeds
11-15, the sealed closed score (4 conditions) on seeds 11-13, the pre-registered rule and the verdict.

The closed score is scripts/arena2_closed.py, published only after the finalists were fixed; its sha256 was written into the
pre-registration and is checked here. Finalists: the three best of the round by the rule of section 156.

usage: python3 -I scripts/arena2_final.py ENC1 ENC2 ENC3 > data/arena/final_r2.txt      (e.g. r2_24 r2_11 r2_14)"""
import multiprocessing
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHA = '979f5a77f8bf639cad0ee7401922b438c354b5c5a9996b241b7a1d4f98bac714'
GEN = ['r2_23', 'r2_22', 'r2_24']
SEEDS, CLOSED_SEEDS = (11, 12, 13, 14, 15), (11, 12, 13)


def load():
    sys.path.insert(0, HERE)
    import arena2 as B
    argv, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, '..')]
    import arena2_closed as Z
    sys.argv = argv
    return B, Z


def job(a):
    arena, cid, seed = a
    B, Z = load()
    if arena == 'ms':
        S = B.ms()
        return a, None, Z.closed(S['text'], S['shape'])
    text, miss = B.score(f'arena/{arena}/{cid}/cand.py', seed, arena == 'enc', True, show=False)
    c = Z.closed(text, B.ms()['shape']) if text is not None and seed in CLOSED_SEEDS else None
    return a, miss, c


def main(enc):
    with open(os.path.join(HERE, 'arena2_closed.py'), 'rb') as f:
        assert hashlib.sha256(f.read()).hexdigest() == SHA, 'закрытый счёт не тот, что в предрегистрации'
    fin = [('gen', c) for c in GEN] + [('enc', c) for c in enc]
    jobs = [('ms', 'рукопись', 0)] + [(a, c, s) for a, c in fin for s in SEEDS]
    with multiprocessing.get_context('spawn').Pool(8) as pool:
        res = {a: (miss, c) for a, miss, c in pool.map(job, jobs, chunksize=1)}
    _, Z = load()
    m = res[jobs[0]][1]
    Z.show('рукопись', m, m)
    table = []
    for arena, cid in fin:
        n = 18 if arena == 'gen' else 21
        print(f'\n=== {arena} {cid} ===')
        full = good = 0
        for s in SEEDS:
            miss, c = res[arena, cid, s]
            full += not miss
            print(f'  зерно {s}: открытый {n - len(miss)} из {n}' + (f'; не выполнено: {", ".join(miss)}' if miss else ''))
            if c is not None:
                good += 4 - len(Z.show(f'  зерно {s}', c, m)) >= 3
        table.append((arena, cid, full, good, full >= 4 and good >= 2))
    print('\nИтог:  арена файл   полный открытый (из 5)  закрытый ≥ 3 из 4 (из 3 зёрен)  достигает')
    for arena, cid, full, good, r in table:
        print(f'       {arena:<5} {cid:<6} {full:>10} {good:>25} {"да" if r else "нет":>22}')
    g, e = (any(r for a, *_, r in table if a == x) for x in ('gen', 'enc'))
    print('\nвердикт: ' + {(True, True): 'обе', (True, False): 'только автомат', (False, True): 'только запись языка',
                          (False, False): 'ни одна'}[g, e])


if __name__ == '__main__':
    os.chdir(os.path.join(HERE, '..'))
    main(sys.argv[1:4])
