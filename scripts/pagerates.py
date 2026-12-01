"""Direct estimation of page-to-page word rate dispersion (sigma) and lag-1 autocorrelation (rho).

Model (matching activevocab2.Weights of test 28):
  Within each stratum s (section+language for Voynich; whole text for prose/verse/Macer),
  word w has page count Y_{s,t} | X_{s,t} ~ Poisson(mu_s * n_{s,t} * exp(X_{s,t} - sigma^2 / 2)),
  where X_{s,t} is a stationary Gaussian AR(1) process along the pages of stratum s:
      X_{s,t} = rho * X_{s,t-1} + sqrt(1 - rho^2) * sigma * z_{s,t},   Var(X) = sigma^2.

Estimator (exact centered Method of Moments for Log-Normal Poisson AR(1)):
  For stratum s with m_s >= 2 pages, page lengths n_t, N_s = sum n_t, p_t = n_t / N_s,
  word count C_s = sum Y_t >= 2, and finite-population factor fpc_s = (N_s - C_s) / (N_s - 1):
    B_{0,s} = sum_t [ (Y_t - C_s p_t)^2 - Y_t (1 - p_t) fpc_s ]
    B_{1,s} = sum_{(t,t') in A_s} [ (Y_t - C_s p_t)(Y_{t'} - C_s p_{t'}) + C_s p_t p_{t'} fpc_s ]
  Under the null (sigma = 0, hypergeometric/multinomial), E[B_{0,s}] = E[B_{1,s}] = 0 exactly.
  Under the AR(1) Log-Normal Poisson model with gamma_k = exp(rho^k * sigma^2) - 1:
    E[B_{0,s}] = M_s^2 * sum_k a_{s,k} gamma_k,   E[B_{1,s}] = M_s^2 * sum_k b_{s,k} gamma_k,
    E[C_s(C_s - 1)] = M_s^2 * (1 + sum_k c_{s,k} gamma_k),
  where a_{s,k}, b_{s,k}, c_{s,k} depend only on the page-length fractions p_t.
  Per word w we compute g0_w = sum_s B_{0,s} / sum_s (C_s(C_s-1) sum_t p_t^2) and
  g1_w = sum_s B_{1,s} / sum_s (C_s(C_s-1) sum_{(t,t')} p_t p_{t'}).
  Primary bin estimate: invert (median_w g0_w, median_w g1_w) through the exact finite-stratum
  AR(1) equations (robust to outlier content words and free of denominator selection bias).
  Per-word sigma_w IQR is computed via monotonic inversion at the bin's rho; per-word rho_w IQR
  is reported over words with sigma_w > 0.15. 95% CIs use a synchronized circular-block page
  bootstrap (block length L = 5 pages within each stratum, 500 replicates, fixed seed).

Usage:
  python3 -I scripts/pagerates.py [pages.json latin.words decameron.txt dante.txt macer.raw]
"""
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import burst as bu
import neighbors as nb
import units as un
import synth as sy
import linerules as lr
import activevocab2 as av2
from selfcopy2 import learn_ops, Pool, pages_of

BINS = [('50-149', 50, 149), ('150+', 150, 10 ** 9)]
BOOT_N = 500
BLOCK_LEN = 5
RHO_CAP = 0.95
MIN_PAGE_WORDS = 50
TEXT_WORDS = 35000


# ---------- stratum geometry & exact AR(1) moment inversion ----------

def build_stratum(lens, pairs=None):
    """Precompute page fractions and exact lag-weight vectors (ak, bk, ck) for a stratum."""
    N = sum(lens)
    m = len(lens)
    ps = [n / N for n in lens]
    if pairs is None:
        pairs = [(i, i + 1) for i in range(m - 1)]
    ck = [0.0] * m
    for i in range(m):
        ck[0] += ps[i] * ps[i]
        for j in range(i + 1, m):
            ck[j - i] += 2.0 * ps[i] * ps[j]
    sp2 = ck[0]
    sp1 = sum(ps[i] * ps[j] for i, j in pairs)
    # E[B0] / M^2 = sum_t p_t^2 (gamma_0 - 2 sum_j p_j gamma_{|t-j|} + sum_k c_k gamma_k)
    ak = [sp2 * c for c in ck]
    ak[0] += sp2
    for t in range(m):
        p2 = ps[t] * ps[t]
        for j in range(m):
            ak[abs(t - j)] -= 2.0 * p2 * ps[j]
    # E[B1] / M^2 = sum_{(t,t')} p_t p_{t'} (gamma_{|t-t'|} - sum_j p_j gamma_{|t-j|} - sum_j p_j gamma_{|t'-j|} + sum_k c_k gamma_k)
    bk = [sp1 * c for c in ck]
    for t, tp in pairs:
        pp = ps[t] * ps[tp]
        bk[abs(t - tp)] += pp
        for j in range(m):
            bk[abs(t - j)] -= pp * ps[j]
            bk[abs(tp - j)] -= pp * ps[j]
    return dict(lens=lens, N=N, ps=ps, m=m, sp2=sp2, sp1=sp1, pairs=pairs, ak=ak, bk=bk, ck=ck)


