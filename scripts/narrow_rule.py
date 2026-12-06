"""Narrow scribal junction rule on top of natural-language word order, plus inverse problem on the manuscript.

Four natural-language bases (first 34,857 words each):
  - Caesar (sandhi.caesar, 9 words/line, blocks of 29 lines)
  - Dante (equivalent to sandhi.dante, verse = line, loaded in memory without writing to data/)
  - German prose 1400-1450 (sandhi.german, 6 manuscripts, manuscript lines)
  - Decameron (data/verse/decameron.txt, apostrophes glued, >=5-word lines, 9 words/line, blocks of 29 lines)

Three scribal rule types applied strictly inside lines (line-end word keeps ordinary ending in A;
line-start word keeps ordinary start in B and C):
  (A) Ending variant: n most frequent last signs get a distinct variant sign before trigger starts.
  (B) Start variant:  n most frequent first signs get a distinct variant sign after trigger ends.
  (C) Added prefix:   one new sign Q is prefixed before words starting with trigger starts after n most frequent ends.

Grid (fixed before run):
  n in (1, 2, 3, 5, 8)
  trigger set on the other side: '1' (top 1), '3' (top 3), 'half' (top len(alphabet)//2 by frequency)
  firing probability p in (1.0, 0.6)

Measures: within-line junction excess (bits, naibbe.junction), across-line junction excess & ratio
(sandhi.across), rule width K (rule_size.rule_size), share of net excess in the single strongest cell
(junction_table method, 200 shuffles), hapax share among types, h2 (voy.h2), mean word length (signs).

Inverse problem on the manuscript (ZL3b, EVA):
  Manuscript shuffled inside lines, then word starts rewritten using the first m cells of rule_size(ms)
  for m in (0, 1, 3, 8, 15, 44) via redraw-style start-family sampling (strict w[1:], w[1:] + q-pairs,
  and strong p=0.98 redraw).

Usage:
  python3 -I scripts/narrow_rule.py             # full run (selftest + baselines + 360 grid + inverse)
  python3 -I scripts/narrow_rule.py --selftest  # known-answer check only
"""
import multiprocessing  # noqa: F401  (import stdlib struct before scripts/struct.py shadows it)
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alphabet_pairs as AP
import naibbe as NB
import rule_size as RS
import sandhi as sd
import units as un
import voy

SEED = 7500
CELL_PERM = 200
CELL_SEED = 6101
PROCS = max(1, min(12, (os.cpu_count() or 2) - 2))

NS = (1, 2, 3, 5, 8)
TSETS = ('1', '3', 'half')
PROBS = (1.0, 0.6)
KINDS = ('A', 'B', 'C')
INV_MS = (0, 1, 3, 8, 15, 44)

PUA_BASE = 0xE100


# ---------- loading bases without writing anything to data/ ----------

def load_dante():
    """Identical to sandhi.dante(), but filters Wikisource interlanguage links in memory (no write to data/)."""
    with open('data/verse/dante.txt', encoding='utf-8') as f:
        t = ''.join(l for l in f if not re.match(r'[a-z]{2,3}:', l))
    t = t.replace('\u2019', '').replace("'", '')
    out = []
    for ch in re.split(r'\n==[^=\n]+==\n', t)[1:]:
        cl = []
        for l in ch.split('\n'):
            if l.lstrip().startswith('<'):
                continue
            l = re.sub(r'\[p\.[^\]]*\]', ' ', l)
            if re.search(r'fonte del testo|Citazioni di questo|Decameron|Indice', l):
                continue
            ws = un.norm(l)
            if ws:
                cl.append(ws)
        if cl:
            out.append(cl)
    return sd.cut(out)


def load_decameron():
    """Decameron prose: apostrophes glued (like Dante), short title/metadata lines (<5 words) dropped (like units.py),
    chopped into 9-word lines, first 34,857 words, grouped into 29-line blocks."""
    ls = [l for l in un.chapters('data/verse/decameron.txt', True) if len(l) >= 5]
    return sd.blocks(un.take(un.chop(ls, 9), sd.N))


def load_bases():
    return [
        ('Цезарь', sd.caesar()),
        ('Данте', load_dante()),
        ('Немецкая проза', sd.german()),
        ('Декамерон', load_decameron()),
    ]


# ---------- sign ordering and scribal rules ----------

def sorted_signs(counter):
    return [s for s, _ in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))]


