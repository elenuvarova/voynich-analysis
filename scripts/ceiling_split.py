"""Section 86: where does the residual of section 65 sit, and what explains it?

Section 65 measured 6A - 6W = +0.114 dB per word (what the sign-chain predictor knows about earlier words, lines and the
page, beyond the ladder of section 63 and beyond its own model of the word). Its map by place ("first word +0.36",
"paragraph-first line +0.34") was of 6A over the ladder, which includes the better model of the word itself. Here:
  1. 6A - 6W is split by place: position in the line, paragraph-first line (marked from the layout, not from letters),
     first line of the page, known line-edge forms (line-first word = y/d/p/t/k + ch/sh, line-last word on -m);
  2. the ladder gets three more named steps, in this order, and 6A - 6W is measured again after each:
       J2   junction with two signs on each side: inside the line, P(first two signs | last two signs of the previous
            word) / P(first two signs), Witten-Bell backed off to the last sign (add-0.5 lost 21 % of a planted
            two-sign rule on Caesar: changed before the run on the manuscript); the line start keeps P(first sign |
            line start) as in section 63;
       Edge known line-edge forms: at the line start the first sign is replaced by the start-form class (y/d/p/t/k +
            ch/sh as one key per added sign); at the line end the last TWO signs instead of the last sign;
       Par  paragraph-first line: P(first sign, contains p or f | paragraph-first line by layout, first word or not).
     Every step is a factor context -> feature of the word, as P(feature | context) / P(feature), add-0.5, and the
     product is renormalised exactly over the words, as bans.Model does for steps 3-4.
Paragraph-first line, three markings: M1 ZL (<%> or locus type @/*); M2 by layout only: the first paragraph line of a
page with words, or a left-aligned line (ZL locus P0) whose previous paragraph line has at most 0.6 of the glyphs of the
line before it (section 51's "short line"; no letters used); M3: M1 lines whose first word does not start with a
gallows p/f/t/k. Par uses M2; ParZL (same factor, M1) is reported beside it.
The predictor (ceiling.Predictor, memories W and A, chain shares chosen on the predictor alone) is computed once;
for every ladder only the mixture share lam is tuned, on the even pages, as in section 65.
Rule (findings.md, section 86, before the run). Known answers: (a) the base factors reproduce the section 63 ladder
word by word (max |diff| < 1e-9); (b) Caesar with the section 65 plant (first letter fixed by the last two letters of
the previous word): J2 removes at least 80 % of 6A - 6W.
usage: python3 -I scripts/ceiling_split.py [--selftest] [--real]"""
import contextlib
import io
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bans
import ceiling as CE
import pagecov as pc
import voy

DB = bans.DB
SHORT = 0.6
GAL = ('p', 'f')
START_FORM = re.compile(r'^[ydptk](ch|sh)')


# ---------- factors: (name, context(line, i, flags) -> key or None, feature(word) -> key) ----------

def f_first1(w): return w[0]
def f_first2(w): return w[:2] if len(w) > 1 else w + '$'
def f_last1(w): return w[-1]
def f_last2(w): return w[-2:] if len(w) > 1 else '^' + w
def f_startform(w): return ('F', w[0]) if START_FORM.match(w) else w[0]
def f_par(w): return (w[0], any(g in w for g in GAL))


def c_j1(l, i, fl): return '^' if i == 0 else l[i - 1][-1]
def c_jstart(l, i, fl): return '^' if i == 0 else None
def c_jint(l, i, fl): return None if i == 0 else f_last2(l[i - 1])
def c_end(l, i, fl): return i == len(l) - 1
def c_par(l, i, fl): return (fl['par'], i == 0)
def c_parzl(l, i, fl): return (fl['zl_par'], i == 0)


LADDERS = {
    'base': (('J', c_j1, f_first1), ('E', c_end, f_last1)),
    'J2': (('Js', c_jstart, f_first1), ('Ji', c_jint, f_first2), ('E', c_end, f_last1)),
    'J2+Edge': (('Js', c_jstart, f_startform), ('Ji', c_jint, f_first2), ('E', c_end, f_last2)),
    'J2+Edge+Par': (('Js', c_jstart, f_startform), ('Ji', c_jint, f_first2), ('E', c_end, f_last2),
                    ('P', c_par, f_par)),
    'J2+Edge+ParZL': (('Js', c_jstart, f_startform), ('Ji', c_jint, f_first2), ('E', c_end, f_last2),
                      ('P', c_parzl, f_par)),
}
ORDER = ('base', 'J2', 'J2+Edge', 'J2+Edge+Par', 'J2+Edge+ParZL')


