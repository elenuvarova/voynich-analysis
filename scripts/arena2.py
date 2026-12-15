"""Section 156: round 2 of the arena. The closed conditions K1-K5 of section 155 join the open score (18 conditions), and
a writing of a real text (arena enc) must also say which base words stand behind every written word.

enc candidates return {'pages': pages, 'base': source name, 'align': the same nesting as pages with a list of base word
indices (positions in read(base)) for every written word; [] = the written word stands for no base word}.
Three conditions of faithfulness:
  V1 order and cover: indices never go back (a base word may be split over neighbouring written words) and at least
     COVER_MIN of the base words between the first and the last used one are written;
  V2 at most INSERT_MAX of the written words stand for no base word;
  V3 readable: a written word seen at least twice is read as the base words that stand most often behind its other
     occurrences (leave one out; ties: wrong); at least READ_MIN of such words are read correctly.

usage: python3 -I scripts/arena2.py FILE [--enc] [--seed N] [--full]   (--full adds K4 and K5, about 75 s)
       python3 -I scripts/arena2.py --gates"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys
import tempfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arena as A

COVER_MIN, INSERT_MAX, READ_MIN = 0.95, 0.02, 0.5
K_NAMES = {'K1': 'K1 повторы по классам', 'K2': 'K2 состав избытка', 'K3': 'K3 ступень строки',
           'K4': 'K4 знаки страницы', 'K5': 'K5 предпочтения'}


def k_fast(text, shape):
    _, pages, langs, _, L = A.views(text, shape)
    flat = [[w for l in p for w in l] for p in pages]
    C = A.NA.count(flat, langs)
    sh = A.NA.shares(C)
    try:
        lp = A.LL.ratio(A.LL.ladder(L), 'line', A.LL.LEVELS[0])
    except ZeroDivisionError:
        lp = float('nan')
    return {'K1': A.CA.repeats(pages)['cratio'], 'K2': (sh['rare'], sh[('f', 'FF')], A.NA.boot(C)['rare']), 'K3': lp}


def k_slow(text, shape):
    _, pages, langs, secs, _ = A.views(text, shape)
    flat = [[w for l in p for w in l] for p in pages]
    r4 = {k: A.PS.summarise(v, A.PS.SEED)[1:] for k, v in A.PS.score_text(flat, langs, groups=secs).items()}
    r5 = {k: A.PC.summarise(v, A.PC.SEED)[1:] for k, v in A.PC.score_text(flat, langs, secs)[0].items()}
    return {'K4': {k: A.PS.verdict(*v) for k, v in r4.items()}, 'K5': {k: A.PC.verdict(*v) for k, v in r5.items()},
            'R2': {k: v[1][2] for k, v in r4.items()}}


def k_misses(k, ms):
    out = []
    if not all(A.CA.TOL_R3[0] <= x <= A.CA.TOL_R3[1] for x in k['K1']):
        out.append('K1')
    lo, hi = ms['K2'][2]
    if not (lo <= k['K2'][0] <= hi and abs(k['K2'][1] - ms['K2'][1]) <= 0.15):
        out.append('K2')
    if not 0.5 <= (k['K3'] - 1) / (ms['K3'] - 1) <= 2:
        out.append('K3')
    for n, want in (('K4', 'знаки'), ('K5', 'предпочтения')):
        if n in k and (len(k[n]) != 4 or any(v != want for v in k[n].values())):
            out.append(n)
    return out


# ---------- faithfulness of a writing ----------

def faith(pages, info):
    """-> dict(cover, insert, read, read_shift), error"""
    name, al = info.get('base'), info.get('align')
    if not isinstance(name, str) or name not in A.sources():
        return None, 'нет поля base с именем текста'
    n_base = len(A.read_source(name))
    try:
        if not (len(al) == len(pages) and all(len(a) == len(p) and all(len(x) == len(y) and all(
                len(u) == len(v) for u, v in zip(x, y)) for x, y in zip(a, p)) for a, p in zip(al, pages))):
            return None, 'align не той же формы, что pages'
        seq = [tuple(t) for a in al for x in a for u in x for t in u]
    except TypeError:
        return None, 'align не той же формы, что pages'
    words = [w for p in pages for x in p for l in x for w in l]
    last, used = -1, set()
    for t in seq:
        for j, i in enumerate(t):
            if type(i) is not int or not 0 <= i < n_base:
                return None, 'в align не номер слова основы'
            if i < last or (i == last and j > 0):
                return None, 'align идёт назад: слова основы переставлены'
            last = i
            used.add(i)
    if not used:
        return None, 'align пуст'
    base = A.read_source(name)
    cover = len(used) / (max(used) - min(used) + 1)
    insert = sum(not t for t in seq) / len(seq)
    # a piece of a split base word is read as (word, number of the piece)
    vals, prev, piece = [], None, 0
    for t in seq:
        piece = piece + 1 if t and t[0] == prev else 0
        vals.append((tuple(base[i] for i in t), piece))
        if t:
            prev = t[-1]

    def readable(vals):
        by = defaultdict(Counter)
        for w, v in zip(words, vals):
            by[w][v] += 1
        ok = n = 0
        for w, v in zip(words, vals):
            c = by[w]
            if sum(c.values()) < 2:
                continue
            n += 1
            own = c[v] - 1
            ok += own > 0 and all(own > k for x, k in c.items() if x != v)
        return ok / n if n else 0.

    return dict(cover=cover, insert=insert, read=readable(vals), shift=readable(vals[1:] + vals[:1])), None


def faith_misses(f):
    if f is None:
        return ['V1 порядок и полнота', 'V2 вставки', 'V3 читаемость']
    return ([] if f['cover'] >= COVER_MIN else ['V1 порядок и полнота']) + (
        [] if f['insert'] <= INSERT_MAX else ['V2 вставки']) + ([] if f['read'] >= READ_MIN else ['V3 читаемость'])


# ---------- score ----------

_MS = {}


def ms():
    if not _MS:
        shape, text = A.manuscript()
        _MS.update(shape=shape, text=text, open=A.open_score(text, shape), k=k_fast(text, shape))
    return _MS


def score(path, seed, enc, full, show=True):
    """-> text, misses (None, [error] if the candidate did not run)"""
    info = {}
    text, err = A.run_candidate(path, seed, enc, info)
    if err:
        if show:
            print(f'{path}, зерно {seed}: {err}')
        return None, [err]
    return text, judge(text, info, enc, full, f'{path}, зерно {seed}', show)


def judge(text, info, enc, full, tag, show=True):
    S = ms()
    m, k = A.open_score(text, S['shape']), k_fast(text, S['shape'])
    if full:
        k.update(k_slow(text, S['shape']))
    miss = A.open_misses(m, S['open']) + [K_NAMES[x] for x in k_misses(k, S['k'])]
    f, ferr = faith(text, info) if enc else (None, None)
    if enc:
        miss += faith_misses(f)
    if show:
        A.show_open(tag, m, S['open'])
        a, b = k['K2'], S['k']['K2']
        print('  K1 повторы / ожидание по классам частоты: ' + ' / '.join(f'{x:.2f}' for x in k['K1']) + '  рукопись '
              + ' / '.join(f'{x:.2f}' for x in S['k']['K1']) + '  (каждый 0,67–1,5)')
        print(f'  K2 пары с редким словом {a[0]:.3f} ({b[2][0]:.3f}–{b[2][1]:.3f}); пары двух частых {a[1]:.3f} '
              f'({b[1] - 0.15:.3f}–{b[1] + 0.15:.3f})')
        e = S['k']['K3'] - 1
        print(f'  K3 строка / страница {k["K3"]:.3f}  рукопись {S["k"]["K3"]:.3f}  ({1 + e / 2:.3f}–{1 + 2 * e:.3f})')
        if full:
            for n in ('K4', 'K5'):
                print(f'  {n} ' + ', '.join(f'{c[0]} {c[1]}: {v}' for c, v in sorted(k[n].items())))
            print('  K4, доля помощи без родственников (нужно ≥ 0,5): ' + ', '.join(
                f'{c[0]} {c[1]}: {v:.2f}' for c, v in sorted(k['R2'].items())))
        if enc:
            print(f'  верность: {ferr}' if ferr else
                  f'  V1 полнота {f["cover"]:.3f} (≥ {COVER_MIN}); V2 вставок {f["insert"]:.3f} (≤ {INSERT_MAX}); '
                  f'V3 читаемость {f["read"]:.3f} (≥ {READ_MIN}; со сдвинутой разметкой {f["shift"]:.3f})')
        n = 13 + (5 if full else 3) + (3 if enc else 0)
        print(f'  ВСЕГО {n - len(miss)} из {n}' + (f'; не выполнено: {", ".join(miss)}' if miss else ''))
    return miss


# ---------- gates ----------

G_COPY = '''
def generate(shape, seed, read):
    ws = read('dante'); i = 0; pages = []; al = []
    for p in shape:
        P = []; Q = []
        for par in p['pars']:
            P.append([]); Q.append([])
            for n in par:
                P[-1].append(ws[i:i + n * STEP:STEP]); Q[-1].append([[j] for j in range(i, i + n * STEP, STEP)]); i += n * STEP
        pages.append(P); al.append(Q)
    return {'pages': pages, 'base': 'dante', 'align': al}
'''
G_LIE = '''
import random
def generate(shape, seed, read):
    rng = random.Random(seed); i = 0; pages = []; al = []
    voc = [a + b + c for a in ['ch', 'sh', 'd', 'qok', 'ot'] for b in ['e', 'o', 'ee', 'a'] for c in ['y', 'dy', 'l', 'r', 'in']]
    for p in shape:
        P = []; Q = []
        for par in p['pars']:
            P.append([]); Q.append([])
            for n in par:
                P[-1].append([rng.choice(voc) for _ in range(n)]); Q[-1].append([[j] for j in range(i, i + n)]); i += n
        pages.append(P); al.append(Q)
    return {'pages': pages, 'base': 'dante', 'align': al}
'''


def gates():
    S = ms()
    print('== G1 рукопись: 18 из 18')
    ok = [not judge(S['text'], {}, False, True, 'рукопись')]
    print('== G2 финалисты раздела 155 повторяют свои K1–K5 (data/arena/final.txt)')
    for p, enc, want in (('arena/enc/g0_07/cand.py', True, {'K1', 'K3'}), ('arena/gen/g0_05/cand.py', False, {'K2', 'K4'})):
        _, miss = score(p, 1, enc, True)
        ok.append({x[:2] for x in miss if x[0] == 'K'} == want)
    print('== G3 верность на известном ответе')
    with tempfile.TemporaryDirectory() as d:
        for tag, src, want in (('Данте, слово в слово', G_COPY.replace('STEP', '1'), []),
                               ('«Декамерон» через слово', G_COPY.replace('STEP', '2').replace('dante', 'decameron'), ['V1']),
                               ('случайные слова с выдуманной разметкой', G_LIE, ['V3'])):
            fp = os.path.join(d, 'c.py')
            with open(fp, 'w') as fh:
                fh.write(src)
            info = {}
            text, err = A.run_candidate(fp, 1, True, info)
            f, ferr = faith(text, info) if not err else (None, err)
            got = [x[:2] for x in faith_misses(f)]
            ok.append(got == want)
            print(f'  {tag}: {ferr or {k: round(v, 3) for k, v in f.items()}}; не выполнено {got}, ждали {want}')
    print('ворота: ' + ' '.join('✓' if x else '✗' for x in ok))


if __name__ == '__main__':
    args = sys.argv[1:]
    files = [os.path.abspath(a) for a in args if a.endswith('.py')]
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    if '--gates' in args:
        gates()
    elif files:
        seed = int(args[args.index('--seed') + 1]) if '--seed' in args else 1
        for fp in files:
            score(os.path.relpath(fp), seed, '--enc' in args, '--full' in args)
    else:
        print(__doc__)