def corpus_edge_order(chs):
    ws = [w for l in sd.flat(chs) for w in l]
    ec = Counter(w[-1] for w in ws)
    sc = Counter(w[0] for w in ws)
    return sorted_signs(ec), sorted_signs(sc), ec, sc


def pick_tset(ordered_signs, tset):
    if tset == '1':
        k = 1
    elif tset == '3':
        k = 3
    elif tset == 'half':
        k = len(ordered_signs) // 2
    else:
        raise ValueError(tset)
    return ordered_signs[:k]


def apply_rule(chs, kind, n, tset, p, seed, cross=False):
    """Apply scribal rule (A, B, or C) to chapters -> lines -> words.
    Returns (new_chs, meta_dict) where meta_dict holds human-readable sign labels and rule stats.
    Trigger conditions are evaluated on the original words of each line (no chained self-modification via 1-char words).
    """
    end_ord, start_ord, ec, sc = corpus_edge_order(chs)
    rng = random.Random(seed)
    labels = {}
    fired = 0
    eligible = 0

    if kind == 'A':
        targets = end_ord[:n]
        trig = set(pick_tset(start_ord, tset))
        trig_list = pick_tset(start_ord, tset)
        alt = {e: chr(PUA_BASE + i) for i, e in enumerate(targets)}
        for e, ch_code in alt.items():
            labels[ch_code] = f"{e}'"
        out = []
        for ch in chs:
            nch = []
            for li, l in enumerate(ch):
                nl = list(l)
                for i in range(len(l) - 1):
                    e = l[i][-1]
                    if e in alt and l[i + 1][0] in trig:
                        eligible += 1
                        if p >= 1.0 or rng.random() < p:
                            nl[i] = l[i][:-1] + alt[e]
                            fired += 1
                if cross and li + 1 < len(ch):
                    e = l[-1][-1]
                    if e in alt and ch[li + 1][0][0] in trig:
                        eligible += 1
                        if p >= 1.0 or rng.random() < p:
                            nl[-1] = l[-1][:-1] + alt[e]
                            fired += 1
                nch.append(nl)
            out.append(nch)
        n_forms = len(targets)
        n_combos = len(targets) * len(trig)

    elif kind == 'B':
        targets = start_ord[:n]
        trig = set(pick_tset(end_ord, tset))
        trig_list = pick_tset(end_ord, tset)
        alt = {s: chr(PUA_BASE + i) for i, s in enumerate(targets)}
        for s, ch_code in alt.items():
            labels[ch_code] = f"{s}'"
        out = []
        for ch in chs:
            nch = []
            for li, l in enumerate(ch):
                nl = list(l)
                if cross and li > 0:
                    s = l[0][0]
                    if ch[li - 1][-1][-1] in trig and s in alt:
                        eligible += 1
                        if p >= 1.0 or rng.random() < p:
                            nl[0] = alt[s] + l[0][1:]
                            fired += 1
                for i in range(1, len(l)):
                    s = l[i][0]
                    if l[i - 1][-1] in trig and s in alt:
                        eligible += 1
                        if p >= 1.0 or rng.random() < p:
                            nl[i] = alt[s] + l[i][1:]
                            fired += 1
                nch.append(nl)
            out.append(nch)
        n_forms = len(targets)
        n_combos = len(targets) * len(trig)

    elif kind == 'C':
        ends = set(end_ord[:n])
        targets = end_ord[:n]
        trig = set(pick_tset(start_ord, tset))
        trig_list = pick_tset(start_ord, tset)
        qchar = chr(PUA_BASE)
        labels[qchar] = 'Q'
        out = []
        for ch in chs:
            nch = []
            for li, l in enumerate(ch):
                nl = list(l)
                if cross and li > 0:
                    if ch[li - 1][-1][-1] in ends and l[0][0] in trig:
                        eligible += 1
                        if p >= 1.0 or rng.random() < p:
                            nl[0] = qchar + l[0]
                            fired += 1
                for i in range(1, len(l)):
                    if l[i - 1][-1] in ends and l[i][0] in trig:
                        eligible += 1
                        if p >= 1.0 or rng.random() < p:
                            nl[i] = qchar + l[i]
                            fired += 1
                nch.append(nl)
            out.append(nch)
        n_forms = 1
        n_combos = len(targets) * len(trig)
    else:
        raise ValueError(kind)

    meta = dict(
        targets=targets,
        trig=trig_list,
        n_trig=len(trig),
        n_forms=n_forms,
        n_combos=n_combos,
        eligible=eligible,
        fired=fired,
        labels=labels,
    )
    return out, meta


