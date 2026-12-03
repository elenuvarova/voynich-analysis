"""Timm self-citation generator: vocabulary parameter search (<=30 configs, 3 seeds) and full junction table.

Step 1 (--sweep): runs up to 30 conf.properties configurations (seeds 19, 55, 7; 4200 lines each) and selects the best
configuration strictly by the three vocabulary measures of Section 56 (h2, hapax share, mean word length; tolerances
0.15 bits, 5 pp, 0.30 glyphs) subject to keeping the bifolium link (32g, 'двойной лист − тетрадь, то же расстояние'
with 95 % CI lower bound > 0).

Step 2 (full junction table): on the best configuration, replaces the 3-pair junction rule of Section 56 with the full
conditional table P(start | last glyph of previous word) taken from the manuscript, redrawing a word's 1- or 2-glyph
start among the start-variants of its stem inside each line; line-start and line-end forms unchanged from timm_rules.py.
Includes a known-answer check on shuffled manuscript lines.

Step 3 (--eval, or default all-in-one): runs every Section 56 measure (timm_rules.measures and pagerates_timm 32g/36/37)
on (a) best configuration without rules, (b) best configuration + Section 56 rules, (c) best configuration + full
junction table, alongside the manuscript measured by the same code.

usage: python3 -I scripts/timm_full.py [--sweep] [--eval CFG] [--all]"""
import concurrent.futures
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import contextlib
import io
import os
import random
import shutil
import subprocess
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import naibbe as NB
import pagecov as pc
import pagerates_family as PF
import pagerates_leaf as L
import pagerates_modes as PM
import pagerates_timm as PT
import timm_rules as TR

SEEDS = (19, 55, 7)
LINES = 4200
RUN_DIR = 'data/gibberish/timm_run'
OUT_DIR = 'data/gibberish/timm_full'
WORK_DIR = 'data/gibberish/timm_full/work'

TOL_H2 = 0.15
TOL_HAP = 0.05
TOL_LEN = 0.30

