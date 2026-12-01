"""Test 9. Where does the similarity of neighbouring words live?
- along the text: identical / one-sign-apart pairs at distance d = 1..30 inside a page, against what the page's
  own vocabulary gives (exact expectation under shuffling within the page) and against shuffles within the section
  and the whole book;
- vertically: the word right above (previous line, nearest centre) against the other words of the line above.
usage: neighbors.py pages.json macer.raw latin.words ms_wiki.txt   (or: neighbors.py pages.json --selftest)"""
import os, sys, re, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy

D = [1, 2, 3, 4, 5, 7, 10, 15, 20, 30]


# ---------- texts as pages → lines → words (None = unreadable) ----------

def voynich(path, **kw):
    P = voy.load(path); out, sec = [], []
    for l in voy.lines(P, keep_bad=True, **kw):
        if not out or l['page'] != out[-1][0]:
            out.append((l['page'], [])); sec.append(l['section'])
        out[-1][1].append(l['words'])
    return [p for _, p in out], sec


def macer(path):
    """Chapters (one herb each) as pages, verse lines as lines."""
    t = open(path, encoding='utf-8').read()
    t = re.sub(r'\{\{[^{}]*\}\}', ' ', t); t = re.sub(r'<[^>]+>', ' ', t)
    pages = []
    for ch in re.split(r'\n==[^=\n]+==\n', t)[1:]:
        ls = [re.findall(r'[a-z]+', l.lower()) for l in ch.split('\n')]
        ls = [l for l in ls if l]
        if ls: pages.append(ls)
    return pages, ['M'] * len(pages)


def chopped(ws, per_line=9, per_page=300):
    """Prose without layout: cut into pseudo-lines and pseudo-pages of Voynich-like size."""
    pages = []
    for i in range(0, len(ws), per_page):
        chunk = ws[i:i + per_page]
        pages.append([chunk[j:j + per_line] for j in range(0, len(chunk), per_line)])
    return pages, ['X'] * len(pages)


# ---------- along the text ----------

def eqn(a, b):
    return (a is not None and a == b), voy.near(a, b)


def along(pages, d):
    """Per page: (identical pairs, near pairs, pairs) at distance d."""
    out = []
    for p in pages:
        s = [w for l in p for w in l]; e = n = k = 0
        for a, b in zip(s, s[d:]):
            if a is None or b is None: continue
            x, y = eqn(a, b); e += x; n += y; k += 1
        out.append((e, n, k))
    return out


def page_expect(pages):
    """Exact chance that two different positions of a page hold identical / near words, per page."""
    out = []
    for p in pages:
        c = Counter(w for l in p for w in l if w is not None); m = sum(c.values())
        if m < 2: out.append((0, 0)); continue
        tot = m * (m - 1)
        eq = sum(v * (v - 1) for v in c.values()) / tot
        ts = [w for w in c if len(w) >= 3]; nr = 0
        for i, a in enumerate(ts):
            for b in ts[i + 1:]:
                if voy.ed1(a, b): nr += 2 * c[a] * c[b]
        out.append((eq, nr / tot))
    return out


def shuffle_pool(pages, keys, rng):
    """Shuffle words among all pages with the same key (section or whole book); page and line sizes stay."""
    pools = {}
    for p, k in zip(pages, keys): pools.setdefault(k, []).extend(w for l in p for w in l)
    for v in pools.values(): rng.shuffle(v)
    it = {k: iter(v) for k, v in pools.items()}
    return [[[next(it[k]) for _ in l] for l in p] for p, k in zip(pages, keys)]


def ratio_ci(obs, exp, n=500, seed=0):
    """obs, exp: per-page counts; ratio of sums with a page bootstrap."""
    rng = random.Random(seed); r = []
    idx = range(len(obs))
    for _ in range(n):
        s = [rng.randrange(len(obs)) for _ in idx]
        o = sum(obs[i] for i in s); e = sum(exp[i] for i in s)
        r.append(o / e if e else float('nan'))
    r.sort()
    return r[int(.025 * n)], r[int(.975 * n)]