# ---------- measures ----------

def _pair_terms(counts):
    n = sum(counts.values())
    if not n:
        return {}
    a, b = Counter(), Counter()
    for (x, y), v in counts.items():
        a[x] += v
        b[y] += v
    inv_n = 1.0 / n
    return {p: v * inv_n * math.log2(v * n / (a[p[0]] * b[p[1]])) for p, v in counts.items()}


def top1_cell_excess(el, n_perm=CELL_PERM, seed=CELL_SEED):
    """Exact junction_table signed excess decomposition on edge pairs (first, last).
    Returns (top_pair, top_delta, excess, top_share).
    """
    obs = Counter()
    for l in el:
        for x, y in zip(l, l[1:]):
            obs[(x[1], y[0])] += 1
    ot = _pair_terms(obs)
    ends = {g[1] for l in el for g in l}
    starts = {g[0] for l in el for g in l}
    universe = sorted((e, s) for e in ends for s in starts)
    acc = Counter()
    rng = random.Random(seed)
    for _ in range(n_perm):
        sh_c = Counter()
        for l in el:
            vals = list(l)
            rng.shuffle(vals)
            for x, y in zip(vals, vals[1:]):
                sh_c[(x[1], y[0])] += 1
        t = _pair_terms(sh_c)
        for p, v in t.items():
            acc[p] += v
    delta = {p: ot.get(p, 0.0) - acc.get(p, 0.0) / n_perm for p in universe}
    excess = sum(delta.values())
    top_p = min(delta, key=lambda p: (-delta[p], p))
    top_d = delta[top_p]
    share = top_d / excess if excess > 0 else float('nan')
    return top_p, top_d, excess, share


def fmt_sign(s, labels):
    return labels.get(s, s)


def measure_all(chs, labels=None):
    labels = labels or {}
    ls = [l for l in sd.flat(chs) if l]
    ws = [w for l in ls for w in l]
    el = AP.edges(ls)

    within = NB.junction(ls)
    acr, sig, npairs = sd.across(chs)
    ratio = acr / within if within > 0 else float('nan')

    K, order = RS.rule_size(el)
    top_p, top_d, jt_ex, top_share = top1_cell_excess(el)

    c = Counter(ws)
    hapax = sum(v == 1 for v in c.values()) / len(c)
    h2 = voy.h2(ws)
    mlen = sum(len(w) for w in ws) / len(ws)
    E, S, _, _, _, _ = AP.alphabet(el)

    return dict(
        n_words=len(ws),
        types=len(c),
        within=within,
        across=acr,
        across_sig=sig,
        ratio=ratio,
        K=K,
        top_cell=(fmt_sign(top_p[0], labels), fmt_sign(top_p[1], labels)),
        top_delta=top_d,
        jt_excess=jt_ex,
        top_share=top_share,
        hapax=hapax,
        h2=h2,
        mlen=mlen,
        E=E,
        S=S,
        order_head=[(fmt_sign(a, labels), fmt_sign(b, labels), cnt) for (a, b), _, cnt in order[:5]],
    )


def shuffle_chapters_within_lines(chs, seed):
    rng = random.Random(seed)
    out = []
    for ch in chs:
        nch = []
        for l in ch:
            nl = list(l)
            rng.shuffle(nl)
            nch.append(nl)
        out.append(nch)
    return out


# ---------- inverse problem on the manuscript ----------

def build_rule_size_model(el, order, m):
    """Exact rule_size conditional model P_m(s|e) and lift L_m(e, s) = P_m(s|e) / q(s|e)
    for the first m special cells of rule_size(el)."""
    q, starts = RS.null_q(el)
    c = RS.table(el)
    sp = defaultdict(set)
    for (e, s), _, _ in order[:m]:
        sp[e].add(s)
    w = RS.weights(c, q, starts, sp, 15)
    lift = {}
    special_sign = {}
    for e in c:
        N_e = sum(c[e].values())
        spec = sp[e]
        m_e = N_e - sum(c[e][s] for s in spec)
        Zt = sum(q[e][s] * w[s] for s in starts if s not in spec)
        lift[e] = {}
        for s in starts:
            if s in spec:
                p_es = c[e][s] / N_e if N_e else 0.0
                # positive or negative relative to null q[e][s]
                special_sign[(e, s)] = '+' if p_es > q[e][s] else '-'
            else:
                p_es = (m_e * q[e][s] * w[s] / Zt) / N_e if (N_e and Zt > 0) else q[e][s]
            lift[e][s] = p_es / q[e][s] if q[e][s] > 0 else 1.0
    return lift, special_sign, q, c


