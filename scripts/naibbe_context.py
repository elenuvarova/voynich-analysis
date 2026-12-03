"""Context-dependent Naibbe cipher experiments (table selection conditioned on the previous word's last glyph).

Adapts the Naibbe cipher (Greshko 2025) to standard-library Python (csv instead of pandas) and tests the simplest
context-dependent modifications that could produce word-to-word junction structure without breaking unique decryption:
  - author: Greshko's precomputed Pliny Book 16 ciphertext (known-answer check reproducing section 55);
  - base:   standard 52-card Naibbe re-encrypted on Pliny Book 16 with our code;
  - (a):    q- rule from manuscript P_q(prev_last) (section 56) when a chunk has both q- and non-q tables;
  - (b):    full manuscript junction table P(first_glyph | prev_last_glyph) weighted by card deck W(t) * P(s|e);
  - (b0):   sensitivity check: pure P(first_glyph | prev_last_glyph) without card-deck weights;
  - (a)+(v), (b)+(v), (b0)+(v): same with line-start reset (v) at 39-glyph lines (section 44 & 55).

Attribution and License for the adapted Naibbe cipher tables/encryption/decryption logic:
-------------------------------------------------------------------------------
Copyright (c) 2025, Michael A. Greshko

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software, datasets, and associated documentation files (the "Software
and Datasets"), to deal in the Software without restriction, including without
limitation the rights to use, copy, modify, merge, publish, distribute,
sublicense, and/or sell copies of the Software and Datasets, and to permit
persons to whom the Software is furnished to do so, subject to the following
conditions:

- The above copyright notice and this permission notice shall be included in
  all copies or substantial portions of the Software and Datasets.
- Any publications making use of the Software and Datasets, or any substantial
  portions thereof, shall cite the Software and Datasets's original publication:

> Greshko, Michael A. (2025). The Naibbe cipher: a substitution cipher that
  encrypts Latin and Italian as Voynich Manuscript-like ciphertext.
  Cryptologia. https://doi.org/10.1080/01611194.2025.2566408

THE SOFTWARE AND DATASETS ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO
EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES
OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE AND DATASETS.
-------------------------------------------------------------------------------

usage: python3 -I scripts/naibbe_context.py
"""
import csv
import os
import random
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC
import naibbe as NB
import pagecov as pc
import pagerates_family as PF
import pagerates_leaf as L
import pagerates_modes as PM
import pagerates_timm as PT

TABLES_CSV = 'data/naibbe/repo/references/naibbe_tables.csv'
PLAINTEXT_PATH = 'data/naibbe/repo/input/examples/nathist_book16.txt'
AUTHOR_CT_PATH = 'data/naibbe/repo/encrypted/nathist_output_ciphertext.txt'

TABLES = ['alpha', 'beta1', 'beta2', 'beta3', 'gamma1', 'gamma2']
CARD_WEIGHTS = {'alpha': 20, 'beta1': 8, 'beta2': 8, 'beta3': 8, 'gamma1': 4, 'gamma2': 4}
RESPACING = 17  # 17/36 unigram probability, matching Greshko's naibbe.py

RESPACE_SEED = 5701
VARIANT_SEEDS = {
    'base': 5710,
    'a': 5720,
    'b': 5730,
    'b0': 5740,
    'a+v': 5750,
    'b+v': 5760,
    'b0+v': 5770,
}


# ---------- Glyph helpers ----------

def first_glyph(w):
    g = pc.glyphs(w)
    return g[0] if g else ''


def last_glyph(w):
    g = pc.glyphs(w)
    return g[-1] if g else ''


# ---------- Naibbe tables (csv, stdlib only) ----------

