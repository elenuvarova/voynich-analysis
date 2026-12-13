"""Real scribal abbreviations in ReF (German, 1350-1550) and CATMuS Medieval (1300-1500)
tested against the Voynich manuscript's bit budget and page-level word similarity.

Usage:
    python3 -I scripts/real_abbrev.py

Two consecutive runs produce byte-for-byte identical stdout (verified with cmp).
All random seeds are fixed (inherited from near_anatomy, line_ladder, etc., plus local seeds).
"""
import multiprocessing
import math
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import abbrev_writing as AW
import code_pair_anatomy as CP
import family_code_bases as FB
import lemma_excess as LE
import line_forms_catmus as LFC
import line_set as LS
import nomenclator_anatomy as NAN
import period_ms as pm
import ref_bases_code as RB
import sandhi as sd
import unit_budget as UB
import voy

# ---------- constants & normalization ----------

VOYNICH_PAGES_JSON = 'data/pages.json'
VOYNICH_ZL_TXT = 'data/ZL3b-n.txt'
VOL_CAP = 10000
SEED_VOL = 14401

# Combining marks representing nasal/general abbreviation bars that Unicode NFC precomposes
# onto vowels/n/y (e.g. ē -> e + U+0304, ẽ -> e + U+0303, ñ -> n + U+0303).
# We decompose ONLY these two combining marks so that tilde/macron abbreviation signs are
# always counted as separate signs consistently on every base letter (matching n̄, q̃, c̾, etc.),
# while keeping ordinary vowel diacritics (ä, ö, ü, í, û, ç, ...) composed as single letters.
SPLIT_COMBINING = {'\u0303', '\u0304'}

# Punctuation / digits / editorial markup stripped from diplomatic words
PUNCT_REF = re.compile(r'[\s/.·=\-\[\]"\'(),:;!?¶0-9①-⓿–—¬‐⸗“”„’|\uf1e1\u0332]+')
PUNCT_CATMUS = re.compile(r'[\s·.,:;!?/()\[\]=\-–—¬‐⸗\u200d"“”„\'’|¶⟦⟧‸^0-9]+')

# A normalized diplomatic token is kept as a word if it contains at least one letter,
# modifier letter, or standalone/combining medieval abbreviation sign.
HAS_WORD_SIGN = re.compile(
    r'[^\W\d_]|[\u204a&\uf1ac\ue8b3\u0303\u0304\u0335\u033e\u035b\u0363-\u036f\u1dc0-\u1dff\ua749\ua750-\ua778]'
)

# Medieval abbreviation signs shared by ReF and CATMuS (verified on tok_dipl -> tok_anno in ReF):
#   combining nasal/abbrevs: tilde (0303), macron (0304), stroke overlay (0335),
#                            vertical tilde (033E), zigzag (035B), ur-above (1DD1)
#   modifier abbrevs:        ˢ (02E2, -er hook), ꝰ (A770, -us)
#   Latin Ext-D / stroked:   ꝉ (A749), ꝑ ꝓ ꝕ ꝗ ꝙ ꝝ ꝟ ꝫ ꝭ ꝯ ꝵ (A750-A778), ł (0142), ħ (0127), ẜ (1E9C), đ (0111)
#   standalone / MUFI:       ⁊ (204A), & (0026), U+F1AC (MUFI abbrev semicolon), U+E8B3 (quia)
ABBREV_COMMON = (
    {'\u0303', '\u0304', '\u0335', '\u033e', '\u035b', '\u1dd1',
     '\u02e2', '\ua770', '\ua749', '\u0142', '\u0127', '\u1e9c', '\u0111',
     '\u204a', '&', '\uf1ac', '\ue8b3'}
    | {chr(c) for c in range(0xA750, 0xA779)}
)

# In CATMuS (Latin / French / Italian / Castilian / Dutch — no German umlaut/diphthong superscripts
# like uͦ, oͤ, uͥ), combining superscript letters (0363-036F, 1DC0-1DFF) and modifier superscript
# letters (1D43-1D6A) are genuine abbreviation marks (qͣm=quam, pͥma=prima, resurrͦne=resurrectione, ...).
ABBREV_CATMUS = (
    ABBREV_COMMON
    | {chr(c) for c in range(0x0363, 0x0370)}
    | {chr(c) for c in range(0x1DC0, 0x1E00)}
    | {chr(c) for c in range(0x1D43, 0x1D6B)}
)

# ReF subset highlighted in sections 138, 141, 142
SEC138_RULE = ['ref-rub/F229', 'ref-mlu/F120', 'ref-mlu/F251', 'ref-mlu/F264', 'ref-mlu/F243']
SEC138_DESC = ['ref-mlu/F110', 'ref-mlu/F312', 'ref-mlu/F306', 'ref-mlu/F002', 'ref-mlu/F245', 'ref-rub/F159']


def decompose_abbrev_bars(s):
    """Decompose precomposed U+0303 (tilde) and U+0304 (macron) into base + combining mark."""
    out = []
    for ch in s:
        d = unicodedata.normalize('NFD', ch)
        if len(d) > 1 and any(c in SPLIT_COMBINING for c in d[1:]):
            base = unicodedata.normalize('NFC', ''.join(c for c in d if c not in SPLIT_COMBINING))
            marks = ''.join(c for c in d[1:] if c in SPLIT_COMBINING)
            out.append(base + marks)
        else:
            out.append(ch)
    return ''.join(out)


def clean_dipl_ref(s):
    s = unicodedata.normalize('NFC', s.replace('\u200d', '')).lower()
    s = PUNCT_REF.sub('', s)
    return decompose_abbrev_bars(s)


def clean_dipl_catmus(s):
    s = unicodedata.normalize('NFC', s.replace('\u200d', '')).lower()
    s = PUNCT_CATMUS.sub('', s)
    return decompose_abbrev_bars(s)


def has_abbrev(w, sign_set):
    return any(ch in sign_set for ch in w)


def abbrev_density(ws, sign_set):
    return sum(1 for w in ws if has_abbrev(w, sign_set)) / len(ws) if ws else float('nan')


# ---------- statistics helpers ----------

def spearman(x, y):
    """Spearman rank correlation with exact average-rank tie handling."""
    n = len(x)
    if n < 3:
        return float('nan')

    def avg_ranks(vals):
        order = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            mean_r = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[order[k]] = mean_r
            i = j + 1
        return r

    rx, ry = avg_ranks(x), avg_ranks(y)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = sum((a - mx) ** 2 for a in rx)
    dy = sum((b - my) ** 2 for b in ry)
    if dx == 0 or dy == 0:
        return float('nan')
    return num / math.sqrt(dx * dy)