def manuscript_pools(ms_lines, include_q=False):
    """Candidate pools preserving the word's tail and last EVA sign (as junction_table.redraw)."""
    vocab = Counter(w for l in ms_lines for w in l)
    by_tail = defaultdict(list)
    for w in sorted(vocab):
        if len(w) > 1:
            by_tail[w[1:]].append(w)

    cand_map = {}
    for w in sorted(vocab):
        cands = set()
        if len(w) > 1 and len(by_tail[w[1:]]) >= 2:
            cands.update(by_tail[w[1:]])
        else:
            cands.add(w)
        if include_q:
            if w.startswith('q') and len(w) > 2 and w[1:] in vocab:
                cands.add(w[1:])
                if len(w[1:]) > 1:
                    cands.update(by_tail[w[2:]])
            if not w.startswith('q') and ('q' + w) in vocab:
                cands.add('q' + w)
        # Keep strictly words with the same last EVA sign as w (junction_table.redraw invariant)
        cands = sorted(v for v in cands if v[-1] == w[-1])
        cand_map[w] = cands
    return vocab, cand_map


def redraw_manuscript_m(shuf_chs, vocab, cand_map, lift, special_sign, order, m, seed, mode='empirical'):
    """Rewrite word starts inside lines (i >= 1) of shuffled manuscript using the first m cells of rule_size.
    mode='empirical': weight each candidate v by vocab[v] * lift[e][v[0]] (exact rule_size model lift).
    mode='strong':    junction_table.redraw(..., plant=True) style with p=0.98 for positive cells and avoidance
                      of negative cells among the first m cells.
    """
    rng = random.Random(seed)
    sp_pos = defaultdict(set)
    sp_neg = defaultdict(set)
    for (e, s), _, _ in order[:m]:
        if special_sign.get((e, s)) == '+':
            sp_pos[e].add(s)
        else:
            sp_neg[e].add(s)

    out = []
    eligible = changed = 0
    for ch in shuf_chs:
        nch = []
        for l in ch:
            nl = list(l)
            for i in range(1, len(nl)):
                w = nl[i]
                cands = cand_map.get(w, [w])
                if len(cands) < 2:
                    continue
                eligible += 1
                e = nl[i - 1][-1]
                if mode == 'empirical':
                    le = lift.get(e)
                    if le is None:
                        wts = [vocab[v] for v in cands]
                    else:
                        wts = [vocab[v] * le.get(v[0], 1.0) for v in cands]
                    if sum(wts) <= 0:
                        wts = [vocab[v] for v in cands]
                    new = rng.choices(cands, weights=wts)[0]
                elif mode == 'strong':
                    pos_s = sp_pos.get(e, set())
                    neg_s = sp_neg.get(e, set())
                    pref = [v for v in cands if v[0] in pos_s]
                    non_neg = [v for v in cands if v[0] not in neg_s]
                    if pref and rng.random() < 0.98:
                        le = lift.get(e, {})
                        wts = [vocab[v] * le.get(v[0], 1.0) for v in pref]
                        new = rng.choices(pref, weights=wts)[0]
                    elif non_neg and neg_s and any(v[0] in neg_s for v in cands) and rng.random() < 0.98:
                        wts = [vocab[v] for v in non_neg]
                        new = rng.choices(non_neg, weights=wts)[0]
                    else:
                        wts = [vocab[v] for v in cands]
                        new = rng.choices(cands, weights=wts)[0]
                else:
                    raise ValueError(mode)
                assert new[-1] == w[-1]
                if new != w:
                    changed += 1
                nl[i] = new
            nch.append(nl)
        out.append(nch)
    return out, eligible, changed


# ---------- known-answer selftest ----------

