"""Test 23. Self-citation with a short window and rare edits, on top of the generator of test 21.
Part 2 of synth.py (page vocabulary) is replaced: with probability c the word is a copy; with probability r the copy
comes from a recent word (distance back ~ 1 + exponential with mean W, so recent words are likelier), otherwise from
anywhere earlier on the page; with probability eps it gets one edit.
Edits are not a hand-made table: they are the single edits seen between one-sign-apart words at d ≤ 10 on the fitting
pages, drawn with their frequencies among those that apply to the word.
Fitted on even pages (c, r, W, eps) to the near-pair profile against the page vocabulary, the share of distinct words and
adjacent repeats; scored on odd pages on what was not fitted: identical-pair profile, hapax share, near pairs against the
3-line block (test 22), page spread (test 20), edge coupling. Then the halves swap. Known answer: a fit to the text of the
generator itself must return its own W and eps.
usage: selfcopy2.py pages.json"""
import os, sys, random, statistics, itertools
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import synth as sy, linerules as lr, scales as sc, burst as bu, edges as ed

D = [1, 2, 3, 5, 10, 20, 30]
GRID = dict(c=(.05, .1, .2, .3), r=(0., .5, 1.), W=(3, 8, 20), eps=(0., .5, .8, 1.))
SEEDS_FIT = 3
SEEDS_TEST = 10


# ---------- edits learned from the text ----------

def op_of(a, b):
    """The edit that turns a into b (ed1 words), as (kind, x, y, place)."""
    place = lambda i, n: 'н' if i == 0 else 'к' if i == n - 1 else 'с'
    if len(a) == len(b):
        i = next(j for j in range(len(a)) if a[j] != b[j]); return ('sub', a[i], b[i], place(i, len(a)))
    if len(b) == len(a) + 1:
        i = next(j for j in range(len(b)) if b[:j] + b[j + 1:] == a); return ('ins', '', b[i], place(i, len(b)))
    i = next(j for j in range(len(a)) if a[:j] + a[j + 1:] == b); return ('del', a[i], '', place(i, len(a)))


def learn_ops(pages, dmax=10):
    ops = Counter()
    for p in pages:
        s = [w for l in p for w in l]
        for d in range(1, dmax + 1):
            for a, b in zip(s, s[d:]):
                if voy.near(a, b): ops[op_of(a, b)] += 1; ops[op_of(b, a)] += 1
    return ops


def spots(w, op):
    """Positions where op applies to w."""
    k, x, y, pl = op; n = len(w)
    ok = lambda i, m: (pl == 'н' and i == 0) or (pl == 'к' and i == m - 1) or (pl == 'с' and 0 < i < m - 1)
    if k == 'sub': return [i for i in range(n) if w[i] == x and ok(i, n)]
    if k == 'del': return [i for i in range(n) if w[i] == x and ok(i, n)] if n > 3 else []
    return [i for i in range(n + 1) if ok(i, n + 1)]


def apply_op(w, op, i):
    k, x, y, _ = op
    return w[:i] + y + w[i + 1:] if k == 'sub' else w[:i] + w[i + 1:] if k == 'del' else w[:i] + y + w[i:]


def edit(w, ops, rng):
    cand = [(op, n) for op, n in ops.items() if spots(w, op)]
    if not cand: return w
    op = rng.choices([o for o, _ in cand], [n for _, n in cand])[0]
    return apply_op(w, op, rng.choice(spots(w, op)))


# ---------- generator ----------

class Pool:
    """Fresh words from the letter chain, generated once and drawn at random (fast grid search)."""
    def __init__(self, chain, n, rng):
        self.ws = {lang: sy.letters_gen(m, n, rng) for lang, m in chain.items()}

    def take(self, lang, k, rng):
        ws = self.ws[lang]; return [ws[rng.randrange(len(ws))] for _ in range(k)]


def generate(shape, M, pool, ops, c, r, W, eps, rng):
    out = []
    for lang, lines in shape:
        hist = []; page = []
        for par, n in lines:
            line = []
            for i in range(n):
                prev = '^' if i == 0 else line[-1][-1]
                if hist and rng.random() < c:
                    cands = []
                    for _ in range(sy.K):
                        if rng.random() < r:
                            d = 1 + int(rng.expovariate(1. / W))
                            w = hist[-d] if d <= len(hist) else rng.choice(hist)
                        else:
                            w = rng.choice(hist)
                        if eps and rng.random() < eps: w = edit(w, ops, rng)
                        cands.append(w)
                else:
                    cands = pool.take(lang, sy.K, rng)
                wt = M['W'].get(prev if not (i == 0 and par) else None)
                word = rng.choices(cands, [wt.get(x[0], .05) if wt else 1 for x in cands])[0]
                hist.append(word); line.append(word)
            if line and not par and line[0][:2] in ('ch', 'sh') and rng.random() < M['p_add']:
                line[0] = rng.choices(list(M['added']), list(M['added'].values()))[0] + line[0]
            if len(line) >= 2 and line[-1][-1] in 'rl' and rng.random() < M['p_m']:
                line[-1] = line[-1][:-1] + 'm'
            page.append(line)
        out.append(page)
    return out


