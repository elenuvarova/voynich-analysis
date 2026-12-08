"""Section 91: does the sheet order proposed for quires 13 and 20 hold on words it was not fitted to?

Layfield & Davis (Digital Medievalist 19, 2026, tables 14-15) read every bifolium a|b as four consecutive pages
(a r, a v, b r, b v) and chose, among all 5! = 120 and 6! = 720 orders of the sheets, the one with the highest mean
LSA similarity of the pages that meet at transitions between sheets (last page of a sheet, first page of the next).
Their LSA dropped the 29 most frequent words (their figure A3) before fitting. Here the order is tested on those
29 words only, so the noise the order was fitted to is not in the measure.

Measure M: for two pages i, j of one quire, s(i, j) = sum_w B1_w(i, j) / sum_w D1_w(i, j) over the 29 words: the exact
random-allocation covariance of word rates of pagecov.py (expectation 0 under random allocation of the quire's
tokens to its pages). Paragraph text of data/pages.json, uncertain spaces joined.
For an order of sheets:  T_face = mean s over the n-1 transitions (their criterion);
                         T_rest = mean s over the other page pairs of consecutive sheets;
                         J = T_face - T_rest (a transition stronger than the rest of the two sheets).
Null: all n! orders of a quire, sheets not flipped; r = normalised mid-rank of the proposed order (0 = best);
the two quires are pooled as R = r13 + r20 with the exact distribution over all 86,400 pairs of orders.
f116v has no text: the last page of 103|116 is f116r.
Rule (findings.md, section 91, before the run): the proposed neighbours hold on unfitted words if p_R(T_face) <= 0.05;
they are not confirmed if p_R > 0.20 with gates G0-G3 passed; otherwise undecided. Reading order only if also
p_R(J) <= 0.05; if T_rest passes and J does not: 'neighbouring sheets resemble each other as wholes'.

usage: python3 -I scripts/sheet_order.py --selftest   # exact formulas, notation, small known answers
       python3 -I scripts/sheet_order.py --gates      # G0-G4, 400 draws each
       python3 -I scripts/sheet_order.py --real       # the two proposed orders, then descriptive checks
       python3 -I scripts/sheet_order.py --weight --gates   # section 91a: permutation nulls A and B on known answers
       python3 -I scripts/sheet_order.py --weight --real    # section 91a: how much of '1 in 720' is left in quire 20
"""
import itertools
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 9101
DRAWS = 400
STOP = ('daiin chedy shedy ol chol aiin qokeey qokeedy chey qokain dar qokedy or qokaiin ar shey okaiin dain chor '
        'dal s qokal dy shol okeey al cheey otaiin otedy').split()
assert len(STOP) == 29
SHEETS = {'13': [(75, 84), (76, 83), (77, 82), (78, 81), (79, 80)],
          '20': [(103, 116), (104, 115), (105, 114), (106, 113), (107, 112), (108, 111)]}
QUIRE = {'13': 'M', '20': 'T'}
LD = {'13': [(77, 82), (78, 81), (75, 84), (76, 83), (79, 80)],
      '20': [(105, 114), (104, 115), (106, 113), (107, 112), (108, 111), (103, 116)]}
LD_ALT13 = [(76, 83), (77, 82), (79, 80), (75, 84), (78, 81)]


# ---------- material ----------

def quire_pages(path='data/pages.json', commas='join'):
    """-> {'13': {page: tokens}, '20': {...}} paragraph text."""
    P = voy.load(os.path.join(ROOT, path))
    out = {'13': defaultdict(list), '20': defaultdict(list)}
    rev = {v: k for k, v in QUIRE.items()}
    for l in voy.lines(P, commas=commas):
        if l['quire'] in rev:
            out[rev[l['quire']]][l['page']] += l['words']
    return {q: dict(v) for q, v in out.items()}


def sheet_pages(sheet, pages, flip=False):
    a, b = sheet
    ps = [p for p in (f'f{a}r', f'f{a}v', f'f{b}r', f'f{b}v') if p in pages and pages[p]]
    return ps[::-1] if flip else ps


# ---------- measure ----------

def simmat(pages, units):
    """pages: {name: tokens} of one stratum -> {(i, j): s} for every unordered pair (both keys)."""
    names = sorted(pages)
    cnt = {n: Counter(pages[n]) for n in names}
    lens = {n: len(pages[n]) for n in names}
    N = sum(lens.values())
    ps = {n: lens[n] / N for n in names}
    B, D = defaultdict(float), defaultdict(float)
    for u in units:
        ys = {n: cnt[n][u] for n in names}
        C = sum(ys.values())
        if C < 2:
            continue
        fpc = (N - C) / (N - 1.)
        d = {n: ys[n] - C * ps[n] for n in names}
        for i, j in itertools.combinations(names, 2):
            B[(i, j)] += d[i] * d[j] + C * ps[i] * ps[j] * fpc
            D[(i, j)] += C * (C - 1) * ps[i] * ps[j]
    out = {}
    for (i, j), b in B.items():
        out[(i, j)] = out[(j, i)] = b / D[(i, j)] if D[(i, j)] > 0 else 0.
    return out


