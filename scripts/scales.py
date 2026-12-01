"""Test 22. At what scale do the two leftovers of part three live?
1. Neighbours one sign apart at distance d against a ladder of baselines: the vocabulary of the section+language,
   page, paragraph, 3-line block, line (exact chance that two random positions of the unit hold such a pair; both words
   of a pair must sit in the same unit). Known answers: the manuscript shuffled inside lines, inside pages.
2. The same pairs split by kind of edit (o/a, e/ee, ch/sh, initial q …), each against the page vocabulary.
3. Reading noise: words with an alternative reading in ZL ([o:a] …) and words where ZL and RF differ by one sign;
   how much of the near-pair excess they could make out of the repeat excess.
4. Near pairs without the 20 most frequent words.
5. Page spread of mid-frequency words (test 20) with finer strata: + scribe, + quire, blocks of 4 and 8 pages;
   Caesar and Boccaccio cut the same way. Known answers: shuffled inside the section, shuffled inside 4-page blocks.
usage: scales.py pages.json pages_rf.json ZL3b-n.txt latin.words decameron.txt macer.raw dante.txt"""
import os, sys, re, random, difflib, statistics
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb, burst as bu, units as un

D = [1, 2, 3, 5, 10, 20, 30]


# ---------- one-sign-apart pairs inside a vocabulary, fast ----------

def kind(a, b):
    """Name of the single edit between a and b (ed1 words)."""
    if len(a) == len(b):
        i = next(j for j in range(len(a)) if a[j] != b[j]); x, y = sorted((a[i], b[i]))
        if {x, y} == {'c', 's'} and i + 1 < len(a) and a[i + 1] == 'h': return 'ch/sh'
        pos = 'нач.' if i == 0 else 'кон.' if i == len(a) - 1 else 'сер.'
        return f'{x}/{y} {pos}'
    if len(a) > len(b): a, b = b, a
    i = next(j for j in range(len(b)) if b[:j] + b[j + 1:] == a); c = b[i]
    if (i > 0 and b[i - 1] == c) or (i + 1 < len(b) and b[i + 1] == c): return f'{c}/{c}{c}'
    pos = 'нач.' if i == 0 else 'кон.' if i == len(b) - 1 else 'сер.'
    return f'±{c} {pos}'


def near_pairs(types):
    """Unordered pairs of distinct words (len ≥ 3) one substitution, insertion or deletion apart."""
    ts = [w for w in types if len(w) >= 3]; dl = defaultdict(list); have = set(ts)
    for w in ts:
        for i in range(len(w)): dl[(w[:i] + w[i + 1:], i)].append(w)
    out = set()
    for (v, i), ws in dl.items():                      # substitutions share the deletion at the same place
        for j, a in enumerate(ws):
            for b in ws[j + 1:]:
                if len(a) == len(b): out.add((min(a, b), max(a, b)))
    for w in ts:                                       # insertions: a deletion of w is itself a word
        for i in range(len(w)):
            v = w[:i] + w[i + 1:]
            if v in have and len(v) >= 3: out.add((min(v, w), max(v, w)))
    return out


def unit_probs(counter, by_kind=False, skip=frozenset()):
    """Chance that two random distinct positions of a unit hold an identical / near pair (pairs with a skipped word
    are not counted, but the positions still are)."""
    m = sum(counter.values())
    if m < 2: return 0., 0., Counter()
    tot = m * (m - 1)
    eq = sum(v * (v - 1) for w, v in counter.items() if w not in skip) / tot
    ks = Counter(); nr = 0.
    for a, b in near_pairs(counter):
        if a in skip or b in skip: continue
        p = 2 * counter[a] * counter[b] / tot; nr += p
        if by_kind: ks[kind(a, b)] += p
    return eq, nr, ks


# ---------- tokens with their units ----------