def invert_ar1(g0_obs, g1_obs, weight_infos, rho_cap=RHO_CAP):
    """Solve finite-stratum Log-Normal Poisson AR(1) moment equations for (sigma, rho)."""
    if g0_obs <= 1e-6:
        return 0.0, float('nan')
    tot_d0 = sum(w * info['sp2'] for w, info in weight_infos)
    tot_d1 = sum(w * info['sp1'] for w, info in weight_infos)
    if tot_d0 <= 0.0 or tot_d1 <= 0.0:
        return 0.0, float('nan')
    s2 = min(9.0, math.log(1.0 + g0_obs))
    rho = max(-rho_cap, min(rho_cap, math.log(1.0 + g1_obs) / s2)) if (1.0 + g1_obs > 1e-9) else 0.0
    for _ in range(80):
        wd0 = wd1 = rem0 = rem1 = 0.0
        for w, info in weight_infos:
            m = info['m']; ak = info['ak']; bk = info['bk']; ck = info['ck']
            sp2 = info['sp2']; sp1 = info['sp1']
            if s2 <= 1e-9:
                wt = w; g0_c = g1_c = a_sum = b_sum = 0.0
            else:
                gbar = a_sum = b_sum = 0.0
                rk = 1.0
                g0_c = math.exp(s2) - 1.0
                g1_c = math.exp(rho * s2) - 1.0
                for k in range(m):
                    gk = math.exp(rk * s2) - 1.0
                    gbar += ck[k] * gk
                    a_sum += ak[k] * gk
                    b_sum += bk[k] * gk
                    rk *= rho
                wt = w / (1.0 + gbar)
            wd0 += wt * sp2
            wd1 += wt * sp1
            rem0 += wt * (a_sum - sp2 * g0_c)
            rem1 += wt * (b_sum - sp1 * g1_c)
        if wd0 <= 0.0 or wd1 <= 0.0:
            break
        ng0 = (g0_obs * tot_d0 - rem0) / wd0
        ng1 = (g1_obs * tot_d1 - rem1) / wd1
        ns2 = min(9.0, math.log(1.0 + ng0)) if ng0 > 0.0 else 0.0
        if ns2 > 1e-6 and 1.0 + ng1 > 1e-9:
            nrho = max(-rho_cap, min(rho_cap, math.log(1.0 + ng1) / ns2))
        else:
            nrho = 0.0
        s2_nx = 0.5 * s2 + 0.5 * ns2
        rho_nx = 0.5 * rho + 0.5 * nrho
        if abs(s2_nx - s2) < 1e-7 and abs(rho_nx - rho) < 1e-7:
            s2, rho = s2_nx, rho_nx
            break
        s2, rho = s2_nx, rho_nx
    if s2 <= 1e-6:
        return 0.0, float('nan')
    return math.sqrt(s2), rho


def invert_sigma_given_rho(g0_obs, rho, weight_infos):
    """Monotonic 1D inversion for per-word sigma given a fixed bin rho."""
    if g0_obs <= 1e-6:
        return 0.0
    if not math.isfinite(rho):
        rho = 0.0
    rho = max(-RHO_CAP, min(RHO_CAP, rho))
    tot_d0 = sum(w * info['sp2'] for w, info in weight_infos)
    if tot_d0 <= 0.0:
        return 0.0
    s2 = min(9.0, math.log(1.0 + g0_obs))
    for _ in range(50):
        wd0 = rem0 = 0.0
        for w, info in weight_infos:
            m = info['m']; ak = info['ak']; ck = info['ck']; sp2 = info['sp2']
            gbar = a_sum = 0.0
            rk = 1.0
            g0_c = math.exp(s2) - 1.0
            for k in range(m):
                gk = math.exp(rk * s2) - 1.0
                gbar += ck[k] * gk
                a_sum += ak[k] * gk
                rk *= rho
            wt = w / (1.0 + gbar)
            wd0 += wt * sp2
            rem0 += wt * (a_sum - sp2 * g0_c)
        if wd0 <= 0.0:
            break
        ng0 = (g0_obs * tot_d0 - rem0) / wd0
        ns2 = min(9.0, math.log(1.0 + ng0)) if ng0 > 0.0 else 0.0
        s2_nx = 0.5 * s2 + 0.5 * ns2
        if abs(s2_nx - s2) < 1e-7:
            s2 = s2_nx
            break
        s2 = s2_nx
    return math.sqrt(max(0.0, s2))


def qtile(xs, p):
    if not xs:
        return float('nan')
    s = sorted(xs)
    pos = p * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = min(len(s) - 1, lo + 1)
    frac = pos - lo
    return s[lo] * (1.0 - frac) + s[hi] * frac


# ---------- core corpus analysis ----------