def ratio(pairs, extra=(), s=.5):
    """P(b | a) / P(b), add-s, as bans.ratio_table: keys b = features seen plus extra (the alphabet for one-sign
    features, as bans does); None contexts count in P(b) only; -> (rows of the contexts seen, row of an unseen one)."""
    keys_b = sorted({b for _, b in pairs} | set(extra), key=repr)
    jb = Counter(b for _, b in pairs); n = len(pairs)
    pb = {b: (jb[b] + s) / (n + s * len(keys_b)) for b in keys_b}
    ja = defaultdict(Counter)
    for a, b in pairs:
        if a is not None: ja[a][b] += 1
    out = {}
    for a, c in ja.items():
        na = sum(c.values())
        out[a] = {b: ((c[b] + s) / (na + s * len(keys_b))) / pb[b] for b in keys_b}
    return out, {b: (1 / len(keys_b)) / pb[b] for b in keys_b}


def wb_ratio(pairs, s=.5):
    """For the two-sign junction: P(b | last two signs) by Witten-Bell, backed off to P(b | last sign), backed off to
    the add-s marginal; ratio to the marginal. -> (rows of the two-sign contexts seen, fallback by the last sign)."""
    keys_b = sorted({b for _, b in pairs}, key=repr)
    jb = Counter(b for _, b in pairs); n = len(pairs)
    pb = {b: (jb[b] + s) / (n + s * len(keys_b)) for b in keys_b}
    c2, c1 = defaultdict(Counter), defaultdict(Counter)
    for a, b in pairs:
        if a is not None:
            c2[a][b] += 1; c1[a[-1:]][b] += 1
    def wb(c, lower):
        t, u = sum(c.values()), len(c)
        return {b: (c[b] + u * lower[b]) / (t + u) for b in keys_b}
    p1 = {a: wb(c, pb) for a, c in c1.items()}
    rows = {a: {b: v / pb[b] for b, v in wb(c, p1[a[-1:]]).items()} for a, c in c2.items()}
    rows1 = {a: {b: v / pb[b] for b, v in p.items()} for a, p in p1.items()}
    return rows, rows1


class Model(bans.Model):
    """bans.Model with the junction and line-edge reweighting replaced by a product of named factors."""
    def __init__(self, train_pages, alphabet, factors):
        super().__init__(train_pages, alphabet)
        self.factors = factors
        pairs = [[] for _ in factors]
        for p in train_pages:
            for l, fl in zip(p['lines'], p['flags']):
                for i, w in enumerate(l):
                    for k, (_, c, f) in enumerate(factors):
                        pairs[k].append((c(l, i, fl), f(w)))
        one = (f_first1, f_last1, f_startform)
        self.R = []
        for x, (_, c, f) in zip(pairs, factors):
            if c is c_jint:
                rows, rows1 = wb_ratio(x)
                self.R.append((rows, lambda a, r1=rows1: r1.get(a[-1:], {})))
            else:
                rows, unseen = ratio(x, alphabet if f in one else ())
                self.R.append((rows, lambda a, u=unseen: u))
        self.Tc = {}

    def F(self, ctx, w):
        x = 1.
        for k, (_, _, f) in enumerate(self.factors):
            if ctx[k] is not None:
                rows, fb = self.R[k]
                row = rows.get(ctx[k])
                if row is None:
                    row = fb(ctx[k])
                x *= row.get(f(w), 1.)
        return x

    def T(self, ctx):
        t = self.Tc.get(ctx)
        if t is None:
            t = self.Tc[ctx] = sum(self.L0.p(v) * self.F(ctx, v) for v in self.V)
        return t

    def records(self, pages, seed=6301):
        rng = random.Random(seed)
        out = []
        for page in pages:
            bif, ctl = self.pools(page, rng)
            cache = Counter(); n_cache = 0; recent = []
            for line, fl in zip(page['lines'], page['flags']):
                for i, w in enumerate(line):
                    ctx = tuple(c(line, i, fl) for _, c, _ in self.factors)
                    F = self.F(ctx, w)
                    T = self.T(ctx)
                    rec = dict(L0=self.L0.p(w), inV=w in self.V, FJ=F, FJE=F, T=(T, T), comp={})
                    cx = [0., 0., 0.]
                    sums = lambda d: (lambda s: (s, s))(sum(pu * self.F(ctx, u) for u, pu in d.items()))
                    if n_cache:
                        d = {u: c / n_cache for u, c in cache.items()}
                        rec['comp']['cache'] = (d.get(w, 0.),) + sums(d)
                        for u in cache:
                            if u not in self.V:
                                p0 = self.L0.p(u); x = p0 * self.F(ctx, u)
                                cx[0] += p0; cx[1] += x; cx[2] += x
                    ed = defaultdict(float)
                    rs = [r for r in dict.fromkeys(reversed(recent[-bans.RECENT:])) if self.neighbours(r)]
                    for r in rs:
                        nb = self.nb[r]
                        for v in nb: ed[v] += 1 / len(nb) / len(rs)
                    if ed:
                        rec['comp']['edit'] = (ed.get(w, 0.),) + sums(ed)
                    for name, d in (('bif', bif), ('quire', ctl)):
                        if d: rec['comp'][name] = (d.get(w, 0.),) + sums(d)
                    rec['cx'] = cx
                    out.append(rec)
                    cache[w] += 1; n_cache += 1; recent.append(w)
        return out