def along_report(name, pages, keys, rng, shuffles=10):
    pe = page_expect(pages)
    print(f"\n== {name}: вдоль текста (одинаковые / ±1 знак), отношение к ожидаемому")
    print(f"  {'d':>3s} {'пар':>7s} {'одинак.':>8s} {'×стр.':>6s} {'95%':>12s} {'×разд.':>7s} {'×книга':>7s}"
          f" {'±1':>7s} {'×стр.':>6s} {'95%':>12s} {'×разд.':>7s} {'×книга':>7s}")
    secp = [shuffle_pool(pages, keys, rng) for _ in range(shuffles)]
    allp = [shuffle_pool(pages, [0] * len(pages), rng) for _ in range(shuffles)]
    rows = {}
    for d in D:
        a = along(pages, d); K = sum(x[2] for x in a)
        if K < 200: continue
        E = sum(x[0] for x in a); N = sum(x[1] for x in a)
        ee = [x[2] * q[0] for x, q in zip(a, pe)]; en = [x[2] * q[1] for x, q in zip(a, pe)]
        def mean_rate(ps, j):
            vals = []
            for p in ps:
                b = along(p, d); vals.append(sum(x[j] for x in b) / max(1, sum(x[2] for x in b)))
            return sum(vals) / len(vals)
        se, sn = mean_rate(secp, 0), mean_rate(secp, 1); ge, gn = mean_rate(allp, 0), mean_rate(allp, 1)
        ce = ratio_ci([x[0] for x in a], ee); cn = ratio_ci([x[1] for x in a], en)
        re_, rn = E / max(1e-9, sum(ee)), N / max(1e-9, sum(en))
        rows[d] = (re_, rn)
        print(f"  {d:3d} {K:7d} {E / K * 1000:8.1f} {re_:6.2f} {ce[0]:5.2f}–{ce[1]:<5.2f} {E / K / max(se, 1e-9):7.2f} {E / K / max(ge, 1e-9):7.2f}"
              f" {N / K * 1000:7.1f} {rn:6.2f} {cn[0]:5.2f}–{cn[1]:<5.2f} {N / K / max(sn, 1e-9):7.2f} {N / K / max(gn, 1e-9):7.2f}")
    return rows


# ---------- across the line break ----------

def linebreak(pages):
    """d=1 pairs inside a line vs pairs across a line break (last word of a line → first word of the next)."""
    pe = page_expect(pages); res = {}
    for kind in ('inside', 'across'):
        o = [0, 0]; e = [0., 0.]
        for p, q in zip(pages, pe):
            prs = ([(a, b) for l in p for a, b in zip(l, l[1:])] if kind == 'inside'
                   else [(l1[-1], l2[0]) for l1, l2 in zip(p, p[1:]) if l1 and l2])
            for a, b in prs:
                if a is None or b is None: continue
                x, y = eqn(a, b); o[0] += x; o[1] += y; e[0] += q[0]; e[1] += q[1]
        res[kind] = (o, e)
    return res


# ---------- vertical ----------

def centres(line):
    c, pos = [], 0
    for w in line:
        L = len(w) if w else 3; c.append(pos + L / 2); pos += L + 1
    return c


def vertical(pages, gap=1, inner=True):
    """Per page: aligned (identical, near, pairs) and other-words-of-that-line (identical, near, pairs)."""
    out = []
    for p in pages:
        ae = an = ak = oe = on = ok = 0
        for up, lo in zip(p, p[gap:]):
            if len(up) < 2 or len(lo) < 3: continue
            cu, cl = centres(up), centres(lo)
            rng_ = range(1, len(lo) - 1) if inner else range(len(lo))
            for i in rng_:
                w = lo[i]
                if w is None: continue
                j = min(range(len(up)), key=lambda k: abs(cu[k] - cl[i]))
                for k, u in enumerate(up):
                    if u is None or (inner and (k == 0 or k == len(up) - 1)): continue
                    x, y = eqn(w, u)
                    if k == j: ae += x; an += y; ak += 1
                    else: oe += x; on += y; ok += 1
        out.append((ae, an, ak, oe, on, ok))
    return out