def stats(order, S, pages, flips=None):
    """order: list of sheets -> (T_face, T_rest, J)."""
    sp = [sheet_pages(sh, pages, bool(flips and flips[k])) for k, sh in enumerate(order)]
    face, rest = [], []
    for A, Bs in zip(sp, sp[1:]):
        for i in A:
            for j in Bs:
                (face if (i == A[-1] and j == Bs[0]) else rest).append(S[(i, j)])
    tf, tr = statistics.fmean(face), statistics.fmean(rest)
    return tf, tr, tf - tr


def ranks(obs_order, S, pages, sheets, flips=False, only=None):
    """Normalised mid-ranks (0 = best) of obs_order among all orders, for T_face, T_rest, J; plus the best order."""
    obs = stats(obs_order, S, pages)
    allv, best = [], None
    for perm in itertools.permutations(sheets):
        if only and not only(perm):
            continue
        if flips:
            for fl in itertools.product((0, 1), repeat=len(perm)):
                allv.append(stats(perm, S, pages, fl))
        else:
            v = stats(perm, S, pages)
            allv.append(v)
            if best is None or v[0] > best[0][0]:
                best = (v, list(perm))
    n = len(allv)
    r = []
    for k in range(3):
        gt = sum(1 for v in allv if v[k] > obs[k] + 1e-12)
        eq = sum(1 for v in allv if abs(v[k] - obs[k]) <= 1e-12)
        r.append((gt + eq / 2) / n)
    return obs, r, n, best


def combined_p(r13, r20, n13=120, n20=720):
    """P(R <= r13 + r20) when the true ranks are uniform on their mid-rank grids."""
    a = [(k + .5) / n13 for k in range(n13)]
    b = sorted((k + .5) / n20 for k in range(n20))
    obs = r13 + r20 + 1e-12
    tot = 0
    for x in a:
        lo, hi = 0, n20
        while lo < hi:
            m = (lo + hi) // 2
            if b[m] <= obs - x:
                lo = m + 1
            else:
                hi = m
        tot += lo
    return tot / (n13 * n20)


def test(pages_by_q, order_by_q, units_by_q=None, sheets_by_q=None):
    """-> dict per statistic: combined p and per-quire ranks."""
    res = {}
    for q in ('13', '20'):
        pg = pages_by_q[q]
        S = simmat(pg, units_by_q[q] if units_by_q else STOP)
        res[q] = ranks(order_by_q[q], S, pg, (sheets_by_q or SHEETS)[q])
    n13, n20 = res['13'][2], res['20'][2]
    out = {}
    for k, name in enumerate(('face', 'rest', 'J')):
        out[name] = combined_p(res['13'][1][k], res['20'][1][k], n13, n20)
    return out, res


# ---------- known-answer texts ----------

def plant(seq, group, sd, rho, rng):
    """seq: list of (name, tokens) in reading order of one stratum. Every page is resampled from the stratum's
    vocabulary with weights c_w exp(X_{w,g}), g = group(name); with rho, X follows an AR(1) over successive groups
    (as pagerates_leaf.planted)."""
    cnt = Counter(t for _, ts in seq for t in ts)
    vocab = sorted(cnt, key=lambda w: (-cnt[w], w))
    base = [math.log(cnt[w]) for w in vocab]
    X, prev, out = {}, None, {}
    for name, ts in seq:
        g = group(name)
        if g not in X:
            if rho is None or prev is None:
                X[g] = [rng.gauss(0, sd) for _ in vocab]
            else:
                X[g] = [rho * x + math.sqrt(1 - rho * rho) * rng.gauss(0, sd) for x in prev]
            prev = X[g]
        out[name] = rng.choices(vocab, weights=[math.exp(b + x) for b, x in zip(base, X[g])], k=len(ts))
    return out


def shuffle_q(pages, rng):
    pool = [t for n in sorted(pages) for t in pages[n]]
    rng.shuffle(pool)
    out, k = {}, 0
    for n in sorted(pages):
        out[n] = pool[k:k + len(pages[n])]; k += len(pages[n])
    return out


def sheet_of(sheets):
    m = {}
    for sh in sheets:
        for leaf in sh:
            m[f'f{leaf}r'] = m[f'f{leaf}v'] = sh
    return m


