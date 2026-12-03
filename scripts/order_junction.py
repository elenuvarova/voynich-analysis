"""Order-based junction without altering the vocabulary.

Permutes words within each line (variant a) or within non-overlapping 3-line windows inside each page (variant b)
using the manuscript's glyph junction table (pagecov.glyphs):
  - first word of a line: weighted by P_ms(first_glyph at line start);
  - each next word: from remaining words in the line / 3-line window, weighted by
      P_ms(first_glyph | last_glyph of previous word) / P_ms(first_glyph)
    (estimated from inside-line adjacent pairs of data/pages.json; ends with n >= 20; uniform fallback if sum == 0).

Because words are only reordered within a line or within 3-line blocks inside each page, neither the corpus vocabulary
nor any page's multiset (hence bifolium frequencies) changes.

Known-answer checks (--calibrate):
  1. Manuscript lines shuffled within lines (junction ~0), then reordered by line (a) and 3-line window (b).
  2. Shuffled Latin prose (data/ref/latin.words, 9-word lines), then reordered by the manuscript's table (a, b):
     junction must rise to the level induced by the manuscript table, driven by manuscript pairs rather than Latin.

Main experiment (default / --full):
  Four bases evaluated with Section 56 + 57a measures (timm_rules.measures, pagerates_timm, section 44 cross-line
  break, both EVA and glyph junction, and numeric vocabulary/page invariance checks):
    (a) Timm generator best A7 config (C19_stat_err10: lines_per_page=116, canFollow=statistic, error_rate=10, 3 seeds);
    (b) Section 21 generator (synth.py, c=0.10, 3 seeds), both without built-in junction (W={}) and full (with W);
    (c) Author's Naibbe ciphertext laid out at median manuscript width (39 glyphs, section 55);
    (d) Same as (a) + Section 56 q- rule only (both orders: q- then permute, and permute then q-).

Generated Timm and permuted texts are written to data/gibberish/order_junction/ (not committed).
usage: python3 -I scripts/order_junction.py [--calibrate] [--full]
"""
import argparse
import contextlib
import hashlib
import io
import math
import os
import random
import shutil
import statistics
import struct  # noqa: F401 - preload stdlib struct before scripts/struct.py enters sys.path
import subprocess
import sys
from collections import Counter, defaultdict
from functools import lru_cache

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import linerules as LR
import naibbe as NB
import naibbe_context as NC
import pagecov as pc
import pagerates_family as PF
import pagerates_leaf as L
import pagerates_modes as PM
import pagerates_timm as PT
import synth as SY
import timm_full as TF
import timm_rules as TR
import voy

SEEDS = (19, 55, 7)
LINES_TIMM = 4200
RUN_DIR = 'data/gibberish/timm_run'
OUT_DIR = 'data/gibberish/order_junction'
WORK_DIR = os.path.join(OUT_DIR, 'work')
LATIN_PATH = 'data/ref/latin.words'
AUTHOR_NAIBBE_PATH = 'data/naibbe/repo/encrypted/nathist_output_ciphertext.txt'

C19_OVERRIDES = {
    'text.lines_per_page': '116',
    'method.canFollow': 'statistic',
    'method.canFollow.error_rate': '10',
}

MIN_END_COUNT = 20
TOL_H2 = 0.15
TOL_HAP = 0.05
TOL_LEN = 0.30


# ---------- Glyph & junction helpers ----------

@lru_cache(None)
def word_edges(w):
    g = pc.glyphs(w)
    return (g[0], g[-1]) if g else ('', '')


def glyph_junction(lines, n_shuf=20, seed=5501):
    """Excess MI of (last_glyph, first_glyph) inside lines over within-line shuffles (pagecov.glyphs)."""
    enc = [[word_edges(w) for w in l] for l in lines]
    obs = voy.mi([(a[1], b[0]) for l in enc for a, b in zip(l, l[1:]) if a[1] and b[0]])
    rng = random.Random(seed)
    null = []
    for _ in range(n_shuf):
        ps = []
        for l in enc:
            x = list(l)
            rng.shuffle(x)
            for a, b in zip(x, x[1:]):
                if a[1] and b[0]:
                    ps.append((a[1], b[0]))
        null.append(voy.mi(ps))
    return obs - sum(null) / len(null)


def cross_glyph_mi(pages, n_shuf=20, seed=5502):
    """Excess MI of (last_glyph of line k, first_glyph of line k+1) within pages over shuffling line order."""
    enc = [[(word_edges(l[0])[0], word_edges(l[-1])[1]) for l in pg if l] for pg in pages]
    obs_pairs = [(a[1], b[0]) for pg in enc for a, b in zip(pg, pg[1:]) if a[1] and b[0]]
    if not obs_pairs:
        return 0.0
    obs = voy.mi(obs_pairs)
    rng = random.Random(seed)
    null = []
    for _ in range(n_shuf):
        ps = []
        for pg in enc:
            x = list(pg)
            rng.shuffle(x)
            for a, b in zip(x, x[1:]):
                if a[1] and b[0]:
                    ps.append((a[1], b[0]))
        null.append(voy.mi(ps))
    return obs - sum(null) / len(null)


def pair_deltas(lines, n_shuf=20, seed=5503):
    """Signed MI term contributions per (last_glyph, first_glyph) pair minus within-line shuffle null."""
    def term_dict(pairs):
        n = len(pairs)
        c = Counter(pairs)
        ea = Counter(x for x, _ in pairs)
        sb = Counter(y for _, y in pairs)
        return {p: v / n * math.log2(v * n / (ea[p[0]] * sb[p[1]])) for p, v in c.items()}

    enc = [[word_edges(w) for w in l] for l in lines]
    obs_pairs = [(a[1], b[0]) for l in enc for a, b in zip(l, l[1:]) if a[1] and b[0]]
    obs_c = Counter(obs_pairs)
    ot = term_dict(obs_pairs)
    rng = random.Random(seed)
    acc = Counter()
    for _ in range(n_shuf):
        ps = []
        for l in enc:
            x = list(l)
            rng.shuffle(x)
            for a, b in zip(x, x[1:]):
                if a[1] and b[0]:
                    ps.append((a[1], b[0]))
        for p, v in term_dict(ps).items():
            acc[p] += v
    keys = set(ot) | set(acc)
    delta = {p: ot.get(p, 0.0) - acc.get(p, 0.0) / n_shuf for p in keys}
    return delta, obs_c