def vertical_report(name, pages):
    print(f"\n== {name}: по вертикали — слово прямо над данным против остальных слов той строки")
    print(f"  {'строка выше':12s} {'слова':7s} {'пар':>6s} {'одинак. над':>11s} {'прочие':>7s} {'×':>5s} {'95%':>11s}"
          f" {'±1 над':>7s} {'прочие':>7s} {'×':>5s} {'95%':>11s}")
    res = {}
    for gap in (1, 2):
        for inner in (True, False):
            v = vertical(pages, gap, inner)
            A = [sum(x[i] for x in v) for i in range(6)]
            if A[2] == 0 or A[5] == 0: continue
            ae, an = A[0] / A[2], A[1] / A[2]; oe, on = A[3] / A[5], A[4] / A[5]
            # bootstrap the ratio: expected aligned count = aligned pairs × rate among the other words, per page
            exp_e = [x[2] * (x[3] / x[5]) if x[5] else 0 for x in v]; exp_n = [x[2] * (x[4] / x[5]) if x[5] else 0 for x in v]
            ce = ratio_ci([x[0] for x in v], exp_e); cn = ratio_ci([x[1] for x in v], exp_n)
            lab = f"{'1' if gap == 1 else '2'}, {'внутр.' if inner else 'все'}"
            res[(gap, inner)] = (ae / oe if oe else float('nan'), an / on if on else float('nan'))
            print(f"  {lab:12s} {'':7s} {A[2]:6d} {ae * 1000:11.1f} {oe * 1000:7.1f} {res[(gap, inner)][0]:5.2f} {ce[0]:5.2f}–{ce[1]:<5.2f}"
                  f" {an * 1000:7.1f} {on * 1000:7.1f} {res[(gap, inner)][1]:5.2f} {cn[0]:5.2f}–{cn[1]:<5.2f}")
    return res


def report(name, pages, keys, rng):
    along_report(name, pages, keys, rng)
    lb = linebreak(pages)
    print(f"  перенос строки (d=1): внутри строки ±1 ×{lb['inside'][0][1] / max(1e-9, lb['inside'][1][1]):.2f}, "
          f"одинак. ×{lb['inside'][0][0] / max(1e-9, lb['inside'][1][0]):.2f}; через перенос ±1 ×{lb['across'][0][1] / max(1e-9, lb['across'][1][1]):.2f}, "
          f"одинак. ×{lb['across'][0][0] / max(1e-9, lb['across'][1][0]):.2f}  (пар через перенос: {sum(1 for p in pages for _ in p[1:])})")
    vertical_report(name, pages)


# ---------- self-test on texts with a known answer ----------

def mutate(w, rng, alpha='aceodhiklnqrsty'):
    i = rng.randrange(len(w)); op = rng.random()
    if op < .5 or len(w) < 4: return w[:i] + rng.choice(alpha) + w[i + 1:]
    return w[:i] + w[i + 1:]


def selftest(pages, keys):
    rng = random.Random(11)
    flat = [[w for w in l] for p in pages for l in p]
    shuf = shuffle_pool(pages, list(range(len(pages))), rng)  # shuffle inside each page
    report('САМОПРОВЕРКА: рукопись, слова перемешаны внутри страницы (ожидаем × ≈ 1)', shuf, keys, rng)
    planted = []
    for p in shuf:
        q = [p[0][:]]
        for l in p[1:]:
            up = q[-1]; cu, cl = centres(up), centres(l); new = l[:]
            for i in range(1, len(l) - 1):
                j = min(range(len(up)), key=lambda k: abs(cu[k] - cl[i]))
                if up[j] and len(up[j]) >= 4 and rng.random() < .15: new[i] = mutate(up[j], rng)
            q.append(new)
        planted.append(q)
    report('САМОПРОВЕРКА: то же + 15 % слов списаны со слова сверху с изменением одного знака (ожидаем пик по вертикали)', planted, keys, rng)


if __name__ == '__main__':
    rng = random.Random(5)
    V, sec = voynich(sys.argv[1])
    if '--selftest' in sys.argv:
        selftest(V, sec); sys.exit()
    report('ВОЙНИЧ, абзацный текст, ZL', V, sec, rng)
    for lang in 'AB':
        Vl, sl = voynich(sys.argv[1], lang=lang)
        along_report(f'Войнич, язык {lang}', Vl, sl, rng)
        vertical_report(f'Войнич, язык {lang}', Vl)
    M, mk = macer(sys.argv[2]); report('МАКЕР, главы = страницы, стихи = строки', M, mk, rng)
    L, lk = chopped(open(sys.argv[3]).read().split()[:40000]); along_report('Цезарь (нарезан на строки по 9 слов)', L, lk, rng)
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        ms = re.findall(r'[^\W\d_]+', open(sys.argv[4], encoding='utf-8').read().lower())  # hyphen = space
        S, skk = chopped(ms[:40000]); along_report('Малайский, Википедия, связный текст, дефис = пробел', S, skk, rng)