# ---------- measures ----------

def as_tokens(pages, keys):
    ls = [dict(page=i, section=k[0], lang=k[1], par=j == 0, words=l) for i, (p, k) in enumerate(zip(pages, keys)) for j, l in enumerate(p)]
    return sc.tokens(ls)


def measure(pages, keys, full=False, rng=None):
    ws = [w for p in pages for l in p for w in l if w is not None]; f = voy.fingerprint(ws)
    T = as_tokens(pages, keys)
    L = sc.ladder(T, d_list=D if full else D) if full else None
    out = dict(ttr=f['ttr'], reps=f['reps'], hapax=f['hapax'])
    if not full:
        # fitting only needs the page level: compute it alone (much faster than the full ladder)
        cnt = defaultdict(Counter)
        for p in T:
            for w, u in p:
                if w is not None: cnt[u['страница']][w] += 1
        prob = {k: sc.unit_probs(c) for k, c in cnt.items()}
        for d in D:
            o = e = 0.
            for p in T:
                for (a, ua), (b, ub) in zip(p, p[d:]):
                    if a is None or b is None: continue
                    o += voy.near(a, b); e += prob[ua['страница']][1]
            out[('±1', d)] = o / e if e else float('nan')
        return out
    for d in D:
        out[('±1', d)] = sc.ratio(L[('страница', d)][0], 1, 3); out[('=', d)] = sc.ratio(L[('страница', d)][0], 0, 2)
        out[('блок ±1', d)] = sc.ratio(L[('блок 3 строки', d)][0], 1, 3)
    sp = bu.spread([(k, [w for l in p for w in l if w is not None]) for k, p in zip(keys, pages)])
    mid = sorted(o / e for w, (c, o, e) in sp.items() if 50 <= c <= 149 and e < .9 * len(pages))
    out['spread'] = mid[len(mid) // 2] if mid else float('nan')
    n, m, m0, sd, h = ed.edge([l for p in pages for l in p if len(l) >= 2 and None not in l], rng, k=5)
    out['edge'] = m - m0
    return out


def loss(g, t):
    s = sum(((g[('±1', d)] - t[('±1', d)]) / .05) ** 2 for d in D)
    s += ((g['ttr'] - t['ttr']) / (.03 * t['ttr'])) ** 2 + ((g['reps'] - t['reps']) / (.1 * t['reps'])) ** 2
    return s


def fit(shape, keys, target, M, pool, ops, label):
    """Grid search; each point averaged over SEEDS_FIT seeds. Returns the best (loss, params) and the table."""
    rows = []
    for c, r, W, eps in itertools.product(GRID['c'], GRID['r'], GRID['W'], GRID['eps']):
        if r == 0 and W != GRID['W'][0]: continue          # no window: W does not matter
        ms = [measure(generate(shape, M, pool, ops, c, r, W, eps, random.Random(100 + s)), keys) for s in range(SEEDS_FIT)]
        g = {k: statistics.mean(m[k] for m in ms) for k in ms[0]}
        rows.append((loss(g, target), (c, r, W, eps), g))
    rows.sort(key=lambda x: x[0])
    print(f"  {label}: лучшие точки (c, r, W, ε) и потери")
    for l, p, g in rows[:6]:
        print(f"    c={p[0]:.2f} r={p[1]:.1f} W={p[2]:2d} ε={p[3]:.2f}  потеря {l:7.1f}   разных {g['ttr']:.1%} повт. {g['reps']:.1f}  ±1: "
              + ' '.join(f"{g[('±1', d)]:.2f}" for d in D))
    return rows


def fmt(vals, k, pct=False):
    xs = [v[k] for v in vals]; m = statistics.mean(xs); s = statistics.pstdev(xs) if len(xs) > 1 else 0
    return f"{m:.1%}±{s:.1%}" if pct else f"{m:.2f}±{s:.2f}"


def report(name, vals):
    v = vals if isinstance(vals, list) else [vals]
    print(f"  {name:34s}{fmt(v, 'ttr', True):>13s}{fmt(v, 'reps'):>11s}{fmt(v, 'hapax', True):>13s}{fmt(v, 'edge'):>11s}"
          + ''.join(f"{fmt(v, ('±1', d)):>11s}" for d in (1, 2, 10, 30))
          + ''.join(f"{fmt(v, ('=', d)):>11s}" for d in (1, 2, 10))
          + ''.join(f"{fmt(v, ('блок ±1', d)):>11s}" for d in (10, 20)) + f"{fmt(v, 'spread'):>11s}")


def header():
    print(f"  {'текст':34s}{'разных':>13s}{'повт.':>11s}{'гапаксов':>13s}{'стык':>11s}"
          + ''.join(f"{'±1 d=' + str(d):>11s}" for d in (1, 2, 10, 30)) + ''.join(f"{'= d=' + str(d):>11s}" for d in (1, 2, 10))
          + ''.join(f"{'блок d=' + str(d):>11s}" for d in (10, 20)) + f"{'разброс':>11s}")


def pages_of(ls, chosen):
    real = []; keys = []
    for p in chosen:
        x = [l for l in ls if l['page'] == p]
        if x: real.append([l['words'] for l in x]); keys.append((x[0]['section'], x[0]['lang']))
    return real, keys


if __name__ == '__main__':
    rng = random.Random(23)
    P = voy.load(sys.argv[1])
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    halves = [[p for i, p in enumerate(pages) if i % 2 == 0], [p for i, p in enumerate(pages) if i % 2 == 1]]
    names = ['чётные', 'нечётные']
    quick = '--quick' in sys.argv
    if quick: GRID.update(c=(.1, .2), r=(0., 1.), W=(8,), eps=(0., .8)); SEEDS_TEST = 3

    for fi, ti in ((0, 1), (1, 0)):
        Lf = [l for l in L if l['page'] in set(halves[fi])]; Lt = [l for l in L if l['page'] in set(halves[ti])]
        signs = lr.derive(Lf); M = sy.fit(Lf, signs)
        real_f, keys_f = pages_of(Lf, halves[fi]); real_t, keys_t = pages_of(Lt, halves[ti])
        sh_f = sy.shape_of(Lf); sh_t = sy.shape_of(Lt)
        ops = learn_ops(real_f)
        pool = Pool(M['chain'], 150000, random.Random(7))
        print(f"\n==== подбор на страницах «{names[fi]}», проверка на «{names[ti]}»")
        print(f"  видов правок из пар «±1» (d ≤ 10): {len(ops)}; частые: " + ', '.join(f"{k}{x}→{y}({pl}) {n}" for (k, x, y, pl), n in ops.most_common(8)))
        target = measure(real_f, keys_f)
        print(f"  цель: разных {target['ttr']:.1%}, повт. {target['reps']:.1f}, ±1: " + ' '.join(f"{target[('±1', d)]:.2f}" for d in D))
        rows = fit(sh_f, keys_f, target, M, pool, ops, 'подбор')
        best = rows[0][1]
        noedit = min((r for r in rows if r[1][3] == 0 and r[1][1] > 0), key=lambda x: x[0])[1]
        nowin = min((r for r in rows if r[1][1] == 0 and r[1][3] == 0), key=lambda x: x[0])[1]
        print(f"  выбрано: c={best[0]} r={best[1]} W={best[2]} ε={best[3]};  лучшее без правок: {noedit};  лучшее без окна и правок (тест 21): {nowin}")

        print(f"\n  проверка на «{names[ti]}» ({len(real_t)} стр.; генераторы — среднее±разброс по {SEEDS_TEST} зёрнам)")
        header()
        report('Войнич', measure(real_t, keys_t, True, rng))
        for name, p in [('окно + правки (выбранное)', best), ('окно без правок', noedit), ('без окна и правок (тест 21)', nowin)]:
            vals = [measure(generate(sh_t, M, pool, ops, *p, random.Random(200 + s)), keys_t, True, rng) for s in range(SEEDS_TEST)]
            report(name, vals)

        if fi == 0:
            print("\n  самопроверка: подбор на тексте генератора с известными параметрами (c=0.1, r=1, W=8, ε=0.8)")
            fake = generate(sh_f, M, pool, ops, .1, 1., 8, .8, random.Random(999))
            ft = measure(fake, keys_f)
            r2 = fit(sh_f, keys_f, ft, M, pool, ops, 'подбор на генераторе')
            print(f"  возвращено: c={r2[0][1][0]} r={r2[0][1][1]} W={r2[0][1][2]} ε={r2[0][1][3]}")