def tokens(ls):
    """Pages → list of (word or None, unit keys). Lines as voy.lines(keep_bad=True) gives them."""
    pages = []; last = None
    for l in ls:
        if l['page'] != last:
            pages.append([]); last = l['page']; li = -1; par = -1
        li += 1
        if l['par'] or par < 0: par += 1
        n = len(l['words'])
        for j, w in enumerate(l['words']):
            pages[-1].append((w, {'раздел + язык': (l['section'], l['lang']), 'страница': l['page'],
                                  'абзац': (l['page'], par), 'блок 3 строки': (l['page'], li // 3),
                                  'строка': (l['page'], li), 'inner': 0 < j < n - 1}))
    return pages


LEVELS = ['раздел + язык', 'страница', 'абзац', 'блок 3 строки', 'строка']


def ladder(pages, d_list=D, skip=frozenset(), by_kind=False):
    """For each level and d: per-page lists of (obs eq, obs near, exp eq, exp near, pairs) + per kind."""
    out = {}
    for lev in LEVELS:
        cnt = defaultdict(Counter)
        for p in pages:
            for w, u in p:
                if w is not None: cnt[u[lev]][w] += 1
        prob = {k: unit_probs(c, by_kind and lev == 'страница', skip) for k, c in cnt.items()}
        for d in d_list:
            rows = []; ko = Counter(); ke = Counter()
            for p in pages:
                oe = on = ee = en = n = 0
                for (a, ua), (b, ub) in zip(p, p[d:]):
                    if a is None or b is None or ua[lev] != ub[lev]: continue
                    if a in skip or b in skip:
                        q = prob[ua[lev]]; n += 1; ee += q[0]; en += q[1]; continue
                    q = prob[ua[lev]]; n += 1; ee += q[0]; en += q[1]
                    oe += a == b
                    if voy.near(a, b):
                        on += 1
                        if by_kind and lev == 'страница': ko[kind(a, b)] += 1
                    if by_kind and lev == 'страница':
                        for k, v in q[2].items(): ke[k] += v
                rows.append((oe, on, ee, en, n))
            out[(lev, d)] = (rows, ko, ke)
    return out


def ratio(rows, j_obs, j_exp):
    o = sum(r[j_obs] for r in rows); e = sum(r[j_exp] for r in rows)
    return o / e if e else float('nan')


def show_ladder(name, pages, ci=False):
    L = ladder(pages)
    print(f"\n== {name}: пары «±1 знак» на расстоянии d против словаря участка (в скобках — одинаковые пары)")
    print(f"  {'мерка':16s}" + ''.join(f"{'d=' + str(d):>16s}" for d in D))
    for lev in LEVELS:
        s = f"  {lev:16s}"
        for d in D:
            rows = L[(lev, d)][0]; n = sum(r[4] for r in rows)
            if n < 300 or sum(r[3] for r in rows) < 5: s += f"{'—':>16s}"; continue
            s += f"{ratio(rows, 1, 3):8.2f} ({ratio(rows, 0, 2):4.2f})"[:16].rjust(16)
        print(s)
        if ci:
            c = []
            for d in (1, 2, 10):
                rows = L[(lev, d)][0]
                if sum(r[4] for r in rows) >= 300:
                    lo, hi = nb.ratio_ci([r[1] for r in rows], [r[3] for r in rows]); c.append(f"d={d} {lo:.2f}–{hi:.2f}")
            print(f"  {'':16s}95 % по страницам, ±1: " + '; '.join(c))
    print(f"  пар при d=1 по меркам: " + ', '.join(f"{lev} {sum(r[4] for r in L[(lev, 1)][0])}" for lev in LEVELS))
    return L


# ---------- reading noise ----------

def zl_alternatives(path):
    """Paragraph words of the raw ZL file and how many carry an alternative reading [x:y]."""
    words = alt = 0
    for line in open(path, encoding='latin-1'):
        m = re.match(r'^<(f\w+)\.(\d+),(.)P\w*>\s*(.*)$', line.rstrip('\n'))
        if not m: continue
        t = re.sub(r'<[^>]*>', '.', m.group(4)); t = re.sub(r'\{[^}]*\}', '', t)
        for w in re.split(r'[.,]+', t):
            if not w: continue
            words += 1; alt += '[' in w
    return words, alt


def zl_vs_rf(A, B):
    """Per page: align the word sequences; count words, words read one sign apart, words read otherwise."""
    pa = {p['page']: p for p in A}; pb = {p['page']: p for p in B}; n = one = other = 0; kinds = Counter()
    for pg in pa:
        if pg not in pb: continue
        a = [w for l in pa[pg]['lines'] if l['loc'].startswith('P') for w in voy.split_raw(l['raw'])]
        b = [w for l in pb[pg]['lines'] if l['loc'].startswith('P') for w in voy.split_raw(l['raw'])]
        n += len(a)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if op != 'replace': continue
            if i2 - i1 == j2 - j1:
                for x, y in zip(a[i1:i2], b[j1:j2]):
                    if voy.bad(x) or voy.bad(y): continue
                    if voy.ed1(x, y): one += 1; kinds[kind(x, y)] += 1
                    else: other += 1
            else: other += max(i2 - i1, j2 - j1)
    return n, one, other, kinds


# ---------- page spread with finer strata ----------

def strata(V, how):
    """V: list of dicts (words, section, lang, hand, quire). Returns (key, words) for burst.spread."""
    out = []; seen = Counter()
    for p in V:
        base = (p['section'], p['lang'])
        if how == 'раздел + язык': k = base
        elif how == '+ писец': k = base + (p['hand'],)
        elif how == '+ тетрадь': k = base + (p['quire'],)
        elif how.startswith('блок'):
            size = int(how.split()[1]); k = base + (seen[base] // size,); seen[base] += 1
        elif how == 'вся книга': k = 'X'
        else: raise ValueError(how)
        out.append((k, p['words']))
    return out


def mid_spread(pages, lo=50, hi=149):
    s = bu.spread(pages)
    r = sorted(o / e for w, (c, o, e) in s.items() if lo <= c <= hi and e < .9 * len(pages))
    if len(r) < 10: return float('nan'), float('nan'), float('nan'), len(r)
    return r[len(r) // 2], bu.q(r, .25), bu.q(r, .75), len(r)


def spread_table(name, variants):
    print(f"  {name}")
    for how, pages in variants:
        a = mid_spread(pages, 20, 49); b = mid_spread(pages)
        print(f"    {how:16s}{len({k for k, _ in pages}):6d}  20–49: {a[0]:.2f} [{a[1]:.2f}–{a[2]:.2f}] ({a[3]:4d})"
              f"   50–149: {b[0]:.2f} [{b[1]:.2f}–{b[2]:.2f}] ({b[3]:4d})")


def shuffle_inside(pages, rng):
    pools = defaultdict(list)
    for k, ws in pages: pools[k] += ws
    for v in pools.values(): rng.shuffle(v)
    it = {k: iter(v) for k, v in pools.items()}
    return [(k, [next(it[k]) for _ in ws]) for k, ws in pages]


def reshuffle(pages, lev, rng, copies=1):
    """Shuffle the readable words inside each unit of level lev; with copies > 1 the copies get their own unit keys,
    so the ratios of sums are averages over the shuffles."""
    out = []
    for c in range(copies):
        for p in pages:
            groups = defaultdict(list)
            for i, (w, u) in enumerate(p):
                if w is not None: groups[u[lev]].append(i)
            q = [(w, {k: (c, v) if k != 'inner' else v for k, v in u.items()}) for w, u in p]
            for idx in groups.values():
                ws = [p[i][0] for i in idx]; rng.shuffle(ws)
                for i, w in zip(idx, ws): q[i] = (w, q[i][1])
            out.append(q)
    return out


def in_or_across(pages, d_list=(3, 4, 5, 6, 8)):
    """Near pairs at the same distance d inside one line vs spanning a line break; only inner words of lines,
    against the page vocabulary of inner words."""
    prob = []
    for p in pages:
        c = Counter(w for w, u in p if w is not None and u['inner']); prob.append(unit_probs(c))
    out = {}
    for d in d_list:
        o = {True: [0, 0., 0], False: [0, 0., 0]}
        for p, q in zip(pages, prob):
            for (a, ua), (b, ub) in zip(p, p[d:]):
                if a is None or b is None or not ua['inner'] or not ub['inner']: continue
                k = ua['строка'] == ub['строка']; o[k][0] += voy.near(a, b); o[k][1] += q[1]; o[k][2] += 1
        out[d] = o
    return out


if __name__ == '__main__':
    rng = random.Random(22)
    P = voy.load(sys.argv[1]); LK = voy.lines(P, keep_bad=True)
    T = tokens(LK)

    print("== 0. самопроверка мерок")
    show_ladder('рукопись, слова перемешаны внутри строк (5 перемешиваний; ожидаем: строка ≈ 1)', reshuffle(T, 'строка', rng, 5))
    show_ladder('рукопись, слова перемешаны внутри страниц (5 перемешиваний; ожидаем: страница и мельче ≈ 1)', reshuffle(T, 'страница', rng, 5))

    print("\n== 1. рукопись")
    L = show_ladder('Войнич, абзацный текст', T, ci=True)
    for lang in 'AB':
        show_ladder(f'Войнич, язык {lang}', tokens([l for l in LK if l['lang'] == lang]))
    print("\n== 1б. одинаковое расстояние внутри строки и через перенос (только внутренние слова строк, против словаря страницы)")
    for name, pages in [('Войнич', T), ('Войнич, слова перемешаны внутри страниц', reshuffle(T, 'страница', rng, 5))]:
        r = in_or_across(pages)
        print(f"  {name}: " + '; '.join(f"d={d}: внутри ×{v[True][0] / v[True][1]:.2f} ({v[True][2]}), через перенос ×{v[False][0] / v[False][1]:.2f} ({v[False][2]})"
                                       for d, v in r.items()))
    # texts with real lines: Macer (chapters = pages), Dante (30 verse lines = a page)
    as_lines = lambda pages: [dict(page=i, section='X', lang='X', par=j == 0, words=l) for i, p in enumerate(pages) for j, l in enumerate(p)]
    M = nb.macer(sys.argv[6])[0]
    Dn = un.chapters(sys.argv[7], True); Dn = [Dn[i:i + 30] for i in range(0, len(Dn), 30)]
    for name, pages in [('Макер (главы = страницы, стихи = строки)', M), ('Данте (30 стихов = страница)', Dn)]:
        show_ladder(name, tokens(as_lines(pages)))
        show_ladder(name + ', слова перемешаны внутри строк', reshuffle(tokens(as_lines(pages)), 'строка', rng, 5))

    print("\n== 2. виды правок у пар «±1» (против словаря страницы)")
    K = ladder(T, d_list=[1, 2, 10, 30], by_kind=True)
    tot = {d: sum(K[('страница', d)][1].values()) for d in (1, 2, 10, 30)}
    ex1 = sum(r[1] - r[3] for r in K[('страница', 1)][0])
    print(f"  {'вид':12s}{'пар d=1':>8s}{'доля':>7s}{'×d=1':>7s}{'×d=2':>7s}{'×d=10':>7s}{'×d=30':>7s}{'доля избытка d=1':>18s}")
    for k, c in K[('страница', 1)][1].most_common(16):
        rs = [K[('страница', d)][1][k] / K[('страница', d)][2][k] if K[('страница', d)][2][k] else float('nan') for d in (1, 2, 10, 30)]
        exk = c - K[('страница', 1)][2][k]
        print(f"  {k:12s}{c:8d}{c / tot[1]:7.1%}" + ''.join(f"{r:7.2f}" for r in rs) + f"{exk / ex1:18.0%}")
    top = [k for k, _ in K[('страница', 1)][1].most_common(16)]
    rest_o = sum(v for k, v in K[('страница', 1)][1].items() if k not in top)
    rest_e = sum(v for k, v in K[('страница', 1)][2].items() if k not in top)
    print(f"  {'прочие':12s}{rest_o:8d}{rest_o / tot[1]:7.1%}{rest_o / rest_e:7.2f}{'':21s}{(rest_o - rest_e) / ex1:18.0%}")
    n_kinds = sum(1 for k, v in K[('страница', 1)][1].items() if v >= 5)
    print(f"  видов правок с ≥ 5 парами при d=1: {n_kinds}; избыток при d=1: {ex1:.0f} пар из {tot[1]}")
    qp = [(a, b) for p in T for (a, _), (b, _) in zip(p, p[1:]) if voy.near(a, b) and kind(a, b) == '±q нач.']
    qy = sum(1 for a, b in qp if b.startswith('q') and a.endswith('y'))
    print(f"  пары «±q» при d=1: {len(qp)}; из них «слово на -y, за ним его форма с q» {qy} ({qy / len(qp):.0%}),"
          f" «форма с q, за ней форма без q» {sum(1 for a, b in qp if a.startswith('q'))}")

    print("\n== 3. шум чтения")
    zw, za = zl_alternatives(sys.argv[3])
    print(f"  ZL: слов абзацного текста с пометкой разночтения [x:y]: {za} из {zw} ({za / zw:.1%})")
    n, one, other, kinds = zl_vs_rf(P, voy.load(sys.argv[2]))
    print(f"  ZL против RF: слов {n}, прочитаны с разницей в один знак {one} ({one / n:.2%}), иначе {other} ({other / n:.2%})")
    print(f"    частые виды расхождений: " + ', '.join(f"{k} {v}" for k, v in kinds.most_common(8)))
    r = max(za / zw, one / n)
    print(f"  если каждое слово с вероятностью r = {r:.1%} читается с ошибкой в один знак, из избыточных повторов"
          f" получаются избыточные пары «±1»:")
    for d in (1, 2, 10):
        rows = L[('страница', d)][0]; npair = sum(x[4] for x in rows)
        xe = sum(x[0] - x[2] for x in rows); xn = sum(x[1] - x[3] for x in rows)
        print(f"    d={d:2d}: избыток повторов {xe / npair * 1000:5.2f}‰, избыток «±1» {xn / npair * 1000:5.2f}‰;"
              f" шум дал бы ≤ {2 * r * xe / npair * 1000:5.2f}‰, то есть {2 * r * xe / xn if xn > 0 else float('nan'):.0%} избытка;"
              f" нужное r = {xn / (2 * xe) if xe > 0 else float('nan'):.0%}")

    print("\n== 4. без 20 самых частых слов")
    freq = Counter(w for p in T for w, _ in p if w is not None); top20 = frozenset(w for w, _ in freq.most_common(20))
    print(f"  20 самых частых: {' '.join(sorted(top20))}")
    S = ladder(T, d_list=[1, 2, 10, 30], skip=top20)
    for lev in ('страница', 'абзац'):
        print(f"  {lev:16s}" + ''.join(f"  d={d}: ±1 ×{ratio(S[(lev, d)][0], 1, 3):.2f}, одинак. ×{ratio(S[(lev, d)][0], 0, 2):.2f}" for d in (1, 2, 10, 30)))
    nall = sum(x[1] for x in L[('страница', 1)][0]); nsk = sum(x[1] for x in S[('страница', 1)][0])
    print(f"  пар «±1» при d=1: все {nall}, без частых {nsk} ({nsk / nall:.0%})")

    print("\n== 5. разброс слов по страницам (тест 20) при более мелких слоях; медиана [межквартильный размах] (слов)")
    pg = defaultdict(list); meta = {}
    for l in voy.lines(P):
        pg[l['page']] += l['words']; meta[l['page']] = l
    V = [dict(words=ws, section=meta[p]['section'], lang=meta[p]['lang'], hand=meta[p]['hand'], quire=meta[p]['quire'])
         for p, ws in pg.items() if len(ws) >= 50]
    HOW = ['вся книга', 'раздел + язык', '+ писец', '+ тетрадь', 'блок 8', 'блок 4']
    spread_table('Войнич', [(h, strata(V, h)) for h in HOW])
    base = strata(V, 'раздел + язык')
    sh = shuffle_inside(base, rng); Vs = [dict(p, words=ws) for p, (_, ws) in zip(V, sh)]
    spread_table('Войнич, перемешан внутри раздела и языка (ожидаем ≈ 1 везде)', [(h, strata(Vs, h)) for h in HOW[1:]])
    sh4 = shuffle_inside(strata(V, 'блок 4'), rng); V4 = [dict(p, words=ws) for p, (_, ws) in zip(V, sh4)]
    spread_table('Войнич, перемешан внутри блоков по 4 страницы (ожидаем < 1 по разделу, ≈ 1 по блоку 4)',
                 [(h, strata(V4, h)) for h in ('раздел + язык', 'блок 8', 'блок 4')])
    for name, ws in [('Цезарь, страницы по 300', open(sys.argv[4]).read().split()[:35000]),
                     ('Боккаччо, страницы по 300', [w for l in un.chapters(sys.argv[5]) if len(l) >= 5 for w in l][:35000])]:
        X = [dict(words=w, section='X', lang='X', hand='X', quire='X') for _, w in bu.chop(ws)]
        spread_table(name, [(h, strata(X, h)) for h in ('раздел + язык', 'блок 8', 'блок 4')])