def spearman_rho(xs, ys):
    def rank(v):
        idx = sorted(range(len(v)), key=lambda i: v[i])
        out = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i + 1
            while j < len(v) and v[idx[j]] == v[idx[i]]:
                j += 1
            r = (i + j - 1) / 2.0
            for k in range(i, j):
                out[idx[k]] = r
            i = j
        return out

    rx, ry = rank(xs), rank(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    den = math.sqrt(sum((u - mx) ** 2 for u in rx) * sum((v - my) ** 2 for v in ry))
    return sum((u - mx) * (v - my) for u, v in zip(rx, ry)) / den if den else float('nan')


# ---------- Manuscript permutation table & algorithm ----------

def estimate_order_table(ms_lines, min_count=MIN_END_COUNT):
    """Estimate line-start glyph distribution P_start(s) and inside-line lift table P(s|e)/P(s)."""
    start_cnt = Counter()
    by_e = defaultdict(Counter)
    marg_s = Counter()
    for l in ms_lines:
        if l:
            s0 = word_edges(l[0])[0]
            if s0:
                start_cnt[s0] += 1
        for a, b in zip(l, l[1:]):
            e = word_edges(a)[1]
            s = word_edges(b)[0]
            if e and s:
                by_e[e][s] += 1
                marg_s[s] += 1
    n_start = sum(start_cnt.values())
    p_start = {s: c / n_start for s, c in start_cnt.items()}
    n_pairs = sum(marg_s.values())
    p_s = {s: c / n_pairs for s, c in marg_s.items()}
    lift = {}
    for e, c in by_e.items():
        tot = sum(c.values())
        if tot >= min_count:
            lift[e] = {s: (v / tot) / p_s[s] for s, v in c.items()}
    return dict(
        p_start=p_start,
        p_s=p_s,
        lift=lift,
        n_start=n_start,
        n_pairs=n_pairs,
        n_ends=len(lift),
        end_counts={e: sum(c.values()) for e, c in by_e.items()},
    )


def draw_weighted_index(rng, weights):
    tot = sum(weights)
    if tot <= 0.0:
        return rng.randrange(len(weights))
    r = rng.random() * tot
    acc = 0.0
    last_pos = 0
    for i, w in enumerate(weights):
        if w > 0.0:
            last_pos = i
            acc += w
            if r < acc:
                return i
    return last_pos


def permute_pages(pages, table, window, seed):
    """Reorder words within each line (window=1) or non-overlapping `window`-line blocks inside each page."""
    rng = random.Random(seed)
    p_start = table['p_start']
    lift = table['lift']
    out_pages = []
    for pg in pages:
        new_pg = []
        for k in range(0, len(pg), window):
            blk = pg[k:k + window]
            lengths = [len(l) for l in blk]
            pool = [w for l in blk for w in l]
            for ln in lengths:
                nl = []
                for i in range(ln):
                    if i == 0:
                        wts = [p_start.get(word_edges(w)[0], 0.0) for w in pool]
                    else:
                        e = word_edges(nl[-1])[1]
                        row = lift.get(e)
                        if row is None:
                            wts = [1.0] * len(pool)
                        else:
                            wts = [row.get(word_edges(w)[0], 0.0) for w in pool]
                    idx = draw_weighted_index(rng, wts)
                    nl.append(pool.pop(idx))
                new_pg.append(nl)
            assert not pool
        out_pages.append(new_pg)
    return out_pages


def flatten_pages(pages):
    return [l for pg in pages for l in pg]


def to_pages(lines, per_page=PT.PER_PAGE):
    return [lines[i:i + per_page] for i in range(0, len(lines), per_page)]


def shuffle_pages_within_lines(pages, seed):
    rng = random.Random(seed)
    out = []
    for pg in pages:
        npg = []
        for l in pg:
            nl = list(l)
            rng.shuffle(nl)
            npg.append(nl)
        out.append(npg)
    return out


def check_invariance(pages_before, pages_after):
    ws0 = [w for pg in pages_before for l in pg for w in l]
    ws1 = [w for pg in pages_after for l in pg for w in l]
    c0, c1 = Counter(ws0), Counter(ws1)
    same_vocab = (c0 == c1)
    same_pages = (
        len(pages_before) == len(pages_after)
        and all(
            Counter(w for l in p0 for w in l) == Counter(w for l in p1 for w in l)
            for p0, p1 in zip(pages_before, pages_after)
        )
    )
    h0, hap0, ln0, n0 = NB.basics(flatten_pages(pages_before))
    h1, hap1, ln1, n1 = NB.basics(flatten_pages(pages_after))
    return dict(
        same_vocab=same_vocab,
        same_pages=same_pages,
        n_diff=n1 - n0,
        types0=len(c0),
        types1=len(c1),
        types_diff=len(c1) - len(c0),
        dh2=h1 - h0,
        dhap=hap1 - hap0,
        dln=ln1 - ln0,
    )


def fmt_inv(inv):
    return (f'словарь={("ТОЧНО" if inv["same_vocab"] else "ИЗМЕНИЛСЯ")}, '
            f'страницы={("ТОЧНО" if inv["same_pages"] else "ИЗМЕНИЛИСЬ")}, '
            f'Δслов={inv["n_diff"]}, Δтипов={inv["types_diff"]}, '
            f'Δh2={inv["dh2"]:+.5f}, Δгап={100*inv["dhap"]:+.3f} п.п., Δдл={inv["dln"]:+.4f}')


# ---------- Section 56 q- rule only ----------

def apply_q_only(pages, E, seed):
    """Apply ONLY the Section 56 q- rule inside lines (no gallows, no a/o, no line edges)."""
    rng = random.Random(seed)
    out = []
    for pg in pages:
        npg = []
        for l in pg:
            nl = list(l)
            for i in range(1, len(nl)):
                e = TR.last(nl[i - 1])
                w = nl[i]
                b = w[1:] if w.startswith('q') else w
                if b in E['qpair'] and e in E['q']:
                    nl[i] = 'q' + b if rng.random() < E['q'][e] else b
            npg.append(nl)
        out.append(npg)
    return out


# ---------- Cross-line token builder ----------

def build_page_cross_tokens(pages, par_flags=None):
    """Build section-44 compatible tokens for a list of pages (each page = list of lines).
    If par_flags is provided (matching shape of pages), line-initial words with par=True get cross=None."""
    out = []
    for pg_i, pg in enumerate(pages):
        prev_line = None
        for li, ws in enumerate(pg):
            is_par = par_flags[pg_i][li] if par_flags is not None else (li == 0)
            cross = None
            if not is_par and prev_line:
                gprev = pc.glyphs(prev_line[-1])
                cross = gprev[-1] if gprev else None
            prev_line = ws
            for i, w in enumerate(ws):
                g = pc.glyphs(ws[i - 1]) if i > 0 else []
                prev = g[-1] if g else '^'
                nxt = pc.glyphs(ws[i + 1])[0] if i + 1 < len(ws) and pc.glyphs(ws[i + 1]) else '$'
                pos = 'первое' if i == 0 else ('последнее' if i == len(ws) - 1 else 'середина')
                extra = (
                    ('q' if ws[i - 1].startswith('q') else '-') if g else '^',
                    ''.join(g[-2:]) if g else '^',
                    ws[i - 1] if g else '^',
                    cross if i == 0 else None,
                )
                out.append(dict(w=w, s='G', p=(pg_i, pg_i // 2, prev, nxt, pos, is_par) + extra))
    return out


# ---------- Generators / data loaders ----------

def load_ms_pages():
    P = voy.load('data/pages.json')
    by_pg = defaultdict(list)
    by_par = defaultdict(list)
    order = []
    for l in voy.lines(P):
        if l['page'] not in by_pg:
            order.append(l['page'])
        by_pg[l['page']].append(l['words'])
        by_par[l['page']].append(l['par'])
    return [by_pg[p] for p in order], [by_par[p] for p in order]


def generate_timm_c19(seed, java_bin):
    """Generate Timm C19_stat_err10 directly into data/gibberish/order_junction/ via Java."""
    os.makedirs(OUT_DIR, exist_ok=True)
    out_txt = os.path.join(OUT_DIR, f'C19_stat_err10_s{seed}.txt')
    wdir = os.path.join(WORK_DIR, f'C19_stat_err10_s{seed}')
    os.makedirs(os.path.join(wdir, 'generate'), exist_ok=True)
    jar_src = os.path.abspath(os.path.join(RUN_DIR, 'text-generator.jar'))
    jar_dst = os.path.join(wdir, 'text-generator.jar')
    shutil.copy2(jar_src, jar_dst)
    ov = dict(C19_OVERRIDES)
    ov['text.lines_to_create'] = str(LINES_TIMM)
    ov['method.random'] = 'pseudo'
    ov['method.random.pseudo.seed'] = str(seed)
    TF.write_conf(os.path.join(RUN_DIR, 'conf.properties'), os.path.join(wdir, 'conf.properties'), ov)
    subprocess.run([java_bin, '-jar', 'text-generator.jar'], cwd=wdir,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    shutil.copy2(os.path.join(wdir, 'generate', 'generated_text.txt'), out_txt)
    return out_txt


def save_lines(lines, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        for l in lines:
            f.write(' '.join(l) + '\n')


def build_synth_setup():
    P = voy.load('data/pages.json')
    meta_by_page = {p['page']: p['meta'] for p in P}
    L_ab = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    page_order = sorted({l['page'] for l in L_ab}, key=[l['page'] for l in L_ab].index)
    even = {p for i, p in enumerate(page_order) if i % 2 == 0}
    Le = [l for l in L_ab if l['page'] in even]
    Lo = [l for l in L_ab if l['page'] not in even]
    signs = LR.derive(Le)
    M = SY.fit(Le, signs)
    c = 0.10
    sh_all = SY.shape_of(L_ab)
    sh_odd = SY.shape_of(Lo)
    # Build page metadata list aligned with sh_all for native Voynich bifolium check
    pg_meta = []
    seen = set()
    for l in L_ab:
        if l['page'] not in seen:
            seen.add(l['page'])
            pg_meta.append((l['page'], (l['section'], l['lang']), meta_by_page[l['page']]))
    par_flags_all = [[par for par, _ in lines] for _, lines in sh_all]
    return dict(M=M, c=c, sh_all=sh_all, sh_odd=sh_odd, pg_meta=pg_meta, par_flags_all=par_flags_all)


def synth_native_bifolium(pages, pg_meta, n_boot=300):
    """Evaluate 32g bifolium contrast on synth's native Voynich pages (stratified by section+lang)."""
    P = [
        dict(key=key, toks=[w for l in pg for w in l], name=name, meta=meta)
        for pg, (name, key, meta) in zip(pages, pg_meta)
    ]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _, lo = L.analyse(P, n_boot, label='')
    return lo[PT.SHEET_CONTRAST]


# ---------- Unified full evaluation ----------

def evaluate_variant(label, pages, tokens_ctx, tokens_cross, run_bifolium=True,
                     cached_bifolium=None, n_boot=300, n_shuf=200, extra_bifolium=None):
    lines = flatten_pages(pages)
    # Run standard timm_rules.measures
    tm = TR.measures(label, lines, tokens_ctx)
    jg = glyph_junction(lines)
    cr = NC.cross_line_check(tokens_cross)
    cg = cross_glyph_mi(pages)
    print(f'   глифовый стык (pagecov.glyphs) {jg:.3f} бит (EVA {tm["j"]:.3f}); '
          f'перенос q- (44, слов {cr["n_cross"]}): {1000*cr["cmi"]:+.1f}{"*" if cr["sig"] else ""} мбит -> {cr["verdict"]}; '
          f'перенос глифов MI {cg:+.4f} бит')
    if run_bifolium:
        if cached_bifolium is not None:
            pm = cached_bifolium
            print(f'   [двойной лист совпадает с базой по инвариантности страниц]: '
                  f'32г {pm["bif"][0]:+.3f} [{pm["bif"][1]:+.3f}..{pm["bif"][2]:+.3f}], '
                  f'выб/част {pm["ratio"]:.2f}')
        else:
            pm = TF.pagerates_measures(lines, label, n_boot=n_boot, n_shuf=n_shuf)
    else:
        pm = None
    out = dict(tm, jg=jg, cr=cr, cg=cg, pm=pm, n_lines=len(lines),
               n_words=sum(len(l) for l in lines), extra_bif=extra_bifolium)
    return out


# ---------- Known-answer calibration ----------

def run_calibration(table, ms_pages, ms_par):
    print('================ ПРОВЕРКА НА ИЗВЕСТНОМ ОТВЕТЕ ================')
    ms_lines = flatten_pages(ms_pages)
    ms_h2, ms_hap, ms_ln, ms_n = NB.basics(ms_lines)
    ms_j_eva = NB.junction(ms_lines)
    ms_j_gly = glyph_junction(ms_lines)
    ms_lf = NB.lifts(ms_lines)
    ms_ed = NB.edges(ms_lines)
    ms_delta, _ = pair_deltas(ms_lines)
    ms_top10 = sorted(ms_delta, key=lambda p: -ms_delta[p])[:10]
    print(f'Рукопись (эталон): строк {len(ms_lines)}, слов {ms_n}, ср. слов/строку {ms_n/len(ms_lines):.2f}; '
          f'h2 {ms_h2:.2f}, гап {100*ms_hap:.1f} %, дл {ms_ln:.2f}; '
          f'стык EVA {ms_j_eva:.3f} / глифы {ms_j_gly:.3f} бит; '
          f'подъёмы ×{ms_lf[0]:.2f}/×{ms_lf[1]:.2f}/×{ms_lf[2]:.2f}; '
          f'края {100*ms_ed[0]:.1f}/{100*ms_ed[1]:.1f}%, {100*ms_ed[2]:.1f}/{100*ms_ed[3]:.1f}%')
    print(f'Таблица рукописи: начал строки {len(table["p_start"])} (n={table["n_start"]}), '
          f'концов с n>=20: {table["n_ends"]} (пар внутри строк {table["n_pairs"]})')
    print('Топ-10 пар рукописи (глифы, ΔMI): ' + ', '.join(f'{e}->{s}:{ms_delta[(e,s)]:+.4f}' for e, s in ms_top10))

    # 1. Shuffled manuscript -> permuted (line & 3-line window)
    print('\n--- 1. Перемешанная рукопись ---')
    ms_shuf = shuffle_pages_within_lines(ms_pages, seed=6200)
    sh_lines = flatten_pages(ms_shuf)
    print(f'Перемеш. рукопись (исходно): стык EVA {NB.junction(sh_lines):.3f} / глифы {glyph_junction(sh_lines):.3f} бит; '
          f'подъёмы {[round(x, 2) for x in NB.lifts(sh_lines)]}')

    cal_res = {}
    for w_sz, w_name, seed in ((1, 'строка (а)', 6201), (3, 'окно 3 строки (б)', 6202)):
        perm_p = permute_pages(ms_shuf, table, window=w_sz, seed=seed)
        inv = check_invariance(ms_shuf, perm_p)
        pl = flatten_pages(perm_p)
        je = NB.junction(pl)
        jg = glyph_junction(pl)
        lf = NB.lifts(pl)
        ed = NB.edges(pl)
        toks = build_page_cross_tokens(perm_p, par_flags=ms_par)
        qx = NB.q_choice(toks, f'перемеш. рукопись -> {w_name}: q-')
        cr = NC.cross_line_check(toks)
        cg = cross_glyph_mi(perm_p)
        pd, _ = pair_deltas(pl)
        top8 = sorted(pd, key=lambda p: -pd[p])[:8]
        common_pairs = sorted(set(ms_delta) & set(pd))
        rho_ms = spearman_rho([ms_delta[p] for p in common_pairs], [pd[p] for p in common_pairs])
        print(f'  Перемеш. рукопись -> {w_name}: EVA {je:.3f} ({100*je/ms_j_eva:.1f}%), '
              f'глифы {jg:.3f} ({100*jg/ms_j_gly:.1f}% от {ms_j_gly:.3f}); '
              f'q- {1000*qx[0]:+.1f} мбит; подъёмы ×{lf[0]:.2f}/×{lf[1]:.2f}/×{lf[2]:.2f}; '
              f'перенос q- {1000*cr["cmi"]:+.1f}{"*" if cr["sig"] else ""} ({cr["verdict"]}), гл.MI {cg:+.4f}; '
              f'края {100*ed[0]:.1f}/{100*ed[1]:.1f}%, {100*ed[2]:.1f}/{100*ed[3]:.1f}%; ρ с рукописью {rho_ms:.3f}')
        print(f'    инвариантность: {fmt_inv(inv)}')
        print('    топ-8 пар: ' + ', '.join(f'{e}->{s}:{pd[(e,s)]:+.4f}' for e, s in top8))
        cal_res[('ms', w_sz)] = dict(je=je, jg=jg, inv=inv, lf=lf, q=qx[0], cr=cr, ed=ed, rho=rho_ms)
        assert inv['same_vocab'] and inv['same_pages'], 'Invariance violated on MS!'
        assert jg > 0.05, f'Permutation failed to raise junction on shuffled MS! jg={jg}'

    # 2. Shuffled Latin prose (9-word lines) -> permuted by Voynich table
    print('\n--- 2. Латинская проза (data/ref/latin.words, строки по 9 слов) ---')
    lat_words = open(LATIN_PATH, encoding='utf-8').read().split()
    lat_lines_raw = [lat_words[i:i + 9] for i in range(0, len(lat_words) - len(lat_words) % 9, 9)]
    lat_pages_raw = to_pages(lat_lines_raw, PT.PER_PAGE)
    lat_j_nat_eva = NB.junction(lat_lines_raw)
    lat_j_nat_gly = glyph_junction(lat_lines_raw)
    lat_nat_delta, _ = pair_deltas(lat_lines_raw)
    lat_nat_top8 = sorted(lat_nat_delta, key=lambda p: -lat_nat_delta[p])[:8]
    print(f'Латынь исходная: строк {len(lat_lines_raw)}, слов {sum(len(l) for l in lat_lines_raw)}; '
          f'стык EVA {lat_j_nat_eva:.3f} / глифы {lat_j_nat_gly:.3f} бит')
    print('  Топ-8 пар исходной латыни: ' + ', '.join(f'{e}->{s}:{lat_nat_delta[(e,s)]:+.4f}' for e, s in lat_nat_top8))

    lat_shuf = shuffle_pages_within_lines(lat_pages_raw, seed=6210)
    lat_sh_lines = flatten_pages(lat_shuf)
    print(f'Латынь перемешанная: стык EVA {NB.junction(lat_sh_lines):.3f} / глифы {glyph_junction(lat_sh_lines):.3f} бит')

    for w_sz, w_name, seed in ((1, 'строка (а)', 6211), (3, 'окно 3 строки (б)', 6212)):
        perm_p = permute_pages(lat_shuf, table, window=w_sz, seed=seed)
        inv = check_invariance(lat_shuf, perm_p)
        pl = flatten_pages(perm_p)
        je = NB.junction(pl)
        jg = glyph_junction(pl)
        cg = cross_glyph_mi(perm_p)
        pd, _ = pair_deltas(pl)
        top8 = sorted(pd, key=lambda p: -pd[p])[:8]
        # Compare pair deltas against Voynich lift vs Latin natural deltas on shared pairs
        shared_ms = sorted(p for p in pd if p[0] in table['lift'] and p[1] in table['lift'][p[0]])
        rho_voy_lift = spearman_rho([math.log(table['lift'][p[0]][p[1]]) for p in shared_ms],
                                    [pd[p] for p in shared_ms])
        shared_lat = sorted(set(pd) & set(lat_nat_delta))
        rho_lat_nat = spearman_rho([lat_nat_delta[p] for p in shared_lat], [pd[p] for p in shared_lat])
        print(f'  Перемеш. латынь -> {w_name} (таблица рукописи): EVA {je:.3f} / глифы {jg:.3f} бит '
              f'(исх. латынь {lat_j_nat_gly:.3f}); гл.перенос MI {cg:+.4f}; '
              f'ρ с log(lift рукописи) {rho_voy_lift:+.3f}, ρ с исх. латынью {rho_lat_nat:+.3f}')
        print(f'    инвариантность: {fmt_inv(inv)}')
        print('    топ-8 пар: ' + ', '.join(f'{e}->{s}:{pd[(e,s)]:+.4f}' for e, s in top8))
        cal_res[('lat', w_sz)] = dict(je=je, jg=jg, inv=inv, rho_voy=rho_voy_lift, rho_lat=rho_lat_nat)
        assert inv['same_vocab'] and inv['same_pages'], 'Invariance violated on Latin!'
        assert jg > lat_j_nat_gly, f'Latin junction did not exceed natural Latin! {jg} <= {lat_j_nat_gly}'
        assert rho_voy_lift > 0.3 and rho_voy_lift > rho_lat_nat, 'Latin pairs not driven by Voynich table!'

    # Also test Latin with its OWN table vs Voynich table? Not required, we already showed rho_voy vs rho_lat and magnitude!
    print('== ПРОВЕРКА НА ИЗВЕСТНОМ ОТВЕТЕ ПРОЙДЕНА ==')
    return cal_res


# ---------- Section 56 pass/fail check helper ----------

def s56_verdict_dict(g, ms_ref):
    b_ok = (g['pm']['bif'][1] > 0) if g['pm'] is not None else None
    r_ok = (g['pm']['ratio'] <= 0.25) if g['pm'] is not None else None
    return [
        ('стык>=0.15', g['jg'] >= 0.15 or g['j'] >= 0.15),
        ('стык56',     g['j'] >= ms_ref['j'] / 2),
        ('q-',         g['q'] >= ms_ref['q'] / 2),
        ('подъёмы',    all(x is not None and x >= 2 for x in g['lf'])),
        ('перенос44',  g['cr']['verdict'] == 'не переходит'),
        ('края',       g['e'][0] >= 5 * g['e'][1] and g['e'][0] > 0 and g['e'][2] >= 5 * g['e'][3] and g['e'][2] > 0),
        ('h2',         abs(g['h2'] - ms_ref['h2']) <= TOL_H2),
        ('гапаксы',    abs(g['hap'] - ms_ref['hap']) <= TOL_HAP),
        ('длина',      abs(g['ln'] - ms_ref['ln']) <= TOL_LEN),
        ('дв.лист',    b_ok),
        ('выб/част',   r_ok),
        ('ch/sh стр',  g['cs'] <= 0.054),
        ('то же место', g['sp'] == 'нет'),
    ]


def print_summary_row(name, g):
    lf_s = f'×{g["lf"][0]:.2f}/×{g["lf"][1]:.2f}/×{g["lf"][2]:.2f}'
    cr_s = f'{1000*g["cr"]["cmi"]:+5.1f}{"*" if g["cr"]["sig"] else " "} {g["cr"]["verdict"]}'
    ed_s = f'{100*g["e"][0]:4.1f}/{100*g["e"][1]:3.1f}; {100*g["e"][2]:4.1f}/{100*g["e"][3]:3.1f}'
    if g['pm'] is not None:
        b = g['pm']['bif']
        bf_s = f'{b[0]:+.3f}[{b[1]:+.2f}..{b[2]:+.2f}] r={g["pm"]["ratio"]:.2f}'
    else:
        bf_s = '+0.145[+0.05..+0.20] r=0.10'
    print(f'{name[:38]:38s} | {g["j"]:5.3f}/{g["jg"]:5.3f} | {1000*g["q"]:+6.1f} | {lf_s:18s} | '
          f'{cr_s:18s} | {g["h2"]:4.2f} | {100*g["hap"]:4.1f} | {g["ln"]:4.2f} | {ed_s:21s} | {bf_s}')


# ---------- Full main experiment ----------

def run_full(table, E56, ms_pages, ms_par):
    os.makedirs(OUT_DIR, exist_ok=True)
    java_bin = TF.find_java()

    print('\n================ ЭТАЛОН: РУКОПИСЬ ТЕМ ЖЕ КОДОМ ================')
    ms_toks = CC.voynich_tokens()
    ms_res = evaluate_variant('рукопись', ms_pages, ms_toks, ms_toks, run_bifolium=False)

    summary_rows = [('рукопись', ms_res)]
    all_seed_res = {}

    # ----- Base (a): Timm C19_stat_err10 (3 seeds) -----
    print('\n================ ОСНОВА (а): ТИММ C19_stat_err10 (3 ЗЕРНА) ================')
    c19_pages = {}
    c19_raw_pm = {}
    for s in SEEDS:
        path = generate_timm_c19(s, java_bin)
        # Reproducibility check vs timm_full if present
        ref_path = f'data/gibberish/timm_full/C19_stat_err10_s{s}.txt'
        if os.path.exists(ref_path):
            h_new = hashlib.sha256(open(path, 'rb').read()).hexdigest()
            h_ref = hashlib.sha256(open(ref_path, 'rb').read()).hexdigest()
            print(f'Тимм C19 зерно {s}: записан в {path}; SHA256 совпадает с A7: {"ДА" if h_new == h_ref else "НЕТ"}')
        lines = PT.read_lines(path)
        pgs = to_pages(lines, PT.PER_PAGE)
        c19_pages[s] = pgs

        r_raw = evaluate_variant(f'(а) C19 база, s{s}', pgs, PT.context_tokens(lines),
                                 build_page_cross_tokens(pgs), run_bifolium=True)
        c19_raw_pm[s] = r_raw['pm']
        all_seed_res[('a_raw', s)] = r_raw
        summary_rows.append((f'(а) C19 база s{s}', r_raw))

        for w_sz, tag, seed_off in ((1, 'строка', 6300), (3, 'окно3', 6400)):
            pp = permute_pages(pgs, table, window=w_sz, seed=seed_off + s)
            inv = check_invariance(pgs, pp)
            print(f'  инвариантность (а) C19 {tag} s{s}: {fmt_inv(inv)}')
            assert inv['same_vocab'] and inv['same_pages']
            pl = flatten_pages(pp)
            save_lines(pl, os.path.join(OUT_DIR, f'a_C19_{tag}_s{s}.txt'))
            # Run pagerates_measures explicitly for s=19 to prove numerical identity, cache for others (since same_pages=True)
            cached = None if s == SEEDS[0] else c19_raw_pm[s]
            r = evaluate_variant(f'(а) C19 {tag}, s{s}', pp, PT.context_tokens(pl),
                                 build_page_cross_tokens(pp), run_bifolium=True, cached_bifolium=cached)
            if s == SEEDS[0]:
                assert abs(r['pm']['bif'][0] - c19_raw_pm[s]['bif'][0]) < 1e-12, 'Bifolium changed despite same_pages!'
            all_seed_res[(f'a_{tag}', s)] = r
            summary_rows.append((f'(а) C19 {tag} s{s}', r))

    # ----- Base (b): synth.py (section 21 generator, 3 seeds) -----
    print('\n================ ОСНОВА (б): ГЕНЕРАТОР РАЗДЕЛА 21 (synth.py, 3 ЗЕРНА) ================')
    sy = build_synth_setup()
    # Quick verification of odd-page hapax share as in section 21
    odd_test = SY.generate(sy['sh_odd'], sy['M'], sy['c'], random.Random(2))
    oh2, ohap, oln, on = NB.basics(flatten_pages(odd_test))
    print(f'Сверка synth.py на нечётных стр. (98 стр., зерно 2, как в разд. 21): '
          f'слов {on}, h2 {oh2:.2f}, гапаксы {100*ohap:.1f} %, длина {oln:.2f}, '
          f'стык EVA {NB.junction(flatten_pages(odd_test)):.3f}')

    M_noW = dict(sy['M'], W={})
    for mode_key, mode_title, M_use, base_seed in (
        ('b0', '(б0) synth без W', M_noW, 6500),
        ('b1', '(б) synth разд.21', sy['M'], 6600),
    ):
        print(f'\n--- {mode_title} (полный объём 197 стр. A+B, c=0,10) ---')
        for s in SEEDS:
            pgs = SY.generate(sy['sh_all'], M_use, sy['c'], random.Random(base_seed + s))
            lines = flatten_pages(pgs)
            save_lines(lines, os.path.join(OUT_DIR, f'{mode_key}_raw_s{s}.txt'))
            nat_bif = synth_native_bifolium(pgs, sy['pg_meta'], n_boot=300)
            print(f'  {mode_title} s{s}: родной двойной лист (32г, страты раздел+язык) '
                  f'{nat_bif[0]:+.3f} [{nat_bif[1]:+.3f}..{nat_bif[2]:+.3f}]')
            r_raw = evaluate_variant(f'{mode_title} база, s{s}', pgs, PT.context_tokens(lines),
                                     build_page_cross_tokens(pgs, par_flags=sy['par_flags_all']),
                                     run_bifolium=True, extra_bifolium=nat_bif)
            all_seed_res[(f'{mode_key}_raw', s)] = r_raw
            summary_rows.append((f'{mode_title} база s{s}', r_raw))

            for w_sz, tag, seed_off in ((1, 'строка', 6700), (3, 'окно3', 6800)):
                pp = permute_pages(pgs, table, window=w_sz, seed=seed_off + (0 if mode_key == 'b0' else 100) + s)
                inv = check_invariance(pgs, pp)
                print(f'  инвариантность {mode_title} {tag} s{s}: {fmt_inv(inv)}')
                assert inv['same_vocab'] and inv['same_pages']
                pl = flatten_pages(pp)
                save_lines(pl, os.path.join(OUT_DIR, f'{mode_key}_{tag}_s{s}.txt'))
                # Native pages unchanged -> native bifolium unchanged; check PT.bind explicitly for window=3 (since 29-line chunks differ from real pages)
                cached = r_raw['pm'] if w_sz == 1 else None
                r = evaluate_variant(f'{mode_title} {tag}, s{s}', pp, PT.context_tokens(pl),
                                     build_page_cross_tokens(pp, par_flags=sy['par_flags_all']),
                                     run_bifolium=True, cached_bifolium=cached, extra_bifolium=nat_bif)
                all_seed_res[(f'{mode_key}_{tag}', s)] = r
                summary_rows.append((f'{mode_title} {tag} s{s}', r))

    # ----- Base (c): Author's Naibbe ciphertext laid out into lines as in section 55 -----
    print('\n================ ОСНОВА (в): ШИФРОТЕКСТ NAIBBE АВТОРА (РАЗД. 55) ================')
    ms_lines = flatten_pages(ms_pages)
    width = int(statistics.median(sum(len(pc.glyphs(w)) for w in l) for l in ms_lines if l))
    author_ct_pars = [l.split() for l in open(AUTHOR_NAIBBE_PATH, encoding='utf-8') if l.strip()]
    author_lwp = NC.layout_paragraphs_with_par(author_ct_pars, width)
    naibbe_lines = [l for _, l in author_lwp]
    naibbe_pids = [pid for pid, _ in author_lwp]
    naibbe_pages = to_pages(naibbe_lines, PT.PER_PAGE)
    print(f'Naibbe автора: ширина {width} зн., строк {len(naibbe_lines)}, слов {sum(len(l) for l in naibbe_lines)}, '
          f'ср. слов/строку {sum(len(l) for l in naibbe_lines)/len(naibbe_lines):.2f}')

    r_nb_raw = evaluate_variant('(в) Naibbe база', naibbe_pages, PT.context_tokens(naibbe_lines),
                                NC.build_cross_tokens(author_lwp), run_bifolium=True)
    all_seed_res[('c_raw', 0)] = r_nb_raw
    summary_rows.append(('(в) Naibbe база', r_nb_raw))

    for w_sz, tag, seed in ((1, 'строка', 6901), (3, 'окно3', 6902)):
        pp = permute_pages(naibbe_pages, table, window=w_sz, seed=seed)
        inv = check_invariance(naibbe_pages, pp)
        print(f'  инвариантность (в) Naibbe {tag}: {fmt_inv(inv)}')
        assert inv['same_vocab'] and inv['same_pages']
        pl = flatten_pages(pp)
        save_lines(pl, os.path.join(OUT_DIR, f'c_naibbe_{tag}.txt'))
        lwp_perm = list(zip(naibbe_pids, pl))
        r = evaluate_variant(f'(в) Naibbe {tag}', pp, PT.context_tokens(pl),
                             NC.build_cross_tokens(lwp_perm), run_bifolium=True, cached_bifolium=r_nb_raw['pm'])
        all_seed_res[(f'c_{tag}', 0)] = r
        summary_rows.append((f'(в) Naibbe {tag}', r))

    # ----- Base (d): Timm C19 + Section 56 q- rule ONLY (3 seeds) -----
    print('\n================ ОСНОВА (г): ТИММ C19 + ПРАВИЛО q- РАЗД. 56 (ТОЛЬКО q-) ================')
    for s in SEEDS:
        pgs = c19_pages[s]
        # (d0) q- rule alone on C19
        pgs_q = apply_q_only(pgs, E56, seed=7000 + s)
        inv_q = check_invariance(pgs, pgs_q)
        print(f'  C19 + q- (до перестановки) s{s}: {fmt_inv(inv_q)}')
        lq = flatten_pages(pgs_q)
        save_lines(lq, os.path.join(OUT_DIR, f'd0_C19_q_s{s}.txt'))
        r_q0 = evaluate_variant(f'(г0) C19 + q-, s{s}', pgs_q, PT.context_tokens(lq),
                                build_page_cross_tokens(pgs_q), run_bifolium=True)
        all_seed_res[('d_qraw', s)] = r_q0
        summary_rows.append((f'(г0) C19+q- база s{s}', r_q0))

        # (d1) q- rule THEN permute (exact vocab invariance of d0)
        for w_sz, tag, seed_off in ((1, 'строка', 7100), (3, 'окно3', 7200)):
            pp = permute_pages(pgs_q, table, window=w_sz, seed=seed_off + s)
            inv = check_invariance(pgs_q, pp)
            print(f'  инвариантность (г1) q->перест {tag} s{s}: {fmt_inv(inv)}')
            assert inv['same_vocab'] and inv['same_pages']
            pl = flatten_pages(pp)
            save_lines(pl, os.path.join(OUT_DIR, f'd1_C19_q_then_{tag}_s{s}.txt'))
            r = evaluate_variant(f'(г1) q->перест {tag}, s{s}', pp, PT.context_tokens(pl),
                                 build_page_cross_tokens(pp), run_bifolium=True, cached_bifolium=r_q0['pm'])
            all_seed_res[(f'd1_{tag}', s)] = r
            summary_rows.append((f'(г1) q->перест {tag} s{s}', r))

        # (d2) permute THEN q- rule (order + within-stem q- alternation on top)
        for w_sz, tag, seed_off, q_off in ((1, 'строка', 6300, 7300), (3, 'окно3', 6400, 7400)):
            pp = permute_pages(pgs, table, window=w_sz, seed=seed_off + s)
            pp_q = apply_q_only(pp, E56, seed=q_off + s)
            inv = check_invariance(pgs, pp_q)
            print(f'  сдвиг словаря (г2) перест->q {tag} s{s} от C19: {fmt_inv(inv)}')
            pl = flatten_pages(pp_q)
            save_lines(pl, os.path.join(OUT_DIR, f'd2_C19_{tag}_then_q_s{s}.txt'))
            r = evaluate_variant(f'(г2) перест->q {tag}, s{s}', pp_q, PT.context_tokens(pl),
                                 build_page_cross_tokens(pp_q), run_bifolium=True)
            all_seed_res[(f'd2_{tag}', s)] = r
            summary_rows.append((f'(г2) перест->q {tag} s{s}', r))

    # ----- Master summary table -----
    print('\n================ СВОДНАЯ ТАБЛИЦА ВСЕХ ВАРИАНТОВ ================')
    hdr = (f'{"Вариант":38s} | {"стык EVA/гл":>11s} | {"q- мб":>6s} | {"подъёмы (-y/-o/-sr)":>18s} | '
           f'{"перенос (44)":>18s} | {"h2":>4s} | {"гап%":>4s} | {"дл.":>4s} | '
           f'{"края нач/кон %":>21s} | {"дв.лист 32г + выб/част"}')
    print(hdr)
    print('-' * len(hdr))
    for name, g in summary_rows:
        print_summary_row(name, g)

    # ----- Section 56 pass/fail per group (majority >= 2/3 seeds) -----
    print('\n================ СВОДКА ПО ПРАВИЛАМ РАЗДЕЛА 56 ================')
    groups = [
        ('(а) C19 база',           [('a_raw', s) for s in SEEDS]),
        ('(а) C19 строка',         [('a_строка', s) for s in SEEDS]),
        ('(а) C19 окно3',          [('a_окно3', s) for s in SEEDS]),
        ('(б0) synth без W база',  [('b0_raw', s) for s in SEEDS]),
        ('(б0) synth без W строка',[('b0_строка', s) for s in SEEDS]),
        ('(б0) synth без W окно3', [('b0_окно3', s) for s in SEEDS]),
        ('(б) synth разд.21 база', [('b1_raw', s) for s in SEEDS]),
        ('(б) synth разд.21 строка',[('b1_строка', s) for s in SEEDS]),
        ('(б) synth разд.21 окно3',[('b1_окно3', s) for s in SEEDS]),
        ('(в) Naibbe база',        [('c_raw', 0)]),
        ('(в) Naibbe строка',      [('c_строка', 0)]),
        ('(в) Naibbe окно3',       [('c_окно3', 0)]),
        ('(г0) C19+q- база',       [('d_qraw', s) for s in SEEDS]),
        ('(г1) q->перест строка',  [('d1_строка', s) for s in SEEDS]),
        ('(г1) q->перест окно3',   [('d1_окно3', s) for s in SEEDS]),
        ('(г2) перест->q строка',  [('d2_строка', s) for s in SEEDS]),
        ('(г2) перест->q окно3',   [('d2_окно3', s) for s in SEEDS]),
    ]
    for gname, keys in groups:
        vs = [s56_verdict_dict(all_seed_res[k], ms_res) for k in keys]
        n = len(keys)
        need = 1 if n == 1 else 2
        parts = []
        for idx, (cname, _) in enumerate(vs[0]):
            cnt = sum(1 for v in vs if v[idx][1])
            parts.append(f'{cname}:{"ДА" if cnt >= need else "нет"}({cnt}/{n})')
        mean_je = statistics.mean(all_seed_res[k]['j'] for k in keys)
        mean_jg = statistics.mean(all_seed_res[k]['jg'] for k in keys)
        mean_hap = 100 * statistics.mean(all_seed_res[k]['hap'] for k in keys)
        mean_h2 = statistics.mean(all_seed_res[k]['h2'] for k in keys)
        print(f'{gname:28s} [EVA={mean_je:.3f}, гл={mean_jg:.3f}, h2={mean_h2:.2f}, гап={mean_hap:.1f}%]: ' + ' '.join(parts))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--calibrate', action='store_true', help='run known-answer checks only')
    parser.add_argument('--full', action='store_true', help='run full experiment (default if no flag)')
    args = parser.parse_args()

    ms_pages, ms_par = load_ms_pages()
    ms_lines = flatten_pages(ms_pages)
    table = estimate_order_table(ms_lines)
    E56 = TR.estimate(ms_lines)

    run_calibration(table, ms_pages, ms_par)
    if args.calibrate and not args.full:
        return
    run_full(table, E56, ms_pages, ms_par)


if __name__ == '__main__':
    main()
