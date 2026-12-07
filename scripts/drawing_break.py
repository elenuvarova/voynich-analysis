"""Section 87: does the writing restart after a drawing in the middle of a line?

ZL marks a line interrupted by a drawing with <->. Three things are measured together at those breaks, each against the
same lines (or the same pages) of the manuscript:
  junction across the drawing: the last sign of the word before the break -> the first sign of the word after it.
      J(pairs) = MI minus the mean MI with the second elements permuted (200 times), bits, EVA signs as section 45.
      D = the pairs across a drawing; W = for every break, one ordinary adjacent pair drawn from the same line (200
      draws, median J); L = the line-break pair of the same line (its last word -> the first word of the next line of
      the same paragraph). R_D = J(D) / J(W), R_L = J(L) / J(W); 95 % intervals = estimate +- 1.96 SD over 500
      half-samples of lines without replacement (a bootstrap with repeated lines inflates J: repeated pairs look
      dependent against the permutation null; found on the planted reset before the run).
  line-start form after the drawing: among words on a ch/sh base (ch/sh-word, or y/d/p/t/k + ch/sh), the share with
      y- or d- added (the line-start forms of section 46; p/t/k before ch follow the junction inside the line).
      S at the line start (first word of a line), after a drawing, and mid-line, on the pages that have breaks;
      N_D = (S_after - S_mid) / (S_start - S_mid), 95 % by resampling pages.
  line-end form before the drawing: among words ending in m, r or l, the share of -m (section 51); N_B likewise with
      the line end, before a drawing and mid-line.
Rules (findings.md, section 87, before the run): junction kept if the lower end of R_D >= 0.5, broken if its upper
end <= 0.3, otherwise undecided. A form appears if the lower end of N >= 0.5, is absent if the upper end <= 0.25,
otherwise partial. Power gates on the real lines: the measure must call a planted reset broken and a planted
continuation kept; planted line-start (line-end) rates after (before) the drawing must come out "appears", planted
mid-line rates "absent". A measure whose gates fail gives no verdict.
usage: python3 -I scripts/drawing_break.py [--selftest] [--real]"""
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_end_space as LES

NPERM = 200
NBOOT = 500
NW = 50
SEED = 8701


def mi(pairs):
    n = len(pairs)
    if not n: return 0.
    j = Counter(pairs); a = Counter(x for x, _ in pairs); b = Counter(y for _, y in pairs)
    return sum(c / n * math.log2(c * n / (a[x] * b[y])) for (x, y), c in j.items())


def J(pairs, rng, nperm=NPERM):
    obs = mi(pairs)
    xs = [x for x, _ in pairs]; ys = [y for _, y in pairs]
    null = 0.
    for _ in range(nperm):
        rng.shuffle(ys); null += mi(list(zip(xs, ys)))
    return obs - null / nperm


# ---------- data ----------

def load():
    """-> list of line dicts: page, segs (word lists between drawings), par_end; only paragraph text (ZL)."""
    return [l for l in LES.zl_lines() if any(l['segs'])]


def break_units(lines):
    """One unit per line with at least one break that has words on both sides:
    D = [(word before, word after)], W = [adjacent pairs inside segments], L = (last word, first word of the next line
    of the same paragraph) or None, page."""
    out = []
    for k, l in enumerate(lines):
        segs = l['segs']
        D = [(a[-1], b[0]) for a, b in zip(segs, segs[1:]) if a and b]
        if not D: continue
        W = [(s[i], s[i + 1]) for s in segs for i in range(len(s) - 1)]
        nxt = lines[k + 1] if k + 1 < len(lines) else None
        flat = [w for s in segs for w in s]
        L = None
        if nxt and nxt['page'] == l['page'] and not l['par_end']:
            nf = [w for s in nxt['segs'] for w in s]
            if nf: L = (flat[-1], nf[0])
        out.append(dict(page=l['page'], D=D, W=W, L=L))
    return out


def sig(pairs):
    return [(a[-1], b[0]) for a, b in pairs]


def junction(units, rng, nperm=NPERM, nw=NW):
    D = sig([p for u in units for p in u['D']])
    L = sig([u['L'] for u in units if u['L']])
    jw = []
    for _ in range(nw):
        W = sig([rng.choice(u['W']) for u in units for _ in u['D'] if u['W']])
        jw.append(J(W, rng, nperm))
    jW = statistics.median(jw)
    return J(D, rng, nperm), jW, J(L, rng, nperm)