def selftest():
    ok = True
    print('== Проверка на известном ответе (selftest)')

    # (a) Baselines match section 74 K values: Caesar 37, Dante 55, German 48 (plus manuscript 44)
    print('\n-- (а) Основы без правила: K должен совпасть с разделом 74 (Цезарь 37, Данте 55, нем. 48; рук. 44)')
    bases = load_bases()
    expected_k = {'Цезарь': 37, 'Данте': 55, 'Немецкая проза': 48}
    ms_chs = sd.manuscript()
    ms_k, _ = RS.rule_size(AP.edges(sd.flat(ms_chs)))
    good_ms = (ms_k == 44)
    ok &= good_ms
    print(f'  {"Рукопись ZL3b EVA":<22} K = {ms_k:>3} (ожидание 44)   {"ДА" if good_ms else "НЕТ"}')
    base_map = {}
    for name, chs in bases:
        base_map[name] = chs
        k, _ = RS.rule_size(AP.edges(sd.flat(chs)))
        if name in expected_k:
            good = (k == expected_k[name])
            ok &= good
            print(f'  {name:<22} K = {k:>3} (ожидание {expected_k[name]})   {"ДА" if good else "НЕТ"}')
        else:
            print(f'  {name:<22} K = {k:>3} (новая основа, порога нет)')

    # (b) Rule (A) with n=5 on shuffled-within-lines base gives K near number of rule cells
    print('\n-- (б) Правило вида (А), n = 5 на перемешанном внутри строк Цезаре')
    shuf_c = shuffle_chapters_within_lines(base_map['Цезарь'], SEED + 1)
    k_shuf, _ = RS.rule_size(AP.edges(sd.flat(shuf_c)))
    w_shuf = NB.junction(sd.flat(shuf_c))
    good_shuf = (k_shuf <= 2 and abs(w_shuf) < 0.01)
    ok &= good_shuf
    print(f'  Перемеш. Цезарь без правила:      стык {w_shuf:+.3f} бит, K = {k_shuf:>3} (порог K <= 2, |стык| < 0,01)   {"ДА" if good_shuf else "НЕТ"}')

    for tset, p, exp_cells, lo, hi, gated in (
        ('1', 1.0, 10, 8, 12, True),
        ('1', 0.6, 10, 7, 14, True),
        ('3', 0.6, 30, 24, 36, True),
        ('3', 1.0, 30, 24, 36, False),
    ):
        rc, meta = apply_rule(shuf_c, 'A', 5, tset, p, SEED + 10 + exp_cells + int(p * 10), cross=False)
        k_rc, _ = RS.rule_size(AP.edges(sd.flat(rc)))
        w_rc = NB.junction(sd.flat(rc))
        if gated:
            good = (lo <= k_rc <= hi)
            ok &= good
            verdict = 'ДА' if good else 'НЕТ'
            note = f'(порог {lo}–{hi})   {verdict}'
        else:
            note = '(диагностика: при p=1,0 жадный BIC у rule_size уходит в дополнение из нулевых клеток)'
        print(f'  (А) n=5, набор={tset:<4} p={p:.1f} (клеток правила 2*{meta["n_combos"]}={exp_cells:>2}): '
              f'стык {w_rc:.3f} бит, K = {k_rc:>3} {note}')

    # (c) Cross-line break test: cross=True does NOT break (> 0.25), cross=False breaks (<= 0.15)
    print('\n-- (в) Обрыв на переносе строки (перемеш. Цезарь, n = 3, набор = 3, p = 1,0)')
    for kind in KINDS:
        c_true, _ = apply_rule(shuf_c, kind, 3, '3', 1.0, SEED + 50 + ord(kind), cross=True)
        c_false, _ = apply_rule(shuf_c, kind, 3, '3', 1.0, SEED + 60 + ord(kind), cross=False)
        wt = NB.junction(sd.flat(c_true))
        at, sig_t, _ = sd.across(c_true)
        rt = at / wt
        wf = NB.junction(sd.flat(c_false))
        af, sig_f, _ = sd.across(c_false)
        rf = af / wf
        good = (rt > 0.25 and sig_t and rf <= 0.15)
        ok &= good
        print(f'  вид ({kind}): через перенос: внутри {wt:.3f}, перенос {at:+.3f}{"*" if sig_t else " "}, отн. {rt:5.2f}; '
              f'только внутри: внутри {wf:.3f}, перенос {af:+.3f}{"*" if sig_f else " "}, отн. {rf:5.2f}   {"ДА" if good else "НЕТ"}')

    print(f'\nSELFTEST {"PASS" if ok else "FAIL"}')
    return ok


# ---------- parallel grid worker ----------

_G_BASES = {}


def _init_worker(bases_dict):
    global _G_BASES
    _G_BASES = bases_dict


def _run_grid_task(task):
    idx, base_name, kind, n, tset, p = task
    chs = _G_BASES[base_name]
    out_chs, meta = apply_rule(chs, kind, n, tset, p, SEED + 1000 + idx, cross=False)
    m = measure_all(out_chs, labels=meta['labels'])
    m['base'] = base_name
    m['kind'] = kind
    m['n'] = n
    m['tset'] = tset
    m['p'] = p
    m['n_trig'] = meta['n_trig']
    m['n_forms'] = meta['n_forms']
    m['n_combos'] = meta['n_combos']
    m['fired'] = meta['fired']
    return m