def organize_strata(pages, min_words=MIN_PAGE_WORDS, contiguous_only=False):
    """pages: list of (stratum_key, word_list) in book order.
    Returns (skeys, infos, strata_pages) keeping strata with >= 2 pages and >= 1 adjacent pair."""
    filtered = [(idx, k, ws) for idx, (k, ws) in enumerate(pages) if len(ws) >= min_words]
    strata_raw = defaultdict(list)
    for pos, (_, k, ws) in enumerate(filtered):
        strata_raw[k].append((pos, ws))
    skeys = sorted(strata_raw.keys(), key=lambda x: str(x))
    infos = {}
    strata_pages = {}
    for k in skeys:
        items = strata_raw[k]
        if len(items) < 2:
            continue
        lens = [len(ws) for _, ws in items]
        if contiguous_only:
            pairs = [(i, i + 1) for i in range(len(items) - 1) if items[i + 1][0] == items[i][0] + 1]
        else:
            pairs = [(i, i + 1) for i in range(len(items) - 1)]
        if not pairs:
            continue
        infos[k] = build_stratum(lens, pairs=pairs)
        strata_pages[k] = [ws for _, ws in items]
    kept_keys = [k for k in skeys if k in infos]
    # All filtered words (for frequency binning, matching burst.py)
    tot = Counter(w for _, _, ws in filtered for w in ws)
    n_pages = len(filtered)
    n_pairs = sum(len(infos[k]['pairs']) for k in kept_keys)
    return kept_keys, infos, strata_pages, tot, n_pages, n_pairs


def analyze_corpus(pages, min_words=MIN_PAGE_WORDS, contiguous_only=False,
                   n_boot=BOOT_N, block_len=BLOCK_LEN, boot_seed=2026):
    """Estimate sigma and rho per frequency bin with per-word IQR and synchronized block bootstrap 95% CIs."""
    skeys, infos, strata_pages, tot, n_pages, n_pairs = organize_strata(
        pages, min_words=min_words, contiguous_only=contiguous_only
    )
    w_counts = {k: [Counter(ws) for ws in strata_pages[k]] for k in skeys}

    # Pre-generate synchronized circular-block page weights per stratum
    boot_pw = []
    if n_boot > 0:
        rng = random.Random(boot_seed)
        for _ in range(n_boot):
            rep = {}
            for k in skeys:
                m = infos[k]['m']
                lb = min(block_len, m)
                n_blocks = (m + lb - 1) // lb
                pm = [0] * m
                drawn = 0
                for _b in range(n_blocks):
                    st = rng.randrange(m)
                    for off in range(lb):
                        if drawn < m:
                            pm[(st + off) % m] += 1
                            drawn += 1
                rep[k] = pm
            boot_pw.append(rep)

    results = dict(n_pages=n_pages, n_pairs=n_pairs, n_strata=len(skeys), bins={})

    for bname, lo, hi in BINS:
        words = sorted(w for w, c in tot.items() if lo <= c <= hi)
        cc_by_k = defaultdict(float)
        w_records = []  # (word, count, g0_w, g1_w, per_k_dict, word_winfos)
        tot_B0 = tot_D0 = tot_B1 = tot_D1 = 0.0

        for w in words:
            per_k = {}
            w_winfos = []
            tb0 = td0 = tb1 = td1 = 0.0
            for k in skeys:
                info = infos[k]
                ys = [c[w] for c in w_counts[k]]
                C = sum(ys)
                if C < 2:
                    continue
                N = info['N']; ps = info['ps']
                fpc = (N - C) / (N - 1.0)
                cc = C * (C - 1)
                b0s = [(y - C * p) ** 2 - y * (1.0 - p) * fpc for y, p in zip(ys, ps)]
                d0s = [cc * p * p for p in ps]
                # Map each adjacent pair (i, j) to its left-page index i for synchronized bootstrap
                b1_by_page = [0.0] * info['m']
                d1_by_page = [0.0] * info['m']
                for i, j in info['pairs']:
                    b1_by_page[i] += (ys[i] - C * ps[i]) * (ys[j] - C * ps[j]) + C * ps[i] * ps[j] * fpc
                    d1_by_page[i] += cc * ps[i] * ps[j]
                per_k[k] = (b0s, d0s, b1_by_page, d1_by_page)
                sb0 = sum(b0s); sd0 = sum(d0s); sb1 = sum(b1_by_page); sd1 = sum(d1_by_page)
                tb0 += sb0; td0 += sd0; tb1 += sb1; td1 += sd1
                cc_by_k[k] += cc
                w_winfos.append((cc, info))
            if td0 > 0.0 and td1 > 0.0:
                w_records.append((w, tot[w], tb0 / td0, tb1 / td1, per_k, w_winfos))
                tot_B0 += tb0; tot_D0 += td0; tot_B1 += tb1; tot_D1 += td1

        if not w_records:
            results['bins'][bname] = None
            continue

        winfos = [(cc_by_k[k], infos[k]) for k in skeys if cc_by_k[k] > 0.0]
        g0_list = [r[2] for r in w_records]
        g1_list = [r[3] for r in w_records]
        mg0 = statistics.median(g0_list)
        mg1 = statistics.median(g1_list)

        # Primary robust estimate (median of per-word normalized moments + exact AR(1) finite-stratum inversion)
        sig_med, rho_med = invert_ar1(mg0, mg1, winfos)

        # Unadjusted (within-stratum) median estimate
        sig_naive = math.sqrt(math.log(1.0 + mg0)) if mg0 > 0.0 else 0.0
        rho_naive = (math.log(1.0 + mg1) / math.log(1.0 + mg0)) if (mg0 > 1e-6 and 1.0 + mg1 > 1e-9) else float('nan')

        # Pooled companion estimate (sensitive to outlier words)
        pg0 = tot_B0 / tot_D0; pg1 = tot_B1 / tot_D1
        sig_pool, rho_pool = invert_ar1(pg0, pg1, winfos)

        # Per-word sigma_w (monotonic inversion using bin rho_med) and per-word rho_w (for words with sigma_w > 0.15)
        per_word = []
        sig_words = []
        rho_words = []
        for w, cnt, g0_w, g1_w, _, w_winfos in w_records:
            sw = invert_sigma_given_rho(g0_w, rho_med if math.isfinite(rho_med) else 0.0, w_winfos)
            sig_words.append(sw)
            _, rw = invert_ar1(g0_w, g1_w, w_winfos)
            if sw > 0.15 and math.isfinite(rw):
                rho_words.append(rw)
            per_word.append((w, cnt, sw, rw, g0_w, g1_w))

        # Synchronized circular-block page bootstrap for 95% CIs of (sig_med, rho_med, sig_pool, rho_pool, mg1)
        bs_med = []; br_med = []; bs_pool = []; br_pool = []; bg1_med = []
        for rep in boot_pw:
            bg0s = []; bg1s = []
            pb0 = pd0 = pb1 = pd1 = 0.0
            for _, _, _, _, per_k, _ in w_records:
                tb0 = td0 = tb1 = td1 = 0.0
                for k, (b0s, d0s, b1s, d1s) in per_k.items():
                    pm = rep[k]
                    for idx, mult in enumerate(pm):
                        if mult:
                            tb0 += b0s[idx] * mult
                            td0 += d0s[idx] * mult
                            tb1 += b1s[idx] * mult
                            td1 += d1s[idx] * mult
                if td0 > 0.0 and td1 > 0.0:
                    bg0s.append(tb0 / td0)
                    bg1s.append(tb1 / td1)
                    pb0 += tb0; pd0 += td0; pb1 += tb1; pd1 += td1
            if bg0s:
                bm0 = statistics.median(bg0s)
                bm1 = statistics.median(bg1s)
                bg1_med.append(bm1)
                sm_, rm_ = invert_ar1(bm0, bm1, winfos)
                bs_med.append(sm_)
                if math.isfinite(rm_):
                    br_med.append(rm_)
            if pd0 > 0.0 and pd1 > 0.0:
                sp_, rp_ = invert_ar1(pb0 / pd0, pb1 / pd1, winfos)
                bs_pool.append(sp_)
                if math.isfinite(rp_):
                    br_pool.append(rp_)

        ci = lambda a: (qtile(a, 0.025), qtile(a, 0.975)) if a else (float('nan'), float('nan'))
        results['bins'][bname] = dict(
            n_words=len(w_records),
            sig=sig_med,
            sig_iqr=(qtile(sig_words, 0.25), qtile(sig_words, 0.75)),
            sig_ci=ci(bs_med),
            rho=rho_med,
            rho_ci=ci(br_med),
            rho_ci_valid=len(br_med),
            rho_words_med=qtile(rho_words, 0.5),
            rho_words_iqr=(qtile(rho_words, 0.25), qtile(rho_words, 0.75)),
            rho_words_n=len(rho_words),
            sig_pool=sig_pool,
            sig_pool_ci=ci(bs_pool),
            rho_pool=rho_pool,
            rho_pool_ci=ci(br_pool),
            sig_naive=sig_naive,
            rho_naive=rho_naive,
            mg0=mg0,
            mg1=mg1,
            mg1_ci=ci(bg1_med),
            per_word=per_word,
        )
    return results