def junction_boot(units, seed=SEED, nboot=NBOOT):
    """Point estimates on all lines; interval = estimate +- 1.96 SD over half-samples of lines drawn WITHOUT
    replacement (a resample with repeated lines makes repeated pairs look dependent against the permutation null;
    a half-sample without replacement has about the variance of the full sample)."""
    rng = random.Random(seed)
    jd, jw, jl = junction(units, rng)
    rd, rl = [], []
    m = len(units) // 2
    for _ in range(nboot):
        s = rng.sample(units, m)
        a, b, c = junction(s, rng, nperm=50, nw=5)
        if b > 0:
            rd.append(a / b); rl.append(c / b)
    sd_d, sd_l = statistics.stdev(rd), statistics.stdev(rl)
    RD, RL = jd / jw, jl / jw
    return dict(J_D=jd, J_W=jw, J_L=jl, R_D=RD, R_L=RL, R_D_ci=(RD - 1.96 * sd_d, RD + 1.96 * sd_d),
                R_L_ci=(RL - 1.96 * sd_l, RL + 1.96 * sd_l))


def score_table(lines, s=.5):
    """Within-line junction tables by leaving one page out: page -> (P(first | last), P(first)), add-s, from the
    ordinary adjacent pairs inside segments of every OTHER page."""
    by = defaultdict(list)
    for l in lines:
        for seg in l['segs']:
            by[l['page']] += [(seg[i][-1], seg[i + 1][0]) for i in range(len(seg) - 1)]
    tot = Counter(p for v in by.values() for p in v)
    signs = sorted({b for _, b in tot} | {a for a, _ in tot})
    out = {}
    for pg, v in by.items():
        c = tot.copy(); c.subtract(Counter(v))
        jb = Counter(); ja = defaultdict(Counter)
        for (a, b), k in c.items():
            if k > 0: jb[b] += k; ja[a][b] += k
        n = sum(jb.values())
        pb = {b: (jb[b] + s) / (n + s * len(signs)) for b in signs}
        cond = {a: {b: (ja[a][b] + s) / (sum(ja[a].values()) + s * len(signs)) for b in signs} for a in signs}
        out[pg] = (cond, pb)
    return out


def pair_score(tab, page, a, b):
    cond, pb = tab[page]
    return math.log2(cond[a[-1]][b[0]] / pb[b[0]])


def excess(scored, rng, nperm=50):
    """scored = [(page, prev word, word)]: mean score with the true previous words minus the mean with the previous
    words permuted inside the set; keeps the first-sign frequencies of the place, leaves only the dependence."""
    obs = statistics.mean(pair_score(TAB, pg, a, b) for pg, a, b in scored)
    prev = [a for _, a, _ in scored]
    null = 0.
    for _ in range(nperm):
        rng.shuffle(prev)
        null += statistics.mean(pair_score(TAB, pg, a, b) for (pg, _, b), a in zip(scored, prev))
    return obs - null / nperm


TAB = None


def score_junction(units, tab, rng, nw=NW, nperm=50):
    """Excess score of D, of W (one same-line pair per break, mean over nw draws), of L."""
    global TAB
    TAB = tab
    d = [(u['page'],) + p for u in units for p in u['D']]
    l = [(u['page'],) + u['L'] for u in units if u['L']]
    w = statistics.mean(excess([(u['page'],) + rng.choice(u['W']) for u in units for _ in u['D'] if u['W']], rng, 10)
                        for _ in range(nw))
    return excess(d, rng, nperm), w, excess(l, rng, nperm)


def score_boot(units, tab, seed=SEED + 30, nboot=NBOOT):
    """R_D, R_L from mean scores; 95 % by resampling lines (no permutation null here, so repeats are harmless)."""
    rng = random.Random(seed)
    d, w, l = score_junction(units, tab, rng)
    rd, rl = [], []
    for _ in range(nboot):
        s = [rng.choice(units) for _ in units]
        a, b, c = score_junction(s, tab, rng, nw=3, nperm=10)
        rd.append(a / b); rl.append(c / b)
    rd.sort(); rl.sort()
    q = lambda v, x: v[int(x * len(v))]
    return dict(S_D=d, S_W=w, S_L=l, R_D=d / w, R_L=l / w, R_D_ci=(q(rd, .025), q(rd, .975)),
                R_L_ci=(q(rl, .025), q(rl, .975)))


def j_verdict(ci):
    return 'сохраняется' if ci[0] >= .5 else 'обрывается' if ci[1] <= .3 else 'не решено'


# ---------- edge forms ----------