def _run_measure_task(args):
    tag, chs = args
    return tag, measure_all(chs)


def _run_inv_task(args):
    label, m_val, shuf_chs, vocab, cmap, ms_el, ms_order, mode, seed = args
    lift_m, sp_sign_m, _, _ = build_rule_size_model(ms_el, ms_order, m_val)
    rew_chs, elig, chg = redraw_manuscript_m(
        shuf_chs, vocab, cmap, lift_m, sp_sign_m, ms_order, m_val, seed=seed, mode=mode
    )
    rm = measure_all(rew_chs)
    return label, m_val, elig, chg, rm


# ---------- formatting helpers ----------

def check_corner(m, base_m):
    dhap = m['hapax'] - base_m['hapax']
    ok_w = 0.15 <= m['within'] <= 0.21
    ok_k = m['K'] <= 44
    ok_r = m['ratio'] <= 0.15
    ok_h = abs(dhap) <= 0.02
    return dict(
        dhap=dhap,
        ok_w=ok_w,
        ok_k=ok_k,
        ok_r=ok_r,
        ok_h=ok_h,
        all=ok_w and ok_k and ok_r and ok_h,
        no_line=ok_w and ok_k and ok_h,
    )


def fmt_row(tag, m, base_m=None):
    tc = f'{m["top_cell"][0]}->{m["top_cell"][1]}'
    sig = '*' if m['across_sig'] else ' '
    if base_m is not None:
        ck = check_corner(m, base_m)
        dh = f'{100 * ck["dhap"]:+5.1f}'
        flags = (
            ('W' if ck['ok_w'] else '.')
            + ('K' if ck['ok_k'] else '.')
            + ('R' if ck['ok_r'] else '.')
            + ('H' if ck['ok_h'] else '.')
        )
    else:
        dh = '  —  '
        flags = ' —  '
    return (
        f'  {tag:<32} {m["within"]:6.3f} {m["across"]:+6.3f}{sig} {100 * m["ratio"]:5.1f}% '
        f'{m["K"]:>4d}  {tc:<6} {100 * m["top_share"]:5.1f}% '
        f'{100 * m["hapax"]:5.1f}% ({dh}) {m["h2"]:5.2f} {m["mlen"]:5.2f}  {flags}'
    )