# Stage 1: 18 broad configurations covering conf.properties axes (all lines_per_page=116 unless stated).
# Remaining slots (up to 30 total) are reserved for Stage 2 targeted refinement around the Stage 1 front-runners.
CONFIGS = [
    # --- Baselines across canFollow modes ---
    ('C01_voynich_def',     {'text.lines_per_page': '116', 'method.canFollow': 'voynich'}),
    ('C02_curveline_def',   {'text.lines_per_page': '116', 'method.canFollow': 'curveline'}),
    ('C03_statistic_def',   {'text.lines_per_page': '116', 'method.canFollow': 'statistic'}),
    ('C04_none_def',        {'text.lines_per_page': '116', 'method.canFollow': 'none'}),
    # --- canFollow error_rate ---
    ('C05_curve_err5',      {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.canFollow.error_rate': '5'}),
    ('C06_curve_err10',     {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.canFollow.error_rate': '10'}),
    ('C07_stat_err5',       {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.canFollow.error_rate': '5'}),
    ('C08_voy_err10',       {'text.lines_per_page': '116', 'method.canFollow': 'voynich',
                             'method.canFollow.error_rate': '10'}),
    # --- Morph probabilities (add_remove, combine_split; replace = 100 - ar - cs >= 20) ---
    ('C09_curve_ar40_cs40', {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.add_remove.probability': '40',
                             'method.morph.combine_split.probability': '40',
                             'method.morph.replace.probability': '20'}),
    ('C10_curve_ar10_cs10', {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.add_remove.probability': '10',
                             'method.morph.combine_split.probability': '10',
                             'method.morph.replace.probability': '80'}),
    ('C11_curve_ar60_cs20', {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.add_remove.probability': '60',
                             'method.morph.combine_split.probability': '20',
                             'method.morph.replace.probability': '20'}),
    ('C12_curve_ar20_cs60', {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.add_remove.probability': '20',
                             'method.morph.combine_split.probability': '60',
                             'method.morph.replace.probability': '20'}),
    # --- Dismiss probability of combined words (controls word length & hapaxes) ---
    ('C13_curve_dism0',     {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C14_curve_dism80',    {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.combined.dismiss_as_source_probability': '80'}),
    # --- Suggestions, word-final substitutions, reuse_last, same_position ---
    ('C15_curve_nosug',     {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.suggestions': 'none', 'method.suggestions.probability': '0'}),
    ('C16_stat_nosug',      {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.suggestions': 'none', 'method.suggestions.probability': '0'}),
    ('C17_curve_nowfs_r0',  {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.morph.use_word_final_substitutions': 'false',
                             'method.morph.reuse_last.probability': '0'}),
    ('C18_curve_sp0_rep1',  {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.sourceChooser.same_position_probability': '0',
                             'text.max_repeat_count': '1'}),
    # --- Stage 2 (12 targeted refinements around Stage 1 front-runners: statistic/curveline + high error_rate + length levers) ---
    ('C19_stat_err10',      {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.canFollow.error_rate': '10'}),
    ('C20_stat_err10_dism0', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                              'method.canFollow.error_rate': '10',
                              'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C21_stat_err10_cs50', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.canFollow.error_rate': '10',
                             'method.morph.add_remove.probability': '20',
                             'method.morph.combine_split.probability': '50',
                             'method.morph.replace.probability': '30',
                             'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C22_stat_err10_cs60', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.canFollow.error_rate': '10',
                             'method.morph.add_remove.probability': '20',
                             'method.morph.combine_split.probability': '60',
                             'method.morph.replace.probability': '20',
                             'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C23_stat_err10_nowfs', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                              'method.canFollow.error_rate': '10',
                              'method.morph.use_word_final_substitutions': 'false',
                              'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C24_stat_err10_nosug', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                              'method.canFollow.error_rate': '10',
                              'method.suggestions': 'none', 'method.suggestions.probability': '0',
                              'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C25_stat_err10_sgrnd', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                              'method.canFollow.error_rate': '10',
                              'method.suggestions': 'random',
                              'method.morph.add_remove.probability': '20',
                              'method.morph.combine_split.probability': '50',
                              'method.morph.replace.probability': '30',
                              'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C26_stat_err8_cs60',  {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.canFollow.error_rate': '8',
                             'method.morph.add_remove.probability': '20',
                             'method.morph.combine_split.probability': '60',
                             'method.morph.replace.probability': '20',
                             'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C27_stat_err10_cs70', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                             'method.canFollow.error_rate': '10',
                             'method.morph.add_remove.probability': '10',
                             'method.morph.combine_split.probability': '70',
                             'method.morph.replace.probability': '20',
                             'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C28_curve_err10_d0',  {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                             'method.canFollow.error_rate': '10',
                             'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C29_curve_err10_cs50', {'text.lines_per_page': '116', 'method.canFollow': 'curveline',
                              'method.canFollow.error_rate': '10',
                              'method.morph.add_remove.probability': '20',
                              'method.morph.combine_split.probability': '50',
                              'method.morph.replace.probability': '30',
                              'method.morph.combined.dismiss_as_source_probability': '0'}),
    ('C30_stat_e10_cs50_r0', {'text.lines_per_page': '116', 'method.canFollow': 'statistic',
                              'method.canFollow.error_rate': '10',
                              'method.morph.add_remove.probability': '20',
                              'method.morph.combine_split.probability': '50',
                              'method.morph.replace.probability': '30',
                              'method.morph.combined.dismiss_as_source_probability': '0',
                              'method.morph.use_word_final_substitutions': 'false',
                              'method.morph.reuse_last.probability': '0'}),
]


def find_java():
    brew = '/opt/homebrew/opt/openjdk/bin/java'
    if os.path.exists(brew):
        return brew
    j = shutil.which('java')
    if not j:
        raise RuntimeError('Java not found (install openjdk)')
    return j


def write_conf(base_path, dst_path, overrides):
    lines = open(base_path, encoding='utf-8').read().splitlines()
    seen = set()
    out = []
    for line in lines:
        s = line.strip()
        if s and not s.startswith('#') and '=' in s:
            k = s.split('=', 1)[0].strip()
            if k in overrides:
                out.append(f'{k}={overrides[k]}')
                seen.add(k)
                continue
        out.append(line)
    for k, v in overrides.items():
        if k not in seen:
            out.append(f'{k}={v}')
    with open(dst_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


def generate_one(cfg_name, overrides, seed, java_bin):
    out_txt = os.path.join(OUT_DIR, f'{cfg_name}_s{seed}.txt')
    if os.path.exists(out_txt) and os.path.getsize(out_txt) > 1000:
        return out_txt
    os.makedirs(OUT_DIR, exist_ok=True)
    wdir = os.path.join(WORK_DIR, f'{cfg_name}_s{seed}')
    os.makedirs(os.path.join(wdir, 'generate'), exist_ok=True)
    jar_src = os.path.abspath(os.path.join(RUN_DIR, 'text-generator.jar'))
    jar_dst = os.path.join(wdir, 'text-generator.jar')
    if not os.path.exists(jar_dst):
        shutil.copy2(jar_src, jar_dst)
    ov = dict(overrides)
    ov['text.lines_to_create'] = str(LINES)
    ov['method.random'] = 'pseudo'
    ov['method.random.pseudo.seed'] = str(seed)
    write_conf(os.path.join(RUN_DIR, 'conf.properties'), os.path.join(wdir, 'conf.properties'), ov)
    subprocess.run([java_bin, '-jar', 'text-generator.jar'], cwd=wdir,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    shutil.copy2(os.path.join(wdir, 'generate', 'generated_text.txt'), out_txt)
    return out_txt


def eval_vocab_and_bif(path, n_boot=200):
    lines = PT.read_lines(path)
    h2, hap, ln, n = NB.basics(lines)
    P = PT.bind(PT.gen_pages(lines))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _, out = L.analyse(P, n_boot, label='')
    bif = out[PT.SHEET_CONTRAST]
    return dict(h2=h2, hap=hap, ln=ln, n=n, bif=bif)


def score_config(seed_res, ms_basics):
    mh2, mhap, mln = ms_basics
    ds, errs = [], []
    pass_all = 0
    bif_ok = 0
    for s in SEEDS:
        r = seed_res[s]
        eh2 = abs(r['h2'] - mh2) / TOL_H2
        ehap = abs(r['hap'] - mhap) / TOL_HAP
        elen = abs(r['ln'] - mln) / TOL_LEN
        d = max(eh2, ehap, elen)
        ds.append(d)
        errs.append((eh2 + ehap + elen) / 3.0)
        if d <= 1.0:
            pass_all += 1
        if r['bif'][1] > 0:
            bif_ok += 1
    return dict(
        mean_d=sum(ds) / len(ds),
        mean_err=sum(errs) / len(errs),
        pass_all=pass_all,
        bif_ok=bif_ok,
        h2=sum(seed_res[s]['h2'] for s in SEEDS) / 3.0,
        hap=sum(seed_res[s]['hap'] for s in SEEDS) / 3.0,
        ln=sum(seed_res[s]['ln'] for s in SEEDS) / 3.0,
        bif_med=sum(seed_res[s]['bif'][0] for s in SEEDS) / 3.0,
        bif_min_lo=min(seed_res[s]['bif'][1] for s in SEEDS),
    )


def run_sweep(configs, n_boot=200, workers=6):
    assert len(configs) <= 30, f'Too many configs: {len(configs)} > 30'
    java_bin = find_java()
    M = NB.ms_lines()
    mh2, mhap, mln, mn = NB.basics(M)
    print(f'== Рукопись (цель подбора): h2 {mh2:.2f} (±{TOL_H2:.2f}); гапаксы {100*mhap:.1f} % (±{100*TOL_HAP:.0f} п. п.); '
          f'длина {mln:.2f} (±{TOL_LEN:.2f}); слов {mn}')

    # Generate all missing files in parallel
    jobs = [(name, ov, s) for name, ov in configs for s in SEEDS]
    paths = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(generate_one, name, ov, s, java_bin): (name, s) for name, ov, s in jobs}
        for fut in concurrent.futures.as_completed(futs):
            name, s = futs[fut]
            paths[(name, s)] = fut.result()

    print(f'\n== Перебор конфигураций ({len(configs)} шт., по 3 зерна 19/55/7, без правил; бутстреп 32г: {n_boot})')
    hdr = f'{"конфигурация":22s} | {"h2 (ср / по зёрн.)":22s} | {"гап., %":18s} | {"длина":16s} | {"дв.лист (ДИ>0)":22s} | {"d_ср":5s} | {"ok":2s}'
    print(hdr)
    print('-' * len(hdr))
    eval_res = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(eval_vocab_and_bif, paths[(name, s)], n_boot): (name, s)
                for name, _ in configs for s in SEEDS}
        for fut in concurrent.futures.as_completed(futs):
            eval_res[futs[fut]] = fut.result()
    summary = {}
    for name, ov in configs:
        sr = {s: eval_res[(name, s)] for s in SEEDS}
        sc = score_config(sr, (mh2, mhap, mln))
        summary[name] = (ov, sr, sc)
        h2s = '/'.join(f'{sr[s]["h2"]:.2f}' for s in SEEDS)
        haps = '/'.join(f'{100*sr[s]["hap"]:.1f}' for s in SEEDS)
        lns = '/'.join(f'{sr[s]["ln"]:.2f}' for s in SEEDS)
        bifs = '/'.join(f'{sr[s]["bif"][0]:+.2f}' for s in SEEDS)
        print(f'{name:22s} | {sc["h2"]:4.2f} ({h2s}) | {100*sc["hap"]:4.1f} ({haps:14s}) | '
              f'{sc["ln"]:4.2f} ({lns:14s}) | {bifs} ({sc["bif_ok"]}/3) | {sc["mean_d"]:5.2f} | {sc["pass_all"]}/3')

    # Pick best: require bif_ok == 3 (fallback >= 2), minimize mean_d then mean_err
    elig = [n for n, (_, _, sc) in summary.items() if sc['bif_ok'] == 3]
    if not elig:
        elig = [n for n, (_, _, sc) in summary.items() if sc['bif_ok'] >= 2]
    elig.sort(key=lambda n: (summary[n][2]['mean_d'], summary[n][2]['mean_err']))
    best = elig[0]
    print(f'\nЛучшая конфигурация (двойной лист ДИ>0 у {summary[best][2]["bif_ok"]}/3 зёрен): {best} '
          f'(d_ср={summary[best][2]["mean_d"]:.2f}, попаданий во все 3 допуска={summary[best][2]["pass_all"]}/3)')
    print('Топ-5 по словарю среди держащих двойной лист:')
    for n in elig[:5]:
        sc = summary[n][2]
        print(f'  {n:22s}: h2={sc["h2"]:.2f} гап={100*sc["hap"]:.1f}% длина={sc["ln"]:.2f} '
              f'дв.лист={sc["bif_med"]:+.3f} (min_lo={sc["bif_min_lo"]:+.3f}, {sc["bif_ok"]}/3) d_ср={sc["mean_d"]:.2f}')
    return best, summary


# ---------- Step 2: Full junction table ----------

def split_start(w):
    """Canonical word start (1 or 2 glyphs) and remaining stem."""
    g = pc.glyphs(w)
    if not g:
        return '', ''
    if len(g) >= 3 and g[0] == 'q' and g[1] == 'o':
        return 'qo', ''.join(g[2:])
    if len(g) >= 3 and g[0] in ('k', 't', 'p', 'f', 'y', 'd', 'o') and g[1] in ('ch', 'sh'):
        return g[0] + g[1], ''.join(g[2:])
    if len(g) >= 2:
        return g[0], ''.join(g[1:])
    return g[0], ''


def estimate_full(M):
    """Estimate full conditional table P(start | prev_last_glyph) and line-edge rules from manuscript M."""
    by_e = defaultdict(Counter)
    marg = Counter()
    for l in M:
        for a, b in zip(l, l[1:]):
            e = TR.last(a)
            s, _ = split_start(b)
            if e and s:
                by_e[e][s] += 1
                marg[s] += 1
    E_edge = TR.estimate(M)
    return dict(by_e=by_e, marg=marg, start=E_edge['start'], end=E_edge['end'])


def apply_full(lines, F, seed):
    """Redraw the 1- or 2-glyph start of each inner-line word by P_ms(start | prev_last) among start-variants
    of its stem present in the text's vocabulary, then apply Section 56 line-start and line-end rules."""
    V = Counter(w for l in lines for w in l)
    by_rest = defaultdict(Counter)
    for w, cnt in V.items():
        s, rest = split_start(w)
        if rest:
            by_rest[rest][w] += cnt
        if len(pc.glyphs(w)) >= 2:
            by_rest[w][w] += cnt

    rng = random.Random(seed)
    out = []
    for l in lines:
        nl = list(l)
        for i in range(1, len(nl)):
            e = TR.last(nl[i - 1])
            w = nl[i]
            if sum(F['by_e'][e].values()) < 20:
                continue
            _, rest = split_start(w)
            grp = by_rest.get(rest) if rest else None
            if (not grp or len(grp) < 2) and len(by_rest.get(w, ())) >= 2:
                grp = by_rest[w]
            if not grp or len(grp) < 2:
                continue
            # Group variants by their canonical start so each start receives weight P_ms(start | e)
            by_s = defaultdict(list)
            for cand, ccnt in grp.items():
                cs, _ = split_start(cand)
                by_s[cs].append((cand, ccnt))
            if len(by_s) < 2:
                continue
            sw = [(cs, F['by_e'][e][cs] + 0.1) for cs in sorted(by_s)]
            tot_w = sum(v for _, v in sw)
            x = rng.random() * tot_w
            chosen_s = sw[-1][0]
            for cs, v in sw:
                x -= v
                if x <= 0:
                    chosen_s = cs
                    break
            sub = by_s[chosen_s]
            if len(sub) == 1:
                nl[i] = sub[0][0]
            else:
                tot_s = sum(c for _, c in sub)
                x = rng.random() * tot_s
                for cand, c in sub:
                    x -= c
                    if x <= 0:
                        nl[i] = cand
                        break
        # Line edges identical to scripts/timm_rules.py
        if nl:
            g = pc.glyphs(nl[0])
            if g and g[0] in ('ch', 'sh'):
                k = TR.pick(rng, F['start'])
                nl[0] = nl[0] if k == '-' else k + nl[0]
            if len(nl) > 1 and TR.last(nl[-1]) in ('m', 'r', 'l'):
                stem = nl[-1][:-1]
                nl[-1] = stem + ('m' if rng.random() < F['end']
                                 else (nl[-1][-1] if nl[-1][-1] != 'm' else rng.choice('rl')))
        out.append(nl)
    return out


# ---------- Step 3: Full Section 56 + pagerates_timm evaluation ----------

def pagerates_measures(path_or_lines, label, n_boot=300, n_shuf=200):
    P = PT.bind(PT.gen_pages(path_or_lines))
    meta = {p['name']: p['meta'] for p in P}
    print(f'\n-- pagerates ({label}): страниц {len(P)}, двойных листов {len(P) // 4}, '
          f'слов {sum(len(p["toks"]) for p in P)}')
    _, lo = L.analyse(P, n_boot, label='лист, разворот, двойной лист (32г)')
    res = PF.analyse(P, PF.narrow, n_boot, 'семьи (36), узкие')
    a = res[('выбор внутри семьи', 'двойной лист', 'тетрадь')][0]
    b = res[('частота семьи', 'двойной лист', 'тетрадь')][0]
    ratio = a / b if b else float('nan')
    print(f'   отношение «выбор / частота» по двойному листу: {a:+.3f} / {b:+.3f} = {ratio:.2f} (рукопись 0,10; порог 0,25)')
    PM.analyse(P, P, meta, 'sheet', n_shuf, 'режимы (37)', fams=PM.families(P))
    return dict(bif=lo[PT.SHEET_CONTRAST], fam_freq=b, fam_choice=a, ratio=ratio)


def eval_best(cfg_name, n_boot=300, n_shuf=200):
    M = NB.ms_lines()
    E56 = TR.estimate(M)
    Ffull = estimate_full(M)

    print(f'\n================ Проверка на известном ответе (перемешанная рукопись + полная таблица) ================')
    M_shuf = [random.Random(5700 + i).sample(l, len(l)) for i, l in enumerate(M)]
    shuf_raw = NB.basics(M_shuf), NB.junction(M_shuf), NB.lifts(M_shuf)
    print(f'перемеш. рукопись без правил: h2 {shuf_raw[0][0]:.2f}, гап {100*shuf_raw[0][1]:.1f} %, '
          f'длина {shuf_raw[0][2]:.2f}, стык {shuf_raw[1]:.3f}, подъёмы {[round(x, 2) for x in shuf_raw[2]]}')
    M_shuf_full = apply_full(M_shuf, Ffull, 5799)
    shuf_full_m = TR.measures('перемеш. рукопись + полная таблица', M_shuf_full, PT.context_tokens(M_shuf_full))

    print(f'\n================ Этап 3: все меры раздела 56 на лучшей конфигурации ({cfg_name}) ================')
    m = TR.measures('рукопись', M, CC.voynich_tokens())

    modes = {}
    for mode_key, mode_title in (('raw', 'без правил'),
                                 ('rules56', 'правила раздела 56'),
                                 ('full', 'полная таблица')):
        modes[mode_key] = {}
        print(f'\n######## Режим: {cfg_name} — {mode_title} ########')
        for s in SEEDS:
            src = os.path.join(OUT_DIR, f'{cfg_name}_s{s}.txt')
            raw_lines = PT.read_lines(src)
            if mode_key == 'raw':
                lines = raw_lines
                out_f = src
            elif mode_key == 'rules56':
                lines = TR.apply(raw_lines, E56, 5600 + s)
                out_f = os.path.join(OUT_DIR, f'{cfg_name}_rules56_s{s}.txt')
                with open(out_f, 'w', encoding='utf-8') as fo:
                    for l in lines:
                        fo.write(' '.join(l) + '\n')
            else:
                lines = apply_full(raw_lines, Ffull, 5700 + s)
                out_f = os.path.join(OUT_DIR, f'{cfg_name}_full_s{s}.txt')
                with open(out_f, 'w', encoding='utf-8') as fo:
                    for l in lines:
                        fo.write(' '.join(l) + '\n')
            tm = TR.measures(f'{cfg_name} ({mode_title}), зерно {s}', lines, PT.context_tokens(out_f))
            pm = pagerates_measures(out_f, f'{cfg_name} ({mode_title}), зерно {s}', n_boot=n_boot, n_shuf=n_shuf)
            modes[mode_key][s] = dict(tm, **pm)

    print('\n================ Сводка по правилам раздела 56 (да = как у рукописи, порог: >= 2 из 3 зёрен) ================')
    for mode_key, mode_title in (('raw', 'без правил'),
                                 ('rules56', 'правила раздела 56'),
                                 ('full', 'полная таблица')):
        print(f'\n--- {cfg_name} — {mode_title} ---')
        for s in SEEDS:
            g = modes[mode_key][s]
            checks = [
                ('стык',       g['j'] >= m['j'] / 2),
                ('q-',         g['q'] >= m['q'] / 2),
                ('подъёмы',    all(x is not None and x >= 2 for x in g['lf'])),
                ('края',       g['e'][0] >= 5 * g['e'][1] and g['e'][0] > 0 and g['e'][2] >= 5 * g['e'][3] and g['e'][2] > 0),
                ('h2',         abs(g['h2'] - m['h2']) <= TOL_H2),
                ('гапаксы',    abs(g['hap'] - m['hap']) <= TOL_HAP),
                ('длина',      abs(g['ln'] - m['ln']) <= TOL_LEN),
                ('дв.лист',    g['bif'][1] > 0),
                ('выб/част',   g['ratio'] <= 0.25),
                ('ch/sh стр',  g['cs'] <= 0.054),
                ('то же место', g['sp'] == 'нет'),
            ]
            print(f'   зерно {s:2d}: ' + ', '.join(f'{k} {"да" if v else "нет"}' for k, v in checks))
            print(f'      числа: стык={g["j"]:.3f} q-={1000*g["q"]:+.1f} подъёмы={[round(x,2) for x in g["lf"]]} '
                  f'края=({100*g["e"][0]:.0f}/{100*g["e"][1]:.1f}%; {100*g["e"][2]:.0f}/{100*g["e"][3]:.1f}%) '
                  f'h2={g["h2"]:.2f} гап={100*g["hap"]:.1f}% длина={g["ln"]:.2f} '
                  f'дв.лист={g["bif"][0]:+.3f}[{g["bif"][1]:+.3f}..{g["bif"][2]:+.3f}] выб/част={g["ratio"]:.2f} '
                  f'ch/sh={100*g["cs"]:.1f}% предп={g["ne"]:+.1f} место={g["sp"]}')


def main():
    args = sys.argv[1:]
    if '--sweep' in args:
        run_sweep(CONFIGS)
    elif '--eval' in args:
        cfg = args[args.index('--eval') + 1]
        eval_best(cfg)
    else:
        best, _ = run_sweep(CONFIGS)
        eval_best(best)


if __name__ == '__main__':
    main()