def ladder(even, test, alphabet, with_bif, factors):
    """As ceiling.ladder, with the generalised model: -> (log-probs on the tuning pages, on the test pages)."""
    train, tune = even[0::2], even[1::2]
    with contextlib.redirect_stdout(io.StringIO()):
        tm = Model(train, alphabet, factors)
        tr = tm.records(tune)
        lam = bans.fit(tr, tm.L0.p0, with_bif)
    top = '5' if with_bif else '4'
    lt = [bans.logp(r, lam[top], 'JE', tm.L0.p0) for r in tr]
    m = Model(even, alphabet, factors)
    lx = [bans.logp(r, lam[top], 'JE', m.L0.p0) for r in m.records(test)]
    return lt, lx


def predictor(pages, alphabet, modes=('W', 'A')):
    """Per mode: (word log-probs on the tuning pages, on the test pages) with chain shares chosen on the predictor."""
    even, odd = pages[0::2], pages[1::2]
    train, tune = even[0::2], even[1::2]
    out = {}
    for mode in modes:
        rt = CE.Predictor(train, alphabet, mode).pairs(tune)
        a = max(CE.shares(mode), key=lambda x: sum(CE.word_lp(rt, x)))
        out[mode] = (CE.word_lp(rt, a), CE.word_lp(CE.Predictor(even, alphabet, mode).pairs(odd), a))
    return out


def gains(pred, lt, lx):
    """6A - 6W per test word over the ladder (lt, lx), each mode's lam tuned on the tuning pages."""
    g = {}
    for mode, (pt, px) in pred.items():
        lam = max(CE.LAMS, key=lambda x: sum(CE.mixlp(u, v, x) for u, v in zip(pt, lt)))
        g[mode] = [CE.mixlp(a, b, lam) - b for a, b in zip(px, lx)]
    return [a - w for a, w in zip(g['A'], g['W'])]


def boot_share(pidx, xs, sel, npg, n=2000, seed=8601):
    """Share of sum(xs) carried by the selected words, and that share / the selected share of words; 95 % over pages."""
    S = [0.] * npg; s = [0.] * npg; N = [0] * npg; c = [0] * npg
    for p, x, k in zip(pidx, xs, sel):
        S[p] += x; N[p] += 1
        if k: s[p] += x; c[p] += 1
    def stat(idx):
        tS = sum(S[i] for i in idx); ts = sum(s[i] for i in idx)
        tN = sum(N[i] for i in idx); tc = sum(c[i] for i in idx)
        sh = ts / tS if tS else float('nan')
        return sh, sh / (tc / tN) if tc else float('nan')
    tot = stat(range(npg))
    rng = random.Random(seed)
    bs = [stat([rng.randrange(npg) for _ in range(npg)]) for _ in range(n)]
    q = lambda v, a: sorted(v)[int(a * n)]
    return tot, (q([b[0] for b in bs], .025), q([b[0] for b in bs], .975)), \
        (q([b[1] for b in bs], .025), q([b[1] for b in bs], .975))


# ---------- the manuscript with line flags ----------