HEAD = (
    f'  {"вариант":<32} {"стык":>6} {"перен.":>7} {"доля":>6} '
    f'{"K":>4}  {"топ-1":<6} {"доля1":>6} '
    f'{"гап.":>6} {"(Δпп)":>7} {"h2":>5} {"длин":>5}  WKRH'
)


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)

    if not selftest():
        print('Остановка: проверка на известном ответе не пройдена.', flush=True)
        sys.exit(1)

    print('\n' + '=' * 108)
    print('== 1. Эталон рукописи и основы без правила (первые 34 857 слов)')
    print(HEAD)

    ms_chs = sd.manuscript()
    bases = load_bases()
    bases_dict = {name: chs for name, chs in bases}

    base_tasks = [('Рукопись Войнича (ZL3b, EVA)', ms_chs)] + [(name, chs) for name, chs in bases]
    with Pool(min(PROCS, len(base_tasks))) as pool:
        base_out = pool.map(_run_measure_task, base_tasks)
    ms_m = base_out[0][1]
    print(fmt_row('Рукопись Войнича (ZL3b, EVA)', ms_m))
    base_metrics = {}
    for name, bm in base_out[1:]:
        base_metrics[name] = bm
        print(fmt_row(f'{name} (без правила)', bm))

    print('\n-- Алфавиты краёв основ и размеры наборов триггеров (1 / 3 / half)')
    for name, chs in bases:
        eo, so, ec, sc = corpus_edge_order(chs)
        tot = sum(ec.values())
        e1 = ec[eo[0]] / tot
        e3 = sum(ec[x] for x in eo[:3]) / tot
        eh = sum(ec[x] for x in eo[:len(eo) // 2]) / tot
        s1 = sc[so[0]] / tot
        s3 = sum(sc[x] for x in so[:3]) / tot
        sh = sum(sc[x] for x in so[:len(so) // 2]) / tot
        print(
            f'  {name:<16} концы ({len(eo):>2}): 1={eo[0]}({e1:.1%}), 3={"".join(eo[:3])}({e3:.1%}), '
            f'half={len(eo)//2}({eh:.1%}) | '
            f'начала ({len(so):>2}): 1={so[0]}({s1:.1%}), 3={"".join(so[:3])}({s3:.1%}), '
            f'half={len(so)//2}({sh:.1%})'
        )

    # ---------- 2. Full 360-point grid ----------
    tasks = []
    idx = 0
    for name, _ in bases:
        for kind in KINDS:
            for n in NS:
                for tset in TSETS:
                    for p in PROBS:
                        tasks.append((idx, name, kind, n, tset, p))
                        idx += 1

    print(f'\n' + '=' * 108)
    print(f'== 2. Основная сетка: {len(tasks)} вариантов (4 основы × 3 вида × 5 n × 3 набора × 2 p)')
    with Pool(PROCS, initializer=_init_worker, initargs=(bases_dict,)) as pool:
        results = pool.map(_run_grid_task, tasks)

    for name, _ in bases:
        print(f'\n--- Основа: {name} (база: стык {base_metrics[name]["within"]:.3f}, перенос '
              f'{base_metrics[name]["across"]:+.3f} [{100 * base_metrics[name]["ratio"]:.1f}%], '
              f'K={base_metrics[name]["K"]}, гап. {100 * base_metrics[name]["hapax"]:.1f}%, '
              f'h2={base_metrics[name]["h2"]:.2f}, длина={base_metrics[name]["mlen"]:.2f})')
        print(HEAD)
        sub = [r for r in results if r['base'] == name]
        for r in sub:
            tag = f'({r["kind"]}) n={r["n"]} set={r["tset"]:<4}({r["n_trig"]:>2}) p={r["p"]:.1f}'
            print(fmt_row(tag, r, base_metrics[name]))

    # ---------- 3. Summary of corner hits and blockers ----------
    print('\n' + '=' * 108)
    print('== 3. Сводка попаданий в «угол рукописи» (W: 0,15–0,21; K: <=44; R: перенос <=15%; H: |Δгап| <=2 п.п.)')
    hits_all = []
    hits_wkh = []
    hits_wk = []
    hits_wrh = []
    for r in results:
        ck = check_corner(r, base_metrics[r['base']])
        if ck['all']:
            hits_all.append((r, ck))
        if ck['no_line']:
            hits_wkh.append((r, ck))
        if ck['ok_w'] and ck['ok_k']:
            hits_wk.append((r, ck))
        if ck['ok_w'] and ck['ok_r'] and ck['ok_h']:
            hits_wrh.append((r, ck))

    print(f'  Всего вариантов в сетке:                                {len(results)}')
    print(f'  Попали в силу 0,15–0,21 (W):                            {sum(1 for r in results if check_corner(r, base_metrics[r["base"]])["ok_w"])}')
    print(f'  Попали в K <= 44 (K):                                   {sum(1 for r in results if check_corner(r, base_metrics[r["base"]])["ok_k"])}')
    print(f'  Попали в перенос <= 15 % (R):                           {sum(1 for r in results if check_corner(r, base_metrics[r["base"]])["ok_r"])}')
    print(f'  Попали в |Δгапаксы| <= 2 п. п. (H):                     {sum(1 for r in results if check_corner(r, base_metrics[r["base"]])["ok_h"])}')
    print(f'  W + K (сильный и узкий):                                {len(hits_wk)}')
    print(f'  W + K + H (сильный, узкий, словарь цел; без переноса):  {len(hits_wkh)}')
    print(f'  W + R + H (сильный, перенос, словарь; без K):           {len(hits_wrh)}')
    print(f'  W + K + R + H (ПОЛНЫЙ «УГОЛ РУКОПИСИ»):                 {len(hits_all)}')

    for name, _ in bases:
        sub = [r for r in results if r['base'] == name]
        cks = [check_corner(r, base_metrics[name]) for r in sub]
        print(
            f'  По основе {name:<15}: '
            f'W={sum(c["ok_w"] for c in cks):>2}, K={sum(c["ok_k"] for c in cks):>2}, '
            f'R={sum(c["ok_r"] for c in cks):>2}, H={sum(c["ok_h"] for c in cks):>2} | '
            f'WK={sum(c["ok_w"] and c["ok_k"] for c in cks):>2}, '
            f'WKH={sum(c["no_line"] for c in cks):>2}, '
            f'WRH={sum(c["ok_w"] and c["ok_r"] and c["ok_h"] for c in cks):>2}, '
            f'ALL={sum(c["all"] for c in cks):>2}'
        )

    if hits_all:
        print('\n-- Полные попадания в «угол рукописи» (отсортированы по n_forms, n_combos, K):')
        print(HEAD)
        for r, _ in sorted(hits_all, key=lambda x: (x[0]['n_forms'], x[0]['n_combos'], x[0]['K'])):
            tag = f'{r["base"][:6]} ({r["kind"]}) n={r["n"]} {r["tset"]:<4} p={r["p"]:.1f}'
            print(fmt_row(tag, r, base_metrics[r['base']]))

    if hits_wkh:
        print('\n-- Попадания в W + K + H (без критерия переноса строки):')
        print(HEAD)
        for r, _ in sorted(hits_wkh, key=lambda x: (x[0]['n_forms'], x[0]['n_combos'], x[0]['K'])):
            tag = f'{r["base"][:6]} ({r["kind"]}) n={r["n"]} {r["tset"]:<4} p={r["p"]:.1f}'
            print(fmt_row(tag, r, base_metrics[r['base']]))

    if hits_wrh:
        print('\n-- Попадания в W + R + H (без критерия K <= 44; первые 15 по K):')
        print(HEAD)
        for r, _ in sorted(hits_wrh, key=lambda x: (x[0]['K'], x[0]['n_combos']))[:15]:
            tag = f'{r["base"][:6]} ({r["kind"]}) n={r["n"]} {r["tset"]:<4} p={r["p"]:.1f}'
            print(fmt_row(tag, r, base_metrics[r['base']]))

    # ---------- 4. Inverse problem on the manuscript ----------
    print('\n' + '=' * 108)
    print('== 4. Обратная задача на рукописи (ZL3b, EVA): перемешана внутри строк, начала переписаны по первым m клеткам')
    ms_ls = sd.flat(ms_chs)
    ms_el = AP.edges(ms_ls)
    ms_K, ms_order = RS.rule_size(ms_el)
    _, sp_sign_all, ms_q, ms_c = build_rule_size_model(ms_el, ms_order, ms_K)

    print(f'  Порядок отбора {ms_K} клеток рукописи (rule_size.rule_size; + выше нуля, - ниже нуля):')
    for i, ((e, s), gain, cnt) in enumerate(ms_order, 1):
        sg = sp_sign_all[(e, s)]
        n_e = sum(ms_c[e].values())
        exp = n_e * ms_q[e][s]
        print(f'    {i:>2}. {e}->{s} ({sg})  набл={cnt:>4}, ожид={exp:6.1f}, ΔLL={gain:7.1f}')

    shuf_ms = shuffle_chapters_within_lines(ms_chs, SEED + 9000)
    shuf_ms_m = measure_all(shuf_ms)
    print('\n  База обратной задачи:')
    print(HEAD)
    print(fmt_row('Рукопись как есть (эталон)', ms_m))
    print(fmt_row('Рукопись, перемешана внутри стр.', shuf_ms_m, ms_m))

    vocab_s, cmap_strict = manuscript_pools(ms_ls, include_q=False)
    vocab_q, cmap_q = manuscript_pools(ms_ls, include_q=True)

    inv_modes = (
        ('Режим 1: строгая семья w[1:] (redraw), эмпирический лифт L_m', cmap_strict, 'empirical', 0),
        ('Режим 2: семья w[1:] + q-пары, эмпирический лифт L_m', cmap_q, 'empirical', 200),
        ('Режим 3: семья w[1:] + q-пары, усиленный redraw (p = 0,98)', cmap_q, 'strong', 700),
    )
    inv_tasks = []
    for label, cmap, mode, off in inv_modes:
        for m_val in INV_MS:
            inv_tasks.append((
                label, m_val, shuf_ms, vocab_q, cmap, ms_el, ms_order, mode, SEED + 9100 + m_val + off
            ))
    with Pool(min(PROCS, len(inv_tasks))) as pool:
        inv_res = pool.map(_run_inv_task, inv_tasks)

    by_label = defaultdict(list)
    for label, m_val, elig, chg, rm in inv_res:
        by_label[label].append((m_val, elig, chg, rm))

    for label, _, _, _ in inv_modes:
        print(f'\n-- {label}')
        print(HEAD)
        for m_val, elig, chg, rm in by_label[label]:
            tag = f'm={m_val:>2} (изм. {chg}/{elig})'
            print(fmt_row(tag, rm, ms_m))


if __name__ == '__main__':
    main()