def median(xs):
    xs = sorted(x for x in xs if not math.isnan(x))
    if not xs:
        return float('nan')
    m = len(xs)
    return xs[m // 2] if m % 2 else 0.5 * (xs[m // 2 - 1] + xs[m // 2])


def budget_dist(h2, ml, ms):
    """Normalized L_inf distance to Voynich tolerance box (<= 1.0 means inside budget)."""
    return max(abs(h2 - ms['h2']) / AR.TOL['h2'], abs(ml - ms['mlen']) / AR.TOL['mlen'])


# ---------- Voynich loader (verify pages.json against ZL3b-n.txt) ----------

def parse_zl_paragraph_words(path):
    """Direct parse of data/ZL3b-n.txt paragraph lines matching scripts/parse.py + voy.lines."""
    out = []
    for line in open(path, encoding='latin-1'):
        line = line.rstrip('\n')
        if line.startswith('#') or not line.strip():
            continue
        m = re.match(r'^<(f\w+)\.(\d+),(.)(\w+)>\s*(.*)$', line)
        if not m:
            continue
        loc = m.group(4)
        if not loc.startswith('P'):
            continue
        t = m.group(5)
        t = re.sub(r'<![^>]*>', '', t)
        t = re.sub(r'<->', ' . ', t)
        t = re.sub(r'<[^>]*>', '', t)
        t = re.sub(r'\[([^:\]]*):[^\]]*\]', r'\1', t)
        t = re.sub(r"\{([^}]*)\}", lambda x: x.group(1).replace("'", ''), t)
        t = re.sub(r'@\d+;', '?', t)
        raw = re.sub(r'\s+', '.', t.strip())
        for w in voy.split_raw(raw, 'split'):
            if not voy.bad(w):
                out.append(w)
    return out


# ---------- ReF paired loader & worker ----------

def load_ref_pair(path):
    """Load a ReF manuscript as both expanded (identical to ref_bases_code.load / lemma_excess.load)
    and diplomatic (tok_dipl utf) on the EXACT same selected pages and lines.

    Selection of pages matches ref_bases_code.load:
      - tokens spanning > 1 line (nl[ti] != 1) are dropped from both layers;
      - pages with >= 50 expanded words are kept until cumulative expanded words >= sd.N (34,857).
    Diplomatic word boundary rule:
      - every valid tok_dipl on a selected page with nl[ti] == 1 becomes a diplomatic word
        (preserving the scribe's actual word spacing: fused words stay fused, split words stay split).
    1-to-1 alignment rule (for diplomatic lemma assignment & expanded-type merge/split stats):
      - tokens with exactly 1 valid tok_dipl and 1 valid tok_anno are paired 1-to-1;
      - 1:N, N:1, N:M, 1:0, 0:1 tokens are counted and reported separately.
    """
    head, pg, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    nl = Counter(ti for p in pg for l in p['lines'] for ti in {ti for _, ti in l})

    exp_pages, dipl_pages = [], []
    an_exp = defaultdict(Counter)
    an_dipl = defaultdict(Counter)
    exp_to_dipl = defaultdict(set)
    dipl_to_exp = defaultdict(set)
    align_counts = Counter()

    n_exp = 0
    for p in pg:
        if n_exp >= sd.N:
            break
        e_lines, d_lines = [], []
        seen_e = set()
        pa_e = defaultdict(Counter)
        pa_d = defaultdict(Counter)
        page_pairs = []
        page_align = Counter()

        # Group dipls per token on this page for alignment classification
        for l in p['lines']:
            e_ws, d_ws = [], []
            # Collect per-token diplomatic strings on this line in order
            tok_dipls = defaultdict(list)
            tok_order = []
            seen_line_ti = set()
            for u, ti in l:
                if nl[ti] != 1:
                    if ti not in seen_line_ti:
                        seen_line_ti.add(ti)
                        page_align['split_line'] += 1
                    continue
                dw = clean_dipl_ref(u)
                if dw and HAS_WORD_SIGN.search(dw):
                    d_ws.append(dw)
                    tok_dipls[ti].append(dw)
                if ti not in seen_line_ti:
                    seen_line_ti.add(ti)
                    tok_order.append(ti)

            for ti in tok_order:
                if ti in seen_e:
                    continue
                seen_e.add(ti)
                valid_a = []
                for asc, lemma, pos, morph in annos[ti]:
                    a = pm.clean(asc)
                    if re.search(r'[^\W\d_]', a):
                        e_ws.append(a)
                        tag = (f'{lemma.lower()}|{pos}', morph) if lemma else ('#' + a, '')
                        pa_e[a][tag] += 1
                        valid_a.append((a, lemma, pos, morph))
                valid_d = tok_dipls.get(ti, [])
                nd, na = len(valid_d), len(valid_a)
                if nd == 0 and na == 0:
                    page_align['0:0'] += 1
                elif nd == 1 and na == 1:
                    page_align['1:1'] += 1
                    dw = valid_d[0]
                    aw, lemma, pos, morph = valid_a[0]
                    dtag = (f'{lemma.lower()}|{pos}', morph) if lemma else ('#' + dw, '')
                    pa_d[dw][dtag] += 1
                    page_pairs.append((aw, dw))
                elif nd == 1 and na > 1:
                    page_align['1:N'] += 1
                elif nd > 1 and na == 1:
                    page_align['N:1'] += 1
                elif nd > 1 and na > 1:
                    page_align['N:M'] += 1
                elif nd > 0 and na == 0:
                    page_align['D:0'] += 1
                else:
                    page_align['0:A'] += 1

            if e_ws:
                e_lines.append(e_ws)
            if d_ws:
                d_lines.append(d_ws)

        if sum(map(len, e_lines)) >= 50:
            exp_pages.append(e_lines)
            dipl_pages.append(d_lines)
            n_exp += sum(map(len, e_lines))
            for a, c in pa_e.items():
                an_exp[a].update(c)
            for d, c in pa_d.items():
                an_dipl[d].update(c)
            for aw, dw in page_pairs:
                exp_to_dipl[aw].add(dw)
                dipl_to_exp[dw].add(aw)
            align_counts.update(page_align)

    # Ensure every diplomatic word type occurring in dipl_pages has an entry in an_dipl
    for p in dipl_pages:
        for l in p:
            for w in l:
                if w not in an_dipl:
                    an_dipl[w][('#' + w, '')] += 1

    return dict(
        head=head,
        exp_pages=exp_pages,
        dipl_pages=dipl_pages,
        an_exp=an_exp,
        an_dipl=an_dipl,
        exp_to_dipl=exp_to_dipl,
        dipl_to_exp=dipl_to_exp,
        align=align_counts,
    )


def measure_ref_layer(pages, an, path, sign_set):
    ws = [w for p in pages for l in p for w in l]
    h2 = voy.h2(ws)
    mlen = sum(map(len, ws)) / len(ws)
    bits = AV.bits(ws)
    dist_sh, hapax_sh, n_types = AW.vocab(pages)
    keys = [('-', path)] * len(pages)
    v = FB.measure(pages, keys)
    flat = [[w for l in p for w in l] for p in pages]
    ex, tot = LE.split(flat, LE.classify(an))
    return dict(
        n=len(ws),
        pages=len(pages),
        h2=h2,
        mlen=mlen,
        bits=bits,
        dist=dist_sh,
        hapax=hapax_sh,
        types=n_types,
        po=v['po'],
        lp=v['lp'],
        rare=v['comp']['rare'],
        FF=v['comp']['FF'],
        strx=1.0 + tot,
        LF=ex['ЛФ'],
        L=ex['Л'],
        R=ex['Р'],
        abbrev=abbrev_density(ws, sign_set),
    )


def _ref_worker(path):
    try:
        data = load_ref_pair(path)
    except Exception as e:  # noqa: BLE001
        return path, None, str(e)[:60]
    exp_pages = data['exp_pages']
    an_exp = data['an_exp']
    nw = sum(len(l) for p in exp_pages for l in p)
    wa = sum(sum(c.values()) for c in an_exp.values())
    wl = sum(n for c in an_exp.values() for (k, _), n in c.items() if not k.startswith('#'))
    lemma_share = wl / wa if wa else 0.0
    if nw < RB.MIN_WORDS or lemma_share < RB.MIN_LEMMA or len(exp_pages) < 10:
        return path, dict(selected=False, words=nw, pages=len(exp_pages), lemma=lemma_share), None

    exp_m = measure_ref_layer(exp_pages, an_exp, path, ABBREV_COMMON)
    dipl_m = measure_ref_layer(data['dipl_pages'], data['an_dipl'], path, ABBREV_COMMON)

    e2d = data['exp_to_dipl']
    d2e = data['dipl_to_exp']
    n_aligned_exp_types = len(e2d)
    merged_types = sum(1 for e, ds in e2d.items() if any(len(d2e[d]) >= 2 for d in ds))
    split_types = sum(1 for e, ds in e2d.items() if len(ds) >= 2)
    merged_share = merged_types / n_aligned_exp_types if n_aligned_exp_types else float('nan')
    split_share = split_types / n_aligned_exp_types if n_aligned_exp_types else float('nan')

    base_ex = exp_m['strx'] - 1.0
    keep_share = (dipl_m['strx'] - 1.0) / base_ex if base_ex > 0 else float('nan')

    return path, dict(
        selected=True,
        date=' '.join(data['head'].get('date', '').split())[:14],
        lemma=lemma_share,
        exp=exp_m,
        dipl=dipl_m,
        keep_share=keep_share,
        merged_share=merged_share,
        split_share=split_share,
        n_aligned_types=n_aligned_exp_types,
        align=dict(data['align']),
    ), None


# ---------- CATMuS loader & worker ----------

def catmus_words(lines):
    """Extract normalized diplomatic words from CATMuS body lines, dropping line-end hyphenated words."""
    ws = []
    n_hyph = 0
    for r in lines:
        raw = unicodedata.normalize('NFC', (r.get('text') or '').strip())
        if not raw:
            continue
        raw_toks = raw.split()
        if not raw_toks:
            continue
        line_hyph = bool(LFC.HYPHEN_END.search(raw))
        cleaned = []
        for idx, tok in enumerate(raw_toks):
            is_last_raw = (idx == len(raw_toks) - 1)
            tok_hyph = is_last_raw and bool(LFC.HYPHEN_END.search(tok))
            form = clean_dipl_catmus(tok)
            if not form or not HAS_WORD_SIGN.search(form):
                continue
            cleaned.append((form, tok_hyph))
        if not cleaned:
            continue
        if line_hyph and not cleaned[-1][1]:
            cleaned[-1] = (cleaned[-1][0], True)
        if cleaned[-1][1]:
            n_hyph += 1
        for form, is_hyph in cleaned:
            if not is_hyph:
                ws.append(form)
    return ws, n_hyph


def _catmus_worker(m):
    ws, n_hyph = catmus_words(m['lines'])
    n = len(ws)
    h2 = voy.h2(ws)
    mlen = sum(map(len, ws)) / n
    bits = AV.bits(ws)
    dist_sh, hapax_sh, n_types = AW.vocab([[ws]])
    abbr = abbrev_density(ws, ABBREV_CATMUS)

    ws10 = ws[:VOL_CAP]
    n10 = len(ws10)
    h2_10 = voy.h2(ws10)
    mlen_10 = sum(map(len, ws10)) / n10
    bits_10 = AV.bits(ws10)

    return dict(
        shelfmark=m['shelfmark'],
        language=m['language'],
        group=m['group'],
        century=m['century'],
        genre=m['genre'],
        verse=m['verse'],
        n_body=m['n_body'],
        n_hyph=n_hyph,
        n=n,
        h2=h2,
        mlen=mlen,
        bits=bits,
        dist=dist_sh,
        hapax=hapax_sh,
        types=n_types,
        abbrev=abbr,
        n10=n10,
        h2_10=h2_10,
        mlen_10=mlen_10,
        bits_10=bits_10,
    )


# ---------- known-answer checks ----------

def run_known_answers():
    print('== 1. Проверки на известном ответе (до основного прогона)')

    # (a) F116 as written vs section 32д/32е (h2 3.11, len 4.32)
    _, f116_pg, f116_an = pm.load(os.path.join(pm.REF, 'ref-mlu/F116.xml'))
    f116_pm_lv = pm.level_lines(f116_pg, f116_an, 'как написано')
    f116_pm_ws = [w for pg in f116_pm_lv for l in pg for w in l]
    h2_pm = voy.h2(f116_pm_ws)
    len_pm = sum(map(len, f116_pm_ws)) / len(f116_pm_ws)

    # All tokens of F116 with our diplomatic normalization (decompose tilde/macron)
    f116_all_ours = [clean_dipl_ref(u) for p in f116_pg for l in p['lines'] for u, _ in l]
    f116_all_ours = [w for w in f116_all_ours if w and HAS_WORD_SIGN.search(w)]
    h2_all_ours = voy.h2(f116_all_ours)
    len_all_ours = sum(map(len, f116_all_ours)) / len(f116_all_ours)

    # Our full paired loader on F116 (nl[ti]==1, pages >= 50 expanded words)
    f116_pair = load_ref_pair('ref-mlu/F116')
    f116_dipl_ws = [w for p in f116_pair['dipl_pages'] for l in p for w in l]
    h2_pair = voy.h2(f116_dipl_ws)
    len_pair = sum(map(len, f116_dipl_ws)) / len(f116_dipl_ws)

    ok_a = (abs(h2_pm - 3.11) <= 0.01 and abs(len_pm - 4.32) <= 0.01
            and abs(h2_pair - 3.11) <= 0.02 and abs(len_pair - 4.32) <= 0.02)
    print(f'  (а) F116 как написано (раздел 32д/32е: h2 3,11, длина 4,32):')
    print(f'      period_ms (все токены, NFC):      слов {len(f116_pm_ws):5d}, h2 {h2_pm:.3f}, длина {len_pm:.3f}')
    print(f'      наша норм. (все токены, ̃/̄ отд.): слов {len(f116_all_ours):5d}, h2 {h2_all_ours:.3f}, длина {len_all_ours:.3f}')
    print(f'      наш загрузчик (без перен., 50+):  слов {len(f116_dipl_ws):5d}, h2 {h2_pair:.3f}, длина {len_pair:.3f}  '
          f'{"✓" if ok_a else "✗"}')

    # (b) F229 expanded repeats sections 138 / 139 / 141
    f229_pair = load_ref_pair('ref-rub/F229')
    f229_exp = measure_ref_layer(f229_pair['exp_pages'], f229_pair['an_exp'], 'ref-rub/F229', ABBREV_COMMON)
    ok_b = f'{f229_exp["strx"]:.3f}' == '1.235' and f'{f229_exp["po"]:.3f}' == '1.231'
    print(f'  (б) F229 раскрытый: стр.* {f229_exp["strx"]:.3f} (ожид. 1,235), стр./другая {f229_exp["po"]:.3f} '
          f'(раздел 138: 1,231), стр./с. {f229_exp["lp"]:.3f} (0,919), с редким {f229_exp["rare"]:.2f} (0,15), '
          f'FF {f229_exp["FF"]:.2f} (0,54)  {"✓" if ok_b else "✗"}')

    # (c) Each distinct expanded word replaced by its own single sign -> 0 one-sign pairs
    exp_types = sorted({w for p in f229_pair['exp_pages'] for l in p for w in l})
    own_signs = [chr(0xF0000 + i) for i in range(len(exp_types))]
    n_pairs_near_sets = sum(len(v) for v in CP.near_sets(own_signs).values())
    n_pairs_direct = sum(
        1 for i in range(min(200, len(own_signs))) for j in range(i + 1, min(200, len(own_signs)))
        if voy.near(own_signs[i], own_signs[j])
    )
    ok_c = n_pairs_near_sets == 0 and n_pairs_direct == 0
    print(f'  (в) Каждое раскрытое слово F229 ({len(exp_types)} типов) -> свой одиночный знак: '
          f'пар на один знак {n_pairs_near_sets} (прямая сверка voy.near: {n_pairs_direct})  {"✓" if ok_c else "✗"}')

    # (d) Voynich manuscript (voy.load on pages.json + direct verification against data/ZL3b-n.txt)
    v_pages = voy.load(VOYNICH_PAGES_JSON)
    v_ws = voy.words(v_pages, kind='P')
    v_zl = parse_zl_paragraph_words(VOYNICH_ZL_TXT)
    zl_match = (v_ws == v_zl)
    v_h2 = voy.h2(v_ws)
    v_len = sum(map(len, v_ws)) / len(v_ws)
    v_bits = AV.bits(v_ws)
    v_dist, v_hapax, v_types = AW.vocab([[v_ws]])
    ok_d = zl_match and len(v_ws) == 34857 and f'{v_h2:.2f}' == '2.11' and f'{v_len:.2f}' == '4.99'
    ceil = (v_h2 + AR.TOL['h2']) * (v_len + AR.TOL['mlen'] + 1.0)
    print(f'  (г) Рукопись Войнича (ZL3b-n.txt = pages.json: {"да" if zl_match else "нет"}, абзацы): '
          f'слов {len(v_ws)}, h2 {v_h2:.3f} (2,11), длина {v_len:.3f} (4,99), бит {v_bits:.2f}, '
          f'потолок {ceil:.2f}, разных {v_dist:.3f} ({v_types}), гапаксы {v_hapax:.3f}  {"✓" if ok_d else "✗"}')

    # Voynich reference measures (page / other, composition, line / page)
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    print(f'      ориентиры рукописи: стр./другая {mm["po"]:.3f}, стр.* {mm["comp"]["ratio"]:.3f}, '
          f'с редким {mm["comp"]["rare"]:.2f} [{ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}], '
          f'FF {mm["comp"]["FF"]:.2f} [{ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}], стр./с. {mm["lp"]:.3f}')

    # Volume dependence of h2 on Voynich
    print('\n  -- Зависимость h2 и длины от объёма на рукописи Войнича:')
    print(f'     {"срез":<30} {"слов":>6} {"h2":>6} {"Δh2":>7} {"длина":>6} {"бит":>6}')
    for label, sub in [
        ('первые 3 000 слов', v_ws[:3000]),
        ('первые 5 000 слов', v_ws[:5000]),
        ('первые 10 000 слов', v_ws[:10000]),
        ('слова 10 001–20 000', v_ws[10000:20000]),
        ('слова 20 001–30 000', v_ws[20000:30000]),
        ('первые 20 000 слов', v_ws[:20000]),
        ('все слова (полный абзацный)', v_ws),
    ]:
        sh2 = voy.h2(sub)
        slen = sum(map(len, sub)) / len(sub)
        print(f'     {label:<30} {len(sub):6d} {sh2:6.3f} {sh2 - v_h2:+7.3f} {slen:6.3f} {AV.bits(sub):6.2f}')

    # Random 10,000-word page-based subsamples (to separate sample-size bias from Herbal-A section effect)
    rng = random.Random(SEED_VOL)
    page_ws = [p_words for p_words in voy.group(voy.lines(v_pages, kind='P'), key='page') if p_words]
    sub_h2s, sub_lens = [], []
    for _ in range(50):
        order = list(range(len(page_ws)))
        rng.shuffle(order)
        buf = []
        for idx in order:
            buf.extend(page_ws[idx])
            if len(buf) >= VOL_CAP:
                break
        buf = buf[:VOL_CAP]
        sub_h2s.append(voy.h2(buf))
        sub_lens.append(sum(map(len, buf)) / len(buf))
    mh2_r = sum(sub_h2s) / len(sub_h2s)
    mlen_r = sum(sub_lens) / len(sub_lens)
    print(f'     {"50 случ. наборов стр. по 10k":<30} {VOL_CAP:6d} {mh2_r:6.3f} {mh2_r - v_h2:+7.3f} {mlen_r:6.3f} '
          f'{mh2_r * (mlen_r + 1):6.2f}  (диапазон h2 {min(sub_h2s):.3f}–{max(sub_h2s):.3f})')

    ok = ok_a and ok_b and ok_c and ok_d
    print(f'  Итог проверок на известном ответе: {"ПРОЙДЕНЫ" if ok else "НЕ ПРОЙДЕНЫ"}')
    ms = dict(h2=v_h2, mlen=v_len, bits=v_bits, dist=v_dist, hapax=v_hapax, types=v_types, ceil=ceil, mm=mm, ci=ci)
    return ok, ms


# ---------- main ----------

def main():
    print('== 0. Нормализация и правила сведения (зафиксировано до прогона)')
    print('  ReF раскрытое:     как ref_bases_code.load / lemma_excess.load (tok_anno ascii, pm.clean,')
    print('                     nl[ti]==1, страницы >= 50 слов, до 34 857 слов целыми страницами с первой).')
    print('  ReF дипломатич.:   те же выбранные страницы и nl[ti]==1; каждый tok_dipl (utf) -> одно слово')
    print('                     (сохраняются границы слов писца: слитные и раздельные написания как есть);')
    print('                     NFC, удаление ZWJ, перевод в нижний регистр, снятие пунктуации/цифр/U+F1E1/U+0332,')
    print('                     разложение составных U+0303 (тильда) и U+0304 (макрон) на букву + знак сокращения;')
    print('                     сохраняются надстрочные знаки, ˢ, ꝰ, ꝑ..ꝵ, ⁊, &, U+F1AC, ſ, ß, умлауты.')
    print('  Сведение 1-к-1:    для назначения лемм дипломатическим типам (ЛФ/Л/Р) и для подсчёта долей')
    print('                     слившихся/распавшихся раскрытых слов берутся токены с 1 tok_dipl и 1 tok_anno;')
    print('                     все случаи 1:N, N:1, N:M, D:0, 0:A считаются и выводятся отдельно.')
    print('  CATMuS Medieval:   XIV–XV вв., >= 300 основных строк (line_forms_catmus.load_catmus);')
    print('                     те же правила нормализации (нижний регистр, снятие пунктуации и цифр,')
    print('                     разложение U+0303/U+0304 на букву + знак, отброс слов с переносом на конце строки,')
    print('                     однознаковые слова вроде ⁊ сохранены). Меры на всём тексте и на min(N, 10 000).')
    print()

    ok, ms = run_known_answers()
    if not ok:
        sys.exit(1)

    # ---------- 2. ReF ----------
    print('\n== 2. ReF как написано против раскрытого текста (отбор раздела 138)')
    ref_files = RB.files()
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        ref_raw = pool.map(_ref_worker, ref_files)

    bad = [(p, e) for p, info, e in ref_raw if e]
    sel = [(p, info) for p, info, e in ref_raw if info and info.get('selected')]
    sel.sort(key=lambda x: (-x[1]['exp']['po'], x[0]))

    print(f'  Файлов ReF: {len(ref_files)}; не прочитано: {len(bad)}; прошло отбор (>= 8000 слов, лемма >= 80 %, >= 10 стр.): {len(sel)}')

    # Token alignment summary across selected manuscripts
    tot_align = Counter()
    for _, info in sel:
        tot_align.update(info['align'])
    non_split_toks = sum(tot_align[k] for k in ('1:1', '1:N', 'N:1', 'N:M', 'D:0', '0:A'))
    non_1to1 = non_split_toks - tot_align['1:1']
    print(f'  Сведение токенов на выбранных страницах ({len(sel)} рукописей):')
    print(f'    токенов разорванных переносом (отброшены в обоих слоях): {tot_align["split_line"]:,}')
    print(f'    целых непустых токенов: {non_split_toks:,} (пустых 0:0: {tot_align["0:0"]:,})')
    print(f'      1:1 (прямое соответствие): {tot_align["1:1"]:,} ({tot_align["1:1"]/non_split_toks:.2%})')
    print(f'      1:N (слитное дипл., >1 аннот.): {tot_align["1:N"]:,} ({tot_align["1:N"]/non_split_toks:.2%})')
    print(f'      N:1 (раздельное дипл., 1 аннот.): {tot_align["N:1"]:,} ({tot_align["N:1"]/non_split_toks:.2%})')
    print(f'      N:M (>1 дипл., >1 аннот.): {tot_align["N:M"]:,} ({tot_align["N:M"]/non_split_toks:.2%})')
    print(f'      D:0 (только дипл.): {tot_align["D:0"]:,} ({tot_align["D:0"]/non_split_toks:.2%})')
    print(f'      0:A (только аннот.): {tot_align["0:A"]:,} ({tot_align["0:A"]/non_split_toks:.2%})')
    print(f'    итого не 1:1 (теряются из выравнивания 1:1, но сохраняются в своих слоях): {non_1to1:,} ({non_1to1/non_split_toks:.2%})')

    # Table 2a: budget, vocab, abbreviations, merges/splits (all 133 ReF manuscripts)
    print('\n-- Таблица 2а. ReF (все 133 рукописи, по убыванию «страница / другая» раскрытого): бюджет, словарь, сокращения')
    print(f'  {"рукопись":<14} {"стр":>4} {"слов_р":>6} {"слов_д":>6} {"сокр%":>6} '
          f'{"h2_р":>5} {"h2_д":>5} {"дл_р":>5} {"дл_д":>5} {"бит_р":>6} {"бит_д":>6} '
          f'{"раз_р":>6} {"раз_д":>6} {"гап_р":>6} {"гап_д":>6} {"слил%":>6} {"расп%":>6} {"бюд"}')
    ref_in_tol_exp = []
    ref_in_tol_dipl = []
    for p, info in sel:
        e, d = info['exp'], info['dipl']
        ok_e = UB.in_tol(e['h2'], e['mlen'], ms)
        ok_d = UB.in_tol(d['h2'], d['mlen'], ms)
        if ok_e:
            ref_in_tol_exp.append(p)
        if ok_d:
            ref_in_tol_dipl.append(p)
        print(f'  {p:<14} {e["pages"]:4d} {e["n"]:6d} {d["n"]:6d} {100*d["abbrev"]:5.1f}% '
              f'{e["h2"]:5.2f} {d["h2"]:5.2f} {e["mlen"]:5.2f} {d["mlen"]:5.2f} {e["bits"]:6.2f} {d["bits"]:6.2f} '
              f'{e["dist"]:6.3f} {d["dist"]:6.3f} {e["hapax"]:6.3f} {d["hapax"]:6.3f} '
              f'{100*info["merged_share"]:5.1f}% {100*info["split_share"]:5.1f}% {"ДА" if ok_d else "нет":>3}')

    # Table 2b: page excess, line/page, LF/L/R, rare, FF (all 133 ReF manuscripts)
    print('\n-- Таблица 2б. ReF (все 133 рукописи): избыток страницы, ЛФ / Л / Р, состав (редк, FF), строка / страница')
    print(f'  {"рукопись":<14} {"с/д_р":>6} {"с/д_д":>6} {"стр*_р":>6} {"стр*_д":>6} {"доля":>6} '
          f'{"ЛФ_р":>6} {"Л_р":>6} {"Р_р":>6} {"ЛФ_д":>6} {"Л_д":>6} {"Р_д":>6} '
          f'{"рдк_р":>6} {"рдк_д":>6} {"FF_р":>6} {"FF_д":>6} {"ст/с_р":>6} {"ст/с_д":>6}')
    for p, info in sel:
        e, d = info['exp'], info['dipl']
        sh_s = f'{info["keep_share"]:6.2f}' if not math.isnan(info['keep_share']) else '   nan'
        print(f'  {p:<14} {e["po"]:6.3f} {d["po"]:6.3f} {e["strx"]:6.3f} {d["strx"]:6.3f} {sh_s} '
              f'{e["LF"]:+6.3f} {e["L"]:+6.3f} {e["R"]:+6.3f} {d["LF"]:+6.3f} {d["L"]:+6.3f} {d["R"]:+6.3f} '
              f'{e["rare"]:6.2f} {d["rare"]:6.2f} {e["FF"]:6.2f} {d["FF"]:6.2f} {e["lp"]:6.3f} {d["lp"]:6.3f}')

    # ReF summary statistics
    print('\n-- Сводка по ReF (133 рукописи):')
    by_p = dict(sel)
    print(f'  В бюджете (h2 2,11±0,15 и длина 4,99±0,30): раскрыто {len(ref_in_tol_exp)}/133, как написано {len(ref_in_tol_dipl)}/133')
    print(f'  Бит <= потолка 14,22: раскрыто {sum(i["exp"]["bits"] <= ms["ceil"] for _, i in sel)}/133, '
          f'как написано {sum(i["dipl"]["bits"] <= ms["ceil"] for _, i in sel)}/133')
    for label, vals in [
        ('h2 раскрыто', [i['exp']['h2'] for _, i in sel]),
        ('h2 как написано', [i['dipl']['h2'] for _, i in sel]),
        ('Δh2 (дипл − раскр)', [i['dipl']['h2'] - i['exp']['h2'] for _, i in sel]),
        ('длина раскрыто', [i['exp']['mlen'] for _, i in sel]),
        ('длина как написано', [i['dipl']['mlen'] for _, i in sel]),
        ('Δдлина (дипл − раскр)', [i['dipl']['mlen'] - i['exp']['mlen'] for _, i in sel]),
        ('бит раскрыто', [i['exp']['bits'] for _, i in sel]),
        ('бит как написано', [i['dipl']['bits'] for _, i in sel]),
        ('Δбит (дипл − раскр)', [i['dipl']['bits'] - i['exp']['bits'] for _, i in sel]),
        ('доля слов со знаком сокр. (дипл)', [i['dipl']['abbrev'] for _, i in sel]),
        ('доля слов со знаком сокр. (раскр, контроль)', [i['exp']['abbrev'] for _, i in sel]),
        ('доля слившихся раскрытых типов', [i['merged_share'] for _, i in sel]),
        ('доля распавшихся раскрытых типов', [i['split_share'] for _, i in sel]),
        ('стр./другая раскрыто', [i['exp']['po'] for _, i in sel]),
        ('стр./другая как написано', [i['dipl']['po'] for _, i in sel]),
        ('стр.* раскрыто', [i['exp']['strx'] for _, i in sel]),
        ('стр.* как написано', [i['dipl']['strx'] for _, i in sel]),
        ('ЛФ раскрыто', [i['exp']['LF'] for _, i in sel]),
        ('ЛФ как написано', [i['dipl']['LF'] for _, i in sel]),
        ('Л раскрыто', [i['exp']['L'] for _, i in sel]),
        ('Л как написано', [i['dipl']['L'] for _, i in sel]),
        ('Р раскрыто', [i['exp']['R'] for _, i in sel]),
        ('Р как написано', [i['dipl']['R'] for _, i in sel]),
    ]:
        print(f'    {label:<44}: мед {median(vals):+7.3f} | ср {sum(vals)/len(vals):+7.3f} | '
              f'мин {min(vals):+7.3f} | макс {max(vals):+7.3f}')

    best_ref_h2 = min(sel, key=lambda x: x[1]['dipl']['h2'])
    best_ref_bits = min(sel, key=lambda x: x[1]['dipl']['bits'])
    best_ref_dist = min(sel, key=lambda x: budget_dist(x[1]['dipl']['h2'], x[1]['dipl']['mlen'], ms))
    print(f'  Наименьшая h2 (как написано): {best_ref_h2[0]} h2 {best_ref_h2[1]["dipl"]["h2"]:.3f}, '
          f'дл {best_ref_h2[1]["dipl"]["mlen"]:.3f}, бит {best_ref_h2[1]["dipl"]["bits"]:.2f}, '
          f'сокр {100*best_ref_h2[1]["dipl"]["abbrev"]:.1f}%')
    print(f'  Наименьшие бит/слово (как написано): {best_ref_bits[0]} бит {best_ref_bits[1]["dipl"]["bits"]:.2f}, '
          f'h2 {best_ref_bits[1]["dipl"]["h2"]:.3f}, дл {best_ref_bits[1]["dipl"]["mlen"]:.3f}, '
          f'сокр {100*best_ref_bits[1]["dipl"]["abbrev"]:.1f}%')
    print(f'  Ближе всех к окну бюджета (как написано): {best_ref_dist[0]} h2 {best_ref_dist[1]["dipl"]["h2"]:.3f}, '
          f'дл {best_ref_dist[1]["dipl"]["mlen"]:.3f} (норм. расст. {budget_dist(best_ref_dist[1]["dipl"]["h2"], best_ref_dist[1]["dipl"]["mlen"], ms):.2f})')

    # Retention of page excess on bases with clear excess
    hi_po = [(p, i) for p, i in sel if i['exp']['po'] >= RB.PAGE_MIN]
    hi_strx = [(p, i) for p, i in sel if i['exp']['strx'] >= 1.05]
    print(f'  Сохранение избытка страницы (доля >= 0,6):')
    print(f'    среди 5 основ правила раздела 138 (стр./др. >= 1,162): '
          f'{sum(i["keep_share"] >= 0.6 for _, i in hi_po)}/{len(hi_po)} '
          f'(доли: ' + ', '.join(f'{p.split("/")[1]} {i["keep_share"]:.2f}' for p, i in hi_po) + ')')
    print(f'    среди рукописей с стр.*_раскр >= 1,05 ({len(hi_strx)} шт.): '
          f'{sum(i["keep_share"] >= 0.6 for _, i in hi_strx)}/{len(hi_strx)}, '
          f'медиана доли {median([i["keep_share"] for _, i in hi_strx]):.2f}')

    print('\n-- 11 рукописей разделов 138 / 141 / 142 (раскрыто -> как написано):')
    print(f'  {"рукопись":<14} {"роль":<8} {"сокр%":>6} {"h2_р→д":>12} {"дл_р→д":>12} {"бит_р→д":>13} '
          f'{"с/д_р→д":>14} {"стр*_р→д":>14} {"доля":>6} {"рдк_д":>6} {"FF_д":>6}')
    for p in SEC138_RULE + SEC138_DESC:
        i = by_p[p]
        e, d = i['exp'], i['dipl']
        role = 'правило' if p in SEC138_RULE else 'описание'
        print(f'  {p:<14} {role:<8} {100*d["abbrev"]:5.1f}% '
              f'{e["h2"]:5.2f}→{d["h2"]:5.2f}  {e["mlen"]:5.2f}→{d["mlen"]:5.2f}  {e["bits"]:5.2f}→{d["bits"]:5.2f}  '
              f'{e["po"]:6.3f}→{d["po"]:6.3f}  {e["strx"]:6.3f}→{d["strx"]:6.3f}  '
              f'{i["keep_share"]:6.2f} {d["rare"]:6.2f} {d["FF"]:6.2f}')

    # ---------- 3. CATMuS Medieval ----------
    print('\n== 3. CATMuS Medieval (XIV–XV вв., >= 300 основных строк)')
    c_info = LFC.load_catmus()
    c_sel = c_info['selected']
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        c_rows = pool.map(_catmus_worker, c_sel)

    c_rows.sort(key=lambda r: (LFC.LANG_GROUP_ORDER.index(r['group']), r['h2'], r['shelfmark']))
    print(f'  Рукописей CATMuS: {len(c_rows)} (из {c_info["c14_15_rows"]:,} строк XIV–XV вв.)')
    print(f'  {"группа":<11} {"язык":<12} {"в":>2} {"стр":>4} {"слов":>6} {"сокр%":>6} '
          f'{"h2":>5} {"дл":>5} {"бит":>6} {"разн":>6} {"гап":>6} '
          f'{"h2_10k":>6} {"дл_10k":>6} {"б_10k":>6} {"бюд":>3}  шифр')
    c_in_tol_all = []
    c_in_tol_10k = []
    for r in c_rows:
        ok_all = UB.in_tol(r['h2'], r['mlen'], ms)
        ok_10 = UB.in_tol(r['h2_10'], r['mlen_10'], ms)
        if ok_all:
            c_in_tol_all.append(r)
        if ok_10:
            c_in_tol_10k.append(r)
        print(f'  {r["group"]:<11} {r["language"]:<12} {r["century"]:2d} {r["n_body"]:4d} {r["n"]:6d} {100*r["abbrev"]:5.1f}% '
              f'{r["h2"]:5.2f} {r["mlen"]:5.2f} {r["bits"]:6.2f} {r["dist"]:6.3f} {r["hapax"]:6.3f} '
              f'{r["h2_10"]:6.2f} {r["mlen_10"]:6.2f} {r["bits_10"]:6.2f} {"ДА" if (ok_all or ok_10) else "нет":>3}  {r["shelfmark"]}')

    print('\n-- Сводка CATMuS по языковым группам:')
    print(f'  {"группа":<12} {"рук":>3} {"сокр%_мед":>9} {"h2_мед":>7} {"h2_мин":>7} {"дл_мед":>7} {"бит_мед":>8} '
          f'{"бит_мин":>8} {"h2_10k":>7} {"дл_10k":>7} {"<=14,22":>8} {"в_бюдж":>7}')
    for grp in list(LFC.LANG_GROUP_ORDER) + ['ВСЕГО']:
        sub = c_rows if grp == 'ВСЕГО' else [r for r in c_rows if r['group'] == grp]
        n_ceil = sum(r['bits'] <= ms['ceil'] for r in sub)
        n_bud = sum(UB.in_tol(r['h2'], r['mlen'], ms) for r in sub)
        print(f'  {grp:<12} {len(sub):3d} {100*median([r["abbrev"] for r in sub]):8.1f}% '
              f'{median([r["h2"] for r in sub]):7.2f} {min(r["h2"] for r in sub):7.2f} '
              f'{median([r["mlen"] for r in sub]):7.2f} {median([r["bits"] for r in sub]):8.2f} '
              f'{min(r["bits"] for r in sub):8.2f} {median([r["h2_10"] for r in sub]):7.2f} '
              f'{median([r["mlen_10"] for r in sub]):7.2f} {n_ceil:4d}/{len(sub):<3d} {n_bud:3d}/{len(sub):<3d}')

    big_c = [r for r in c_rows if r['n'] > VOL_CAP]
    print(f'  Рукописей CATMuS с объёмом > 10 000 слов: {len(big_c)} из {len(c_rows)}; '
          f'сдвиг (10k − всё): медиана Δh2 {median([r["h2_10"] - r["h2"] for r in big_c]):+.3f}, '
          f'макс |Δh2| {max(abs(r["h2_10"] - r["h2"]) for r in big_c):.3f}, '
          f'медиана Δдлина {median([r["mlen_10"] - r["mlen"] for r in big_c]):+.3f}')
    print(f'  В бюджете CATMuS (h2 2,11±0,15, длина 4,99±0,30): на всём {len(c_in_tol_all)}/{len(c_rows)}, '
          f'на 10k {len(c_in_tol_10k)}/{len(c_rows)}')

    print('\n-- 10 рукописей CATMuS с наименьшей h2 (на всём тексте):')
    for r in sorted(c_rows, key=lambda x: (x['h2'], x['shelfmark']))[:10]:
        print(f'  {r["group"]:<11} {r["language"]:<12} слов {r["n"]:6d} сокр {100*r["abbrev"]:5.1f}% '
              f'h2 {r["h2"]:.3f} (10k {r["h2_10"]:.3f}) дл {r["mlen"]:.3f} бит {r["bits"]:.2f} '
              f'разн {r["dist"]:.3f} гап {r["hapax"]:.3f}  {r["shelfmark"]}')

    print('\n-- 10 рукописей CATMuS с наименьшим числом бит на слово:')
    for r in sorted(c_rows, key=lambda x: (x['bits'], x['shelfmark']))[:10]:
        print(f'  {r["group"]:<11} {r["language"]:<12} слов {r["n"]:6d} сокр {100*r["abbrev"]:5.1f}% '
              f'бит {r["bits"]:.2f} h2 {r["h2"]:.3f} дл {r["mlen"]:.3f} '
              f'разн {r["dist"]:.3f} гап {r["hapax"]:.3f}  {r["shelfmark"]}')

    # ---------- 4. Dependence on abbreviation density ----------
    print('\n== 4. Зависимость h2, длины и бит от плотности сокращений (ранговые корреляции Спирмена)')

    # ReF correlations
    r_ab = [i['dipl']['abbrev'] for _, i in sel]
    print('  -- ReF (133 рукописи):')
    for name, ys in [
        ('h2 (как написано)', [i['dipl']['h2'] for _, i in sel]),
        ('длина (как написано)', [i['dipl']['mlen'] for _, i in sel]),
        ('бит на слово (как написано)', [i['dipl']['bits'] for _, i in sel]),
        ('Δh2 (дипл − раскр)', [i['dipl']['h2'] - i['exp']['h2'] for _, i in sel]),
        ('Δдлина (дипл − раскр)', [i['dipl']['mlen'] - i['exp']['mlen'] for _, i in sel]),
        ('Δбит (дипл − раскр)', [i['dipl']['bits'] - i['exp']['bits'] for _, i in sel]),
        ('доля слившихся раскрытых типов', [i['merged_share'] for _, i in sel]),
        ('доля распавшихся раскрытых типов', [i['split_share'] for _, i in sel]),
        ('стр.* (как написано)', [i['dipl']['strx'] for _, i in sel]),
    ]:
        print(f'    ρ(сокр%, {name:<34}) = {spearman(r_ab, ys):+.3f}')
    hi_ab = [i['dipl']['abbrev'] for _, i in hi_strx]
    hi_sh = [i['keep_share'] for _, i in hi_strx]
    print(f'    ρ(сокр%, {"доля сохр. избытка (стр*_р>=1,05)":<34}) = {spearman(hi_ab, hi_sh):+.3f} (n={len(hi_strx)})')

    # ReF quartiles by abbreviation density
    sel_by_ab = sorted(sel, key=lambda x: (x[1]['dipl']['abbrev'], x[0]))
    q_size = len(sel_by_ab) // 4
    print('\n  -- ReF по квартилям плотности сокращений:')
    print(f'    {"квартиль":<14} {"n":>3} {"сокр%":>13} {"h2_д":>6} {"Δh2":>7} {"дл_д":>6} {"Δдл":>7} {"бит_д":>6} {"Δбит":>7} {"слил%":>6} {"расп%":>6}')
    for qi in range(4):
        lo = qi * q_size
        hi = len(sel_by_ab) if qi == 3 else (qi + 1) * q_size
        chunk = sel_by_ab[lo:hi]
        ab_lo, ab_hi = 100 * chunk[0][1]['dipl']['abbrev'], 100 * chunk[-1][1]['dipl']['abbrev']
        print(f'    Q{qi+1} ({lo+1:3d}–{hi:3d})   {len(chunk):3d} {ab_lo:5.1f}–{ab_hi:5.1f}% '
              f'{median([i["dipl"]["h2"] for _, i in chunk]):6.2f} '
              f'{median([i["dipl"]["h2"] - i["exp"]["h2"] for _, i in chunk]):+7.3f} '
              f'{median([i["dipl"]["mlen"] for _, i in chunk]):6.2f} '
              f'{median([i["dipl"]["mlen"] - i["exp"]["mlen"] for _, i in chunk]):+7.3f} '
              f'{median([i["dipl"]["bits"] for _, i in chunk]):6.2f} '
              f'{median([i["dipl"]["bits"] - i["exp"]["bits"] for _, i in chunk]):+7.3f} '
              f'{100*median([i["merged_share"] for _, i in chunk]):5.1f}% '
              f'{100*median([i["split_share"] for _, i in chunk]):5.1f}%')

    print('\n  -- Топ-10 рукописей ReF по плотности сокращений:')
    for p, i in sel_by_ab[-10:][::-1]:
        e, d = i['exp'], i['dipl']
        print(f'    {p:<14} сокр {100*d["abbrev"]:5.1f}%  h2 {e["h2"]:.2f}→{d["h2"]:.2f} ({d["h2"]-e["h2"]:+.2f})  '
              f'дл {e["mlen"]:.2f}→{d["mlen"]:.2f} ({d["mlen"]-e["mlen"]:+.2f})  '
              f'бит {e["bits"]:.2f}→{d["bits"]:.2f} ({d["bits"]-e["bits"]:+.2f})  '
              f'слил {100*i["merged_share"]:.1f}% расп {100*i["split_share"]:.1f}%')

    # CATMuS correlations
    print('\n  -- CATMuS Medieval (84 рукописи):')
    for grp in ['ВСЕГО'] + list(LFC.LANG_GROUP_ORDER):
        sub = c_rows if grp == 'ВСЕГО' else [r for r in c_rows if r['group'] == grp]
        cab = [r['abbrev'] for r in sub]
        print(f'    {grp:<12} (n={len(sub):2d}): '
              f'ρ(сокр%, h2)={spearman(cab, [r["h2"] for r in sub]):+.3f}, '
              f'ρ(сокр%, дл)={spearman(cab, [r["mlen"] for r in sub]):+.3f}, '
              f'ρ(сокр%, бит)={spearman(cab, [r["bits"] for r in sub]):+.3f} | '
              f'10k: ρ(h2)={spearman(cab, [r["h2_10"] for r in sub]):+.3f}, '
              f'ρ(дл)={spearman(cab, [r["mlen_10"] for r in sub]):+.3f}, '
              f'ρ(бит)={spearman(cab, [r["bits_10"] for r in sub]):+.3f}')

    c_by_ab = sorted(c_rows, key=lambda r: (r['abbrev'], r['shelfmark']))
    cq_size = len(c_by_ab) // 4
    print('\n  -- CATMuS по квартилям плотности сокращений:')
    print(f'    {"квартиль":<14} {"n":>3} {"сокр%":>13} {"h2":>6} {"дл":>6} {"бит":>6} {"h2_10k":>7} {"дл_10k":>7} {"б_10k":>7}')
    for qi in range(4):
        lo = qi * cq_size
        hi = len(c_by_ab) if qi == 3 else (qi + 1) * cq_size
        chunk = c_by_ab[lo:hi]
        ab_lo, ab_hi = 100 * chunk[0]['abbrev'], 100 * chunk[-1]['abbrev']
        print(f'    Q{qi+1} ({lo+1:2d}–{hi:2d})     {len(chunk):3d} {ab_lo:5.1f}–{ab_hi:5.1f}% '
              f'{median([r["h2"] for r in chunk]):6.2f} {median([r["mlen"] for r in chunk]):6.2f} '
              f'{median([r["bits"] for r in chunk]):6.2f} {median([r["h2_10"] for r in chunk]):7.2f} '
              f'{median([r["mlen_10"] for r in chunk]):7.2f} {median([r["bits_10"] for r in chunk]):7.2f}')

    # ---------- 5. Final summary ----------
    print('\n== 5. Итог')
    print(f'  В бюджете рукописи Войнича (h2 2,11±0,15, длина 4,99±0,30):')
    print(f'    ReF как написано:    {len(ref_in_tol_dipl)} из {len(sel)}'
          + (f' ({ref_in_tol_dipl})' if ref_in_tol_dipl else ''))
    print(f'    CATMuS (весь текст): {len(c_in_tol_all)} из {len(c_rows)}'
          + (f' ({[r["shelfmark"] for r in c_in_tol_all]})' if c_in_tol_all else ''))
    print(f'    CATMuS (первые 10k): {len(c_in_tol_10k)} из {len(c_rows)}'
          + (f' ({[r["shelfmark"] for r in c_in_tol_10k]})' if c_in_tol_10k else ''))
    best_c_h2 = min(c_rows, key=lambda x: x['h2'])
    best_c_dist = min(c_rows, key=lambda x: budget_dist(x['h2'], x['mlen'], ms))
    print(f'  Ближайшие к бюджету по h2:')
    print(f'    ReF:    {best_ref_h2[0]} h2 {best_ref_h2[1]["dipl"]["h2"]:.3f}, длина {best_ref_h2[1]["dipl"]["mlen"]:.3f}, '
          f'бит {best_ref_h2[1]["dipl"]["bits"]:.2f}')
    print(f'    CATMuS: {best_c_h2["shelfmark"]} ({best_c_h2["language"]}, сокр {100*best_c_h2["abbrev"]:.1f}%): '
          f'h2 {best_c_h2["h2"]:.3f} (10k {best_c_h2["h2_10"]:.3f}), длина {best_c_h2["mlen"]:.3f}, бит {best_c_h2["bits"]:.2f}')
    print(f'    CATMuS (мин. норм. расст. к окну): {best_c_dist["shelfmark"]} ({best_c_dist["language"]}): '
          f'h2 {best_c_dist["h2"]:.3f}, длина {best_c_dist["mlen"]:.3f}, '
          f'расст. {budget_dist(best_c_dist["h2"], best_c_dist["mlen"], ms):.2f}')
    print(f'  Сравнение с синтетическими схемами раздела 142 (F229 лучшее: h2 2,14, длина 5,30, без избытка; '
          f'F120 С2/С3: в бюджете, без избытка):')
    f229 = by_p['ref-rub/F229']
    f120 = by_p['ref-mlu/F120']
    print(f'    F229 как написано: h2 {f229["dipl"]["h2"]:.2f}, длина {f229["dipl"]["mlen"]:.2f}, бит {f229["dipl"]["bits"]:.2f}, '
          f'стр./др. {f229["dipl"]["po"]:.3f}, стр.* {f229["dipl"]["strx"]:.3f} (доля {f229["keep_share"]:.2f}), '
          f'с редким {f229["dipl"]["rare"]:.2f}, FF {f229["dipl"]["FF"]:.2f}')
    print(f'    F120 как написано: h2 {f120["dipl"]["h2"]:.2f}, длина {f120["dipl"]["mlen"]:.2f}, бит {f120["dipl"]["bits"]:.2f}, '
          f'стр./др. {f120["dipl"]["po"]:.3f}, стр.* {f120["dipl"]["strx"]:.3f} (доля {f120["keep_share"]:.2f}), '
          f'с редким {f120["dipl"]["rare"]:.2f}, FF {f120["dipl"]["FF"]:.2f}')


if __name__ == '__main__':
    main()