def start_choice(w):
    """None if the word is not on a ch/sh base; else True if y- or d- is added, False otherwise."""
    if w[:2] in ('ch', 'sh'): return False
    if len(w) > 3 and w[0] in 'ydptk' and w[1:3] in ('ch', 'sh'): return w[0] in 'yd'
    return None


def end_choice(w):
    return None if w[-1] not in 'mrl' else w[-1] == 'm'


def places(lines, pages):
    """-> list of (page, place, word) for start and end measures; place: start / after / mid (start measure) and
    end / before / mid (end measure); only pages with breaks."""
    st, en = [], []
    for l in lines:
        if l['page'] not in pages: continue
        segs = [s for s in l['segs']]
        flat = [w for s in segs for w in s]
        if not flat: continue
        first_seg = next(i for i, s in enumerate(segs) if s)
        last_seg = max(i for i, s in enumerate(segs) if s)
        for si, s in enumerate(segs):
            for i, w in enumerate(s):
                if si == first_seg and i == 0: ps = 'start'
                elif i == 0 and segs[si - 1]: ps = 'after'
                elif i == 0: ps = None
                else: ps = 'mid'
                if si == last_seg and i == len(s) - 1: pe = 'end'
                elif i == len(s) - 1 and si + 1 < len(segs) and segs[si + 1]: pe = 'before'
                elif i == len(s) - 1: pe = None
                else: pe = 'mid'
                c = start_choice(w)
                if c is not None and ps: st.append((l['page'], ps, c))
                c = end_choice(w)
                if c is not None and pe: en.append((l['page'], pe, c))
    return st, en


def shares(rows, keys):
    n = Counter(p for _, p, _ in rows); k = Counter(p for _, p, c in rows if c)
    return {p: (k[p] / n[p] if n[p] else float('nan'), n[p]) for p in keys}


def norm_boot(rows, keys, seed=SEED + 1, nboot=NBOOT):
    """N = (S_mid-place - S_mid) / (S_edge - S_mid); keys = (edge, between, mid); 95 % by resampling pages."""
    edge, betw, mid = keys
    by = defaultdict(list)
    for r in rows: by[r[0]].append(r)
    pages = sorted(by)
    def N(rs):
        s = shares(rs, keys)
        d = s[edge][0] - s[mid][0]
        return (s[betw][0] - s[mid][0]) / d if d else float('nan')
    rng = random.Random(seed)
    bs = []
    for _ in range(nboot):
        rs = [r for _ in pages for r in by[rng.choice(pages)]]
        x = N(rs)
        if x == x: bs.append(x)
    bs.sort()
    return N(rows), (bs[int(.025 * len(bs))], bs[int(.975 * len(bs)) - 1]), shares(rows, keys)


def f_verdict(ci):
    return 'возникает' if ci[0] >= .5 else 'нет' if ci[1] <= .25 else 'частично'


# ---------- power gates (planted on the real lines) ----------

def plant_reset(units, lines, seed):
    """Every word after a drawing replaced by the first word of a random other line of the same page."""
    rng = random.Random(seed)
    starts = defaultdict(list)
    for l in lines:
        f = [w for s in l['segs'] for w in s]
        if f: starts[l['page']].append(f[0])
    return [dict(u, D=[(a, rng.choice(starts[u['page']])) for a, _ in u['D']]) for u in units]


def plant_keep(units, seed):
    """Every pair across a drawing replaced by an ordinary adjacent pair of the same line."""
    rng = random.Random(seed)
    return [dict(u, D=[rng.choice(u['W']) if u['W'] else d for d in u['D']]) for u in units]


def plant_rate(rows, place, src, seed):
    """Choices at `place` redrawn with the rate observed at `src`."""
    rate = shares(rows, (src,))[src][0]
    rng = random.Random(seed)
    return [(p, ps, rng.random() < rate) if ps == place else (p, ps, c) for p, ps, c in rows]