def lag_profile(pages, lags=(1, 2, 3, 5), min_words=MIN_PAGE_WORDS):
    """Diagnostic: unadjusted median g_k / g_0 decay across lags k = 1, 2, 3, 5."""
    skeys, infos, strata_pages, tot, _, _ = organize_strata(pages, min_words=min_words)
    w_counts = {k: [Counter(ws) for ws in strata_pages[k]] for k in skeys}
    out = {}
    for bname, lo, hi in BINS:
        words = sorted(w for w, c in tot.items() if lo <= c <= hi)
        g0s = []
        gks = {d: [] for d in lags}
        for w in words:
            tb0 = td0 = 0.0
            tbk = {d: 0.0 for d in lags}; tdk = {d: 0.0 for d in lags}
            for k in skeys:
                info = infos[k]; ys = [c[w] for c in w_counts[k]]
                C = sum(ys)
                if C < 2:
                    continue
                N = info['N']; ps = info['ps']; m = info['m']
                fpc = (N - C) / (N - 1.0); cc = C * (C - 1)
                tb0 += sum((y - C * p) ** 2 - y * (1.0 - p) * fpc for y, p in zip(ys, ps))
                td0 += cc * info['sp2']
                for d in lags:
                    if m > d:
                        tbk[d] += sum((ys[i] - C * ps[i]) * (ys[i + d] - C * ps[i + d]) + C * ps[i] * ps[i + d] * fpc
                                      for i in range(m - d))
                        tdk[d] += cc * sum(ps[i] * ps[i + d] for i in range(m - d))
            if td0 > 0:
                g0s.append(tb0 / td0)
                for d in lags:
                    if tdk[d] > 0:
                        gks[d].append(tbk[d] / tdk[d])
        if not g0s:
            out[bname] = None
            continue
        mg0 = statistics.median(g0s)
        s2_0 = math.log(1.0 + mg0) if mg0 > 1e-6 else float('nan')
        prof = {}
        for d in lags:
            mgk = statistics.median(gks[d]) if gks[d] else float('nan')
            prof[d] = (math.log(1.0 + mgk) / s2_0) if (math.isfinite(s2_0) and math.isfinite(mgk) and 1.0 + mgk > 1e-9) else float('nan')
        out[bname] = (mg0, prof)
    return out


