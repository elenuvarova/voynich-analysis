"""Section 165, part B: round 3 of the arena. Can a writing of a real text have the word order of the manuscript, and stay readable?

To the 18 open conditions of arena2.py (21 with the three of faithfulness) are added six:
  N1-N4  the closed measures of round 2 (arena2_closed.py), open now: recency, size of the page's help, word order beyond the edge glyph
         (N3: x0.5-2 of the manuscript, so bounded on both sides), entropy of a sign after two signs
  S1     structure of the order, language B (158): the excess of pairs does not carry over to other leaves (verdict 'не повторяется')
  S2     structure of the order, language B (159): neighbours do not come back on the page more than distant words do ('местного повтора нет')
Faithfulness as in round 2 with one change: V1 lets the writer change the order of base words INSIDE a written line; from line to line the
text still goes forward. How much was moved is printed and not judged: MOVED = share of pairs of words of a line that stand in reverse,
KEPT = share of neighbours in the base that stand side by side, in order. V3 (readable >= .5) is printed as the price of the score.

usage: python3 -I scripts/arena3.py FILE [--enc] [--seed N] [--order | --full]
         (--order adds N1-N4, --full also K4, K5, S1, S2: some minutes)
       python3 -I scripts/arena3.py --gates"""
import multiprocessing
import os
import random
import sys
import tempfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arena as A
import arena2 as B
_argv, sys.argv = sys.argv, [sys.argv[0], os.path.join(HERE, '..')]
import arena2_closed as Z
sys.argv = _argv
import local_pairs as LP
import order_parts as O
import pair_transfer as PT

S_NAMES = {'S1': 'S1 перенос пар между листами', 'S2': 'S2 возврат соседей на странице'}


# ---------- faithfulness with words moved inside a line ----------

def faith(pages, info):
    """-> dict(cover, insert, read, shift, moved, kept), error"""
    name, al = info.get('base'), info.get('align')
    if not isinstance(name, str) or name not in A.sources():
        return None, 'нет поля base с именем текста'
    base = A.read_source(name)
    try:
        same = len(al) == len(pages) and all(len(a) == len(p) and all(len(x) == len(y) and all(
            len(u) == len(v) for u, v in zip(x, y)) for x, y in zip(a, p)) for a, p in zip(al, pages))
        lines = [[tuple(t) for t in u] for a in al for x in a for u in x] if same else None
    except TypeError:
        same = False
    if not same:
        return None, 'align не той же формы, что pages'
    words = [w for p in pages for x in p for l in x for w in l]
    last, used, rev, pairs, good, near = -1, set(), 0, 0, 0, 0
    for l in lines:
        ix = [i for t in l for i in t]
        if any(type(i) is not int or not 0 <= i < len(base) for i in ix):
            return None, 'в align не номер слова основы'
        if any(list(t) != list(range(t[0], t[0] + len(t))) for t in l if t):
            return None, 'за одним записанным словом стоят не соседние слова основы'
        if ix:
            if min(ix) < last:
                return None, 'align идёт назад от строки к строке'
            last = max(ix)
            used.update(ix)
        f = [t[0] for t in l if t]
        for a in range(len(f)):
            for b in range(a + 1, len(f)):
                if f[a] != f[b]:
                    pairs += 1
                    rev += f[a] > f[b]
        near += max(len(l) - 1, 0)
        good += sum(bool(s and t) and t[0] - s[-1] in (0, 1) for s, t in zip(l, l[1:]))
    if not used:
        return None, 'align пуст'
    seq = [t for l in lines for t in l]
    vals, seen = [], Counter()
    for t in seq:          # a piece of a split base word is read as (word, number of the piece)
        vals.append((tuple(base[i] for i in t), seen[t[0]] if t else 0))
        seen.update(t)

    def readable(vals):
        by = defaultdict(Counter)
        for w, v in zip(words, vals):
            by[w][v] += 1
        ok = n = 0
        for w, v in zip(words, vals):
            c = by[w]
            if sum(c.values()) >= 2:
                n += 1
                own = c[v] - 1
                ok += own > 0 and all(own > k for x, k in c.items() if x != v)
        return ok / n if n else 0.

    return dict(cover=len(used) / (max(used) - min(used) + 1), insert=sum(not t for t in seq) / len(seq), read=readable(vals),
                shift=readable(vals[1:] + vals[:1]), moved=rev / pairs if pairs else 0., kept=good / near), None


# ---------- score ----------

_M = {}


def target():
    if not _M:
        S = B.ms()
        _M.update(Z.closed(S['text'], S['shape']))
    return _M


def structure(text, shape):
    T = O.Text(O.rows_of(text, shape, 'B'))
    return PT.transfer(T, PT.SEEDS[0]), LP.measure(T, LP.SEEDS[0])