def load_naibbe_tables(path=TABLES_CSV):
    uni = defaultdict(dict)   # uni[table][letter] = glyph
    pre = defaultdict(dict)   # pre[table][letter] = glyph
    suf = defaultdict(dict)   # suf[table][letter] = glyph
    uni_rev = {}
    pre_rev = {}
    suf_rev = {}

    with open(path, 'r', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            state, table, letter = row['code'].split('_')
            glyph = row['glyphs']
            if state == 'unigram':
                uni[table][letter] = glyph
                uni_rev[glyph] = letter
            elif state == 'prefix':
                pre[table][letter] = glyph
                pre_rev[glyph] = letter
            elif state == 'suffix':
                suf[table][letter] = glyph
                suf_rev[glyph] = letter

    uni_glyphs = set(uni_rev)
    # Cross-bigram ambiguity catalog (as in Greshko's naibbe_v2.py)
    bi_catalog = defaultdict(set)
    for t1 in TABLES:
        for l1, p in pre[t1].items():
            for t2 in TABLES:
                for l2, s in suf[t2].items():
                    bi_catalog[p + s].add((l1, l2))

    return dict(
        uni=uni, pre=pre, suf=suf,
        uni_rev=uni_rev, pre_rev=pre_rev, suf_rev=suf_rev,
        uni_glyphs=uni_glyphs, bi_catalog=bi_catalog,
    )


def clean_line(text):
    """Latin normalization copied from Greshko's naibbe.py."""
    normalized = unicodedata.normalize('NFD', text)
    no_diacritics = ''.join(c for c in normalized if unicodedata.category(c) != 'Mn')
    replacements = {
        'æ': 'ae', 'Æ': 'ae',
        'œ': 'oe', 'Œ': 'oe',
        'ð': 'd',  'Ð': 'd',
        'þ': 'th', 'Þ': 'th',
        'ł': 'l',  'Ł': 'l',
        'ß': 'ss',
        'ø': 'o',  'Ø': 'o',
    }
    replaced = ''.join(replacements.get(c, c) for c in no_diacritics)
    cleaned = ''.join(c for c in replaced if c.isalpha()).upper()
    cleaned = cleaned.replace('W', 'UU').replace('J', 'I').replace('K', 'C')
    return cleaned.lower()


def load_plaintext_paragraphs(path=PLAINTEXT_PATH):
    """Returns list of cleaned non-empty paragraph strings (same line structure as author's file)."""
    pars = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            c = clean_line(line)
            if c:
                pars.append(c)
    return pars


def respace_paragraphs(pars, seed=RESPACE_SEED):
    """Respace each paragraph into 1-2 letter chunks (17/36 unigram probability), fixed seed."""
    rng = random.Random(seed)
    out = []
    for text in pars:
        i = 0
        chunks = []
        while i < len(text):
            if i == len(text) - 1 or rng.random() < (RESPACING / 36):
                chunks.append(text[i])
                i += 1
            else:
                chunks.append(text[i:i + 2])
                i += 2
        out.append(chunks)
    return out


# ---------- Manuscript empirical tables ----------

def estimate_manuscript_tables(ms_lines, min_count=20):
    """Estimate from data/pages.json:
    - q_probs[e]: P(starts with 'q' | prev_last_glyph == e) among manuscript q-twin pairs (section 56);
    - trans_probs[e][s]: full table P(first_glyph == s | prev_last_glyph == e) inside lines.
    """
    vocab = {w for l in ms_lines for w in l}
    qpair = {w[1:] for w in vocab if w.startswith('q') and w[1:] in vocab}
    q_cnt = defaultdict(Counter)
    tr_cnt = defaultdict(Counter)
    for l in ms_lines:
        for i in range(1, len(l)):
            e = last_glyph(l[i - 1])
            w = l[i]
            s = first_glyph(w)
            if e and s:
                tr_cnt[e][s] += 1
            b = w[1:] if w.startswith('q') else w
            if e and b in qpair:
                q_cnt[e][w.startswith('q')] += 1

    q_probs = {
        e: c[True] / (c[True] + c[False])
        for e, c in q_cnt.items()
        if c[True] + c[False] >= min_count
    }
    trans_probs = {}
    for e, c in tr_cnt.items():
        tot = sum(c.values())
        if tot >= min_count:
            trans_probs[e] = {s: v / tot for s, v in c.items()}
    return q_probs, trans_probs


# ---------- Decryption verification (mirrors Greshko's decrypt_naibbe.py) ----------

def decrypt_token_options(token, T):
    """Return list of candidate plaintext strings for a single ciphertext token (BASIC=True)."""
    u = T['uni_rev'].get(token)
    if u is not None:
        return [u]
    opts = []
    seen = set()
    pre_rev, suf_rev = T['pre_rev'], T['suf_rev']
    for i in range(1, len(token)):
        p, s = token[:i], token[i:]
        if p in pre_rev and s in suf_rev:
            cand = pre_rev[p] + suf_rev[s]
            if cand not in seen:
                seen.add(cand)
                opts.append(cand)
    return opts


def verify_decryption(pt_pars, ct_pars, T):
    """Check decryption of every paragraph token-by-token against cleaned plaintext."""
    assert len(pt_pars) == len(ct_pars), f'paragraph count mismatch: {len(pt_pars)} vs {len(ct_pars)}'
    n_tok = 0
    n_unknown = 0
    n_ambig = 0
    n_exact_unique = 0
    pars_ok = 0
    pars_strict = 0

    for pt, ct in zip(pt_pars, ct_pars):
        pos = 0
        ok = True
        strict = True
        for w in ct:
            n_tok += 1
            opts = decrypt_token_options(w, T)
            if not opts:
                n_unknown += 1
                ok = False
                strict = False
                break
            if len(opts) > 1:
                n_ambig += 1
                strict = False
            matched = [o for o in opts if pt[pos:pos + len(o)] == o]
            if not matched:
                ok = False
                strict = False
                break
            if len(opts) == 1:
                n_exact_unique += 1
            pos += len(matched[0])
        if ok and pos == len(pt):
            pars_ok += 1
            if strict:
                pars_strict += 1

    return dict(
        n_tok=n_tok,
        n_unknown=n_unknown,
        n_ambig=n_ambig,
        n_exact_unique=n_exact_unique,
        pars_ok=pars_ok,
        pars_strict=pars_strict,
        pars_total=len(pt_pars),
    )


# ---------- Encryption variants ----------

class Deck:
    def __init__(self, rng):
        self.rng = rng
        self.cards = []
        self.idx = 0

    def draw(self):
        if self.idx >= len(self.cards):
            self.cards = [t for t, c in CARD_WEIGHTS.items() for _ in range(c)]
            self.rng.shuffle(self.cards)
            self.idx = 0
        t = self.cards[self.idx]
        self.idx += 1
        return t


def weighted_choice(rng, items, weights):
    total = sum(weights)
    r = rng.random() * total
    for item, w in zip(items, weights):
        r -= w
        if r <= 0:
            return item
    return items[-1]


def choose_start_table(candidates, prev_end, mode, q_probs, trans_probs, deck, rng):
    """Choose one of the 6 tables for a unigram or bigram prefix given prev_end (or None)."""
    if prev_end is None or mode == 'base':
        return deck.draw()

    if mode == 'a':
        if prev_end in q_probs:
            q_tabs = [t for t in TABLES if candidates[t].startswith('q')]
            nq_tabs = [t for t in TABLES if not candidates[t].startswith('q')]
            if q_tabs and nq_tabs:
                pool = q_tabs if rng.random() < q_probs[prev_end] else nq_tabs
                return weighted_choice(rng, pool, [CARD_WEIGHTS[t] for t in pool])
        return deck.draw()

    if mode in ('b', 'b0'):
        row = trans_probs.get(prev_end)
        if row:
            if mode == 'b':
                wts = [CARD_WEIGHTS[t] * row.get(first_glyph(candidates[t]), 0.0) for t in TABLES]
            else:
                wts = [row.get(first_glyph(candidates[t]), 0.0) for t in TABLES]
            if sum(wts) > 0:
                return weighted_choice(rng, TABLES, wts)
        return deck.draw()

    raise ValueError(f'Unknown mode: {mode}')


def encrypt_chunk(tok, prev_end, mode, T, q_probs, trans_probs, deck, rng):
    """Encrypt one 1- or 2-letter chunk with guaranteed unique decryption."""
    if len(tok) == 1:
        cands = {t: T['uni'][t][tok] for t in TABLES}
        t = choose_start_table(cands, prev_end, mode, q_probs, trans_probs, deck, rng)
        return cands[t]

    l1, l2 = tok[0], tok[1]
    pre_cands = {t: T['pre'][t][l1] for t in TABLES}
    uni_glyphs = T['uni_glyphs']
    bi_cat = T['bi_catalog']

    if mode == 'base' or prev_end is None:
        while True:
            t_pre = deck.draw()
            t_suf = deck.draw()
            combined = pre_cands[t_pre] + T['suf'][t_suf][l2]
            if combined not in uni_glyphs and len(bi_cat[combined]) == 1:
                return combined

    t_pre = choose_start_table(pre_cands, prev_end, mode, q_probs, trans_probs, deck, rng)
    p_glyph = pre_cands[t_pre]
    # Every (t_pre, l1, l2) has >= 2 strictly unambiguous suffixes in naibbe_tables.csv
    while True:
        t_suf = deck.draw()
        combined = p_glyph + T['suf'][t_suf][l2]
        if combined not in uni_glyphs and len(bi_cat[combined]) == 1:
            return combined


def layout_paragraphs_with_par(ct_pars, width):
    """Exact same line-wrapping logic as scripts/naibbe.py:layout(width), preserving paragraph indices."""
    lines_with_par = []
    for pid, ws in enumerate(ct_pars):
        cur, n = [], 0
        for w in ws:
            g = len(pc.glyphs(w))
            if cur and n + g > width:
                lines_with_par.append((pid, cur))
                cur, n = [], 0
            cur.append(w)
            n += g
        if cur:
            lines_with_par.append((pid, cur))
    return lines_with_par


def encrypt_corpus(par_chunks, mode, T, q_probs, trans_probs, width, seed, line_reset=False):
    """Encrypt all paragraphs. If line_reset=True (variant v), wrap lines online at `width` glyphs
    and re-encrypt every line-initial word without context (prev_end=None)."""
    rng = random.Random(seed)
    deck = Deck(rng)
    ct_pars = []
    lines_with_par = []

    for pid, chunks in enumerate(par_chunks):
        if not line_reset:
            ws = []
            prev_end = None
            for tok in chunks:
                w = encrypt_chunk(tok, prev_end, mode, T, q_probs, trans_probs, deck, rng)
                ws.append(w)
                prev_end = last_glyph(w)
            ct_pars.append(ws)
        else:
            par_ws = []
            cur, cur_len = [], 0
            for tok in chunks:
                if not cur:
                    w = encrypt_chunk(tok, None, mode, T, q_probs, trans_probs, deck, rng)
                    cur.append(w)
                    cur_len = len(pc.glyphs(w))
                    par_ws.append(w)
                else:
                    prev_end = last_glyph(cur[-1])
                    w_ctx = encrypt_chunk(tok, prev_end, mode, T, q_probs, trans_probs, deck, rng)
                    g = len(pc.glyphs(w_ctx))
                    if cur_len + g <= width:
                        cur.append(w_ctx)
                        cur_len += g
                        par_ws.append(w_ctx)
                    else:
                        lines_with_par.append((pid, cur))
                        w_start = encrypt_chunk(tok, None, mode, T, q_probs, trans_probs, deck, rng)
                        cur = [w_start]
                        cur_len = len(pc.glyphs(w_start))
                        par_ws.append(w_start)
            if cur:
                lines_with_par.append((pid, cur))
            ct_pars.append(par_ws)

    if not line_reset:
        lines_with_par = layout_paragraphs_with_par(ct_pars, width)

    return ct_pars, lines_with_par


# ---------- Cross-line check (section 44) ----------

def build_cross_tokens(lines_with_par):
    """Build section-44 compatible tokens (p[9] = last glyph of previous line in same paragraph)."""
    out = []
    last_pid = None
    last_ws = None
    for n, (pid, ws) in enumerate(lines_with_par):
        pg = n // PT.PER_PAGE
        cross = last_glyph(last_ws[-1]) if (last_pid == pid and last_ws) else None
        last_pid, last_ws = pid, ws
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
            out.append(dict(w=w, s='G', p=(pg, pg // 2, prev, nxt, pos, False) + extra))
    return out


def cross_line_check(tokens, n_perm=200, seed=4401):
    """Section 44 cross-line test for q- choice plus inside vs cross-line q- shares after y/n/l/r/s."""
    base = lambda t: CC.ALT[0][1](t['w'])
    G = CC.groups(tokens, base)
    rng = random.Random(seed)
    idx = {i for i, t in enumerate(tokens) if t['p'][9] is not None}
    Gx = [[i for i in g if i in idx] for g in G]
    Gx = [g for g in Gx if len(g) >= 2]
    n_cross = sum(map(len, Gx))
    x = CC.cell_cmi(tokens, Gx, (9,), (), n_perm, rng) if n_cross >= 2 else (0.0, False)
    verdict = ('переходит' if x[1] and x[0] >= .018 else
               'не переходит' if not x[1] or x[0] < .009 else 'частично')

    # Descriptive q- shares among tokens in G (inside line vs across line break)
    in_set = {i for g in G for i in g}
    inside_cnt = defaultdict(Counter)
    cross_cnt = defaultdict(Counter)
    for i in in_set:
        t = tokens[i]
        has_q = t['w'].startswith('q')
        if t['p'][2] != '^':
            inside_cnt[t['p'][2]][has_q] += 1
        if t['p'][9] is not None:
            cross_cnt[t['p'][9]][has_q] += 1

    def fmt_rates(cnt):
        parts = []
        for e in ('y', 'n', 'l', 'r', 's'):
            tot = cnt[e][True] + cnt[e][False]
            if tot:
                parts.append(f'-{e} {100 * cnt[e][True] / tot:4.0f}% ({tot})')
            else:
                parts.append(f'-{e}  —  (0)')
        return ', '.join(parts)

    return dict(
        cmi=x[0], sig=x[1], n_cross=n_cross, verdict=verdict,
        inside_str=fmt_rates(inside_cnt), cross_str=fmt_rates(cross_cnt),
    )


# ---------- Full evaluation ----------

def evaluate_text(name, lines, lines_with_par, tokens_ctx, tokens_cross, ms_ref=None, run_bifolium=True):
    h2, hap, ln, n = NB.basics(lines)
    j = NB.junction(lines)
    lf = NB.lifts(lines)
    e = NB.edges(lines)
    print(f'\n================ {name} ================')
    print(f'строк {len(lines)}, слов {n}; h2 {h2:.2f}; гапаксов {100 * hap:.1f} %; длина слова {ln:.2f}; '
          f'стык {j:.3f} бит; подъём -y q- ×{lf[0]:.2f}, -o виселица ×{lf[1]:.2f}, -s/-r a- ×{lf[2]:.2f}; '
          f'y-/d- перед ch/sh: край {100 * e[0]:.1f} %, середина {100 * e[1]:.1f} %; '
          f'-m: край {100 * e[2]:.1f} %, середина {100 * e[3]:.1f} %')
    q_prev, q_page = NB.q_choice(tokens_ctx, f'{name}: выбор q-')
    cr = cross_line_check(tokens_cross)
    print(f'   перенос строки (44, слов {cr["n_cross"]}): последний знак пред. строки '
          f'{1000 * cr["cmi"]:+.1f}{"*" if cr["sig"] else ""} мбит -> {cr["verdict"]}')
    print(f'      внутри строки:  {cr["inside_str"]}')
    print(f'      через перенос:  {cr["cross_str"]}')

    bifol = None
    if run_bifolium:
        P = PT.bind(PT.gen_pages(lines))
        meta = {p['name']: p['meta'] for p in P}
        print(f'   двойной лист (pagerates_timm): страниц {len(P)}, двойных листов {len(P) // 4}, '
              f'слов {sum(len(p["toks"]) for p in P)}')
        _, lout = L.analyse(P, 300, label='лист, разворот, двойной лист (32г)')
        fres = PF.analyse(P, PF.narrow, 300, 'семьи (36), узкие')
        b32 = lout[('двойной лист', 'тетрадь, то же расстояние')]
        f_ch = fres[('выбор внутри семьи', 'двойной лист', 'тетрадь')]
        f_rt = fres[('частота семьи', 'двойной лист', 'тетрадь')]
        ratio = f_ch[0] / f_rt[0] if f_rt[0] else float('nan')
        print(f'   отношение «выбор / частота» по двойному листу: {f_ch[0]:+.3f} / {f_rt[0]:+.3f} = {ratio:.2f}')
        pm_out = PM.analyse(P, P, meta, 'sheet', 200, 'режимы (37)', fams=PM.families(P))
        bifol = dict(b32=b32, f_ch=f_ch, f_rt=f_rt, ratio=ratio, n_sig=pm_out['n_sig'])

    if ms_ref is not None:
        print('   по правилам раздела 55:')
        print(f'      1. h2 {"да" if abs(ms_ref["h2"] - h2) <= .15 else "нет"}; '
              f'гапаксы {"да" if abs(ms_ref["hap"] - hap) <= .05 else "нет"}; '
              f'длина слова {"да" if abs(ms_ref["ln"] - ln) <= .3 else "нет"}')
        print(f'      2. стык {"да" if j >= ms_ref["j"] / 2 else "нет"} ({j:.3f} против {ms_ref["j"]:.3f})')
        print(f'      3. правило q- {"да" if q_prev >= ms_ref["q_prev"] / 2 and q_prev >= 2 * max(q_page, 0) else "нет"} '
              f'(предыдущее {1000 * q_prev:+.1f} мбит против {1000 * ms_ref["q_prev"]:+.1f}; страница {1000 * q_page:+.1f})')
        print(f'      4. таблица пар {"да" if all(x and x >= 2 for x in lf) else "нет"} '
              f'({", ".join(f"×{x:.2f}" for x in lf)})')
        print(f'      5. края строки: начало {"да" if e[0] >= 5 * e[1] and e[0] > 0 else "нет"}, '
              f'конец {"да" if e[2] >= 5 * e[3] and e[2] > 0 else "нет"}')
        if bifol is not None:
            print(f'      6. двойной лист (32г) {"да" if bifol["b32"][1] > 0 else "нет"} '
                  f'({bifol["b32"][0]:+.3f} [{bifol["b32"][1]:+.3f}…{bifol["b32"][2]:+.3f}])')

    return dict(
        name=name, n=n, n_lines=len(lines), h2=h2, hap=hap, ln=ln, j=j,
        lf=lf, e=e, q_prev=q_prev, q_page=q_page, cr=cr, bifol=bifol,
    )


def main():
    T = load_naibbe_tables()
    M = NB.ms_lines()
    width = int(statistics.median(sum(len(pc.glyphs(w)) for w in l) for l in M if l))
    q_probs, trans_probs = estimate_manuscript_tables(M)

    print(f'ширина строки (медиана рукописи): {width} знаков')
    print('доли q- рукописи по концу предыдущего слова (n >= 20, как в разделе 56):')
    print('   ' + ', '.join(f'-{e}: {p:.3f}' for e, p in sorted(q_probs.items(), key=lambda x: -x[1])))
    print(f'полная таблица стыков рукописи P(начало | конец): концов {len(trans_probs)} (n >= 20)')

    pt_pars = load_plaintext_paragraphs()
    par_chunks = respace_paragraphs(pt_pars, seed=RESPACE_SEED)
    print(f'исходный текст Плиния: непустых абзацев {len(pt_pars)}, букв {sum(len(p) for p in pt_pars)}, '
          f'кусков после разрезки (зерно {RESPACE_SEED}): {sum(len(c) for c in par_chunks)}')

    # 1. Manuscript reference
    ms_toks = CC.voynich_tokens()
    ms_res = evaluate_text('рукопись', M, None, ms_toks, ms_toks, ms_ref=None, run_bifolium=False)

    # 2. Known-answer check: author's ciphertext (section 55 reproduction)
    author_ct_pars = [l.split() for l in open(AUTHOR_CT_PATH, encoding='utf-8') if l.strip()]
    dec_author = verify_decryption(pt_pars, author_ct_pars, T)
    author_lwp = layout_paragraphs_with_par(author_ct_pars, width)
    author_lines = [l for _, l in author_lwp]
    print('\n== проверка на известном ответе: шифротекст автора (раздел 55)')
    print(f'   расшифровка автора: слов {dec_author["n_tok"]}, неизвестных {dec_author["n_unknown"]}, '
          f'двусмысленных биграмм {dec_author["n_ambig"]} ({100 * dec_author["n_ambig"] / dec_author["n_tok"]:.2f} %), '
          f'абзацев совпало {dec_author["pars_ok"]}/{dec_author["pars_total"]}')
    author_res = evaluate_text(
        'Naibbe автора (55)', author_lines, author_lwp,
        PT.context_tokens(author_lines), build_cross_tokens(author_lwp),
        ms_ref=ms_res, run_bifolium=True,
    )
    # Check exact agreement with section 55
    s55_ok = (
        round(author_res['h2'], 2) == 2.08
        and round(100 * author_res['hap'], 1) == 40.9
        and round(author_res['ln'], 2) == 4.80
        and round(author_res['j'], 3) == 0.002
        and round(1000 * author_res['q_prev'], 1) == 2.2
        and round(author_res['lf'][0], 2) == 0.97
        and round(author_res['lf'][1], 2) == 1.18
        and round(author_res['lf'][2], 2) == 1.04
    )
    print(f'\n   [сверка с разделом 55]: {"СОВПАДАЕТ ТОЧНО" if s55_ok else "РАСХОЖДЕНИЕ!"}')

    # 3. Our re-implementation and all variants
    specs = [
        ('base',   'base', False, 'Naibbe наш (база)'),
        ('a',      'a',    False, 'вариант (а): правило q-'),
        ('b',      'b',    False, 'вариант (б): полная таблица × колода'),
        ('b0',     'b0',   False, 'вариант (б0): полная таблица без весов колоды'),
        ('a+v',    'a',    True,  'вариант (а)+(в): правило q- + обрыв строки'),
        ('b+v',    'b',    True,  'вариант (б)+(в): полная таблица × колода + обрыв строки'),
        ('b0+v',   'b0',   True,  'вариант (б0)+(в): полная таблица без колоды + обрыв строки'),
    ]

    results = [ms_res, author_res]
    dec_summary = [('Naibbe автора (55)', dec_author)]

    for key, mode, line_reset, label in specs:
        ct_pars, lwp = encrypt_corpus(
            par_chunks, mode, T, q_probs, trans_probs, width,
            seed=VARIANT_SEEDS[key], line_reset=line_reset,
        )
        dec = verify_decryption(pt_pars, ct_pars, T)
        dec_summary.append((label, dec))
        lines = [l for _, l in lwp]
        res = evaluate_text(
            label, lines, lwp,
            PT.context_tokens(lines), build_cross_tokens(lwp),
            ms_ref=ms_res, run_bifolium=True,
        )
        results.append(res)

    # 4. Decryption summary
    print('\n================ СВОДКА РАСШИФРОВКИ ================')
    for label, d in dec_summary:
        print(f'{label:56s} | слов {d["n_tok"]:5d} | [?] {d["n_unknown"]:2d} | двусм. {d["n_ambig"]:3d} | '
              f'строго однозначных {d["n_exact_unique"]:5d}/{d["n_tok"]:5d} | '
              f'абзацев {d["pars_ok"]}/{d["pars_total"]} (строго {d["pars_strict"]})')

    # 5. Master summary table
    print('\n================ СВОДНАЯ ТАБЛИЦА ================')
    hdr = (f'{"Вариант":44s} | {"h2":>4s} | {"гап.%":>5s} | {"дл.":>4s} | {"стык":>5s} | '
           f'{"q- мб":>6s} | {"стр мб":>6s} | {"подъёмы (-y/-o/-sr)":>20s} | '
           f'{"перенос (44)":>18s} | {"дв.лист 32г":>18s}')
    print(hdr)
    print('-' * len(hdr))
    for r in results:
        lf_s = f'×{r["lf"][0]:.2f}/×{r["lf"][1]:.2f}/×{r["lf"][2]:.2f}'
        cr_s = f'{1000 * r["cr"]["cmi"]:+5.1f}{"*" if r["cr"]["sig"] else " "} {r["cr"]["verdict"]}'
        if r['bifol'] is not None:
            b = r['bifol']['b32']
            bf_s = f'{b[0]:+.3f} [{b[1]:+.2f}…{b[2]:+.2f}]'
        else:
            bf_s = '+0.145 [+0.05…+0.20]'
        print(f'{r["name"][:44]:44s} | {r["h2"]:4.2f} | {100 * r["hap"]:5.1f} | {r["ln"]:4.2f} | '
              f'{r["j"]:5.3f} | {1000 * r["q_prev"]:+6.1f} | {1000 * r["q_page"]:+6.1f} | '
              f'{lf_s:>20s} | {cr_s:>18s} | {bf_s:>18s}')


if __name__ == '__main__':
    main()