# ---------- formatting helpers ----------

def fmt_f(x, signed=False):
    if x is None or not math.isfinite(x):
        return '—'
    return f'{x:+.2f}' if signed else f'{x:.2f}'


def fmt_row(label, res, bname):
    b = res['bins'].get(bname)
    if b is None:
        return f'  {label:40s} {"—":>5s}'
    s_ci = f'[{fmt_f(b["sig_ci"][0])}–{fmt_f(b["sig_ci"][1])}]'
    s_iqr = f'[{fmt_f(b["sig_iqr"][0])}–{fmt_f(b["sig_iqr"][1])}]'
    r_ci = f'[{fmt_f(b["rho_ci"][0], True)}..{fmt_f(b["rho_ci"][1], True)}]' if b['rho_ci_valid'] >= 20 else '[—]'
    r_iqr = f'[{fmt_f(b["rho_words_iqr"][0], True)}..{fmt_f(b["rho_words_iqr"][1], True)}]({b["rho_words_n"]})'
    return (f'  {label:40s} {b["n_words"]:4d}  '
            f'{fmt_f(b["sig"]):>5s} {s_ci:13s} {s_iqr:13s}  '
            f'{fmt_f(b["rho"], True):>6s} {r_ci:15s} {r_iqr:19s}  '
            f'{fmt_f(b["sig_pool"]):>5s}/{fmt_f(b["rho_pool"], True):>5s}  '
            f'{fmt_f(b["sig_naive"]):>5s}/{fmt_f(b["rho_naive"], True):>5s}')


def print_header():
    print(f'  {"текст":40s} {"слов":>4s}  '
          f'{"σ":>5s} {"95% ДИ (стр.)":13s} {"IQR по словам":13s}  '
          f'{"ρ":>6s} {"95% ДИ (стр.)":15s} {"IQR ρ (σ>0.15)":19s}  '
          f'{"pool σ/ρ":>11s}  {"naive σ/ρ":>11s}')


def summarize_multiseed(label, res_list):
    for bname, _, _ in BINS:
        bs = [r['bins'][bname] for r in res_list if r['bins'][bname] is not None]
        sigs = [b['sig'] for b in bs]
        rhos = [b['rho'] for b in bs if math.isfinite(b['rho'])]
        spools = [b['sig_pool'] for b in bs]
        rpools = [b['rho_pool'] for b in bs if math.isfinite(b['rho_pool'])]
        mg1s = [b['mg1'] for b in bs]
        ms = statistics.mean(sigs); sds = statistics.pstdev(sigs)
        mr = statistics.mean(rhos) if rhos else float('nan')
        sdr = statistics.pstdev(rhos) if len(rhos) > 1 else float('nan')
        msp = statistics.mean(spools); sdsp = statistics.pstdev(spools)
        mrp = statistics.mean(rpools) if rpools else float('nan')
        sdrp = statistics.pstdev(rpools) if len(rpools) > 1 else float('nan')
        mmg1 = statistics.mean(mg1s); sdmg1 = statistics.pstdev(mg1s)
        print(f'  {label:38s} {bname:6s} ({len(bs):2d}x): '
              f'med σ={ms:.3f}±{sds:.3f}  ρ={fmt_f(mr, True):>5s}±{fmt_f(sdr):>4s} (valid {len(rhos):2d}/{len(bs):2d})  '
              f'pool σ={msp:.3f}±{sdsp:.3f}  ρ={fmt_f(mrp, True):>5s}±{fmt_f(sdrp):>4s}  '
              f'γ1={mmg1:+.4f}±{sdmg1:.4f}')


# ---------- corpus loaders (matching burst.py / section 20) ----------

def load_voynich_pages(path):
    P = voy.load(path)
    L = voy.lines(P)
    pg = defaultdict(list)
    key = {}
    order = []
    for l in L:
        if l['page'] not in pg:
            order.append(l['page'])
        pg[l['page']] += l['words']
        key[l['page']] = (l['section'], l['lang'])
    return [(key[p], pg[p]) for p in order if len(pg[p]) >= MIN_PAGE_WORDS], P