def seq_in(order, pages):
    return [(p, pages[p]) for sh in order for p in sheet_pages(sh, pages)]


def rate(xs):
    return sum(xs) / len(xs)


def g_planted(Q, rng, kind):
    """One draw: a text with a known answer for both quires -> (pages_by_q, order_by_q)."""
    pq, oq = {}, {}
    for q in ('13', '20'):
        pages, sheets = Q[q], SHEETS[q]
        order = sheets[:]
        rng.shuffle(order)
        so = sheet_of(sheets)
        seq = seq_in(order, pages)
        if kind == 'shuffled':
            pq[q] = shuffle_q(pages, rng)
        elif kind == 'sheet':          # sheets with their own vocabulary, no order
            pq[q] = plant(seq, lambda n: so[n], .5, None, rng)
        elif kind == 'drift':          # page-level drift along the secret order
            pq[q] = plant(seq, lambda n: n, .5, .6, rng)
        elif kind == 'sheetdrift':     # sheet-level drift along the secret order (whole sheets alike)
            pq[q] = plant(seq, lambda n: so[n], .5, .6, rng)
        elif kind == 'groups':         # two groups of sheets, no order
            grp = {sh: k % 2 for k, sh in enumerate(order)}
            rng.shuffle(order)
            pq[q] = plant(seq, lambda n: grp[so[n]], .5, None, rng)
        for n in pages:
            pq[q].setdefault(n, pages[n])
        oq[q] = order
    return pq, oq


def g_leafchain(Q, rng):
    """Pseudo-sheets [verso of leaf k, recto of leaf k+1] from real manuscript pages: the true transitions join the two
    sides of one leaf (a link of known size, sections 32-33)."""
    pq, oq, shq = {}, {}, {}
    for q in ('13', '20'):
        pages = Q[q]
        leaves = sorted({int(p[1:-1]) for p in pages if f'f{p[1:-1]}r' in pages and f'f{p[1:-1]}v' in pages})
        n = len(SHEETS[q])
        pick = rng.sample(leaves, n + 1)
        fake, sheets = {}, []
        for k in range(n):
            a, b = pick[k], pick[k + 1]
            na, nb = 1000 + 2 * k, 1001 + 2 * k        # a fake sheet (na|nb): pages f{na}r, f{na}v, f{nb}r, f{nb}v
            fake[f'f{na}r'] = pages[f'f{a}v']
            fake[f'f{nb}r'] = pages[f'f{b}r']
            sheets.append((na, nb))
        pq[q], oq[q] = fake, sheets[:]
        shq[q] = sheets
    return pq, oq, shq


def known_text(path, q, rng):
    """A window of a period manuscript cut into pages with the quire's page sizes, grouped into its sheet shapes,
    in true reading order. Units: the window's own 29 most frequent words."""
    import period_ms as pm
    if not hasattr(known_text, 'cache'):
        known_text.cache = {}
    if path not in known_text.cache:
        _, pages, annos = pm.load(os.path.join(ROOT, pm.REF, path + '.xml'))
        known_text.cache[path] = [w for p in pm.level_lines(pages, annos, 'раскрыто') for l in p for w in l]
    ws = known_text.cache[path]
    Q = known_text.Q
    sizes = [[len(Q[q][p]) for p in sheet_pages(sh, Q[q])] for sh in SHEETS[q]]
    need = sum(map(sum, sizes))
    st = rng.randrange(0, len(ws) - need + 1)
    out, k, sheets = {}, st, []
    for i, sz in enumerate(sizes):
        a, b = 2000 + 2 * i, 2001 + 2 * i
        names = [f'f{a}r', f'f{a}v', f'f{b}r', f'f{b}v'][:len(sz)]
        for n, s in zip(names, sz):
            out[n] = ws[k:k + s]; k += s
        sheets.append((a, b))
    top = [u for u, _ in Counter(t for v in out.values() for t in v).most_common(29)]
    return out, sheets, top


