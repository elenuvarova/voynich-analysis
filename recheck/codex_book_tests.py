"""Section 160: a generator file of another branch on the bench of 156 and in the tests of 157, 158 and 159.
Not independent of scripts/: the point is to put somebody else's program through the same measures.

usage: python3 -I recheck/codex_book_tests.py FILE.py SEED [SEED ...]"""
import multiprocessing
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def job(a):
    path, seed, test = a
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    os.chdir(ROOT)
    argv, sys.argv = sys.argv, [sys.argv[0], os.getcwd()]
    import arena2 as B
    import arena2_closed as Z
    import local_pairs as L
    import order_parts as O
    import pair_transfer as P
    sys.argv = argv
    text, miss = B.score(path, seed, False, test == 'bench', show=False)
    if test == 'bench':
        S = B.ms()
        c, m = Z.closed(text, S['shape']), Z.closed(S['text'], S['shape'])
        bad = Z.misses(c, m)
        return (f'зерно {seed}: открытый {18 - len(miss)} из 18, закрытый {4 - len(bad)} из 4'
                + (f'; не выполнено: {", ".join(miss + bad)}' if miss + bad else '') + f'; N3 {c["N3"]:+.4f}')
    T = O.Text(O.rows_of(text, B.ms()['shape'], None if test == '157' else 'B'))
    if test == '157':
        r = T.parts(O.SEEDS[0])
        return f'зерно {seed}, 157: T {r["T"]:+.4f}, G {r["G"]:+.4f}, M {r["M"]:+.4f}, L {r["L"]:+.4f}, P {r["P"]:+.4f}'
    if test == '158':
        r = P.transfer(T, P.SEEDS[0])
        return f'зерно {seed}, 158 (B): SAME {r["S"]:+.4f} (z {r["zS"]:.1f}), K {max(r["M2"], r["M3"]) / r["S"]:.2f} — {P.nature(r)}'
    r = L.measure(T, L.SEEDS[0])
    return f'зерно {seed}, 159 (B): D_page {r["D"]:+.3f} (z {r["zD"]:.1f}), D_leaf {r["out"]:+.3f} (z {r["zout"]:.1f}) — {L.verdict(r)}'


if __name__ == '__main__':
    path = os.path.abspath(sys.argv[1])
    jobs = [(path, int(s), t) for t in ('bench', '157', '158', '159') for s in sys.argv[2:]]
    with multiprocessing.get_context('spawn').Pool(6) as pool:
        for line in pool.imap(job, jobs):
            print(line, flush=True)
