"""Page excess of one-sign-apart pairs decomposed by scribe (hand), section, and quire.

Checks how much of the Voynich manuscript's page excess (1.324, section 95/118) and especially its FF share
(0.73 [0.67-0.79], section 118) remains when partner pages are restricted to the same scribe (hand), section,
hand + section, or quire inside each Currier language (A, B), and measures the corresponding between-group
excess ('hand within language', 'section within language', 'quire within language'), top-20 FF pairs, and
a ReF German manuscript control (two manuscripts glued as two 'scribes' of one language).

Usage:
  python3 -I scripts/page_within_hand.py --gates   # run known-answer gates only
  python3 -I scripts/page_within_hand.py           # run gates (abort on failure), then full analysis
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_pair_anatomy as CP
import line_ladder as LL
import line_set as LS
import narrow_rule as NR
import near_anatomy as NA
import near_residual as RD
import nomenclator_anatomy as NAN
import oracle_handout as OH
import ref_bases_code as RB
import sandhi as sd
import voy

SEED_BASE = NR.SEED + 14600
SEED_SHUF_HAND = SEED_BASE + 1
SEED_SHUF_LANG = SEED_BASE + 2
SEED_BOOT_EX = SEED_BASE + 10
N_BOOT_EX = 300
MIN_PARTNER_WORDS = 50
FCLS = NA.FCLS
FIDX = {c: i for i, c in enumerate(FCLS)}


# ---------- data loading & filtering ----------

def load_manuscript():
    """Load paragraph lines with lang in ('A', 'B'), grouped by page in book order.
    Matches near_residual.manuscript() (197 pages, 34 309 words) plus hand and quire metadata."""
    L = [l for l in voy.lines(voy.load('data/pages.json')) if l['words'] and l['lang'] in ('A', 'B')]
    pages, meta, last = [], [], None
    for l in L:
        if l['page'] != last:
            pages.append([])
            meta.append(dict(page=l['page'], lang=l['lang'], hand=l['hand'],
                             section=l['section'], quire=l['quire']))
            last = l['page']
        pages[-1].append(l['words'])
    return pages, meta


def filter_group(pages, meta, key_fn):
    """Keep pages whose group key is not None and has at least one other page with >= MIN_PARTNER_WORDS words.
    Returns (kept_idx, gkeys, excluded_info)."""
    nwords = [sum(len(l) for l in p) for p in pages]
    raw_keys = [key_fn(m) for m in meta]
    by = defaultdict(list)
    for i, k in enumerate(raw_keys):
        if k is not None:
            by[k].append(i)
    kept, gkeys, excl = [], [], []
    for i, m in enumerate(meta):
        k = raw_keys[i]
        if k is None:
            excl.append((m['page'], nwords[i], 'нет метаданных'))
            continue
        others50 = [j for j in by[k] if j != i and nwords[j] >= MIN_PARTNER_WORDS]
        if not others50:
            excl.append((m['page'], nwords[i], f'нет партнёра ≥50 слов в {k}'))
            continue
        kept.append(i)
        gkeys.append(k)
    return kept, gkeys, excl


def fclass_pair(freq, a, b):
    return ''.join(sorted(NA.fclass(freq[a]) + NA.fclass(freq[b]), key='RMF'.index))


def pair_alt(a, b):
    return RD.alt(a, b)


# ---------- exact counts, decomposition, and bootstrap ----------

def exact_page_group(flat, inner_keys, outer_keys=None, need_boot=True, seed=SEED_BOOT_EX):
    """Exact all-partners pair counts for same-page vs within-inner-group, and (if outer_keys is given
    and differs from inner_keys) within-inner-group vs between-inner-groups-within-outer-group.
    Verifies exact identity with oracle_handout.Objective."""
    if outer_keys is None:
        outer_keys = inner_keys
    n_pages = len(flat)
    freq = Counter(w for p in flat for w in p)
    types = [w for w, _ in sorted(freq.items(), key=lambda x: (-x[1], x[0]))]
    tidx = {w: i for i, w in enumerate(types)}
    nb = CP.near_sets(types)

    obj_in = OH.Objective(flat, inner_keys, types)
    obj_out = OH.Objective(flat, outer_keys, types)

    N_same = obj_in.S_tot
    N_within = obj_in.T_tot
    N_outer = obj_out.T_tot
    N_between = N_outer - N_within

    S_same = [0] * 6
    S_within = [0] * 6
    S_between = [0] * 6
    for a in types:
        ia = tidx[a]
        for b in nb.get(a, ()):
            if a < b:
                ib = tidx[b]
                s, t_in = obj_in.st(ia, ib)
                _, t_out = obj_out.st(ia, ib)
                t_bt = t_out - t_in
                ci = FIDX[fclass_pair(freq, a, b)]
                S_same[ci] += s
                S_within[ci] += t_in
                S_between[ci] += t_bt

    def pack_stats(num_a, den_a, num_b, den_b):
        if den_a <= 0 or den_b <= 0:
            return dict(ratio=float('nan'), rare=float('nan'), FF=float('nan'),
                        r_a=float('nan'), r_b=float('nan'), exc=float('nan'),
                        cls={c: float('nan') for c in FCLS})
        tot_a = sum(num_a) / den_a
        tot_b = sum(num_b) / den_b
        exc = tot_a - tot_b
        ratio = tot_a / tot_b if tot_b > 0 else float('nan')
        cls = {}
        for c, i in FIDX.items():
            cls[c] = (num_a[i] / den_a - num_b[i] / den_b) / exc if exc > 0 else float('nan')
        rare = cls['RR'] + cls['RM'] + cls['RF'] if exc > 0 else float('nan')
        ff = cls['FF'] if exc > 0 else float('nan')
        return dict(ratio=ratio, rare=rare, FF=ff, r_a=tot_a, r_b=tot_b, exc=exc, cls=cls)

    page_in = pack_stats(S_same, N_same, S_within, N_within)
    group_out = pack_stats(S_within, N_within, S_between, N_between) if N_between > 0 else None

    # Cross-check exact ratio against oracle_handout.State
    oh_ratio = OH.State(obj_in, types, nb).r()
    assert abs(page_in['ratio'] - oh_ratio) <= 1e-12, (page_in['ratio'], oh_ratio)

    out = dict(
        page_in=page_in,
        group_out=group_out,
        N_same=N_same,
        N_within=N_within,
        N_between=N_between,
        n_pages=n_pages,
        n_words=sum(len(p) for p in flat),
    )

    if need_boot:
        # Precompute per-page same counts and per-page-pair counts (only within same outer group)
        cnt = [Counter(p) for p in flat]
        n_p = [len(p) for p in flat]
        same_u = [[0] * 6 for _ in range(n_pages)]
        for u, cu in enumerate(cnt):
            for a, ca in cu.items():
                for b in nb.get(a, ()):
                    if a < b and b in cu:
                        same_u[u][FIDX[fclass_pair(freq, a, b)]] += ca * cu[b]
        # Pair list for u < v in same outer group: (u, v, same_inner, nu_nv, counts_6)
        by_out = defaultdict(list)
        for u, ok in enumerate(outer_keys):
            by_out[ok].append(u)
        edges = []
        # Map each word to pages containing it (fast sparse pair construction)
        for ok, idxs in sorted(by_out.items(), key=lambda x: str(x[0])):
            for i_pos, u in enumerate(idxs):
                cu = cnt[u]
                nu = n_p[u]
                # Pre-expand near neighbours of words on page u -> list of (b, ca, ci)
                near_u = defaultdict(list)
                for a, ca in cu.items():
                    for b in nb.get(a, ()):
                        near_u[b].append((ca, FIDX[fclass_pair(freq, a, b)]))
                for v in idxs[i_pos + 1:]:
                    cv = cnt[v]
                    c6 = [0] * 6
                    for b, cb in cv.items():
                        lst = near_u.get(b)
                        if lst:
                            for ca, ci in lst:
                                c6[ci] += ca * cb
                    edges.append((u, v, inner_keys[u] == inner_keys[v], nu * n_p[v], tuple(c6)))

        rng = random.Random(seed)
        pi_boot = defaultdict(list)
        go_boot = defaultdict(list)
        n_same_u = [n * (n - 1) / 2 for n in n_p]
        for _ in range(N_BOOT_EX):
            w = [0] * n_pages
            for _ in range(n_pages):
                w[rng.randrange(n_pages)] += 1
            bs_s = [0] * 6
            bs_w = [0] * 6
            bs_b = [0] * 6
            bn_s = bn_w = bn_b = 0.0
            for u, wu in enumerate(w):
                if wu:
                    bn_s += wu * n_same_u[u]
                    su = same_u[u]
                    for ci in range(6):
                        bs_s[ci] += wu * su[ci]
            for u, v, same_in, n_uv, c6 in edges:
                wu = w[u]
                if not wu:
                    continue
                wv = w[v]
                if not wv:
                    continue
                wt = wu * wv
                if same_in:
                    bn_w += wt * n_uv
                    for ci in range(6):
                        bs_w[ci] += wt * c6[ci]
                else:
                    bn_b += wt * n_uv
                    for ci in range(6):
                        bs_b[ci] += wt * c6[ci]
            st_pi = pack_stats(bs_s, bn_s, bs_w, bn_w)
            for k in ('ratio', 'rare', 'FF'):
                if not math.isnan(st_pi[k]):
                    pi_boot[k].append(st_pi[k])
            if N_between > 0 and bn_w > 0 and bn_b > 0:
                st_go = pack_stats(bs_w, bn_w, bs_b, bn_b)
                for k in ('ratio', 'rare', 'FF'):
                    if not math.isnan(st_go[k]):
                        go_boot[k].append(st_go[k])

        def ci_of(d):
            res = {}
            for k in ('ratio', 'rare', 'FF'):
                xs = sorted(d[k])
                if len(xs) >= 20:
                    res[k] = (xs[int(0.025 * len(xs))], xs[min(len(xs) - 1, int(0.975 * len(xs)) - 1)])
                else:
                    res[k] = (float('nan'), float('nan'))
            return res

        out['page_in_ci'] = ci_of(pi_boot)
        out['group_out_ci'] = ci_of(go_boot) if N_between > 0 else None
        out['group_out_boot_n'] = len(go_boot['ratio']) if N_between > 0 else 0
    return out


# ---------- 5-partner line_ladder + nomenclator_anatomy for one group ----------

def line_ladder_for_group(pages, meta, kept, gkeys):
    """Run line_ladder.ladder + summary with l['lang'] replaced by the partner group key."""
    L = []
    for idx, gk in zip(kept, gkeys):
        m = meta[idx]
        sec = m['section'] or '-'
        for ws in pages[idx]:
            L.append(dict(words=ws, page=m['page'], section=sec, lang=gk))
    acc = LL.ladder(L)
    return LL.summary(acc)


def nan_for_group(pages, kept, gkeys):
    """Run nomenclator_anatomy.count + shares + boot with group keys instead of language."""
    flat = [[w for l in pages[i] for w in l] for i in kept]
    C = NAN.count(flat, gkeys)
    s = NAN.shares(C)
    ci = NAN.boot(C)
    return s, ci


# ---------- worker jobs (multiprocessing fork) ----------

_G = {}


def _eval_group_job(arg):
    name, key_id, lang_filter, seed = arg
    pages, meta = _G['pages'], _G['meta']
    if lang_filter is not None:
        sel = [i for i, m in enumerate(meta) if m['lang'] == lang_filter]
        pages = [pages[i] for i in sel]
        meta = [meta[i] for i in sel]
    key_fn = GROUP_FNS[key_id]
    kept, gkeys, excl = filter_group(pages, meta, key_fn)
    flat = [[w for l in pages[i] for w in l] for i in kept]
    outer_keys = [meta[i]['lang'] for i in kept]
    ex = exact_page_group(flat, gkeys, outer_keys=outer_keys, need_boot=True, seed=seed)
    ll = line_ladder_for_group(pages, meta, kept, gkeys)
    ns, nci = nan_for_group(pages, kept, gkeys)
    return name, dict(
        name=name,
        n_total=len(pages),
        n_kept=len(kept),
        n_excl=len(excl),
        excl=excl,
        ex=ex,
        ll=ll,
        nan=ns,
        nan_ci=nci,
    )


def _eval_nested_job(arg):
    name, inner_id, outer_id, lang_filter, seed = arg
    pages, meta = _G['pages'], _G['meta']
    if lang_filter is not None:
        sel = [i for i, m in enumerate(meta) if m['lang'] == lang_filter]
        pages = [pages[i] for i in sel]
        meta = [meta[i] for i in sel]
    in_fn = GROUP_FNS[inner_id]
    out_fn = GROUP_FNS[outer_id]
    kept, gkeys, excl = filter_group(pages, meta, in_fn)
    flat = [[w for l in pages[i] for w in l] for i in kept]
    outer_keys = [out_fn(meta[i]) for i in kept]
    ex = exact_page_group(flat, gkeys, outer_keys=outer_keys, need_boot=True, seed=seed)
    return name, dict(name=name, n_kept=len(kept), n_excl=len(excl), ex=ex)


def shuffle_within(pages, group_keys, seed):
    """Shuffle all tokens across pages inside each group, preserving page and line lengths."""
    rng = random.Random(seed)
    by = defaultdict(list)
    for i, g in enumerate(group_keys):
        by[g].append(i)
    new_pages = [None] * len(pages)
    for g in sorted(by, key=str):
        idxs = by[g]
        ws = [w for i in idxs for l in pages[i] for w in l]
        rng.shuffle(ws)
        pos = 0
        for i in idxs:
            pg = []
            for l in pages[i]:
                pg.append(ws[pos:pos + len(l)])
                pos += len(l)
            new_pages[i] = pg
    return new_pages


def _gate_shuffle_job(kind):
    pages, meta = _G['pages'], _G['meta']
    kept, gkeys, _ = filter_group(pages, meta, GROUP_FNS['lang_hand'])
    k_pages = [pages[i] for i in kept]
    k_meta = [meta[i] for i in kept]
    langs = [m['lang'] for m in k_meta]
    if kind == 'orig':
        sh_pages = k_pages
    elif kind == 'shuf_hand':
        sh_pages = shuffle_within(k_pages, gkeys, SEED_SHUF_HAND)
    elif kind == 'shuf_lang':
        sh_pages = shuffle_within(k_pages, langs, SEED_SHUF_LANG)
    else:
        raise ValueError(kind)
    flat = [[w for l in p for w in l] for p in sh_pages]
    ex = exact_page_group(flat, gkeys, outer_keys=langs, need_boot=False)
    ll = line_ladder_for_group(sh_pages, k_meta, list(range(len(sh_pages))), gkeys)
    return kind, dict(
        page_in=ex['page_in']['ratio'],
        hand_in_lang=ex['group_out']['ratio'],
        ll_po=ll['po'],
    )


# ---------- item 3: top 20 FF pairs ----------

def top_ff_pairs(pages, meta, top_n=20, lang_filter=None):
    """Top FF pairs by exact contribution to 'hand within language' and 'page within hand'."""
    if lang_filter is not None:
        sel = [i for i, m in enumerate(meta) if m['lang'] == lang_filter]
        pages = [pages[i] for i in sel]
        meta = [meta[i] for i in sel]
    kept, gkeys, _ = filter_group(pages, meta, GROUP_FNS['lang_hand'])
    flat = [[w for l in pages[i] for w in l] for i in kept]
    langs = [meta[i]['lang'] for i in kept]
    hands = [meta[i]['hand'] for i in kept]
    freq = Counter(w for p in flat for w in p)
    types = [w for w, _ in sorted(freq.items(), key=lambda x: (-x[1], x[0]))]
    tidx = {w: i for i, w in enumerate(types)}
    nb = CP.near_sets(types)

    obj_in = OH.Objective(flat, gkeys, types)
    obj_out = OH.Objective(flat, langs, types)
    N_same = obj_in.S_tot
    N_within = obj_in.T_tot
    N_between = obj_out.T_tot - N_within

    hand_counts = defaultdict(Counter)
    hand_lang_counts = defaultdict(Counter)
    for p, h, lg in zip(flat, hands, langs):
        hand_counts[h].update(p)
        hand_lang_counts[(lg, h)].update(p)

    tot_same = tot_within = tot_between = 0
    ff_same = ff_within = ff_between = 0
    ff_rows = []
    for a in types:
        ia = tidx[a]
        fa = freq[a]
        for b in nb.get(a, ()):
            if a < b:
                ib = tidx[b]
                s, t_in = obj_in.st(ia, ib)
                _, t_out = obj_out.st(ia, ib)
                t_bt = t_out - t_in
                tot_same += s
                tot_within += t_in
                tot_between += t_bt
                if fa >= 20 and freq[b] >= 20:
                    ff_same += s
                    ff_within += t_in
                    ff_between += t_bt
                    c_hand = t_in / N_within - t_bt / N_between
                    c_page = s / N_same - t_in / N_within
                    ff_rows.append(dict(
                        a=a, b=b, alt=pair_alt(a, b),
                        c_hand=c_hand, c_page=c_page,
                        s=s, t_in=t_in, t_bt=t_bt,
                    ))

    exc_hand_tot = tot_within / N_within - tot_between / N_between
    exc_hand_ff = ff_within / N_within - ff_between / N_between
    exc_page_tot = tot_same / N_same - tot_within / N_within
    exc_page_ff = ff_same / N_same - ff_within / N_within

    by_hand = sorted(ff_rows, key=lambda r: (-r['c_hand'], r['a'], r['b']))[:top_n]
    by_hand_neg = sorted(ff_rows, key=lambda r: (r['c_hand'], r['a'], r['b']))[:10]
    by_page = sorted(ff_rows, key=lambda r: (-r['c_page'], r['a'], r['b']))[:top_n]

    hand_list = sorted(hand_counts.keys())
    return dict(
        by_hand=by_hand,
        by_hand_neg=by_hand_neg,
        by_page=by_page,
        exc_hand_tot=exc_hand_tot,
        exc_hand_ff=exc_hand_ff,
        exc_page_tot=exc_page_tot,
        exc_page_ff=exc_page_ff,
        hand_counts=hand_counts,
        hand_lang_counts=hand_lang_counts,
        hands=hand_list,
        n_ff_pairs=len(ff_rows),
        N_same=N_same,
        N_within=N_within,
        N_between=N_between,
    )


# ---------- item 4: ReF control ----------

def take_half_pages(pages, target):
    """Take whole pages from the start of a ReF manuscript up to target words (stopping at first page >= target)."""
    out, n = [], 0
    for p in pages:
        if n >= target:
            break
        out.append(p)
        n += sum(len(l) for l in p)
    return out, n


def _ref_control_job(arg):
    tag, path1, path2, split_same, seed = arg
    half = sd.N // 2
    if split_same:
        p_all, _ = RB.load(path1)
        # Split into two equal halves by word count (whole pages)
        tot = sum(len(l) for p in p_all for l in p)
        mid = min(half, tot // 2)
        p1, n1 = take_half_pages(p_all, mid)
        rest = p_all[len(p1):]
        p2, n2 = take_half_pages(rest, mid)
    else:
        p1_all, _ = RB.load(path1)
        p2_all, _ = RB.load(path2)
        p1, n1 = take_half_pages(p1_all, half)
        p2, n2 = take_half_pages(p2_all, sd.N - half)

    pages = p1 + p2
    meta = ([dict(page=f'H1_p{i}', lang='DE', hand='1', section='-', quire='-') for i in range(len(p1))] +
            [dict(page=f'H2_p{i}', lang='DE', hand='2', section='-', quire='-') for i in range(len(p2))])
    flat = [[w for l in p for w in l] for p in pages]
    langs = [m['lang'] for m in meta]
    hands = [(m['lang'], m['hand']) for m in meta]

    ex_lang = exact_page_group(flat, langs, outer_keys=langs, need_boot=True, seed=seed)
    ex_hand = exact_page_group(flat, hands, outer_keys=langs, need_boot=True, seed=seed + 1)

    kept_all = list(range(len(pages)))
    ll_lang = line_ladder_for_group(pages, meta, kept_all, langs)
    ll_hand = line_ladder_for_group(pages, meta, kept_all, hands)
    ns_lang, nci_lang = nan_for_group(pages, kept_all, langs)
    ns_hand, nci_hand = nan_for_group(pages, kept_all, hands)

    # Top 10 FF pairs driving 'hand within language' in the glued ReF text
    freq = Counter(w for p in flat for w in p)
    types = [w for w, _ in sorted(freq.items(), key=lambda x: (-x[1], x[0]))]
    tidx = {w: i for i, w in enumerate(types)}
    nb = CP.near_sets(types)
    obj_in = OH.Objective(flat, hands, types)
    obj_out = OH.Objective(flat, langs, types)
    N_w = obj_in.T_tot
    N_b = obj_out.T_tot - N_w
    c1 = Counter(w for p in flat[:len(p1)] for w in p)
    c2 = Counter(w for p in flat[len(p1):] for w in p)
    ff_top = []
    for a in types:
        if freq[a] < 20:
            continue
        ia = tidx[a]
        for b in nb.get(a, ()):
            if a < b and freq[b] >= 20:
                ib = tidx[b]
                _, t_in = obj_in.st(ia, ib)
                _, t_out = obj_out.st(ia, ib)
                t_bt = t_out - t_in
                ch = t_in / N_w - t_bt / N_b
                ff_top.append((ch, a, b, c1[a], c2[a], c1[b], c2[b]))
    ff_top.sort(key=lambda x: (-x[0], x[1], x[2]))
    ff_neg = sorted(ff_top, key=lambda x: (x[0], x[1], x[2]))[:5]

    return tag, dict(
        tag=tag, path1=path1, path2=path2,
        n1=n1, n2=n2, np1=len(p1), np2=len(p2),
        ex_lang=ex_lang, ex_hand=ex_hand,
        ll_lang=ll_lang, ll_hand=ll_hand,
        nan_lang=ns_lang, nan_lang_ci=nci_lang,
        nan_hand=ns_hand, nan_hand_ci=nci_hand,
        ff_top=ff_top[:10],
        ff_neg=ff_neg,
    )


GROUP_FNS = {
    'lang': lambda m: (m['lang'],),
    'lang_hand': lambda m: None if m['hand'] is None else (m['lang'], m['hand']),
    'lang_sec': lambda m: None if m['section'] is None else (m['lang'], m['section']),
    'lang_hand_sec': lambda m: None if (m['hand'] is None or m['section'] is None) else (m['lang'], m['hand'], m['section']),
    'lang_quire': lambda m: None if m['quire'] is None else (m['lang'], m['quire']),
}


# ---------- formatting helpers ----------

def fmt_ci(val, ci, dec=3):
    if math.isnan(val):
        return '—'
    f = f'{{:.{dec}f}}'
    if ci is None or math.isnan(ci[0]) or math.isnan(ci[1]):
        return f.format(val)
    return f'{f.format(val)} [{f.format(ci[0])}–{f.format(ci[1])}]'


# ---------- gates ----------

def run_gates(pool):
    pages, meta = _G['pages'], _G['meta']
    # Gate (a): reproduce 1.324 and section 118 composition on group 'язык'
    ll_orig = LL.summary(LL.ladder(LL.manuscript_lines()))
    kept_l, gkeys_l, excl_l = filter_group(pages, meta, GROUP_FNS['lang'])
    flat_l = [[w for l in pages[i] for w in l] for i in kept_l]
    ex_l = exact_page_group(flat_l, gkeys_l, outer_keys=gkeys_l, need_boot=False)
    ll_ab = line_ladder_for_group(pages, meta, kept_l, gkeys_l)
    ns_l, nci_l = nan_for_group(pages, kept_l, gkeys_l)

    ok_a = (
        len(excl_l) == 0
        and f'{ll_orig["po"]:.3f}' == '1.324'
        and f'{ll_ab["po"]:.3f}' == '1.324'
        and f'{ex_l["page_in"]["ratio"]:.3f}' == '1.324'
        and f'{ns_l["rare"]:.2f}' == '0.07'
        and f'{ns_l["FF"]:.2f}' == '0.73'
        and f'{nci_l["rare"][0]:.2f}' == '0.05' and f'{nci_l["rare"][1]:.2f}' == '0.08'
        and f'{nci_l["FF"][0]:.2f}' == '0.67' and f'{nci_l["FF"][1]:.2f}' == '0.79'
    )

    # Gates (b) and (c): shuffles within hand and within language
    sh = dict(pool.map(_gate_shuffle_job, ['orig', 'shuf_hand', 'shuf_lang']))
    orig = sh['orig']
    sh_h = sh['shuf_hand']
    sh_l = sh['shuf_lang']

    diff_h = abs(sh_h['hand_in_lang'] - orig['hand_in_lang'])
    ok_b = abs(sh_h['page_in'] - 1.0) <= 0.03 and diff_h <= 0.03
    ok_c = abs(sh_l['page_in'] - 1.0) <= 0.03 and abs(sh_l['hand_in_lang'] - 1.0) <= 0.03

    print('== Проверка на известном ответе (ворота) ==')
    print(f'  G(a) группа «язык» (197 стр. AB, исключено {len(excl_l)}): '
          f'line_ladder (все 207 стр.) {ll_orig["po"]:.3f}, line_ladder (AB) {ll_ab["po"]:.3f}, '
          f'Objective точное {ex_l["page_in"]["ratio"]:.3f} (нужно 1,324); '
          f'состав 118: с редким {fmt_ci(ns_l["rare"], nci_l["rare"], 2)} (0,07 [0,05–0,08]), '
          f'FF {fmt_ci(ns_l["FF"], nci_l["FF"], 2)} (0,73 [0,67–0,79]) {"✓" if ok_a else "✗"}')
    print(f'  G(b) перемешивание по страницам внутри писца (зерно {SEED_SHUF_HAND}): '
          f'«страница внутри писца» точное {sh_h["page_in"]:.3f} (5 партн. {sh_h["ll_po"]:.3f}; нужно 1 ± 0,03); '
          f'«писец внутри языка» {sh_h["hand_in_lang"]:.3f} против {orig["hand_in_lang"]:.3f} '
          f'(Δ = {sh_h["hand_in_lang"] - orig["hand_in_lang"]:+.4f}) {"✓" if ok_b else "✗"}')
    print(f'  G(c) перемешивание по страницам внутри языка (зерно {SEED_SHUF_LANG}): '
          f'«страница внутри писца» точное {sh_l["page_in"]:.3f} (5 партн. {sh_l["ll_po"]:.3f}), '
          f'«писец внутри языка» {sh_l["hand_in_lang"]:.3f} (оба 1 ± 0,03) {"✓" if ok_c else "✗"}')
    ok = ok_a and ok_b and ok_c
    print(f'  Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


# ---------- main run ----------

def main():
    gates_only = '--gates' in sys.argv
    pages, meta = load_manuscript()
    # Verify exact match with RD.manuscript()
    p_rd, _ = RD.manuscript()
    assert pages == p_rd, 'Loaded manuscript pages differ from near_residual.manuscript()'
    _G['pages'] = pages
    _G['meta'] = meta

    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        if not run_gates(pool):
            sys.exit(1)
        if gates_only:
            return

        # 1. Partner groups (a)-(e), overall and by language A / B
        group_specs = [
            ('(а) язык', 'lang', None, SEED_BOOT_EX + 1),
            ('(б) язык + писец', 'lang_hand', None, SEED_BOOT_EX + 2),
            ('(в) язык + раздел', 'lang_sec', None, SEED_BOOT_EX + 3),
            ('(г) язык + писец + раздел', 'lang_hand_sec', None, SEED_BOOT_EX + 4),
            ('(д) язык + тетрадь', 'lang_quire', None, SEED_BOOT_EX + 5),
            ('  [язык A] язык', 'lang', 'A', SEED_BOOT_EX + 11),
            ('  [язык A] язык + писец', 'lang_hand', 'A', SEED_BOOT_EX + 12),
            ('  [язык A] язык + раздел', 'lang_sec', 'A', SEED_BOOT_EX + 13),
            ('  [язык A] язык + писец + раздел', 'lang_hand_sec', 'A', SEED_BOOT_EX + 14),
            ('  [язык A] язык + тетрадь', 'lang_quire', 'A', SEED_BOOT_EX + 15),
            ('  [язык B] язык', 'lang', 'B', SEED_BOOT_EX + 21),
            ('  [язык B] язык + писец', 'lang_hand', 'B', SEED_BOOT_EX + 22),
            ('  [язык B] язык + раздел', 'lang_sec', 'B', SEED_BOOT_EX + 23),
            ('  [язык B] язык + писец + раздел', 'lang_hand_sec', 'B', SEED_BOOT_EX + 24),
            ('  [язык B] язык + тетрадь', 'lang_quire', 'B', SEED_BOOT_EX + 25),
        ]
        G_res = dict(pool.map(_eval_group_job, group_specs))

        # Additional nested decompositions to separate hand vs section
        nested_specs = [
            ('писец внутри (язык + раздел) [A+B]', 'lang_hand_sec', 'lang_sec', None, SEED_BOOT_EX + 31),
            ('писец внутри (язык + раздел) [B]', 'lang_hand_sec', 'lang_sec', 'B', SEED_BOOT_EX + 32),
            ('раздел внутри (язык + писец) [A+B]', 'lang_hand_sec', 'lang_hand', None, SEED_BOOT_EX + 33),
            ('раздел внутри (язык + писец) [A]', 'lang_hand_sec', 'lang_hand', 'A', SEED_BOOT_EX + 34),
            ('раздел внутри (язык + писец) [B]', 'lang_hand_sec', 'lang_hand', 'B', SEED_BOOT_EX + 35),
        ]
        N_res = dict(pool.map(_eval_nested_job, nested_specs))

        # 4. ReF German controls (run in parallel)
        ref_specs = [
            ('ReF: F229 + F120 (две рукописи)', 'ref-rub/F229', 'ref-mlu/F120', False, SEED_BOOT_EX + 41),
            ('ReF: F120 + F245 (две рук. XV в.)', 'ref-mlu/F120', 'ref-mlu/F245', False, SEED_BOOT_EX + 43),
            ('ReF: F229 (1-я и 2-я пол., 1 писец)', 'ref-rub/F229', 'ref-rub/F229', True, SEED_BOOT_EX + 45),
        ]
        R_res = dict(pool.map(_ref_control_job, ref_specs))

    # 3. Top 20 FF pairs (pooled A+B and Language B alone)
    ff = top_ff_pairs(pages, meta, top_n=20, lang_filter=None)
    ff_b = top_ff_pairs(pages, meta, top_n=20, lang_filter='B')

    # ---------- print metadata summary (quires & hands) ----------
    print('\n== 0. Справка по метаданным (197 страниц с языком A/B, 34 309 слов) ==')
    by_lh = Counter((m['lang'], m['hand']) for m in meta)
    by_lh_w = Counter()
    for p, m in zip(pages, meta):
        by_lh_w[(m['lang'], m['hand'])] += sum(len(l) for l in p)
    print('  (язык, писец): ' + ', '.join(
        f'{k[0]}/{k[1] or "?"}: {by_lh[k]} стр. ({by_lh_w[k]} сл.)'
        for k in sorted(by_lh, key=lambda x: (x[0], str(x[1])))))
    exA = G_res['  [язык A] язык + писец']['ex']
    exB = G_res['  [язык B] язык + писец']['ex']
    exAB = G_res['(б) язык + писец']['ex']
    print(f'  доли пар токенов (язык + писец): N_same A={exA["N_same"]/exAB["N_same"]:.1%} / B={exB["N_same"]/exAB["N_same"]:.1%}; '
          f'N_within A={exA["N_within"]/exAB["N_within"]:.1%} / B={exB["N_within"]/exAB["N_within"]:.1%}; '
          f'N_between A={exA["N_between"]/exAB["N_between"]:.1%} / B={exB["N_between"]/exAB["N_between"]:.1%}')
    q_ranges = defaultdict(list)
    for m in meta:
        q_ranges[m['quire']].append(m['page'])
    print('  тетради Q в data/pages.json (AB): ' + ', '.join(
        f'{q}: {len(ps)} стр. ({ps[0]}–{ps[-1]})' for q, ps in sorted(q_ranges.items())))

    # ---------- print Table 1: partner groups ----------
    print('\n== 1. Избыток страницы при разных группах партнёров ==')
    print(f'  {"группа партнёров":<32} {"точн. [95 %]":>21} {"5 партн. LL [95 %]":>21} {"стр.*":>6}  '
          f'{"с редким [95 %]":>18} {"FF [95 %]":>18}  {"точн.ред/FF":>11} {"искл.":>5}')
    for spec in group_specs:
        r = G_res[spec[0]]
        ex = r['ex']
        pi = ex['page_in']
        ll = r['ll']
        ns, nci = r['nan'], r['nan_ci']
        print(f'  {r["name"]:<32} {fmt_ci(pi["ratio"], ex["page_in_ci"]["ratio"], 3):>21} '
              f'{fmt_ci(ll["po"], ll["po_ci"], 3):>21} {ns["ratio"]:6.3f}  '
              f'{fmt_ci(ns["rare"], nci["rare"], 2):>18} {fmt_ci(ns["FF"], nci["FF"], 2):>18}  '
              f'{pi["rare"]:5.2f}/{pi["FF"]:5.2f} {r["n_excl"]:5d}')
    print('\n  Исключённые страницы (нет другой страницы с ≥50 словами в группе или нет метаданных):')
    for spec in group_specs[:5]:
        r = G_res[spec[0]]
        if r['excl']:
            desc = ', '.join(f'{p} ({w} сл., {why})' for p, w, why in r['excl'])
        else:
            desc = 'нет'
        print(f'    {r["name"]}: {r["n_excl"]} из {r["n_total"]} — {desc}')

    # ---------- print Table 2: group within language decomposition ----------
    print('\n== 2. Разложение: «группа внутри языка» (точные пары, все партнёры) ==')
    print(f'  {"уровень":<38} {"стр./группа":>12} {"группа/язык [95 %]":>21}  '
          f'{"с редким [95 %]":>18} {"FF [95 %]":>18}  {"RR/RM/RF/MM/MF/FF":>28}')
    decomp_rows = [
        ('писец внутри языка [A+B]', G_res['(б) язык + писец']['ex']),
        ('  писец внутри языка A (H1 vs H3:2с)', G_res['  [язык A] язык + писец']['ex']),
        ('  писец внутри языка B (H2/H3/H5)', G_res['  [язык B] язык + писец']['ex']),
        ('раздел внутри языка [A+B]', G_res['(в) язык + раздел']['ex']),
        ('  раздел внутри языка A', G_res['  [язык A] язык + раздел']['ex']),
        ('  раздел внутри языка B', G_res['  [язык B] язык + раздел']['ex']),
        ('писец + раздел внутри языка [A+B]', G_res['(г) язык + писец + раздел']['ex']),
        ('  писец + раздел внутри языка A', G_res['  [язык A] язык + писец + раздел']['ex']),
        ('  писец + раздел внутри языка B', G_res['  [язык B] язык + писец + раздел']['ex']),
        ('тетрадь внутри языка [A+B]', G_res['(д) язык + тетрадь']['ex']),
        ('  тетрадь внутри языка A', G_res['  [язык A] язык + тетрадь']['ex']),
        ('  тетрадь внутри языка B', G_res['  [язык B] язык + тетрадь']['ex']),
    ]
    for name, ex in decomp_rows:
        pi = ex['page_in']
        go = ex['group_out']
        gci = ex['group_out_ci']
        if go is None:
            print(f'  {name:<38} {pi["ratio"]:12.3f} {"—":>21}')
            continue
        cls_s = '/'.join(f'{go["cls"][c]:4.2f}' for c in FCLS)
        print(f'  {name:<38} {pi["ratio"]:12.3f} {fmt_ci(go["ratio"], gci["ratio"], 3):>21}  '
              f'{fmt_ci(go["rare"], gci["rare"], 2):>18} {fmt_ci(go["FF"], gci["FF"], 2):>18}  {cls_s:>28}')

    print('\n  Дополнительно — разделение писца и раздела (вложенные слои):')
    for spec in nested_specs:
        r = N_res[spec[0]]
        ex = r['ex']
        go = ex['group_out']
        gci = ex['group_out_ci']
        cls_s = '/'.join(f'{go["cls"][c]:4.2f}' for c in FCLS)
        print(f'  {spec[0]:<38} {ex["page_in"]["ratio"]:12.3f} {fmt_ci(go["ratio"], gci["ratio"], 3):>21}  '
              f'{fmt_ci(go["rare"], gci["rare"], 2):>18} {fmt_ci(go["FF"], gci["FF"], 2):>18}  {cls_s:>28}')

    # ---------- print Table 3: Top 20 FF pairs ----------
    def print_ff_table(title, rows, key, exc_tot, exc_ff, hands_list, hc_map):
        print(f'\n  -- {title} (весь избыток {exc_tot * 1e4:.3f} на 10⁴ пар, FF {exc_ff * 1e4:.3f})')
        h_hdr = ' '.join(f'H{h:>1}(a/b)' for h in hands_list)
        print(f'  {"#":>2} {"пара (a / b)":<22} {"прав.":<5} {"вкл.10⁴":>8} {"%всего":>7} {"%FF":>6}  {h_hdr}')
        acc = 0.0
        for idx, r in enumerate(rows, 1):
            v = r[key]
            acc += v
            cnts = ' '.join(f'{hc_map[h][r["a"]]:3d}/{hc_map[h][r["b"]]:<3d}' for h in hands_list)
            print(f'  {idx:2d} {r["a"] + " / " + r["b"]:<22} {r["alt"]:<5} {v * 1e4:8.3f} '
                  f'{100 * v / exc_tot:6.1f}% {100 * v / exc_ff:5.1f}%  {cnts}')
        print(f'  Сумма топ-{len(rows)}: {acc * 1e4:.3f} на 10⁴ пар = {100 * acc / exc_tot:.1f}% всего избытка, '
              f'{100 * acc / exc_ff:.1f}% избытка FF')

    print(f'\n== 3. Топ-20 пар FF (всего FF-пар на один знак в A+B: {ff["n_ff_pairs"]}, в B: {ff_b["n_ff_pairs"]}; '
          f'fRos/H4 и f115r исключены) ==')
    print('  (Примечание: в объединённом A+B доля пар языка A падает с 32,4 % в N_within до 5,4 % в N_between, '
          'поэтому в «писец внутри языка [A+B]» сверху оказываются частые пары языка A; для чистого сравнения писцов '
          'H2/H3/H5 ниже приведён отдельный список внутри языка B.)')
    print_ff_table('20 пар FF с наибольшим вкладом в «писец внутри языка» [A+B, 195 стр.]',
                   ff['by_hand'], 'c_hand', ff['exc_hand_tot'], ff['exc_hand_ff'], ff['hands'], ff['hand_counts'])
    print_ff_table('20 пар FF с наибольшим вкладом в «писец внутри языка B» [81 стр., H2/H3/H5]',
                   ff_b['by_hand'], 'c_hand', ff_b['exc_hand_tot'], ff_b['exc_hand_ff'], ff_b['hands'], ff_b['hand_counts'])
    print_ff_table('Топ-10 отрицательных пар FF в «писец внутри языка B» (чаще МЕЖДУ писцами — варианты написания)',
                   ff_b['by_hand_neg'], 'c_hand', ff_b['exc_hand_tot'], ff_b['exc_hand_ff'], ff_b['hands'], ff_b['hand_counts'])
    print_ff_table('20 пар FF с наибольшим вкладом в «страница внутри писца» [A+B, 195 стр.]',
                   ff['by_page'], 'c_page', ff['exc_page_tot'], ff['exc_page_ff'], ff['hands'], ff['hand_counts'])

    # ---------- print Table 4: ReF German control ----------
    print('\n== 4. Контроль на обычном тексте: две рукописи ReF как два «писца» одного языка ==')
    print(f'  {"склейка / уровень":<42} {"точн. [95 %]":>21} {"5 партн. LL [95 %]":>21}  '
          f'{"с редким [95 %]":>18} {"FF [95 %]":>18}  {"точн.ред/FF":>11}')
    for spec in ref_specs:
        r = R_res[spec[0]]
        print(f'\n  [{r["tag"]}] {r["path1"]} ({r["np1"]} стр., {r["n1"]} сл.) + '
              f'{r["path2"]} ({r["np2"]} стр., {r["n2"]} сл.), всего {r["n1"] + r["n2"]} сл.')
        el = r['ex_lang']
        eh = r['ex_hand']
        go = eh['group_out']
        gci = eh['group_out_ci']
        print(f'  {"  страница / другая (язык = склейка)":<42} '
              f'{fmt_ci(el["page_in"]["ratio"], el["page_in_ci"]["ratio"], 3):>21} '
              f'{fmt_ci(r["ll_lang"]["po"], r["ll_lang"]["po_ci"], 3):>21}  '
              f'{fmt_ci(r["nan_lang"]["rare"], r["nan_lang_ci"]["rare"], 2):>18} '
              f'{fmt_ci(r["nan_lang"]["FF"], r["nan_lang_ci"]["FF"], 2):>18}  '
              f'{el["page_in"]["rare"]:5.2f}/{el["page_in"]["FF"]:5.2f}')
        print(f'  {"  страница внутри «писца»":<42} '
              f'{fmt_ci(eh["page_in"]["ratio"], eh["page_in_ci"]["ratio"], 3):>21} '
              f'{fmt_ci(r["ll_hand"]["po"], r["ll_hand"]["po_ci"], 3):>21}  '
              f'{fmt_ci(r["nan_hand"]["rare"], r["nan_hand_ci"]["rare"], 2):>18} '
              f'{fmt_ci(r["nan_hand"]["FF"], r["nan_hand_ci"]["FF"], 2):>18}  '
              f'{eh["page_in"]["rare"]:5.2f}/{eh["page_in"]["FF"]:5.2f}')
        print(f'  {"  «писец» внутри языка (между рук.)":<42} '
              f'{fmt_ci(go["ratio"], gci["ratio"], 3):>21} '
              f'{"—":>21}  '
              f'{fmt_ci(go["rare"], gci["rare"], 2):>18} '
              f'{fmt_ci(go["FF"], gci["FF"], 2):>18}  '
              f'{go["rare"]:5.2f}/{go["FF"]:5.2f}')
        top5 = ', '.join(f'{a}/{b} ({c1a}/{c2a}; {c1b}/{c2b})' for _, a, b, c1a, c2a, c1b, c2b in r['ff_top'][:5])
        neg5 = ', '.join(f'{a}/{b} ({c1a}/{c2a}; {c1b}/{c2b})' for _, a, b, c1a, c2a, c1b, c2b in r['ff_neg'][:5])
        print(f'    топ-5 пар FF в «писце» (+): {top5}')
        print(f'    топ-5 пар FF между «писцами» (−): {neg5}')


if __name__ == '__main__':
    main()