def gates(Q):
    rng = random.Random(SEED)
    ok = True
    print(f'== Ворота ({DRAWS} проб каждая; доля проб с p_R ≤ 0,05)')

    def run(label, gen, key='face', need=None, check=None):
        nonlocal ok
        hits = []
        for _ in range(DRAWS):
            pq, oq, extra = gen()
            res, _ = test(pq, oq, extra.get('units'), extra.get('sheets'))
            hits.append(res[key] <= .05)
        r = rate(hits)
        good = check(r) if check else True
        if need:
            ok &= good
        print(f'   {label:<62} {key:<5} {100 * r:5.1f} %  {need or "(описание)"}'
              f'{"" if good else "  ← НЕ ПРОЙДЕНО"}')
        return r

    gen = lambda kind: (lambda: g_planted(Q, rng, kind) + ({},))  # noqa: E731
    print('-- G0: текст без порядка (нужно ≤ 10 %)')
    for kind, lab in (('shuffled', 'перемешано внутри тетради'), ('sheet', 'заложен двойной лист (σ 0,5), порядка нет')):
        run(lab, gen(kind), 'face', '≤ 10 %', lambda r: r <= .10)
        run(lab, gen(kind), 'J')
    print('-- G1: заложен порядок (дрейф по страницам, σ 0,5, ρ 0,6; нужно ≥ 80 %)')
    run('дрейф вдоль тайного порядка', gen('drift'), 'face', '≥ 80 %', lambda r: r >= .80)
    run('дрейф вдоль тайного порядка', gen('drift'), 'J')
    print('-- G2: рукописи эпохи в настоящем порядке, окна по размерам тетрадей (нужно ≥ 80 %)')
    known_text.Q = Q
    for path, lab in (('ref-mlu/F116', 'F116, Iatromathematisches Hausbuch'), ('ref-mlu/F283', 'F283')):
        def g(path=path):
            pq, oq, sq, uq = {}, {}, {}, {}
            for q in ('13', '20'):
                pq[q], sq[q], uq[q] = known_text(path, q, rng)
                oq[q] = sq[q]
            return pq, oq, dict(units=uq, sheets=sq)
        run(lab, g, 'face', '≥ 80 %', lambda r: r >= .80)
        run(lab, g, 'J')
    print('-- G3: стыки лицо-оборот одного листа самой рукописи (нужно ≥ 80 %)')

    def g3():
        pq, oq, sq = g_leafchain(Q, rng)
        return pq, oq, dict(sheets=sq)
    run('цепочка из настоящих листов', g3, 'face', '≥ 80 %', lambda r: r >= .80)
    print('-- G4: J не должна срабатывать без порядка страниц (нужно ≤ 10 %)')
    run('две группы листов, порядка нет', gen('groups'), 'J', '≤ 10 %', lambda r: r <= .10)
    run('две группы листов, порядка нет', gen('groups'), 'face')
    run('дрейф по целым листам', gen('sheetdrift'), 'J', '≤ 10 %', lambda r: r <= .10)
    run('дрейф по целым листам', gen('sheetdrift'), 'face')
    print('ВОРОТА', 'пройдены' if ok else 'НЕ ПРОЙДЕНЫ')
    return ok


# ---------- self-test ----------

def selftest(Q):
    import pagecov as pc
    ok = True

    def check(name, c, detail=''):
        nonlocal ok
        ok &= bool(c)
        print(f"  [{'ok' if c else 'FAIL'}] {name} {detail}")
    check('число порядков', math.factorial(5) == 120 and math.factorial(6) == 720)
    check('совместный ноль: p(лучший, лучший) = 1/86400',
          abs(combined_p(.5 / 120, .5 / 720) - 1 / 86400) < 1e-12)
    check('совместный ноль: p(худший, худший) = 1', combined_p(1 - .5 / 120, 1 - .5 / 720) == 1.)
    tr = {}
    for q in ('13', '20'):
        sp = [sheet_pages(sh, Q[q]) for sh in LD[q]]
        tr[q] = [f'{a[-1]}→{b[0]}' for a, b in zip(sp, sp[1:])]
    want13 = ['f82v→f78r', 'f81v→f75r', 'f84v→f76r', 'f83v→f79r']
    want20 = ['f114v→f104r', 'f115v→f106r', 'f113v→f107r', 'f112v→f108r', 'f111v→f103r']
    check('переходы Layfield & Davis, тетрадь 13', tr['13'] == want13, ', '.join(tr['13']))
    check('переходы Layfield & Davis, тетрадь 20', tr['20'] == want20, ', '.join(tr['20']))
    check('у листа 103|116 последняя страница f116r', sheet_pages((103, 116), Q['20'])[-1] == 'f116r')
    # M equals pagecov.class_moments pooled over the 29 words
    pages = [dict(key='q', toks=Q['13'][n], name=n, meta={}) for n in sorted(Q['13'])]
    T = pc.Text(pages)
    cm = pc.class_moments(T, STOP, lambda s, i, j: (s['names'][i], s['names'][j]))
    S = simmat(Q['13'], STOP)
    worst = 0.
    for i, j in [('f75r', 'f75v'), ('f78r', 'f82v'), ('f80r', 'f84v')]:
        b = sum(cm[u].get((i, j), (0, 0))[0] for u in STOP)
        d = sum(cm[u].get((i, j), (0, 0))[1] for u in STOP)
        worst = max(worst, abs(b / d - S[(i, j)]))
    check('M совпадает с pagecov.class_moments', worst < 1e-12, f'(расхождение {worst:.1e})')
    # toy: a matrix with a known best chain
    rng = random.Random(SEED + 1)
    pq, oq = g_planted(Q, rng, 'drift')
    res, _ = test(pq, oq)
    check('заложенный порядок находится (одна проба)', res['face'] <= .05, f'p_R = {res["face"]:.4f}')
    pq, oq = g_planted(Q, rng, 'shuffled')
    res, _ = test(pq, oq)
    check('перемешанный текст: p_R не крайний (одна проба)', res['face'] > .01, f'p_R = {res["face"]:.4f}')
    print('SELFTEST', 'passed' if ok else 'FAILED')
    return ok


