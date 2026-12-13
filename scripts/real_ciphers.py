"""Real early modern historical ciphertexts: page excess of one-sign pairs, composition, and homophones.

Measures the page-similarity property of the Voynich manuscript (sections 92, 117, 118, 139, 143, 145) on
real historical early modern ciphertexts with known page (and line) boundaries and >= 3000 cipher signs:
  1. Borg cipher (Vatican MSS Borg.lat.898, 17th c., Latin/Italian, monoalphabetic + digraph, word spaces)
  2. Thomas Fossey veterinary notebook (Beinecke GEN MSS VOL 855, 1710-1716, English, partial monoalphabetic, word spaces)
  3. Christoffer Sehested (Rigsarkivet TKUA 260651, 1657, German, numeric substitution + nomenclator, word spaces)
  4. Louis XIV / Louvois -> Catinat (Grand Chiffre, 1691, French, homophonic syllabic/word nomenclator, code groups)
  5. Antoni Augustyn Deboli (AGAD ZbPop 17, 1789, Polish, alphabetical numeric nomenclator/codebook, code groups)
  6. Rufus King (NARA RG 59, 1797-1803, English, State Dept numeric codebook/nomenclator, code groups)
  7. Copiale cipher (Wolfenbüttel/Meißen, 1734-1736, German, homophonic + logograms, continuous stream without word spaces)

Word-unit rule (fixed before the run):
  - Word-spaced ciphers (Borg, Fossey, Sehested): word = whitespace-separated transcription token (editorial [...]
    and outer punctuation removed; unreadable '?' tokens dropped). In Sehested each ':'-separated cipher code is
    mapped bijectively to one Unicode sign (PUA) so voy.ed1 counts one cipher-sign edit.
  - Space-separated numeric nomenclators/codebooks (Catinat, Deboli, King): word = space-separated code group;
    signs = transcribed characters of the group (digits, plus manuscript suffix letters in Deboli).
  - Continuous sign streams without word spaces (Copiale): no artificial word split; ciphertext reports only
    sign-stream h1/h2 and sign density; deciphered German plaintext is measured in full on the same pages.

Gates (before main results):
  G1 Voynich manuscript (near_residual.manuscript): po ~ 1.324, FF in section-118 interval [0.67, 0.79],
     rare in [0.05, 0.08]; exact count_freq matches oracle_handout.Objective (<= 1e-12) and 5-partner matches
     nomenclator_anatomy.count (<= 1e-12).
  G2 Global shuffle across pages on real ciphertexts (Borg, Catinat, Deboli): exact page / other in 1 +- 0.03.
  G3 Bijective simple letter substitution on plaintexts (Borg Latin, Fossey English, Copiale German): exact
     and 5-partner page / other, rare, FF identical to plaintext (<= 1e-12).
  G4 Homophone vs different-word decomposition: bijective substitution gives homophone share 0.000; planted
     ed1 homophones give homophone share > 0 and exact excess decomposition sums to exact_po - 1 (<= 1e-12).

Usage:
    python3 -I scripts/real_ciphers.py           # gates + full run
    python3 -I scripts/real_ciphers.py --gates   # gates only
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import glob
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import code_pair_anatomy as CP
import family_code_bases as FB
import line_ladder as LL
import narrow_rule as NR
import near_anatomy as NA
import near_residual as RD
import nomenclator_anatomy as NAN
import oracle_handout as OH
import sandhi as sd
import unit_budget as UB
import voy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'ciphers')

MIN_PAGES = 10
MIN_WORDS = 50
MIN_LINES = 2
REL_BASE = 30000

SEED_SHUF = NR.SEED + 14601
SEED_SUB = NR.SEED + 14602
SEED_SYN = NR.SEED + 14603

# Published monoalphabetic key of Borg.lat.898 (Aldarrab, Knight, Megyesi) + M = 'qu' digraph
BORG_KEY = {
    '6': 'a', '5': 'b', 'i': 'c', 'v': 'd', 'w': 'e', '4': 'f', 'c': 'g',
    'm': 'h', 'x': 'i', '8': 'l', '1': 'm', '9': 'n', 'o': 'o', '0': 'p',
    'q': 'r', 'n': 's', 'h': 't', 'd': 'u', 'a': 'v', 'y': 'x', 'k': 'y',
    'b': 'z', 'M': 'qu',
}


# ---------- core metrics ----------

def exact_ratio(flat, langs):
    """Exact page / other ratio (all same-language partner pages) via oracle_handout.Objective."""
    types = sorted({w for p in flat for w in p})
    if not types:
        return float('nan')
    obj = OH.Objective(flat, langs, types)
    nb = CP.near_sets(types)
    return OH.State(obj, types, nb).r()


def count_freq(flat, langs, r_max, f_min, all_partners=False):
    """nomenclator_anatomy.count generalized to custom (r_max, f_min) thresholds and optional exact all-partners.
    r_max: inclusive upper bound for R (c <= r_max); f_min: inclusive lower bound for F (c >= f_min)."""
    ws = [w for p in flat for w in p]
    freq = Counter(ws)
    nb = NA.neighbours(freq)
    cnt = [Counter(p) for p in flat]
    rng = random.Random(NA.SEED_OTHER)
    by = defaultdict(list)
    for i, g in enumerate(langs):
        by[g].append(i)

    def fcl(c):
        return 'R' if c <= r_max else 'F' if c >= f_min else 'M'

    def fc(a, b):
        return ''.join(sorted(fcl(freq[a]) + fcl(freq[b]), key='RMF'.index))

    out = []
    for pi, c in enumerate(cnt):
        acc = defaultdict(lambda: [0, 0])
        n = len(flat[pi])
        tot_s = n * (n - 1) / 2
        for a, ca in c.items():
            for b, pl in nb.get(a, ()):
                if a < b and b in c:
                    k = ca * c[b]
                    acc[('p', pl)][0] += k
                    acc[('f', fc(a, b))][0] += k
                    acc[('k', NAN.kind(a, b))][0] += k
        cand = [q for q in by[langs[pi]] if q != pi]
        tot_o = 0
        if all_partners:
            partners = cand
        else:
            partners = [cand[rng.randrange(len(cand))] for _ in range(NA.PARTNERS)] if cand else []
        for q in partners:
            cq = cnt[q]
            tot_o += n * len(flat[q])
            for a, ca in c.items():
                for b, pl in nb.get(a, ()):
                    if b in cq:
                        k = ca * cq[b]
                        acc[('p', pl)][1] += k
                        acc[('f', fc(a, b))][1] += k
                        acc[('k', NAN.kind(a, b))][1] += k
        out.append((dict(acc), tot_s, tot_o))
    return out


def homophone_split(aligned_pages, langs, null_vals=frozenset()):
    """Decompose one-sign cipher pairs (voy.near) into:
      hom  : same decoded plaintext word/unit (neither null)
      null : at least one token decodes to a null/punctuation marker
      diff : different decoded plaintext words/units (neither null)
    Computes exact all-partner counts (and 5-partner check via CP.counts).
    aligned_pages: list of pages, each page = list of (cipher_tok, plain_tok_or_None) pairs.
    Tokens with plain_tok is None are tracked in 'unk' so totals always match exact_po."""
    # Build joint token pages (c, p), mapping None -> '' so tuples are always comparable
    jpages = [[(c, '' if p is None else p) for c, p in pg] for pg in aligned_pages]
    ct_set = sorted({c for pg in jpages for c, _ in pg})
    nb_c = CP.near_sets(ct_set)

    # Index joint types by cipher type
    by_c = defaultdict(list)
    jtypes = sorted({t for pg in jpages for t in pg})
    for t in jtypes:
        by_c[t[0]].append(t)

    nbr = {}
    for t in jtypes:
        s = {u for cy in nb_c.get(t[0], ()) for u in by_c[cy]}
        if s:
            nbr[t] = s

    def lab(a, b):
        pa, pb = a[1], b[1]
        if not pa or not pb:
            return 'unk'
        if pa in null_vals or pb in null_vals:
            return 'null'
        return 'hom' if pa == pb else 'diff'

    # Exact all-partners count over same-language pages
    cnt = [Counter(pg) for pg in jpages]
    by_l = defaultdict(list)
    for i, g in enumerate(langs):
        by_l[g].append(i)

    same, other = Counter(), Counter()
    S_ = O_ = 0.0
    for pi, c in enumerate(cnt):
        n = len(jpages[pi])
        S_ += n * (n - 1) / 2
        for a, ca in c.items():
            for b in nbr.get(a, ()):
                if a < b and b in c:
                    same[lab(a, b)] += ca * c[b]
        for q in by_l[langs[pi]]:
            if q == pi:
                continue
            cq = cnt[q]
            O_ += n * len(jpages[q])
            for a, ca in c.items():
                for b in nbr.get(a, ()):
                    if b in cq:
                        other[lab(a, b)] += ca * cq[b]

    # Note: in exact loop above, each unordered pair of distinct pages (pi, q) is counted twice (once as (pi, q) and
    # once as (q, pi)), and within each ordered (pi, q) every unordered pair {a, b} is counted twice (as (a, b) and (b, a)),
    # while O_ sums n_pi * n_q over all ordered (pi, q) = 2 * T_tot. Because same counts unordered {a, b} once with
    # S_ = sum n*(n-1)/2, same/S_ and other/O_ are on the EXACT same rate scale (each unordered pair counted once per
    # total unordered pairs)! Let us verify: for same-page {a, b} (a != b), c[a]*c[b] / (n*(n-1)/2). For other-page
    # ordered (pi, q), sum_{a, b: b in nb(a)} c_pi[a]*c_q[b] / (n_pi * n_q) equals 2 * unordered_near_pairs / (2 * n_pi * n_q)
    # = unordered_near_pairs / (n_pi * n_q), exact match!
    cats = ('hom', 'null', 'diff', 'unk')
    tot_same = sum(same[k] for k in cats)
    tot_other = sum(other[k] for k in cats)
    o_rate = tot_other / O_ if O_ > 0 else float('nan')
    s_rate = tot_same / S_ if S_ > 0 else float('nan')
    ratio = s_rate / o_rate if o_rate > 0 else float('nan')

    # Shares of all same-page / other-page one-sign cipher pairs (over known pairs and over all pairs)
    known_same = sum(same[k] for k in ('hom', 'null', 'diff'))
    same_sh = {k: (same[k] / tot_same if tot_same else float('nan')) for k in cats}
    known_sh = {k: (same[k] / known_same if known_same else float('nan')) for k in ('hom', 'null', 'diff')}
    other_sh = {k: (other[k] / tot_other if tot_other else float('nan')) for k in cats}

    # Exact excess contributions: sum over cats equals ratio - 1
    ex_abs = {k: ((same[k] / S_ - other[k] / O_) / o_rate if o_rate > 0 else float('nan')) for k in cats}
    tot_ex = ratio - 1.0
    ex_sh = {k: (ex_abs[k] / tot_ex if tot_ex > 0 else float('nan')) for k in cats}

    # Also cross-check with CP.counts (5 random partners) on single-language docs
    cp_ratio = float('nan')
    if len(set(langs)) == 1 and len(jpages) >= 2:
        sm5, ot5, S5, O5 = CP.counts(jpages, nbr, lab)
        cp_ratio = 1.0 + CP.ex(sm5, ot5, S5, O5, list(cats), list(cats))

    return dict(
        ratio=ratio, cp5_ratio=cp_ratio, tot_same=tot_same, known_same=known_same,
        same_sh=same_sh, known_sh=known_sh, other_sh=other_sh, ex_abs=ex_abs, ex_sh=ex_sh,
    )


def ladder_and_comp(pages, keys):
    """Exact core of family_code_bases.measure (line_ladder po/lp + nomenclator_anatomy count/shares),
    skipping recency_scale (which divides by zero on short-page manuscripts with <21 lines/page)."""
    flat = [[w for l in p for w in l] for p in pages]
    C = NAN.count(flat, [k[1] for k in keys])
    s = LL.summary(LL.ladder(FB.ladder_lines(pages, keys)))
    return dict(C=C, comp=NAN.shares(C), po=s['po'], po_ci=s['po_ci'], lp=s['lp'])


def measure_text(pages, langs, ms_ref):
    """Full battery on a text: pages = list of pages (each page = list of lines of words), langs = list of lang tags."""
    keys = [('-', g) for g in langs]
    flat = [[w for l in p for w in l] for p in pages]
    ws = [w for p in flat for w in p]
    n_tok = len(ws)
    types = sorted(set(ws))
    n_ge3 = sum(len(w) >= 3 for w in ws)
    n_signs = sum(len(w) for w in ws)

    ex_po = exact_ratio(flat, langs)
    v = ladder_and_comp(pages, keys)
    C_std = v['C']
    ci_std = NAN.boot(C_std)
    s_std = v['comp']

    # Exact all-partner composition (standard thresholds R<=2, F>=20)
    C_std_ex = count_freq(flat, langs, 2, 20, all_partners=True)
    s_std_ex = NAN.shares(C_std_ex)

    # Relative thresholds: <= 2 per 30,000 words, >= 20 per 30,000 words
    r_rel = 2.0 * n_tok / REL_BASE
    f_rel = 20.0 * n_tok / REL_BASE
    r_cut = int(math.floor(r_rel + 1e-12))
    f_cut = max(1, int(math.ceil(f_rel - 1e-12)))

    C_rel = count_freq(flat, langs, r_rel, f_rel, all_partners=False)
    s_rel = NAN.shares(C_rel)
    C_rel_ex = count_freq(flat, langs, r_rel, f_rel, all_partners=True)
    s_rel_ex = NAN.shares(C_rel_ex)

    # Hapax-floor relative rare (when r_cut == 0, also check c <= 1 so hapaxes are visible)
    C_hap_ex = count_freq(flat, langs, max(1.0, r_rel), f_rel, all_partners=True)
    s_hap_ex = NAN.shares(C_hap_ex)

    h2 = voy.h2(ws)
    mlen = sum(map(len, ws)) / n_tok
    bits = AV.bits(ws)
    in_tol = UB.in_tol(h2, mlen, ms_ref)

    return dict(
        pages=len(pages), lines=sum(len(p) for p in pages), words=n_tok, signs=n_signs, types=len(types),
        ge3_share=n_ge3 / n_tok,
        exact_po=ex_po,
        po=v['po'], po_ci=v['po_ci'], lp=v['lp'],
        str_ratio=s_std['ratio'],
        rare=s_std['rare'], rare_ci=ci_std['rare'],
        FF=s_std['FF'], FF_ci=ci_std['FF'],
        rare_ex=s_std_ex['rare'], FF_ex=s_std_ex['FF'],
        r_cut=r_cut, f_cut=f_cut,
        rare_rel=s_rel['rare'], FF_rel=s_rel['FF'],
        rare_rel_ex=s_rel_ex['rare'], FF_rel_ex=s_rel_ex['FF'],
        rare_hap_ex=s_hap_ex['rare'],
        h2=h2, mlen=mlen, bits=bits, in_tol=in_tol,
    )


def measure_stream(pages_lines):
    """Continuous sign-stream measures (no word spaces): h1, h2 within lines, h2 with line boundary '#', density."""
    n_pages = len(pages_lines)
    n_lines = sum(len(p) for p in pages_lines)
    all_toks = [t for p in pages_lines for l in p for t in l]
    n_toks = len(all_toks)
    alph = len(set(all_toks))
    h1 = voy.entropy(all_toks)

    # Within-line bigram conditional entropy H(s_t | s_{t-1})
    c2_in, pr_in = Counter(), Counter()
    for p in pages_lines:
        for l in p:
            for a, b in zip(l, l[1:]):
                c2_in[(a, b)] += 1
                pr_in[a] += 1
    n_in = sum(c2_in.values())
    h2_in = -sum(v / n_in * math.log2(v / pr_in[a]) for (a, b), v in c2_in.items())

    # With '#' at line boundaries (analogous to voy.h2 with '#' at word boundaries)
    seq = []
    for p in pages_lines:
        for l in p:
            seq.append('#')
            seq.extend(l)
    c2_lb = Counter(zip(seq, seq[1:]))
    pr_lb = Counter(a for a, _ in zip(seq, seq[1:]))
    n_lb = len(seq) - 1
    h2_lb = -sum(v / n_lb * math.log2(v / pr_lb[a]) for (a, b), v in c2_lb.items())

    per_page = n_toks / n_pages
    per_line = n_toks / n_lines
    return dict(
        pages=n_pages, lines=n_lines, signs=n_toks, alphabet=alph,
        per_page=per_page, per_line=per_line,
        h1=h1, h2_in=h2_in, h2_lb=h2_lb,
        bits_per_line=h2_in * per_line, bits_per_page=h2_in * per_page,
    )


# ---------- corpus loaders ----------

def filter_pages(pages_dict, min_words=MIN_WORDS, min_lines=MIN_LINES):
    """Keep sorted page IDs with >= min_words tokens and >= min_lines lines."""
    pids = []
    for pid in sorted(pages_dict):
        ls = [l for l in pages_dict[pid] if l]
        if len(ls) >= min_lines and sum(len(l) for l in ls) >= min_words:
            pids.append(pid)
    return pids


def load_borg():
    """Borg cipher (Vatican MSS Borg.lat.898, 17th c.): monoalphabetic + digraph M='qu', word spaces."""
    tx_raw = open(os.path.join(DATA, 'borg', 'transcription-0001r-0204v.txt'), encoding='utf-8', errors='replace').read()
    pt_raw = open(os.path.join(DATA, 'borg', 'corrected-Latin-translation.txt'), encoding='utf-8', errors='replace').read()

    # Ciphertext pages
    tx_parts = re.split(r'(?m)^#page\s+(\S+)', tx_raw)
    tx_dict = {}
    for i in range(1, len(tx_parts), 2):
        pid, body = tx_parts[i], tx_parts[i + 1]
        clean = re.sub(r'\[[^\]]*\]', ' ', body)
        lines = []
        for l in clean.splitlines():
            l = l.strip()
            if not l or l.startswith('#') or l.startswith('<'):
                continue
            ws = [re.sub(r'^[,.;:!?()]+|[,.;:!?()]+$', '', w) for w in l.split()]
            ws = [w for w in ws if w and '?' not in w and '<' not in w]
            if ws:
                lines.append(ws)
        if lines:
            tx_dict[pid] = lines

    # Editorial Latin/Italian plaintext pages
    pt_parts = re.split(r'(?m)^#page\s+(\S+)', pt_raw)
    pt_dict = {}
    for i in range(1, len(pt_parts), 2):
        pid, body = pt_parts[i], pt_parts[i + 1]
        paras = [p.strip() for p in re.split(r'\n\s*\n+', body.strip()) if p.strip()]
        lat_paras = [p for p in paras if '|' in p]
        lines = []
        for p in lat_paras:
            for seg in p.split('|'):
                seg = re.sub(r'<[^>]*>', '', seg)
                seg = re.sub(r'\[[^\]]*\.\.[^\]]*\]', ' ', seg)
                seg = re.sub(r'\[([A-Za-z])\]', r'\1', seg)
                seg = re.sub(r'\[[^\]]*\]', ' ', seg)
                ws = [w.lower() for w in re.findall(r'[A-Za-z]+', seg)]
                if ws:
                    lines.append(ws)
        if lines:
            pt_dict[pid] = lines

    pids = filter_pages(tx_dict)
    tx_pages = [tx_dict[p] for p in pids]

    # Same-page editorial plaintext (pages among pids where plaintext also has >= MIN_WORDS & >= MIN_LINES)
    pt_pids = [p for p in pids if p in pt_dict and len(pt_dict[p]) >= MIN_LINES
               and sum(len(l) for l in pt_dict[p]) >= MIN_WORDS]
    pt_pages = [pt_dict[p] for p in pt_pids]

    # Key-decoded word-by-word alignment for homophone check (and decoded plaintext on exact same pids)
    def decode_borg(w):
        out = []
        for ch in w:
            if ch in BORG_KEY:
                out.append(BORG_KEY[ch])
            else:
                return None
        return ''.join(out)

    aligned = [[(w, decode_borg(w)) for l in pg for w in l] for pg in tx_pages]

    def fnum(p):
        return int(re.match(r'(\d+)', p).group(1))

    bi_langs = ['it' if 136 <= fnum(p) <= 165 else 'la' for p in pids]
    key_pt_pages = [[[''.join(BORG_KEY.get(ch, ch) for ch in w) for w in l] for l in pg] for pg in tx_pages]
    return dict(
        name='Borg (MSS Borg.lat.898)', kind='простая замена + диграф M=qu',
        lang='la/it', tx_pages=tx_pages, pt_pages=pt_pages,
        aligned=aligned, null_vals=frozenset(),
        bi_langs=bi_langs, key_pt_pages=key_pt_pages,
        note=f'страниц шифра {len(pids)}, общих с редакц. лат./ит. текстом {len(pt_pids)}',
    )


def load_fossey():
    """Thomas Fossey veterinary notebook (1710-1716, English): partial simple substitution (9 letters -> 1-9)."""
    tx_dir = os.path.join(DATA, 'fossey1710', 'data', 'transcription')
    rd_dir = os.path.join(DATA, 'fossey1710', 'data', 'reading')

    def pnum(path):
        m = re.search(r'(\d+)', os.path.basename(path))
        return int(m.group(1)) if m else 0

    tx_files = sorted(glob.glob(os.path.join(tx_dir, '*.txt')), key=pnum)
    tx_dict, pt_dict, al_dict = {}, {}, {}
    for tf in tx_files:
        bn = os.path.basename(tf)
        rf = os.path.join(rd_dir, bn)
        tl = [l.strip() for l in open(tf, encoding='utf-8') if l.strip() and not l.strip().startswith('#')]
        rl = [l.strip() for l in open(rf, encoding='utf-8') if l.strip() and not l.strip().startswith('#')]
        pid = f'p{pnum(tf):03d}'
        t_lines, r_lines, al = [], [], []
        for tline, rline in zip(tl, rl):
            tw = [w.lower() for w in re.findall(r'[A-Za-z0-9]+', re.sub(r'\[[^\]]*\]|\{[^}]*\}', '', tline))]
            rw = [w.lower() for w in re.findall(r'[A-Za-z0-9]+', re.sub(r'\[[^\]]*\]|\{[^}]*\}', '', rline))]
            if tw:
                t_lines.append(tw)
            if rw:
                r_lines.append(rw)
            if len(tw) == len(rw):
                al.extend(zip(tw, rw))
            else:
                al.extend((w, None) for w in tw)
        tx_dict[pid] = t_lines
        pt_dict[pid] = r_lines
        al_dict[pid] = al

    pids = filter_pages(tx_dict)
    return dict(
        name='Fossey (1710–1716)', kind='частичная простая замена (9 букв → 1–9)',
        lang='en', tx_pages=[tx_dict[p] for p in pids], pt_pages=[pt_dict[p] for p in pids],
        aligned=[al_dict[p] for p in pids], null_vals=frozenset(),
        note=f'страниц {len(pids)} из {len(tx_files)}',
    )


def load_sehested():
    """Christoffer Sehested (1657, German diplomatic letters): numeric letter substitution + nomenclator, word spaces."""
    tx_path = os.path.join(DATA, 'sehested1657', 'transcription.txt')
    dec_path = os.path.join(DATA, 'sehested1657', 'decryption.txt')

    tx_lines, dec_lines = {}, {}
    for l in open(tx_path, encoding='utf-8'):
        if '\t' in l and not l.startswith('#'):
            k, v = l.split('\t', 1)
            if not k.startswith('L27'):  # exclude single 1-page French letter
                tx_lines[k] = v.strip()
    for l in open(dec_path, encoding='utf-8'):
        if '\t' in l and not l.startswith('#'):
            k, v = l.split('\t', 1)
            if not k.startswith('L27'):
                dec_lines[k] = v.strip()

    BAD_MARK = {'[noirci]', '[tache]', '[rayé]', '[C]', '[(]', '[)]'}

    def clean_cipher_tok(tok):
        if tok in BAD_MARK or '?' in tok or '[tache]' in tok or '[noirci]' in tok or '[rayé]' in tok:
            return None
        parts = tok.split(':')
        syms = []
        for p in parts:
            p = p.split('|')[0].replace('*', '').strip()
            if not p or '?' in p:
                return None
            syms.append(p)
        return tuple(syms) if syms else None

    def clean_plain_tok(tok):
        if tok in BAD_MARK or '?' in tok or '[' in tok or '{' in tok or '«' in tok:
            return None
        w = re.sub(r'[^A-Za-zÄÖÜäöüß]', '', tok).lower()
        return w if w else None

    # First pass: collect all cipher symbols to build deterministic bijection -> single Unicode PUA char
    raw_pages = defaultdict(list)
    pt_pages_d = defaultdict(list)
    sym_set = set()
    for k in sorted(tx_lines):
        pg = k.split('_')[0]
        ttoks = tx_lines[k].split()
        dtoks = dec_lines.get(k, '').split()
        same_n = len(ttoks) == len(dtoks)
        line_pairs = []
        for idx, tt in enumerate(ttoks):
            cs = clean_cipher_tok(tt)
            if cs is None:
                continue
            sym_set.update(cs)
            pt = clean_plain_tok(dtoks[idx]) if same_n else None
            line_pairs.append((cs, pt))
        if line_pairs:
            raw_pages[pg].append(line_pairs)
        pws = [clean_plain_tok(dt) for dt in dtoks]
        pws = [w for w in pws if w]
        if pws:
            pt_pages_d[pg].append(pws)

    sym_map = {s: chr(0xE000 + i) for i, s in enumerate(sorted(sym_set))}
    tx_dict, al_dict = {}, {}
    for pg, lines in raw_pages.items():
        tx_dict[pg] = [[''.join(sym_map[s] for s in cs) for cs, _ in l] for l in lines]
        al_dict[pg] = [(''.join(sym_map[s] for s in cs), pt) for l in lines for cs, pt in l]

    pids = filter_pages(tx_dict)
    pt_pids = [p for p in pids if p in pt_pages_d and len(pt_pages_d[p]) >= MIN_LINES
               and sum(len(l) for l in pt_pages_d[p]) >= MIN_WORDS]
    return dict(
        name='Sehested (1657)', kind='числовая замена (s: 90/96) + номенклатор',
        lang='de', tx_pages=[tx_dict[p] for p in pids], pt_pages=[pt_pages_d[p] for p in pt_pids],
        aligned=[al_dict[p] for p in pids], null_vals=frozenset(),
        note=f'алфавит шифра {len(sym_map)} знаков (PUA-биекция); L27 (фр., 1 стр.) исключена; страниц {len(pids)}',
    )


def load_catinat():
    """Louis XIV / Louvois -> Catinat (1691, Grand Chiffre): homophonic syllabic & word numeric nomenclator."""
    data = json.load(open(os.path.join(DATA, 'catinat1691', 'groups.json'), encoding='utf-8'))
    by_page = defaultdict(list)
    for x in data:
        if x.get('kind') != 'num':
            continue
        t = str(x.get('text', '')).strip()
        if not t.isdigit():
            continue
        pid = f'{x["letter"]}_{int(x["scan"]):04d}'
        bbox = x.get('bbox') or [0, 0, 0, 0]
        dec = x.get('dec')
        dec_clean = str(dec).strip().lower() if dec is not None and str(dec).strip() else None
        by_page[pid].append((bbox[1], bbox[0], t, dec_clean))

    tx_dict, pt_dict, al_dict = {}, {}, {}
    for pid, items in by_page.items():
        items.sort(key=lambda z: (z[0], z[1]))
        # Cluster into manuscript/printed lines by y0 (step ~60px, threshold 25px)
        t_lines, p_lines, al = [], [], []
        cur_t, cur_p, prev_y = [], [], None
        for y, x, tok, dec in items:
            if prev_y is not None and y - prev_y > 25:
                if cur_t:
                    t_lines.append(cur_t)
                if cur_p:
                    p_lines.append(cur_p)
                cur_t, cur_p = [], []
            cur_t.append(tok)
            al.append((tok, dec))
            if dec and dec != 'null':
                p_clean = re.sub(r'[^a-zàâçéèêëîïôûùüÿœæ]', '', dec)
                if p_clean:
                    cur_p.append(p_clean)
            prev_y = y
        if cur_t:
            t_lines.append(cur_t)
        if cur_p:
            p_lines.append(cur_p)
        tx_dict[pid] = t_lines
        pt_dict[pid] = p_lines
        al_dict[pid] = al

    pids = filter_pages(tx_dict)
    pt_pids = [p for p in pids if p in pt_dict and len(pt_dict[p]) >= MIN_LINES
               and sum(len(l) for l in pt_dict[p]) >= MIN_WORDS]
    return dict(
        name='Catinat Grand Chiffre (1691)', kind='омофонный слоговой/словесный номенклатор',
        lang='fr', tx_pages=[tx_dict[p] for p in pids], pt_pages=[pt_dict[p] for p in pt_pids],
        aligned=[al_dict[p] for p in pids], null_vals=frozenset({'null'}),
        note=f'только числовые группы; страниц {len(pids)}; откр. текст — слоговые/словесные значения dec без NULL ({len(pt_pids)} стр.)',
    )


def load_deboli():
    """Antoni Augustyn Deboli (1789, Polish): alphabetical numeric nomenclator / codebook (11 aligned despatches)."""
    files = sorted(glob.glob(os.path.join(DATA, 'deboli1789', 'align_*.txt')))
    tx_dict, pt_dict, al_dict = defaultdict(list), defaultdict(list), defaultdict(list)
    for fn in files:
        desp = os.path.basename(fn).split('_')[1]
        for l in open(fn, encoding='utf-8', errors='replace'):
            m = re.match(r'^(k\.\d+[rv])\.(\d+):\s*(.*)', l.strip())
            if not m:
                continue
            pid = f'{desp}_{m.group(1)}'
            t_line, p_line = [], []
            for item in m.group(3).split():
                if '=' not in item:
                    continue
                c, d = item.split('=', 1)
                c = c.strip()
                d = d.strip().lower()
                if not c or '?' in c:
                    continue
                t_line.append(c)
                al_dict[pid].append((c, d if d else None))
                if d and d != '-':
                    dc = re.sub(r'[^a-ząćęłńóśźż]', '', d)
                    if dc:
                        p_line.append(dc)
            if t_line:
                tx_dict[pid].append(t_line)
            if p_line:
                pt_dict[pid].append(p_line)

    pids = filter_pages(tx_dict)
    pt_pids = [p for p in pids if p in pt_dict and len(pt_dict[p]) >= MIN_LINES
               and sum(len(l) for l in pt_dict[p]) >= MIN_WORDS]
    return dict(
        name='Deboli (1789)', kind='алфавитный числовой номенклатор / кодовая книга',
        lang='pl', tx_pages=[tx_dict[p] for p in pids], pt_pages=[pt_dict[p] for p in pt_pids],
        aligned=[al_dict[p] for p in pids], null_vals=frozenset({'-'}),
        note=f'11 выровненных депеш, {len(pids)} стр.; откр. текст — слоговые/словесные значения без пустышек «-» ({len(pt_pids)} стр.)',
    )


def load_king():
    """Rufus King (1797-1803, English): US State Department numeric codebook / nomenclator."""
    key_map = {}
    for l in open(os.path.join(DATA, 'king1797', 'key.tsv'), encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) >= 2 and p[0].isdigit():
            key_map[p[0]] = p[1].strip().lower()

    tx_by_line = defaultdict(lambda: defaultdict(list))
    pt_by_line = defaultdict(lambda: defaultdict(list))
    al_by_page = defaultdict(list)

    for l in open(os.path.join(DATA, 'king1797', 'interlined_spans.tsv'), encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) < 7 or p[0] == 'source':
            continue
        pid = f'{p[1]}_{p[2]}'
        try:
            lno = int(p[3])
        except ValueError:
            lno = 0
        gs = [g for g in p[5].split() if g.isdigit()]
        inter_raw = p[6].strip()
        inter_clean = re.sub(r'—+', ' ', inter_raw)
        inter_clean = re.sub(r'\([^)]*\)', ' ', inter_clean)
        pws = [w.lower() for w in re.findall(r'[A-Za-z]+', inter_clean)]
        if gs:
            tx_by_line[pid][lno].extend(gs)
            for g in gs:
                if g in key_map:
                    dec = key_map[g]
                elif len(gs) == 1 and len(pws) == 1:
                    dec = pws[0]
                else:
                    dec = None
                al_by_page[pid].append((g, dec))
        if pws:
            pt_by_line[pid][lno].extend(pws)

    tx_dict = {pid: [tx_by_line[pid][ln] for ln in sorted(tx_by_line[pid]) if tx_by_line[pid][ln]]
               for pid in tx_by_line}
    pt_dict = {pid: [pt_by_line[pid][ln] for ln in sorted(pt_by_line[pid]) if pt_by_line[pid][ln]]
               for pid in pt_by_line}

    pids = filter_pages(tx_dict)
    pt_pids = [p for p in pids if p in pt_dict and len(pt_dict[p]) >= MIN_LINES
               and sum(len(l) for l in pt_dict[p]) >= MIN_WORDS]
    return dict(
        name='King State Dept (1797–1803)', kind='числовая кодовая книга / номенклатор',
        lang='en', tx_pages=[tx_dict[p] for p in pids], pt_pages=[pt_dict[p] for p in pt_pids],
        aligned=[al_by_page[p] for p in pids], null_vals=frozenset(),
        note=f'только числовые кодовые группы; страниц {len(pids)}; откр. текст — подстрочная расшифровка ({len(pt_pids)} стр.)',
    )


def load_copiale():
    """Copiale cipher (1734-1736, German): continuous homophonic + logograms stream (no word spaces) + German plaintext."""
    tx_raw = open(os.path.join(DATA, 'copiale', 'copiale-transcription.txt'), encoding='utf-8', errors='replace').read()
    pt_raw = open(os.path.join(DATA, 'copiale', 'copiale-deciphered.txt'), encoding='utf-8', errors='replace').read()

    tx_parts = re.split(r'(?m)^##\s*PAGE\s+(\S+)', tx_raw)
    stream_pages = []
    for i in range(1, len(tx_parts), 2):
        body = tx_parts[i + 1]
        lines = []
        for l in body.splitlines():
            l = l.strip()
            if not l or l.startswith('#'):
                continue
            toks = [t for t in l.split() if '?' not in t and not t.startswith('#')]
            if toks:
                lines.append(toks)
        if lines:
            stream_pages.append(lines)

    pt_parts = re.split(r'(?m)^\s*##\s*PAGE\s+(\S+)', pt_raw)
    pt_dict = {}
    for i in range(1, len(pt_parts), 2):
        pid = f'p{int(pt_parts[i]):03d}' if pt_parts[i].isdigit() else pt_parts[i]
        body = pt_parts[i + 1]
        lines = []
        for l in body.splitlines():
            l = l.strip()
            if not l or l.startswith('#'):
                continue
            ws = [w.lower() for w in re.findall(r'[A-Za-zÄÖÜäöüß]+', l)]
            if ws:
                lines.append(ws)
        if lines:
            pt_dict[pid] = lines

    pt_pids = filter_pages(pt_dict)
    return dict(
        name='Copiale (1734–1736)', kind='омофонная замена + логограммы (без пробелов)',
        lang='de', stream_pages=stream_pages, pt_pages=[pt_dict[p] for p in pt_pids],
        note=f'шифр — сплошной поток знаков ({len(stream_pages)} стр., без границ слов); откр. текст — {len(pt_pids)} стр.',
    )


# ---------- gates ----------

def shuffle_pages(pages, seed):
    """Shuffle all word tokens globally across all pages keeping page and line lengths fixed."""
    rng = random.Random(seed)
    ws = [w for p in pages for l in p for w in l]
    rng.shuffle(ws)
    out, idx = [], 0
    for p in pages:
        pg = []
        for l in p:
            pg.append(ws[idx:idx + len(l)])
            idx += len(l)
        out.append(pg)
    return out


def simple_sub(pages, seed):
    """Apply a random bijective single-character substitution to all signs of pages."""
    rng = random.Random(seed)
    alph = sorted({ch for p in pages for l in p for w in l for ch in w})
    perm = alph[:]
    rng.shuffle(perm)
    mp = dict(zip(alph, perm))
    return [[[''.join(mp[ch] for ch in w) for w in l] for l in p] for p in pages]


def run_gates(corpora, copiale, ms_ref):
    print('== Проверка на известном ответе (ворота) ==')

    # G1: Voynich manuscript
    P, K = RD.manuscript()
    fl_ms = [[w for l in p for w in l] for p in P]
    langs_ms = [k[1] for k in K]
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    ex_ms = exact_ratio(fl_ms, langs_ms)
    C_check5 = count_freq(fl_ms, langs_ms, 2, 20, all_partners=False)
    s_check5 = NAN.shares(C_check5)
    C_check_ex = count_freq(fl_ms, langs_ms, 2, 20, all_partners=True)
    s_check_ex = NAN.shares(C_check_ex)
    fb_ms = FB.measure(P, K)
    lc_ms = ladder_and_comp(P, K)
    g1_lc = max(abs(fb_ms['po'] - lc_ms['po']), abs(fb_ms['lp'] - lc_ms['lp']),
                abs(fb_ms['comp']['FF'] - lc_ms['comp']['FF']),
                abs(fb_ms['comp']['rare'] - lc_ms['comp']['rare'])) <= 1e-12

    g1_po = abs(mm['po'] - 1.324) <= 0.002
    g1_ff = 0.67 <= mm['comp']['FF'] <= 0.79 and 0.05 <= mm['comp']['rare'] <= 0.08
    g1_5 = abs(s_check5['ratio'] - mm['comp']['ratio']) <= 1e-12 and abs(s_check5['FF'] - mm['comp']['FF']) <= 1e-12
    g1_ex = abs(s_check_ex['ratio'] - ex_ms) <= 1e-12
    ok1 = g1_po and g1_ff and g1_5 and g1_ex and g1_lc
    print(f'G1 рукопись Войнича: стр./др. (5 партн.) {mm["po"]:.3f} (ожид. 1,324), точное {ex_ms:.3f}; '
          f'с редким {mm["comp"]["rare"]:.2f} [{ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}], '
          f'FF {mm["comp"]["FF"]:.2f} [{ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}]; '
          f'сверка count_freq и FB.measure до 1e−12: {"да" if (g1_5 and g1_ex and g1_lc) else "нет"} {"✓" if ok1 else "✗"}')

    # G2: Global shuffle across pages on real ciphertexts -> exact ratio in 1 +- 0.03
    shuf_targets = ['Borg (MSS Borg.lat.898)', 'Catinat Grand Chiffre (1691)', 'Deboli (1789)']
    g2_vals = []
    ok2 = True
    for i, cname in enumerate(shuf_targets):
        c = next(x for x in corpora if x['name'] == cname)
        sp = shuffle_pages(c['tx_pages'], SEED_SHUF + i)
        fl = [[w for l in p for w in l] for p in sp]
        r = exact_ratio(fl, [c['lang']] * len(fl))
        g2_vals.append(f'{cname.split()[0]} {r:.4f}')
        ok2 &= abs(r - 1.0) <= 0.03
    print(f'G2 перемешивание шифртекста по всем страницам (точное в 1 ± 0,03): '
          + '; '.join(g2_vals) + f' {"✓" if ok2 else "✗"}')

    # G3: Bijective simple letter substitution preserves page/other and composition identically
    sub_targets = [
        ('Borg откр.', next(x for x in corpora if x['name'].startswith('Borg'))['pt_pages'], 'la/it'),
        ('Fossey откр.', next(x for x in corpora if x['name'].startswith('Fossey'))['pt_pages'], 'en'),
        ('Copiale откр.', copiale['pt_pages'], 'de'),
    ]
    g3_vals = []
    ok3 = True
    for i, (tag, pg, lg) in enumerate(sub_targets):
        sub_pg = simple_sub(pg, SEED_SUB + i)
        fl0 = [[w for l in p for w in l] for p in pg]
        fl1 = [[w for l in p for w in l] for p in sub_pg]
        ls = [lg] * len(fl0)
        r0, r1 = exact_ratio(fl0, ls), exact_ratio(fl1, ls)
        m0, m1 = ladder_and_comp(pg, [('-', lg)] * len(pg)), ladder_and_comp(sub_pg, [('-', lg)] * len(sub_pg))
        diff = max(abs(r0 - r1), abs(m0['po'] - m1['po']), abs(m0['comp']['FF'] - m1['comp']['FF']),
                   abs(m0['comp']['rare'] - m1['comp']['rare']))
        ok3 &= diff <= 1e-12
        g3_vals.append(f'{tag} {r0:.4f}={r1:.4f} (Δ={diff:.1e})')
    print(f'G3 простая замена букв сохраняет «страница / другая» и состав: '
          + '; '.join(g3_vals) + f' {"✓" if ok3 else "✗"}')

    # G4: Homophone split check (bijection -> hom=0; synthetic ed1 homophones -> hom>0, exact sum)
    f_pt = next(x for x in corpora if x['name'].startswith('Fossey'))['pt_pages']
    f_sub = simple_sub(f_pt, SEED_SYN)
    al_bij = [[(cw, pw) for cl, pl in zip(cp, pp) for cw, pw in zip(cl, pl)] for cp, pp in zip(f_sub, f_pt)]
    h_bij = homophone_split(al_bij, ['en'] * len(al_bij))
    # Synthetic ed1 homophones on frequent words (>= 5 occurrences)
    rng = random.Random(SEED_SYN + 1)
    freq = Counter(w for p in f_pt for l in p for w in l)
    al_hom = []
    for p in f_pt:
        pg = []
        for l in p:
            for w in l:
                if len(w) >= 3 and freq[w] >= 5 and rng.random() < 0.5:
                    cw = w[:-1] + ('z' if w[-1] != 'z' else 'x')
                else:
                    cw = w
                pg.append((cw, w))
        al_hom.append(pg)
    h_syn = homophone_split(al_hom, ['en'] * len(al_hom))
    sum_err = abs(sum(h_syn['ex_abs'].values()) - (h_syn['ratio'] - 1.0))
    ok4 = (h_bij['same_sh']['hom'] == 0.0 and abs(h_bij['same_sh']['diff'] - 1.0) <= 1e-12
           and h_syn['same_sh']['hom'] > 0.05 and sum_err <= 1e-12)
    print(f'G4 разбор омофоны/разные слова: биекция омоф={h_bij["same_sh"]["hom"]:.3f} разн={h_bij["same_sh"]["diff"]:.3f}; '
          f'заложенные омофоны омоф={h_syn["same_sh"]["hom"]:.3f}, сумма избытка Δ={sum_err:.1e} {"✓" if ok4 else "✗"}')

    ok = ok1 and ok2 and ok3 and ok4
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}\n')
    return ok, mm, ci, ex_ms


# ---------- printing ----------

def fmt_f(x, prec=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return '—'
    return f'{x:.{prec}f}'


def main():
    gates_only = '--gates' in sys.argv
    ms_ref = AR.measure(sd.manuscript())
    corpora = [load_borg(), load_fossey(), load_sehested(), load_catinat(), load_deboli(), load_king()]
    copiale = load_copiale()

    ok, mm, ci, ex_ms = run_gates(corpora, copiale, ms_ref)
    if not ok:
        sys.exit(1)
    if gates_only:
        return

    # Reference Voynich row (full stats via our own measure_text for exact apples-to-apples)
    P_ms, K_ms = RD.manuscript()
    ms_v = measure_text(P_ms, [k[1] for k in K_ms], ms_ref)

    print('== Таблица 1. Настоящие шифртексты с делением на слова / кодовые группы (≥10 стр. по ≥50 ед.) ==')
    print(f'  {"текст":<36} {"стр":>4} {"слов":>6} {"знак":>6} {"тип":>5} {"≥3зн":>5}  '
          f'{"точн.":>6} {"5п(LL)":>6} {"[95% CI]":>13} {"стр/ст":>6}  '
          f'{"редк":>5} {"FF":>5} {"ред*":>5} {"FF*":>5}  '
          f'{"R/Fотн":>7} {"редО*":>5} {"FFо*":>5} {"h1р*":>5}  '
          f'{"h2":>5} {"дл.":>5} {"бит":>6} {"бюд"}')

    def print_row(tag, v):
        ci_s = f'[{v["po_ci"][0]:.2f}–{v["po_ci"][1]:.2f}]'
        rf_s = f'{v["r_cut"]}/{v["f_cut"]}'
        bud = 'да' if v['in_tol'] else 'нет'
        print(f'  {tag:<36} {v["pages"]:>4} {v["words"]:>6} {v["signs"]:>6} {v["types"]:>5} {v["ge3_share"]*100:>4.0f}%  '
              f'{fmt_f(v["exact_po"], 3):>6} {fmt_f(v["po"], 3):>6} {ci_s:>13} {fmt_f(v["lp"], 3):>6}  '
              f'{fmt_f(v["rare"]):>5} {fmt_f(v["FF"]):>5} {fmt_f(v["rare_ex"]):>5} {fmt_f(v["FF_ex"]):>5}  '
              f'{rf_s:>7} {fmt_f(v["rare_rel_ex"]):>5} {fmt_f(v["FF_rel_ex"]):>5} {fmt_f(v["rare_hap_ex"]):>5}  '
              f'{v["h2"]:>5.2f} {v["mlen"]:>5.2f} {v["bits"]:>6.2f} {bud:>3}')

    print_row('Рукопись Войнича (ZL3b)', ms_v)
    print('  ' + '-' * 168)

    results = []
    for c in corpora:
        v_tx = measure_text(c['tx_pages'], [c['lang']] * len(c['tx_pages']), ms_ref)
        v_pt = measure_text(c['pt_pages'], [c['lang']] * len(c['pt_pages']), ms_ref) if len(c['pt_pages']) >= 2 else None
        h_sp = homophone_split(c['aligned'], [c['lang']] * len(c['aligned']), c['null_vals'])
        print_row(c['name'] + ' [шифр]', v_tx)
        if v_pt is not None:
            print_row('  └ открытый текст', v_pt)
        results.append((c, v_tx, v_pt, h_sp))

    # Copiale plaintext alongside
    v_cop_pt = measure_text(copiale['pt_pages'], [copiale['lang']] * len(copiale['pt_pages']), ms_ref)
    print_row('Copiale (1734–36) [откр.текст]', v_cop_pt)

    print('\n  Обозначения: точн. — точная «страница / другая» (все партнёры, Objective); 5п(LL) — line_ladder (5 партнёров);')
    print('  стр/ст — строка / страница; редк, FF — состав избытка (5 партнёров, R≤2, F≥20); ред*, FF* — точный состав (все партнёры);')
    print('  R/Fотн — целые пороги при шкале 2 и 20 на 30 000 слов; редО*, FFо* — точный состав при относительных порогах;')
    print('  h1р* — точная доля редких при R≤max(1, 2N/30000); бюд — попадает ли в допуск бюджета рукописи (h2 2,11±0,15, длина 4,99±0,30).')

    print('\n== Таблица 2. Сравнение 5-партнёрных относительных долей (nomenclator_anatomy.count) ==')
    print(f'  {"текст":<36} {"стр.*(5п)":>9} {"редк(5п)":>9} {"FF(5п)":>8} {"R/Fотн":>7} {"редО(5п)":>9} {"FFо(5п)":>8}  {"примечание"}')
    for c, v_tx, v_pt, _ in results:
        rf_tx = f'{v_tx["r_cut"]}/{v_tx["f_cut"]}'
        print(f'  {c["name"] + " [шифр]":<36} {fmt_f(v_tx["str_ratio"], 3):>9} {fmt_f(v_tx["rare"]):>9} {fmt_f(v_tx["FF"]):>8} '
              f'{rf_tx:>7} {fmt_f(v_tx["rare_rel"]):>9} {fmt_f(v_tx["FF_rel"]):>8}  {c["kind"]}')
        if v_pt is not None:
            rf_pt = f'{v_pt["r_cut"]}/{v_pt["f_cut"]}'
            print(f'  {"  └ открытый текст":<36} {fmt_f(v_pt["str_ratio"], 3):>9} {fmt_f(v_pt["rare"]):>9} {fmt_f(v_pt["FF"]):>8} '
                  f'{rf_pt:>7} {fmt_f(v_pt["rare_rel"]):>9} {fmt_f(v_pt["FF_rel"]):>8}')

    print('\n== Таблица 3. Откуда берутся пары на один знак шифра: омофоны одного слова против разных слов ==')
    print(f'  {"шифртекст":<30} {"пар(стр)":>9} {"известн":>8} | {"омоф%":>6} {"пуст%":>6} {"разн%":>6} | '
          f'{"изб.точн":>8} {"Δомоф":>7} {"Δпуст":>7} {"Δразн":>7} {"Δнеизв":>7} | {"доляОм":>7} {"доляПу":>7} {"доляРз":>7}')
    for c, v_tx, _, h in results:
        tot = h['tot_same']
        kn = h['known_same']
        kn_pct = 100.0 * kn / tot if tot else 0.0
        ex = h['ratio'] - 1.0
        sh_ok = ex > 0.01
        print(f'  {c["name"]:<30} {tot:>9d} {kn_pct:>7.1f}% | '
              f'{h["known_sh"]["hom"]*100:>5.1f}% {h["known_sh"]["null"]*100:>5.1f}% {h["known_sh"]["diff"]*100:>5.1f}% | '
              f'{ex:>+8.3f} {h["ex_abs"]["hom"]:>+7.3f} {h["ex_abs"]["null"]:>+7.3f} {h["ex_abs"]["diff"]:>+7.3f} {h["ex_abs"]["unk"]:>+7.3f} | '
              f'{fmt_f(h["ex_sh"]["hom"] if sh_ok else float("nan")):>7} '
              f'{fmt_f(h["ex_sh"]["null"] if sh_ok else float("nan")):>7} '
              f'{fmt_f(h["ex_sh"]["diff"] if sh_ok else float("nan")):>7}')
    print('  пар(стр) — все пары на 1 знак шифра внутри страниц; известн — доля пар с известным значением обоих слов;')
    print('  омоф%/пуст%/разн% — доли среди известных пар внутри страницы (одно слово открытого текста / пустышка / разные слова);')
    print('  изб.точн = Δомоф + Δпуст + Δразн + Δнеизв = точная «стр./др.» − 1; доляОм/Пу/Рз — доля от избытка (печатается при изб. > 0,01).')

    print('\n== Таблица 4. Шифр без пробелов (поток знаков): Copiale (1734–1736) ==')
    cs = measure_stream(copiale['stream_pages'])
    print(f'  страниц: {cs["pages"]}, строк: {cs["lines"]}, знаков шифра: {cs["signs"]}, алфавит: {cs["alphabet"]} знаков')
    print(f'  плотность: {cs["per_page"]:.1f} знаков/стр., {cs["per_line"]:.1f} знаков/строку')
    print(f'  h1 = {cs["h1"]:.3f} бит/знак; h2 внутри строки = {cs["h2_in"]:.3f} бит/знак; '
          f'h2 с границей строки «#» = {cs["h2_lb"]:.3f} бит/знак')
    print(f'  оценка бит/строку = {cs["bits_per_line"]:.1f}, бит/стр. = {cs["bits_per_page"]:.1f}')

    print('\n== Таблица 5. Контроль языковой и шифровальной неоднородности (Borg и Fossey) ==')
    borg = next(c for c in corpora if c['name'].startswith('Borg'))
    v_borg_bi = measure_text(borg['tx_pages'], borg['bi_langs'], ms_ref)
    v_borg_kd = measure_text(borg['key_pt_pages'], ['la/it'] * len(borg['key_pt_pages']), ms_ref)
    la_p = [borg['tx_pages'][i] for i, g in enumerate(borg['bi_langs']) if g == 'la']
    it_p = [borg['tx_pages'][i] for i, g in enumerate(borg['bi_langs']) if g == 'it']
    v_borg_la = measure_text(la_p, ['la'] * len(la_p), ms_ref)
    v_borg_it = measure_text(it_p, ['it'] * len(it_p), ms_ref)
    fos = next(c for c in corpora if c['name'].startswith('Fossey'))
    enc_idx = [i for i, pg in enumerate(fos['tx_pages'])
               if sum(any(ch.isdigit() for ch in w) for l in pg for w in l) / sum(len(l) for l in pg) >= 0.5]
    v_fos_enc = measure_text([fos['tx_pages'][i] for i in enc_idx], ['en'] * len(enc_idx), ms_ref)
    v_fos_ept = measure_text([fos['pt_pages'][i] for i in enc_idx], ['en'] * len(enc_idx), ms_ref)
    print(f'  {"подвыборка":<36} {"стр":>4} {"слов":>6} {"знак":>6} {"тип":>5} {"≥3зн":>5}  '
          f'{"точн.":>6} {"5п(LL)":>6} {"[95% CI]":>13} {"стр/ст":>6}  '
          f'{"редк":>5} {"FF":>5} {"ред*":>5} {"FF*":>5}  '
          f'{"R/Fотн":>7} {"редО*":>5} {"FFо*":>5} {"h1р*":>5}  '
          f'{"h2":>5} {"дл.":>5} {"бит":>6} {"бюд"}')
    print_row('Borg [шифр, партнёры внутри la/it]', v_borg_bi)
    print_row('Borg [шифр, только латынь]', v_borg_la)
    print_row('Borg [шифр, только итальянский]', v_borg_it)
    print_row('Borg [мех. расшифровка по ключу]', v_borg_kd)
    print_row('Fossey [шифр, ≥50% слов с цифрами]', v_fos_enc)
    print_row('Fossey [откр. на тех же 10 стр.]', v_fos_ept)

    # Summary check vs Voynich intervals
    print('\n== Сверка с рукописью Войнича ==')
    print(f'  рукопись: точная стр./др. {ex_ms:.3f}, 5п {mm["po"]:.3f}, '
          f'с редким [{ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}], FF [{ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}], '
          f'h2 {ms_ref["h2"]:.2f} ± {AR.TOL["h2"]:.2f}, длина {ms_ref["mlen"]:.2f} ± {AR.TOL["mlen"]:.2f}')
    for c, v_tx, v_pt, h in results:
        ex_ok = v_tx['exact_po'] >= 1.162
        comp_ok = (ci['rare'][0] <= v_tx['rare_ex'] <= ci['rare'][1]
                   and ci['FF'][0] <= v_tx['FF_ex'] <= ci['FF'][1]) if v_tx['exact_po'] > 1.0 else False
        print(f'  {c["name"]:<30}: точн. {v_tx["exact_po"]:.3f} (≥1,162: {"да" if ex_ok else "нет"}), '
              f'состав в интерв.: {"да" if comp_ok else "нет"}, '
              f'бюджет: {"да" if v_tx["in_tol"] else "нет"} (h2 {v_tx["h2"]:.2f}, дл. {v_tx["mlen"]:.2f})')


if __name__ == '__main__':
    main()