def zl_flags(path='data/ZL3b-n.txt'):
    """Per page: one dict per paragraph locus line, in file order: glyph length, ZL paragraph start mark <%>."""
    out, page = defaultdict(list), None
    for raw in open(path, encoding='latin-1'):
        raw = raw.rstrip('\n')
        if raw.startswith('#') or not raw.strip(): continue
        m = re.match(r'^<(f\w+)>\s*<!(.*)>', raw)
        if m: page = m.group(1); continue
        m = re.match(r'^<(f\w+)\.(\d+),(.)(\w+)>\s*(.*)$', raw)
        if not m or page is None or not m.group(4).startswith('P'): continue
        t = re.sub(r'<![^>]*>', '', m.group(5))
        zl_par = '<%>' in t
        t = re.sub(r'<[^>]*>', '.', t)
        t = re.sub(r'\[([^:\]]*):[^\]]*\]', r'\1', t)
        t = re.sub(r"\{([^}]*)\}", lambda x: x.group(1).replace("'", ''), t)
        t = re.sub(r'@\d+;', '?', t)
        ws = [w for w in re.split(r'[.,\s]+', t) if w]
        out[m.group(1)].append(dict(length=sum(len(pc.glyphs(w)) for w in ws), zl_par=zl_par))
    return out


def manuscript():
    pages = bans.voynich()
    zf = zl_flags()
    P = voy.load('data/pages.json')
    by = defaultdict(list)
    for l in voy.lines(P):
        by[l['page']].append(l)
    for pg in pages:
        ls, fs = by[pg['name']], zf[pg['name']]
        assert len(ls) == len(fs), pg['name']
        flags, first = [], True
        for k, (l, f) in enumerate(zip(ls, fs)):
            if not l['words']: continue
            short = k >= 2 and fs[k - 2]['length'] and fs[k - 1]['length'] <= SHORT * fs[k - 2]['length']
            zl = f['zl_par'] or l['par']
            flags.append(dict(par=first or (bool(short) and l['loc'] == 'P0'), page_first=first, zl_par=zl,
                              zl_nogal=zl and l['words'][0][0] not in 'pftk'))
            first = False
        assert len(flags) == len(pg['lines'])
        pg['flags'] = flags
    return pages


def plain(pages):
    for pg in pages:
        pg['flags'] = [dict(par=li == 0, page_first=li == 0, zl_par=li == 0, zl_nogal=False)
                       for li in range(len(pg['lines']))]
    return pages


# ---------- known answers ----------

def selftest():
    ok = True
    pages = manuscript()
    alphabet = sorted({c for p in pages for l in p['lines'] for w in l for c in w})
    even, odd = pages[0::2], pages[1::2]
    with contextlib.redirect_stdout(io.StringIO()):
        lt0, lx0, _, _ = CE.ladder(even, odd, alphabet, True)
    lt, lx = ladder(even, odd, alphabet, True, LADDERS['base'])
    d = max(max(abs(a - b) for a, b in zip(lt0, lt)), max(abs(a - b) for a, b in zip(lx0, lx)))
    print(f'SELFTEST (a) base factors vs section 63 ladder on the manuscript: max |diff| = {d:.2e} (need < 1e-9)')
    ok &= d < 1e-9
    caesar = plain(CE.plant_two(bans.lines_file('data/stream/Цезарь_plain.txt')))
    alphabet = sorted({c for p in caesar for l in p['lines'] for w in l for c in w})
    pred = predictor(caesar, alphabet)
    even, odd = caesar[0::2], caesar[1::2]
    r = {}
    for name in ('base', 'J2'):
        lt, lx = ladder(even, odd, alphabet, False, LADDERS[name])
        r[name] = sum(gains(pred, lt, lx)) / len(lx) * DB
    drop = 1 - r['J2'] / r['base']
    print(f'SELFTEST (b) Caesar, first letter planted from the last two letters: 6A - 6W over the base ladder '
          f'{r["base"]:+.3f}, over J2 {r["J2"]:+.3f} dB per word; J2 removes {100 * drop:.0f} % (need >= 80 %)')
    ok &= drop >= .8
    print('SELFTEST', 'passed' if ok else 'FAILED')
    return ok


# ---------- the run ----------