# ---------- real ----------

def tfidf_mat(pages, drop):
    names = sorted(pages)
    df = Counter(w for n in names for w in set(pages[n]) if w not in drop)
    vec = {}
    for n in names:
        c = Counter(w for w in pages[n] if w not in drop and df[w] >= 2)
        vec[n] = {w: v * math.log(len(names) / df[w]) for w, v in c.items()}
    S = {}
    for i, j in itertools.combinations(names, 2):
        a, b = vec[i], vec[j]
        num = sum(a[w] * b.get(w, 0) for w in a)
        den = math.sqrt(sum(x * x for x in a.values()) * sum(x * x for x in b.values()))
        S[(i, j)] = S[(j, i)] = num / den if den else 0.
    return S


def mantel(S1, S2, names, rng, n=9999):
    pairs = list(itertools.combinations(names, 2))

    def corr(perm):
        x = [S1[p] for p in pairs]
        y = [S2[(perm[a], perm[b])] for a, b in pairs]
        return statistics.correlation(x, y)
    ident = {n_: n_ for n_ in names}
    obs = corr(ident)
    ge = 0
    for _ in range(n):
        sh = names[:]
        rng.shuffle(sh)
        ge += corr(dict(zip(names, sh))) >= obs
    return obs, (ge + 1) / (n + 1)


def shared(o1, o2):
    t = lambda o: {(a, b) for a, b in zip(o, o[1:])}  # noqa: E731
    return len(t(o1) & t(o2))


