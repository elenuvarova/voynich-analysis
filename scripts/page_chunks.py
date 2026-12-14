"""Section 152: which sign combinations a page carries - preferences of single signs and sign pairs, or shared chunks.

Section 151: a page's help in predicting a word (sign model of the language with the page on top, page_signs) mostly
survives removing every word within two edits of it; in texts in a language too. Two ways the remaining help can be
carried:
  preferences  the page slightly prefers some signs and sign pairs; every word of the page carries a little of it,
               also words with nothing in common with the target beyond single signs and pairs;
  chunks       the page uses recognisable pieces of words (3+ signs) in words that are otherwise different;
               the help comes from the words that share a piece with the target.
Test. As section 151 (page_signs: same background, page prior BETA, T1 and T2 targets), but the page is put on top
at the sign-pair level only (page_bits2; a page trigram layer would turn every removed piece into a zero count against
the target, which failed the gates in the first version), with controls the CTL pages
nearest in the text's order of the same language and, in the manuscript, the same section (the supplement of 151).
From the own page and the control pages are removed, before training:
  E  every word within two edits of w (section 151's r 2);
  C4 E and every word sharing a substring of 4 signs with w;  C3 E and every word sharing a substring of 3 signs.
Gains G_E, G_C4, G_C3 (bits, control - own), 95 % intervals by resampling pages; Q3 = G_C3 / G_E, Q4 = G_C4 / G_E;
the share of a page's words removed under each is printed.
Rule (findings.md, section 152, before the run; manuscript A and B, T1 and T2 separately):
  only where the interval of G_E lies above 0: 'предпочтения' if the interval of G_C3 lies above 0 and Q3 >= 0.5;
  'куски' if Q3 <= 0.25; else 'смешанное'. Where the interval of G_E is not above 0: 'не судится'.
Gates (T1). K0 the manuscript shuffled across pages of each language: G_E interval contains 0 (T1 and T2).
K1 preferences, planted (page_signs.planted_signs, per-page sign-pair multiplier exp(0.3 z)): 'предпочтения'.
K3 chunks, planted: language A shuffled across its pages; every page takes CH_N chunks (3-sign substrings found in
20-200 word types of A) and CH_F of its tokens are replaced by word types of A that contain one of its chunks
(drawn uniformly among such types): 'куски'.
Description: F229, F120, Dante (controls: the CTL nearest pages).
usage: python3 -I scripts/page_chunks.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oracle_handout as OH
import page_signs as PS

SEED = 152000
CTL = PS.CTL
BOOT = PS.BOOT
CONDS = ('E', 'C4', 'C3')
CH_N, CH_F = 4, 0.3


def page_bits2(w, bg, pg, drop):
    """Bits of w with the page on top at the sign-pair level only: q(c | a b) = (n_pg(b c) + BETA p_bg(c | a b)) /
    (n_pg(b .) + BETA). Without the page trigram layer a word removed for sharing a 3-sign piece leaves no zero
    trigram count behind that would count against the target."""
    bits = 0.
    for a, b, c in PS.grams(w):
        pb = bg.p3(a, b, c)
        nb = pg.b[(b, c)] - drop[('b', b, c)]
        hb = pg.hb[b] - drop[('hb', b)]
        bits -= math.log2((nb + PS.BETA * pb) / (hb + PS.BETA))
    return bits


def subs(w, k):
    return {w[i:i + k] for i in range(len(w) - k + 1)}


def score_text(pages, langs, groups, tsets=('T1', 'T2')):
    """-> {(lang, T): [(page, {cond: gain})]}, {(lang, T): {cond: mean share of own page removed}}"""
    out, share = defaultdict(list), defaultdict(lambda: defaultdict(float))
    for L in sorted(set(langs)):
        idx = [i for i, x in enumerate(langs) if x == L]
        tot = Counter(w for i in idx for w in pages[i])
        alphabet = sorted({ch for w in tot for ch in w} | {PS.EOS})
        full = PS.Counts()
        for w, k in tot.items():
            full.add(w, k)
        pc = {}
        for i in idx:
            c = PS.Counts()
            for w in pages[i]:
                c.add(w)
            pc[i] = c
        ctl = {i: sorted((j for j in idx if j != i and groups[j] == groups[i]), key=lambda j: (abs(j - i), j))[:CTL]
               for i in idx}
        cache = {}
        sb = {}

        def sset(u, k):
            key = (u, k)
            if key not in sb:
                sb[key] = subs(u, k)
            return sb[key]

        def rel(u, v):
            """-> the strictest condition under which v is removed for target u: 'E', 'C4', 'C3' or None."""
            key = (u, v)
            if key not in cache:
                if PS.lev_le(u, v, 2):
                    r = 'E'
                elif sset(u, 4) & sset(v, 4):
                    r = 'C4'
                elif sset(u, 3) & sset(v, 3):
                    r = 'C3'
                else:
                    r = None
                cache[key] = r
            return cache[key]

        removed_by = {'E': ('E',), 'C4': ('E', 'C4'), 'C3': ('E', 'C4', 'C3')}
        for i in idx:
            if not ctl[i]:
                continue
            bgc = PS.Counts()
            bgc.t, bgc.b, bgc.u = full.t.copy(), full.b.copy(), full.u.copy()
            bgc.ht, bgc.hb, bgc.nt, bgc.nb, bgc.n = full.ht.copy(), full.hb.copy(), full.nt.copy(), full.nb.copy(), full.n
            for j in [i] + ctl[i]:
                for w in pages[j]:
                    bgc.add(w, -1)
            bg = PS.Background(bgc, alphabet)
            for pos, w in enumerate(pages[i]):
                if len(w) < 3:
                    continue
                f = tot[w]
                T = 'T1' if f == 1 else ('T2' if 3 <= f <= 19 else None)
                if T not in tsets:
                    continue
                own = pages[i][:pos] + pages[i][pos + 1:]
                gains = {}
                for cnd in CONDS:
                    keep = removed_by[cnd]
                    gone = [v for v in own if rel(w, v) in keep]
                    share[(L, T)][cnd] += len(gone) / max(1, len(own))
                    b_own = page_bits2(w, bg, pc[i], PS.drop_of([w] + gone))
                    b_ctl = 0.
                    for j in ctl[i]:
                        b_ctl += page_bits2(w, bg, pc[j], PS.drop_of([v for v in pages[j] if rel(w, v) in keep]))
                    gains[cnd] = b_ctl / len(ctl[i]) - b_own
                out[(L, T)].append((i, gains))
    for k in share:
        for c in CONDS:
            share[k][c] /= len(out[k])
    return dict(out), {k: dict(v) for k, v in share.items()}


def summarise(rows, seed):
    byp = defaultdict(list)
    for p, g in rows:
        byp[p].append(g)
    pages = sorted(byp)
    n = len(rows)
    G = {c: sum(g[c] for _, g in rows) / n for c in CONDS}
    rng = random.Random(seed)
    boots = {c: [] for c in CONDS}
    for _ in range(BOOT):
        s = {c: 0. for c in CONDS}
        m = 0
        for p in (rng.choice(pages) for _ in pages):
            for g in byp[p]:
                for c in CONDS:
                    s[c] += g[c]
                m += 1
        for c in CONDS:
            boots[c].append(s[c] / m)
    out = {}
    for c in CONDS:
        b = sorted(boots[c])
        out[c] = (G[c], b[int(0.025 * BOOT)], b[int(0.975 * BOOT) - 1])
    Q = {c: (G[c] / G['E'] if G['E'] > 0 else float('nan')) for c in CONDS}
    return n, out, Q


def verdict(s, Q):
    if s['E'][1] <= 0:
        return 'не судится'
    if s['C3'][1] > 0 and Q['C3'] >= 0.5:
        return 'предпочтения'
    if Q['C3'] <= 0.25:
        return 'куски'
    return 'смешанное'


def report(name, res, seed):
    rows, share = res
    verdicts = {}
    for key in sorted(rows):
        L, T = key
        n, s, Q = summarise(rows[key], seed)
        v = verdict(s, Q)
        verdicts[key] = v
        cells = '  '.join(f'{c} {s[c][0]:+.3f} [{s[c][1]:+.3f} … {s[c][2]:+.3f}]' for c in CONDS)
        sh = '/'.join(f'{share[key][c]:.2f}' for c in CONDS)
        print(f'{name:22s} {L:3s} {T}  n {n:5d}  {cells}  Q4 {Q["C4"]:.2f}  Q3 {Q["C3"]:.2f}  убрано {sh}  → {v}')
    return verdicts


def planted_chunks(pages, rng):
    """K3: shuffled pages; CH_F of each page's tokens replaced by types containing one of the page's CH_N chunks."""
    base = PS.shuffled(pages, ['x'] * len(pages), rng)
    types = sorted({w for p in pages for w in p})
    holders = defaultdict(list)
    for w in types:
        for s in subs(w, 3):
            holders[s].append(w)
    chunks = sorted(s for s, ws in holders.items() if 20 <= len(ws) <= 200)
    out = []
    for p in base:
        p = list(p)
        mine = rng.sample(chunks, CH_N)
        for k in rng.sample(range(len(p)), int(round(CH_F * len(p)))):
            p[k] = rng.choice(holders[rng.choice(mine)])
        out.append(p)
    return out


def _gate_job(k):
    pages, langs, secs = PS.ms_pages(sections=True)
    rng = random.Random(SEED + k)
    if k == 0:
        return 'K0', score_text(PS.shuffled(pages, langs, rng), langs, secs)
    a = [i for i, L in enumerate(langs) if L == 'A']
    ap, ag = [pages[i] for i in a], [secs[i] for i in a]
    if k == 1:
        return 'K1', score_text(PS.planted_signs(ap, rng), ['A'] * len(ap), ag, ('T1',))
    return 'K3', score_text(planted_chunks(ap, rng), ['A'] * len(ap), ag, ('T1',))


def gates():
    print(f'== Ворота (BETA {PS.BETA}, контрольных страниц {CTL}: ближайшие того же языка и раздела; бутстрэп {BOOT})')
    with multiprocessing.Pool(3) as pool:
        res = dict(pool.map(_gate_job, (0, 1, 3)))
    v0 = report('K0 перемешанная', res['K0'], SEED)
    v1 = report('K1 заложены знаки', res['K1'], SEED)
    v3 = report('K3 заложены куски', res['K3'], SEED)
    g0 = all(v == 'не судится' for v in v0.values())
    g1 = v1[('A', 'T1')] == 'предпочтения'
    g3 = v3[('A', 'T1')] == 'куски'
    print(f'K0: «не судится» везде {"✓" if g0 else "✗"}; K1: «предпочтения» {"✓" if g1 else "✗"}; '
          f'K3: «куски» {"✓" if g3 else "✗"}')
    ok = g0 and g1 and g3
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


def _real_job(name):
    if name == 'рукопись':
        pages, langs, secs = PS.ms_pages(sections=True)
        return name, score_text(pages, langs, secs)
    pages = PS.flat(OH.load_base(name)[0])
    return name, score_text(pages, ['-'] * len(pages), ['-'] * len(pages))


def real():
    if not gates():
        sys.exit(1)
    print('\n== Тексты')
    names = ['рукопись'] + list(OH.RULE_MS) + [OH.DANTE]
    with multiprocessing.Pool(4) as pool:
        res = dict(pool.map(_real_job, names))
    for nm in names:
        report(nm, res[nm], SEED)


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
