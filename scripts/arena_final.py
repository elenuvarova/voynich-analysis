"""Section 155, final stage: the finalists of both arenas against the open score (seeds 1-5) and the closed score
(seed 1), the pre-registered rule and the verdict by arena.

Finalists (rule of section 155: rank = mean open score on seeds 1-3, ties to the earlier file; five per arena):
gen g0_01-g0_05, enc g0_02, g0_03, g0_04, g0_06, g0_07 (data/arena/g0_verify.txt).

usage: python3 -I scripts/arena_final.py > data/arena/final.txt"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arena as A

FINALISTS = [('gen', f'g0_0{i}') for i in (1, 2, 3, 4, 5)] + [('enc', f'g0_0{i}') for i in (2, 3, 4, 6, 7)]
SEEDS = (1, 2, 3, 4, 5)
CLOSED_SEED = 1


def fmt_closed(k, ms):
    k1 = ' / '.join(f'{x:.2f}' for x in k['K1'])
    lo, hi = ms['K2'][2]
    return [f'    K1 повторы по классам: {k1} (допуск {A.CA.TOL_R3[0]}–{A.CA.TOL_R3[1]} каждый; рукопись '
            + ' / '.join(f'{x:.2f}' for x in ms['K1']) + ')',
            f'    K2 доля с редким {k["K2"][0]:.3f} (рукопись [{lo:.3f}–{hi:.3f}]), FF {k["K2"][1]:.3f} '
            f'(рукопись {ms["K2"][1]:.3f} ±0,15)',
            f'    K3 ступень строки {k["K3"]:.3f} (рукопись {ms["K3"]:.3f}, избыток ×0,5–2)',
            '    K4 ' + ', '.join(f'{c}: {v}' for c, v in sorted(k['K4'].items())),
            '    K5 ' + ', '.join(f'{c}: {v}' for c, v in sorted(k['K5'].items()))]


def main():
    shape, _ = A.manuscript()
    S = A.ms_scores(closed=True)
    print('рукопись, закрытый счёт:')
    print('\n'.join(fmt_closed(S['closed'], S['closed'])))
    table = []
    for arena, cid in FINALISTS:
        path = os.path.join('arena', arena, cid, 'cand.py')
        allow = arena == 'enc'
        print(f'\n=== {arena} {cid} ===')
        full = 0
        km = ['нет текста на зерне 1'] * 5
        for s in SEEDS:
            text, err = A.run_candidate(path, s, allow)
            if err:
                print(f'  зерно {s}: {err}')
                continue
            miss = A.open_misses(A.open_score(text, shape), S['open'])
            full += not miss
            print(f'  зерно {s}: открытый {A.OPEN_N - len(miss)} из {A.OPEN_N}' + (f'; не выполнено: {", ".join(miss)}'
                                                                                 if miss else ''))
            if s == CLOSED_SEED:
                k = A.closed_score(text, shape)
                km = A.closed_misses(k, S['closed'])
                print(f'  закрытый (зерно {CLOSED_SEED}): {5 - len(km)} из 5' + (f'; не выполнено: {", ".join(km)}'
                                                                                 if km else ''))
                print('\n'.join(fmt_closed(k, S['closed'])))
        reach = full >= 4 and len(km) <= 1
        table.append((arena, cid, full, 5 - len(km), km, reach))
        sys.stdout.flush()
    print('\nИтог:')
    print(f'  {"арена":<5} {"файл":<6} {"полный открытый, зёрен":>22} {"закрытый":>9}  не далось  ->  достигает')
    for arena, cid, full, kc, km, reach in table:
        print(f'  {arena:<5} {cid:<6} {full:>22} {kc:>9}  {", ".join(km) or "—"}  ->  {"да" if reach else "нет"}')
    g = any(r for a, *_, r in table if a == 'gen')
    e = any(r for a, *_, r in table if a == 'enc')
    verdict = {(True, True): 'обе', (True, False): 'достигает только автомат',
               (False, True): 'достигает только запись языка', (False, False): 'ни одна'}[(g, e)]
    print(f'\nвердикт: {verdict}')


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    main()