def real(Q):
    def line(lab, res):
        print(f'   {lab:<44} p_R: T_face {res["face"]:.4f}, T_rest {res["rest"]:.4f}, J {res["J"]:.4f}')
    print('\n== Результат: порядок Layfield & Davis на их же стоп-словах (29 слов)')
    res, per = test(Q, LD)
    for q in ('13', '20'):
        (tf, trr, j), r, n, best = per[q]
        print(f'   тетрадь {q}: T_face {tf:+.4f}, T_rest {trr:+.4f}, J {j:+.4f}; ранг среди {n} порядков: '
              f'T_face {r[0]:.4f}, T_rest {r[1]:.4f}, J {r[2]:.4f}')
    line('обе тетради вместе', res)
    face, rest, J = res['face'], res['rest'], res['J']
    verdict = ('держатся на неподобранных словах' if face <= .05 else
               'не подтверждаются' if face > .20 else 'не решено')
    print(f'\n   ПО ПРАВИЛУ: соседства {verdict}.', end='')
    if face <= .05:
        print(' Порядок чтения.' if J <= .05 else
              (' Соседние листы похожи целиком (T_rest проходит, J нет).' if rest <= .05 else ' J не проходит.'))
    else:
        print()

    print('\n== Описательно (в вывод не входит)')
    for q in ('13', '20'):
        S = simmat(Q[q], STOP)
        (_, _, _), r, n, best = ranks(LD[q], S, Q[q], SHEETS[q])
        present = SHEETS[q]
        _, rp, _, _ = ranks(present, S, Q[q], SHEETS[q])
        print(f'   тетрадь {q}: лучший порядок по M: {" ".join(f"{a}|{b}" for a, b in best[1])} '
              f'(T_face {best[0][0]:+.4f}); общих переходов с их порядком {shared(best[1], LD[q])} из {len(LD[q]) - 1}')
        print(f'      нынешнее вложение, прочитанное как стопка листов ({" ".join(f"{a}|{b}" for a, b in present)}): '
              f'ранг T_face {rp[0]:.4f}')
        if q == '13':
            _, ra, _, _ = ranks(LD_ALT13, S, Q[q], SHEETS[q])
            print(f'      их второй порядок ({" ".join(f"{a}|{b}" for a, b in LD_ALT13)}): ранг T_face {ra[0]:.4f}, '
                  f'J {ra[2]:.4f}; общих переходов с лучшим по M {shared(best[1], LD_ALT13)}')
        T2 = tfidf_mat(Q[q], set(STOP))
        _, rt, _, bt = ranks(LD[q], T2, Q[q], SHEETS[q])
        print(f'      наша TF-IDF без стоп-слов (близко к их мере): ранг их порядка {rt[0]:.4f}; '
              f'общих переходов с лучшим по TF-IDF {shared(bt[1], LD[q])}')
        mo, mp = mantel(S, T2, sorted(Q[q]), random.Random(SEED + 300 + int(q)))
        print(f'      Мантель (M на стоп-словах против TF-IDF на остальных словах): r = {mo:+.3f}, p = {mp:.4f}')

    print('\n== Устойчивость (категория вывода не должна меняться)')
    cat = lambda p: 'держатся' if p <= .05 else 'не подтверждаются' if p > .20 else 'не решено'  # noqa: E731
    base = cat(face)
    # flips
    fl = {}
    for q in ('13', '20'):
        S = simmat(Q[q], STOP)
        fl[q] = ranks(LD[q], S, Q[q], SHEETS[q], flips=True)
    pf = combined_p(fl['13'][1][0], fl['20'][1][0], fl['13'][2], fl['20'][2])
    print(f'   листы можно переворачивать (n!·2ⁿ): ранги {fl["13"][1][0]:.4f}, {fl["20"][1][0]:.4f}; '
          f'p_R ≈ {pf:.4f} → {cat(pf)}')
    S20 = simmat(Q['20'], STOP)
    _, r20e, n20e, _ = ranks(LD['20'], S20, Q['20'], SHEETS['20'], only=lambda p: p[-1] == (103, 116))
    pe = combined_p(per['13'][1][0], r20e[0], 120, n20e)
    print(f'   тетрадь 20 только с 103|116 в конце ({n20e} порядков): ранг {r20e[0]:.4f}; p_R {pe:.4f} → {cat(pe)}')
    for lab, path, commas in (('запятые split', 'data/pages.json', 'split'), ('RF1b-e', 'data/pages_rf.json', 'join')):
        Qx = quire_pages(path, commas)
        rx, _ = test(Qx, LD)
        print(f'   {lab}: p_R T_face {rx["face"]:.4f}, J {rx["J"]:.4f} → {cat(rx["face"])}')
    own = {q: [u for u, _ in Counter(t for v in Q[q].values() for t in v).most_common(31)] for q in ('13', '20')}
    ro, _ = test(Q, LD, own)
    print(f'   31 самое частое слово самой тетради: p_R T_face {ro["face"]:.4f}, J {ro["J"]:.4f} → {cat(ro["face"])}')
    print(f'   (основной вывод: {base})')


# ---------- section 91a: how much of "1 in 720" is left in quire 20 (--weight) ----------
#
# Event E (from numbers already printed in section 91): the order best by T_face on the 29 frequent words (simmat) is
# first or second of 720 by T_face on TF-IDF of the other words (tfidf_mat): at most one order is strictly better.
# Without any link between the two sets of words E has probability 2/720. Two exact permutation nulls, the same
# relabelling of pages applied to both matrices: null A puts the pages into the page slots of the sheets at random
# (what the link between the two word sets gives by itself); null B permutes pages inside their own sheet (what
# whole-sheet similarity gives without real transitions). p = 2 x share of permutations with E (one quire of two).
# Rule (findings.md, section 91a): rejected if p <= 0.05; the coincidence is explained by that null if p > 0.20.

WPERM = 10000
WDRAWS = 400
WGPERM = 300
WSEED = SEED + 500


def face_idx(sheets):
    k = {sh: i for i, sh in enumerate(sheets)}
    n = len(sheets)
    return [tuple(k[a] * n + k[b] for a, b in zip(o, o[1:])) for o in itertools.permutations(sheets)]


def face_table(S, pages, sheets, lab=None):
    """Flattened n x n table of T_face terms: S(last page of sheet a, first page of sheet b), pages relabelled by lab."""
    sp = [sheet_pages(sh, pages) for sh in sheets]
    L, F = [p[-1] for p in sp], [p[0] for p in sp]
    if lab:
        L, F = [lab[x] for x in L], [lab[x] for x in F]
    n = len(sheets)
    return [S[(L[a], F[b])] if a != b else 0. for a in range(n) for b in range(n)]


def event(fm, ft, idx):
    """-> (E, number of orders strictly better by ft than the order best by fm, index of that order)."""
    sm = [sum(fm[i] for i in t) for t in idx]
    best = max(range(len(sm)), key=sm.__getitem__)        # the first maximum, as ranks()
    st = [sum(ft[i] for i in t) for t in idx]
    v = st[best]
    gt = sum(1 for x in st if x > v + 1e-12)
    return gt <= 1, gt, best