def shuffle_within_strata(pages, rng):
    pools = defaultdict(list)
    for k, ws in pages:
        pools[k].extend(ws)
    for k in sorted(pools.keys(), key=lambda x: str(x)):
        rng.shuffle(pools[k])
    it = {k: iter(v) for k, v in pools.items()}
    return [(k, [next(it[k]) for _ in ws]) for k, ws in pages]


def setup_av2(P):
    """Fit activevocab2 generator components on full Voynich A+B text (fixed seeds)."""
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages_order = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    M = sy.fit(L, lr.derive(L))
    real_p, keys = pages_of(L, pages_order)
    sh = sy.shape_of(L)
    ops = learn_ops(real_p)
    pool = Pool(M['chain'], 150000, random.Random(7))
    tops = {lang: [w for w, _ in Counter(ws).most_common(200)] for lang, ws in pool.ws.items()}
    return sh, keys, M, pool, ops, tops


def gen_av2_pages(ctx, av, q, wpar, seed):
    sh, keys, M, pool, ops, tops = ctx
    g = av2.generate(sh, keys, M, pool, ops, av, q, wpar, tops, random.Random(seed))
    return [(k, [w for l in p for w in l]) for k, p in zip(keys, g)]


# ---------- main ----------

def main():
    args = sys.argv[1:]
    p_voy = args[0] if len(args) > 0 else 'data/pages.json'
    p_lat = args[1] if len(args) > 1 else 'data/ref/latin.words'
    p_boc = args[2] if len(args) > 2 else 'data/verse/decameron.txt'
    p_dan = args[3] if len(args) > 3 else 'data/verse/dante.txt'
    p_mac = args[4] if len(args) > 4 else 'data/herbal/macer.raw'

    V, P = load_voynich_pages(p_voy)
    ctx = setup_av2(P)

    # Reference corpora (exact same slicing and 300-word pages as burst.py / section 20)
    caesar = bu.chop(open(p_lat, encoding='utf-8').read().split()[:TEXT_WORDS])
    dante_ws = [w for l in un.chapters(p_dan, True) for w in l][:TEXT_WORDS]
    dante = bu.chop(dante_ws)
    bocc_ws = [w for l in un.chapters(p_boc) if len(l) >= 5 for w in l][:TEXT_WORDS]
    boccaccio = bu.chop(bocc_ws)
    macer = [('M', [w for l in p for w in l]) for p in nb.macer(p_mac)[0]]

    print('=== ПРЯМАЯ ОЦЕНКА σ И ρ ПО СЧЁТАМ СЛОВ НА СТРАНИЦАХ ===')
    print(f'Метод: логнормально-пуассоновская AR(1) модель (метод моментов с поправкой на конечную длину слоя);')
    print(f'95% ДИ: синхронный круговой блочный бутстреп по страницам (L={BLOCK_LEN}, B={BOOT_N}, seed=2026).')

    # =========================================================================
    # 1. KNOWN-ANSWER VERIFICATION
    # =========================================================================
    print('\n==== 1. ПРОВЕРКА НА ИЗВЕСТНОМ ОТВЕТЕ ====')

    print('\n-- 1а. Перемешанная рукопись (внутри раздела и языка; ожидается σ ≈ 0, γ1 ≈ 0) --')
    shuf_10 = [analyze_corpus(shuffle_within_strata(V, random.Random(100 + s)), n_boot=0) for s in range(10)]
    summarize_multiseed('Войнич, перемешан (10 зёрен)', shuf_10)
    shuf_one = analyze_corpus(shuffle_within_strata(V, random.Random(100)), n_boot=BOOT_N, boot_seed=2026)
    print('\n  Один прогон с 95% ДИ (seed=100):')
    print_header()
    for bname, _, _ in BINS:
        print(fmt_row(f'Войнич перемешан ({bname})', shuf_one, bname))

    print('\n-- 1б. activevocab2.generate: чистый модуль Weights (c=0, q=0, N=200; 5 зёрен) --', flush=True)
    print('  (проверка точности восстановления σ и ρ, и различимости (0.6, 0) vs (1.0, 0.9))')
    pure_specs = [
        ('Weights (σ=0.0, ρ=0.0, N=0)', (0.0, 0.0, 0)),
        ('Weights (σ=0.6, ρ=0.5, N=200)', (0.6, 0.5, 200)),
        ('Weights (σ=0.3, ρ=0.9, N=200)', (0.3, 0.9, 200)),
        ('Weights (σ=0.6, ρ=0.0, N=200)', (0.6, 0.0, 200)),
        ('Weights (σ=1.0, ρ=0.9, N=200)', (1.0, 0.9, 200)),
    ]
    pure_one = {}
    pure_pages0 = {}
    for label, wpar in pure_specs:
        rs = []
        for s in range(5):
            pgs_g = gen_av2_pages(ctx, (0.0, 5, 100, 0.0), dict(A=0.0, B=0.0), wpar, 400 + s)
            if s == 0:
                pure_pages0[label] = pgs_g
                r0 = analyze_corpus(pgs_g, n_boot=BOOT_N, boot_seed=2026)
                pure_one[label] = r0
                rs.append(r0)
            else:
                rs.append(analyze_corpus(pgs_g, n_boot=0))
        summarize_multiseed(label, rs)
        sys.stdout.flush()

    print('\n  Один прогон каждого режима с 95% ДИ (seed=400), бин 50–149:')
    print_header()
    for label, _ in pure_specs[1:]:
        print(fmt_row(label, pure_one[label], '50-149'))
    print('  То же, бин 150+:')
    for label, _ in pure_specs[1:]:
        print(fmt_row(label, pure_one[label], '150+'))

    print('\n-- 1в. Полный activevocab2.generate (с активным словарём AV; 5 зёрен) --', flush=True)
    print('  (показывает, сколько σ и ρ добавляет сам активный словарь AV без Weights)')
    full_specs = [
        ('AV только (тест 27; W=0)', (0.3, 5, 100, 0.5), dict(A=0.0, B=0.0), (0.0, 0.0, 0)),
        ('AV + W(0.6, 0.5, 200) [нечёт.]', (0.3, 5, 100, 0.5), dict(A=0.01, B=0.0), (0.6, 0.5, 200)),
        ('AV + W(0.3, 0.9, 200)', (0.3, 5, 100, 0.5), dict(A=0.01, B=0.0), (0.3, 0.9, 200)),
        ('AV + W(0.6, 0.0, 200)', (0.3, 5, 100, 0.5), dict(A=0.01, B=0.0), (0.6, 0.0, 200)),
        ('AV + W(1.0, 0.9, 50) [чёт.]', (0.3, 5, 300, 0.5), dict(A=0.02, B=0.0), (1.0, 0.9, 50)),
    ]
    full_one = {}
    full_pages0 = {}
    for label, av, q, wpar in full_specs:
        rs = []
        for s in range(5):
            pgs_g = gen_av2_pages(ctx, av, q, wpar, 500 + s)
            if s == 0:
                full_pages0[label] = pgs_g
                r0 = analyze_corpus(pgs_g, n_boot=BOOT_N, boot_seed=2026)
                full_one[label] = r0
                rs.append(r0)
            else:
                rs.append(analyze_corpus(pgs_g, n_boot=0))
        summarize_multiseed(label, rs)
        sys.stdout.flush()

    # =========================================================================
    # 2. MAIN COMPARISON TABLE (REAL CORPORA + TEST 28 GENERATORS)
    # =========================================================================
    print('\n==== 2. ОСНОВНОЕ СРАВНЕНИЕ: РУКОПИСЬ, ПРОЗА, СТИХИ, ГЕНЕРАТОР ====')

    corpora = [
        ('Войнич (внутри раздела и языка)', V, MIN_PAGE_WORDS, False),
        ('Войнич (только строго смежные стр.)', V, MIN_PAGE_WORDS, True),
        ('Войнич (без деления на разделы)', [('X', ws) for _, ws in V], MIN_PAGE_WORDS, False),
        ('Войнич, язык A (внутри раздела)', [x for x in V if x[0][1] == 'A'], MIN_PAGE_WORDS, False),
        ('Войнич, язык B (внутри раздела)', [x for x in V if x[0][1] == 'B'], MIN_PAGE_WORDS, False),
        ('Цезарь (проза, стр.=300)', caesar, MIN_PAGE_WORDS, False),
        ('Боккаччо (проза, стр.=300)', boccaccio, MIN_PAGE_WORDS, False),
        ('Данте (стих, стр.=300)', dante, MIN_PAGE_WORDS, False),
        ('Макер (стих-травник, стр.=глава)', macer, 1, False),
    ]
    corpus_res = {}
    for label, pgs, min_w, contig in corpora:
        corpus_res[label] = analyze_corpus(pgs, min_words=min_w, contiguous_only=contig,
                                           n_boot=BOOT_N, boot_seed=2026)

    # Add single-seed representative runs of test 28 generators (seed=500) + test 27 baseline
    gen_rows = [
        ('Ген. тест 28 нечёт. (0.6,0.5,N=200)', full_one['AV + W(0.6, 0.5, 200) [нечёт.]']),
        ('Ген. тест 28 чёт. (1.0,0.9,N=50)', full_one['AV + W(1.0, 0.9, 50) [чёт.]']),
        ('Ген. тест 27 (только AV, W=0)', full_one['AV только (тест 27; W=0)']),
        ('Ген. Weights (0.6,0.5,N=200, без AV)', pure_one['Weights (σ=0.6, ρ=0.5, N=200)']),
    ]

    print('\n-- 2а. Обзор размеров корпусов --')
    for label, pgs, min_w, contig in corpora:
        r = corpus_res[label]
        tot_w = sum(len(ws) for _, ws in pgs if len(ws) >= min_w)
        n50 = r['bins']['50-149']['n_words'] if r['bins']['50-149'] else 0
        n150 = r['bins']['150+']['n_words'] if r['bins']['150+'] else 0
        print(f'  {label:40s} слов={tot_w:6d}  стр.={r["n_pages"]:3d}  пар={r["n_pairs"]:3d}  слоёв={r["n_strata"]:2d}  (50-149: {n50:2d}, 150+: {n150:2d})')

    for bname, _, _ in BINS:
        print(f'\n-- 2б. Частота слов {bname} --')
        print_header()
        for label, _, _, _ in corpora:
            print(fmt_row(label, corpus_res[label], bname))
        print('  ' + '-' * 134)
        for label, r in gen_rows:
            print(fmt_row(label, r, bname))
        print(fmt_row('Контроль: Войнич перемешан (seed=100)', shuf_one, bname))

    # =========================================================================
    # 3. DIAGNOSTICS: LAG DECAY, VOYNICH STRATA, EXTREME WORDS
    # =========================================================================
    print('\n==== 3. ДОПОЛНИТЕЛЬНАЯ ДИАГНОСТИКА ====')

    print('\n-- 3а. Затухание корреляции по лагам k = 1, 2, 3, 5 (сырое ln(1+γ_k)/ln(1+γ_0)) --')
    print(f'  {"текст":38s} {"бин":6s} {"γ_0":>7s} {"k=1":>7s} {"k=2":>7s} {"k=3":>7s} {"k=5":>7s}')
    diag_corpora = [
        ('Войнич (раздел+язык)', V, MIN_PAGE_WORDS),
        ('Цезарь (стр.=300)', caesar, MIN_PAGE_WORDS),
        ('Боккаччо (стр.=300)', boccaccio, MIN_PAGE_WORDS),
        ('Данте (стр.=300)', dante, MIN_PAGE_WORDS),
        ('Макер (главы)', macer, 1),
        ('Ген. тест 28 нечёт. (seed=500)', full_pages0['AV + W(0.6, 0.5, 200) [нечёт.]'], MIN_PAGE_WORDS),
        ('Ген. Weights (0.6,0.5,N=200)', pure_pages0['Weights (σ=0.6, ρ=0.5, N=200)'], MIN_PAGE_WORDS),
    ]
    for label, pgs, min_w in diag_corpora:
        lp = lag_profile(pgs, lags=(1, 2, 3, 5), min_words=min_w)
        for bname, _, _ in BINS:
            item = lp.get(bname)
            if item is None:
                continue
            mg0, prof = item
            print(f'  {label:38s} {bname:6s} {mg0:+7.3f}' + ''.join(f'{fmt_f(prof[d], True):>7s}' for d in (1, 2, 3, 5)))

    print('\n-- 3б. Крупные слои рукописи по отдельности (слова частоты >= 20 внутри слоя) --')
    major_strata = [('H', 'A'), ('H', 'B'), ('B', 'B'), ('S', 'B'), ('P', 'A')]
    for sk in major_strata:
        sub = [x for x in V if x[0] == sk]
        # Use a local bin >= 20 inside the stratum so smaller strata have enough words
        skeys, infos, strata_pages, tot, n_pg, n_pr = organize_strata(sub)
        info = infos[sk]
        w_counts = [Counter(ws) for ws in strata_pages[sk]]
        words = sorted(w for w, c in tot.items() if c >= 20)
        g0s = []; g1s = []; tot_cc = 0.0
        for w in words:
            ys = [c[w] for c in w_counts]
            C = sum(ys); N = info['N']; ps = info['ps']
            fpc = (N - C) / (N - 1.0); cc = C * (C - 1)
            b0 = sum((y - C * p) ** 2 - y * (1.0 - p) * fpc for y, p in zip(ys, ps))
            b1 = sum((ys[i] - C * ps[i]) * (ys[j] - C * ps[j]) + C * ps[i] * ps[j] * fpc for i, j in info['pairs'])
            g0s.append(b0 / (cc * info['sp2']))
            g1s.append(b1 / (cc * info['sp1']))
            tot_cc += cc
        sig_s, rho_s = invert_ar1(statistics.median(g0s), statistics.median(g1s), [(tot_cc, info)])
        sig_sn = math.sqrt(math.log(1.0 + max(0.0, statistics.median(g0s))))
        print(f'  слой {str(sk):12s} стр.={n_pg:2d}  слов(>=20)={len(words):3d}  σ={sig_s:.2f} (naive {sig_sn:.2f})  ρ={fmt_f(rho_s, True)}')

    print('\n-- 3в. Примеры слов с наибольшим и наименьшим σ --')
    for label in ['Войнич (внутри раздела и языка)', 'Цезарь (проза, стр.=300)',
                  'Боккаччо (проза, стр.=300)', 'Данте (стих, стр.=300)',
                  'Макер (стих-травник, стр.=глава)']:
        print(f'  {label}:')
        for bname, _, _ in BINS:
            b = corpus_res[label]['bins'].get(bname)
            if not b:
                continue
            pw = sorted(b['per_word'], key=lambda t: -t[2])
            hi_s = ', '.join(f'{w}({c}) σ={s:.2f}' for w, c, s, _, _, _ in pw[:6])
            lo_s = ', '.join(f'{w}({c}) σ={s:.2f}' for w, c, s, _, _, _ in pw[-5:])
            print(f'    {bname:6s} топ σ: {hi_s}')
            print(f'    {bname:6s} мин σ: {lo_s}')


if __name__ == '__main__':
    main()