def judge(text, info, enc, full, order=False):
    """-> misses, report (text)"""
    S = B.ms()
    miss, out = B.judge(text, {}, False, full, '', show=False), []
    if full or order:
        c, m = Z.closed(text, S['shape']), target()
        miss += Z.misses(c, m)
        out.append(f'  N1 R(1) {c["N1"][0]:.2f}, полугашение {c["N1"][1]} (рукопись {m["N1"][0]:.2f}, {m["N1"][1]}); N2 '
                   + ', '.join(f'{v:+.2f} ({m["N2"][k]:+.2f})' for k, v in sorted(c['N2'].items()))
                   + f'; N3 порядок слов {c["N3"]:+.4f} ({m["N3"] / 2:.4f}–{2 * m["N3"]:.4f}); N4 {c["N4"]:.3f} ({m["N4"]:.3f} ± 0,15)')
    if full:
        s, l = structure(text, S['shape'])
        bad = [k for k, ok in (('S1', PT.nature(s) == 'не повторяется'), ('S2', LP.verdict(l) == 'местного повтора нет')) if not ok]
        miss += [S_NAMES[k] for k in bad]
        out.append(f'  S1 перенос {s["S"]:+.3f} (z {s["zS"]:.1f}; провал, если ≥ {PT.MIN_S} при z > 3); '
                   f'S2 D_page {l["D"]:+.2f} (z {l["zD"]:.1f}; провал, если z > 3)')
    if enc:
        f, err = faith(text, info)
        miss += B.faith_misses(f)
        out.append(f'  верность: {err}' if err else f'  V1 полнота {f["cover"]:.3f}; V2 вставок {f["insert"]:.3f}; V3 читаемость {f["read"]:.3f} '
                   f'(сдвинутая разметка {f["shift"]:.3f}); переставлено {f["moved"]:.2f}, соседей сохранено {f["kept"]:.2f}')
    n = (24 if full else 20 if order else 16) + (3 if enc else 0)
    return miss, '\n'.join([f'  ВСЕГО {n - len(miss)} из {n}' + (f'; не выполнено: {", ".join(miss)}' if miss else '')] + out)


def score(path, seed, enc, full, order=False):
    info = {}
    text, err = A.run_candidate(path, seed, enc, info)
    if err:
        return [err], '  ' + err
    return judge(text, info, enc, full, order)


# ---------- gates ----------

MOVE = B.G_COPY.replace('STEP', '1').replace('def generate', 'import random\ndef generate').replace(
    "    return {'pages'", """    rng = random.Random(seed)
    for P, Q in zip(pages, al):
        for p, q in zip(P, Q):
            for k in range(len(p)):
                o = rng.sample(range(len(p[k])), len(p[k])); p[k] = [p[k][i] for i in o]; q[k] = [q[k][i] for i in o]
    return {'pages'""")
BACK = B.G_COPY.replace('STEP', '1').replace("    return {'pages'", "    for Q in al:\n        for q in Q:\n            q.reverse() if len({len(x) for x in q}) == 1 else None\n    return {'pages'")


def gate_job(a):
    kind, x = a
    S = B.ms()
    if kind == 'ms':
        text = S['text']
        if x == 'строки':
            rng = random.Random(165001)
            text = [[[rng.sample(l, len(l)) for l in par] for par in p] for p in text]
        return a, *judge(text, {}, False, True)
    if kind == 'faith':
        with tempfile.TemporaryDirectory() as d:
            fp = os.path.join(d, 'c.py')
            with open(fp, 'w') as fh:
                fh.write(dict(move=MOVE, back=BACK)[x])
            info = {}
            text, err = A.run_candidate(fp, 1, True, info)
        f, ferr = faith(text, info) if not err else (None, err)
        return a, B.faith_misses(f), '  ' + str(ferr or {k: round(v, 3) for k, v in f.items()})
    return a, *score(x, 401 if kind == 'gen' else 11, kind == 'enc', True)


OFF = '../voynich-wt/arena-order/arena/codex-order/run/short_off/cand.py'


def gates():
    jobs = [('ms', 'как есть'), ('ms', 'строки'), ('faith', 'move'), ('faith', 'back')] + [
        ('enc', f'arena/enc/{c}/cand.py') for c in ('r2_24', 'r2_11', 'r2_14')] + [('gen', OFF)]
    want = {0: lambda m: not m, 1: lambda m: any(x.startswith('N3') for x in m), 2: lambda m: not m, 3: lambda m: 'V1 порядок и полнота' in m,
            7: lambda m: m == [S_NAMES['S1']]}
    ok = True
    for k, (a, miss, rep) in enumerate(O.pool_map(gate_job, jobs)):
        good = want.get(k, lambda m: any(x.startswith('N3') for x in m) and not any(x[0] in 'KV' for x in m))(miss)
        ok &= good
        print(f'{"✓" if good else "✗"} {a[0]} {a[1]}\n{rep}', flush=True)
    print('ворота ' + ('пройдены' if ok else 'НЕ ПРОЙДЕНЫ'))


if __name__ == '__main__':
    args = sys.argv[1:]
    files = [os.path.abspath(a) for a in args if a.endswith('.py')]
    os.chdir(os.path.join(HERE, '..'))
    if '--gates' in args:
        gates()
    elif files:
        seed = int(args[args.index('--seed') + 1]) if '--seed' in args else 1
        for fp in files:
            print(f'{os.path.relpath(fp)}, зерно {seed}\n' + score(os.path.relpath(fp), seed, '--enc' in args, '--full' in args, '--order' in args)[1])
    else:
        print(__doc__)