def slot_pages(pages, sheets):
    return [p for sh in sheets for p in sheet_pages(sh, pages)]


def relabel(kind, pages, sheets, rng):
    if kind == 'A':
        names = slot_pages(pages, sheets)
        sh = names[:]
        rng.shuffle(sh)
        return dict(zip(names, sh))
    lab = {}
    for s in sheets:
        ps = sheet_pages(s, pages)
        q = ps[:]
        rng.shuffle(q)
        lab.update(zip(ps, q))
    return lab


def null_share(SM, ST, pages, sheets, kind, n, rng, idx):
    k = 0
    for _ in range(n):
        lab = relabel(kind, pages, sheets, rng)
        k += event(face_table(SM, pages, sheets, lab), face_table(ST, pages, sheets, lab), idx)[0]
    return (k + 1) / (n + 1)


def pair_corr(SM, ST, pages):
    pr = list(itertools.combinations(sorted(pages), 2))
    return statistics.correlation([SM[x] for x in pr], [ST[x] for x in pr])


def w_world(Q, kind, rng):
    """One draw of a quire-20-shaped text with a known answer -> (pages, sheets, units)."""
    if kind.startswith('ref-mlu/'):
        known_text.Q = Q
        path, _, how = kind.partition(':')
        pages, sheets, top = known_text(path, '20', rng)
        if how:                     # 'A': pages into the slots at random; 'B': pages permuted inside their sheet
            lab = relabel(how, pages, sheets, rng)
            pages = {n: pages[lab[n]] for n in pages}
        return pages, sheets, top
    pages, sheets = Q['20'], SHEETS['20']
    order = sheets[:]
    rng.shuffle(order)
    so = sheet_of(sheets)
    seq = seq_in(order, pages)
    if kind == 'shuffled':
        out = shuffle_q(pages, rng)
    elif kind == 'pagegroups':      # four groups of pages, put into the page slots at random (null A true)
        grp = {p: rng.randrange(4) for p in pages}
        out = plant(seq, lambda n: grp[n], .5, None, rng)
    elif kind == 'sheet':           # own vocabulary per sheet (null B true)
        out = plant(seq, lambda n: so[n], .5, None, rng)
    elif kind == 'groups':          # two groups of sheets (null B true)
        grp = {sh: k % 2 for k, sh in enumerate(order)}
        out = plant(seq, lambda n: grp[so[n]], .5, None, rng)
    elif kind == 'sheetdrift':      # drift by whole sheets along the secret order (null B true)
        out = plant(seq, lambda n: so[n], .5, .6, rng)
    elif kind == 'drift':           # page-level drift along the secret order (power)
        out = plant(seq, lambda n: n, .5, .6, rng)
    for n in pages:
        out.setdefault(n, pages[n])
    return out, sheets, STOP