def run():
    pages = manuscript()
    alphabet = sorted({c for p in pages for l in p['lines'] for w in l for c in w})
    even, odd = pages[0::2], pages[1::2]
    pidx, groups = [], defaultdict(list)
    for pi, pg in enumerate(odd):
        for l, fl in zip(pg['lines'], pg['flags']):
            for i, w in enumerate(l):
                pidx.append(pi)
                n = len(l)
                groups['первое слово строки'].append(i == 0)
                groups['второе слово'].append(i == 1 and n > 2)
                groups['середина'].append(0 < i < n - 1 and not (i == 1 and n > 2))
                groups['последнее слово строки'].append(i == n - 1 and n > 1)
                groups['первое или последнее'].append(i == 0 or i == n - 1)
                groups['строка — первая абзаца по виду'].append(fl['par'])
                groups['  из них не первая на странице'].append(fl['par'] and not fl['page_first'])
                groups['строка — первая на странице'].append(fl['page_first'])
                groups['строка — начало абзаца по ZL (<%> или @/*)'].append(fl['zl_par'])
                groups['  из них первое слово без виселицы p/f/t/k'].append(fl['zl_nogal'])
                groups['первое слово — форма начала (y/d/p/t/k + ch/sh)'].append(i == 0 and bool(START_FORM.match(w)))
                groups['последнее слово на -m'].append(i == n - 1 and n > 1 and w.endswith('m'))
    npg = len(odd)
    print(f'рукопись: проверка {len(pidx)} слов на {npg} страницах; строк — первых абзаца по виду: '
          f'{sum(f["par"] for p in odd for f in p["flags"])}, из них первых на странице '
          f'{sum(f["page_first"] for p in odd for f in p["flags"])}', flush=True)
    pred = predictor(pages, alphabet)
    print('предсказатель посчитан', flush=True)
    res, lxs = {}, {}
    for name in ORDER:
        lt, lx = ladder(even, odd, alphabet, True, LADDERS[name])
        if name != 'base':
            ref = lxs['J2+Edge'] if name == 'J2+Edge+ParZL' else prev_lx
            t, lo, hi = CE.boot(pidx, [a - b for a, b in zip(lx, ref)], npg)
            print(f'\n   ступень {name}: выигрыш лестницы над предыдущей {t:+.3f} дБ на слово [{lo:+.3f}…{hi:+.3f}]')
        prev_lx = lx
        lxs[name] = lx
        d = gains(pred, lt, lx)
        res[name] = CE.boot(pidx, d, npg)
        t, lo, hi = res[name]
        print(f'== лестница {name}: 6A − 6W = {t:+.3f} дБ на слово [{lo:+.3f}…{hi:+.3f}]', flush=True)
        if name in ('base', 'J2+Edge+Par'):
            tot = sum(d)
            for g, sel in groups.items():
                k = sum(sel)
                if k < 100: continue
                m = sum(x for x, s in zip(d, sel) if s) / k * DB
                (sh, rr), shi, rri = boot_share(pidx, d, sel, npg)
                print(f'     {g:<50} слов {k:5d} ({100 * k / len(d):4.1f} %): среднее {m:+.3f} дБ; '
                      f'доля суммы {100 * sh:5.1f} % [{100 * shi[0]:.1f}…{100 * shi[1]:.1f}]; '
                      f'во сколько раз больше доли слов {rr:.2f} [{rri[0]:.2f}…{rri[1]:.2f}]', flush=True)
    t0 = res['base'][0]
    t, lo, hi = res['J2+Edge+Par']
    print(f'\n   снято тремя ступенями: {100 * (1 - t / t0):.0f} % (J2 {100 * (1 - res["J2"][0] / t0):.0f} %, '
          f'+Edge {100 * (res["J2"][0] - res["J2+Edge"][0]) / t0:.0f} %, '
          f'+Par {100 * (res["J2+Edge"][0] - t) / t0:.0f} %)')
    v = ('объяснён' if t <= .03 and t <= t0 / 4 else 'сохраняется' if lo > .063 else 'частично')
    print(f'   по правилу: остаток раздела 65 {v}')
    t2 = res['J2+Edge+ParZL'][0]
    print(f'   для сравнения, Par по разметке ZL вместо разметки по виду: 6A − 6W = {t2:+.3f} '
          f'[{res["J2+Edge+ParZL"][1]:+.3f}…{res["J2+Edge+ParZL"][2]:+.3f}]')


def main():
    if not selftest():
        sys.exit(1)
    if '--real' in sys.argv:
        run()


if __name__ == '__main__':
    main()