def gates(units, lines, st, en):
    ok = {}
    tab = score_table(lines)
    a = score_boot(plant_reset(units, lines, SEED + 10), tab, seed=SEED + 11)
    b = score_boot(plant_keep(units, SEED + 12), tab, seed=SEED + 13)
    ok['junction'] = j_verdict(a['R_D_ci']) == 'обрывается' and j_verdict(b['R_D_ci']) == 'сохраняется'
    print(f'GATE junction: planted reset R_D {a["R_D"]:+.2f} [{a["R_D_ci"][0]:+.2f}…{a["R_D_ci"][1]:+.2f}] '
          f'-> {j_verdict(a["R_D_ci"])}; planted continuation R_D {b["R_D"]:+.2f} '
          f'[{b["R_D_ci"][0]:+.2f}…{b["R_D_ci"][1]:+.2f}] -> {j_verdict(b["R_D_ci"])}; PASS={ok["junction"]}', flush=True)
    for name, rows, keys in (('start', st, ('start', 'after', 'mid')), ('end', en, ('end', 'before', 'mid'))):
        edge, betw, mid = keys
        x = norm_boot(plant_rate(rows, betw, edge, SEED + 20), keys, nboot=500)
        y = norm_boot(plant_rate(rows, betw, mid, SEED + 21), keys, nboot=500)
        ok[name] = f_verdict(x[1]) == 'возникает' and f_verdict(y[1]) == 'нет'
        print(f'GATE {name} form: planted edge rate N {x[0]:+.2f} [{x[1][0]:+.2f}…{x[1][1]:+.2f}] -> {f_verdict(x[1])}; '
              f'planted mid rate N {y[0]:+.2f} [{y[1][0]:+.2f}…{y[1][1]:+.2f}] -> {f_verdict(y[1])}; '
              f'PASS={ok[name]}', flush=True)
    return ok


def selftest():
    rng = random.Random(1)
    xs = [rng.randrange(5) for _ in range(800)]
    dep = [(x, x) for x in xs]
    ind = [(x, rng.randrange(5)) for x in xs]
    a, b = J(dep, rng, 50), J(ind, rng, 50)
    print(f'SELFTEST J: copied pairs {a:.3f} bits (need ~log2 5 = 2.32), independent {b:+.4f} (need |x| < 0.01)')
    ok = abs(a - math.log2(5)) < .05 and abs(b) < .01
    print('SELFTEST', 'passed' if ok else 'FAILED')
    return ok


def main():
    if not selftest(): sys.exit(1)
    lines = load()
    units = break_units(lines)
    pages = {u['page'] for u in units}
    st, en = places(lines, pages)
    print(f'строк с разрывом рисунком {len(units)}, разрывов {sum(len(u["D"]) for u in units)}, страниц {len(pages)}; '
          f'пар через перенос строки {sum(1 for u in units if u["L"])}')
    print('объёмы, мера начала:', {k: v[1] for k, v in shares(st, ('start', 'after', 'mid')).items()},
          '; мера конца:', {k: v[1] for k, v in shares(en, ('end', 'before', 'mid')).items()})
    g = gates(units, lines, st, en)
    if '--real' not in sys.argv:
        print('STOP: gates only'); return
    s = score_boot(units, score_table(lines))
    print(f'\nСТЫК (главная мера, выигрыш предсказания первого знака): через рисунок {s["S_D"]:+.4f}, '
          f'внутри тех же строк {s["S_W"]:+.4f}, через перенос {s["S_L"]:+.4f} бита на пару')
    print(f'   R_D = {s["R_D"]:+.2f} [{s["R_D_ci"][0]:+.2f}…{s["R_D_ci"][1]:+.2f}] -> '
          f'{j_verdict(s["R_D_ci"]) if g["junction"] else "без вердикта (ворота)"}')
    print(f'   R_L = {s["R_L"]:+.2f} [{s["R_L_ci"][0]:+.2f}…{s["R_L_ci"][1]:+.2f}] (контроль: перенос строки)')
    r = junction_boot(units)
    print(f'\nописательно, взаимная информация: J через рисунок {r["J_D"]:+.4f}, внутри тех же строк {r["J_W"]:+.4f}, через перенос {r["J_L"]:+.4f} бита')
    print(f'   R_D = {r["R_D"]:+.2f} [{r["R_D_ci"][0]:+.2f}…{r["R_D_ci"][1]:+.2f}], '
          f'R_L = {r["R_L"]:+.2f} [{r["R_L_ci"][0]:+.2f}…{r["R_L_ci"][1]:+.2f}] (без вердикта: мера не прошла ворота)')
    for name, rows, keys in (('ФОРМА НАЧАЛА после рисунка (y-/d- на основе ch/sh)', st, ('start', 'after', 'mid')),
                             ('ФОРМА КОНЦА перед рисунком (-m среди -m/-r/-l)', en, ('end', 'before', 'mid'))):
        n, ci, s = norm_boot(rows, keys)
        key = 'start' if keys[0] == 'start' else 'end'
        print(f'\n{name}: ' + '; '.join(f'{k} {100 * v[0]:.1f} % ({v[1]})' for k, v in s.items()))
        print(f'   N = {n:+.2f} [{ci[0]:+.2f}…{ci[1]:+.2f}] -> {f_verdict(ci) if g[key] else "без вердикта (ворота)"}')


if __name__ == '__main__':
    main()