def weight_gates(Q):
    rng = random.Random(WSEED)
    idx = face_idx(SHEETS['20'])
    print(f'== Раздел 91а, ворота (форма тетради 20; {WDRAWS} проб на мир, {WGPERM} перестановок на пробу; '
          f'нули считаются только в пробах, где случилось E; отвергнут = 2 × доля ≤ 0,05)')
    ok = True
    worlds = (('shuffled', 'слова перемешаны', 'E', .02),
              ('pagegroups', 'группы страниц, разложенные по листам случайно', 'A', .10),
              ('sheet', 'свой словарь у листа', 'B', .10),
              ('groups', 'две группы листов', 'B', .10),
              ('sheetdrift', 'дрейф по целым листам', 'B', .10),
              ('ref-mlu/F116:A', 'F116, страницы окна по местам случайно', 'A', .10),
              ('ref-mlu/F283:A', 'F283, страницы окна по местам случайно', 'A', .10),
              ('ref-mlu/F116:B', 'F116, страницы окна внутри своего листа', 'B', .10),
              ('ref-mlu/F283:B', 'F283, страницы окна внутри своего листа', 'B', .10),
              ('drift', 'дрейф по страницам вдоль порядка (σ 0,5, ρ 0,6)', None, None),
              ('ref-mlu/F116', 'F116, окна подряд', None, None),
              ('ref-mlu/F283', 'F283, окна подряд', None, None))
    for kind, lab, gate, lim in worlds:
        nE, rejA, rejB, shA, shB, rs = 0, 0, 0, [], [], []
        for _ in range(WDRAWS):
            pages, sheets, units = w_world(Q, kind, rng)
            SM, ST = simmat(pages, units), tfidf_mat(pages, set(units))
            rs.append(pair_corr(SM, ST, pages))
            if not event(face_table(SM, pages, sheets), face_table(ST, pages, sheets), idx)[0]:
                continue
            nE += 1
            a = null_share(SM, ST, pages, sheets, 'A', WGPERM, rng, idx)
            b = null_share(SM, ST, pages, sheets, 'B', WGPERM, rng, idx)
            shA.append(a); shB.append(b)
            rejA += 2 * a <= .05
            rejB += 2 * b <= .05
        rA = rejA / nE if nE else float('nan')
        rB = rejB / nE if nE else float('nan')
        med = lambda xs: statistics.median(xs) if xs else float('nan')  # noqa: E731
        line = (f'   {lab:<50} E {nE:3d}/{WDRAWS} ({100 * nE / WDRAWS:4.1f} %); при E: A отвергнут {100 * rA:5.1f} %, '
                f'B отвергнут {100 * rB:5.1f} %; медиана доли A {med(shA):.3f}, B {med(shB):.3f}; '
                f'связь матриц r {statistics.median(rs):+.2f}; без условия: E и A {100 * rejA / WDRAWS:.1f} %, '
                f'E и B {100 * rejB / WDRAWS:.1f} %')
        if gate == 'E':
            good = nE / WDRAWS <= lim
            line += f'  [E ≤ {int(100 * lim)} %: {"пройдено" if good else "НЕ ПРОЙДЕНО"}]'
            ok &= good
        elif gate:
            r = rA if gate == 'A' else rB
            if nE < 20:
                line += f'  [{gate} ≤ {int(100 * lim)} %: не судится, проб с E меньше 20]'
            else:
                good = r <= lim
                line += f'  [{gate} ≤ {int(100 * lim)} %: {"пройдено" if good else "НЕ ПРОЙДЕНО"}]'
                ok &= good
        else:
            line += '  [мощность]'
        print(line)
    print('ВОРОТА 91а', 'пройдены' if ok else 'НЕ ПРОЙДЕНЫ')
    return ok


def weight_real(Q):
    pages, sheets = Q['20'], SHEETS['20']
    idx = face_idx(sheets)
    SM, ST = simmat(pages, STOP), tfidf_mat(pages, set(STOP))
    E, gt, best = event(face_table(SM, pages, sheets), face_table(ST, pages, sheets), idx)
    order = list(itertools.permutations(sheets))[best]
    print('\n== Раздел 91а: тетрадь 20, сколько остаётся от «1 из 720»')
    print(f'   лучший порядок по частым словам: {" ".join(f"{a}|{b}" for a, b in order)} '
          f'({"совпадает" if list(order) == LD["20"] else "не совпадает"} с порядком Layfield & Davis); '
          f'по TF-IDF остальных слов лучше него {gt} из 720 → E {"случилось" if E else "не случилось"}; '
          f'связь матриц по парам страниц r = {pair_corr(SM, ST, pages):+.3f}')
    cat = lambda p: 'отвергнут' if p <= .05 else 'объясняет совпадение' if p > .20 else 'не решено'  # noqa: E731
    res = {}
    for kind, lab, seed in (('A', 'ноль A (страницы по местам листов случайно)', WSEED + 1),
                            ('B', 'ноль B (страницы внутри своего листа)', WSEED + 2)):
        sh = null_share(SM, ST, pages, sheets, kind, WPERM, random.Random(seed), idx)
        p = min(1., 2 * sh)
        res[kind] = p
        print(f'   {lab:<46} доля проб с E {sh:.4f} ({sh * 720:.1f} из 720); p = 2 × доля = {p:.4f} → {cat(p)}')
    a, b = cat(res['A']), cat(res['B'])
    if a == 'объясняет совпадение':
        out = '«1 из 720» снимается: совпадение дают сами связанные наборы слов при любой раскладке страниц'
    elif a == 'отвергнут' and b == 'объясняет совпадение':
        out = 'настоящие листы важны, но целиком; последовательность листов от групп листов не отличается'
    elif a == 'отвергнут' and b == 'отвергнут':
        out = 'совпадение держится на самих страницах стыков (согласуется с чтением по порядку)'
    else:
        out = 'не решено'
    print(f'   ПО ПРАВИЛУ: {out}')


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    Q = quire_pages()
    if not selftest(Q):
        sys.exit(1)
    if '--selftest' in a:
        return
    if '--weight' in a:
        if '--gates' in a:
            weight_gates(Q)
        if '--real' in a:
            weight_real(Q)
        return
    if '--gates' in a:
        gates(Q)
    if '--real' in a:
        real(Q)


if __name__ == '__main__':
    main()
