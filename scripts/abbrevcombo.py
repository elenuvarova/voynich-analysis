"""Test A6 (outsource): medieval abbreviations + vowel dropping + fixed verbose cipher (1-3 signs/char).

Follows docs/findings.md sections 4, 10, 24, 26 and reuses scripts/voy.py, scripts/simple.py,
scripts/units.py, scripts/scales.py, scripts/burst.py.
Texts: Caesar (Latin), Dante (Italian verse), Boccaccio (Italian prose), 34 857 words each.

Factorial order per text:
  base -> single (A, V, M) -> pairs (A+V, A+M, V+M) -> triple (A+V+M).
Three verbose table styles (26-sign output alphabet, tuned so A+V+M has mean word length ~5.0):
  1. 'позиц.'     - primary: disjoint positional classes (H1/H2/H3/MID/END), strictly prefix-free;
  2. 'нейтр.'     - control: prefix-free by first sign, endings spread across all 26 signs;
  3. 'BPE-Войнич' - control: real 1-3-sign BPE pieces from Voynich (mirroring verbose.py).

Usage:
  python3 -I scripts/abbrevcombo.py data/pages.json data/ref/latin.words data/verse/dante.txt data/verse/decameron.txt
"""
import os
import sys
import random
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import simple as sm
import units as un
import scales as sc
import burst as bu

ALPH = 'abcdefghijklmnopqrstuvwxyz'

# Target corridors from the main question
TARGET_H2 = (2.0, 2.3)
TARGET_LEN = (4.5, 5.5)
TARGET_HAPAX = (0.60, 0.75)
TARGET_EDGE = (0.12, 0.25)


# ---------- BPE (same algorithm as scripts/verbose.py, which runs at import time) ----------

def voynich_bpe_pieces(words, merges=120):
    """Run BPE on Voynich words and return distinct 1-3-sign pieces grouped by length, sorted by frequency."""
    wc = Counter(words)
    segs = {w: list(w) for w in wc}
    for _ in range(merges):
        pc = Counter()
        for w, s in segs.items():
            c = wc[w]
            for a, b in zip(s, s[1:]):
                pc[(a, b)] += c
        if not pc:
            break
        (a, b), _ = pc.most_common(1)[0]
        ab = a + b
        for w, s in segs.items():
            i = 0
            out = []
            while i < len(s):
                if i + 1 < len(s) and s[i] == a and s[i + 1] == b:
                    out.append(ab)
                    i += 2
                else:
                    out.append(s[i])
                    i += 1
            segs[w] = out
    units = Counter()
    for w, s in segs.items():
        c = wc[w]
        for u in s:
            units[u] += c
    # Also include all individual EVA signs with their corpus frequency as fallback len-1 pieces
    char_cnt = Counter(ch for w in words for ch in w)
    for ch, c in char_cnt.items():
        if ch not in units:
            units[ch] = 0
    by_len = {1: [], 2: [], 3: []}
    for u, c in units.most_common():
        if 1 <= len(u) <= 3:
            by_len[len(u)].append((u, c))
    return by_len


# ---------- verbose cipher table builders ----------

def symbol_inventory(pages_av, pages_base, pages_a):
    """Return (av_syms_sorted_with_counts, extra_syms_sorted) covering every symbol in base/A/V/A+V."""
    cnt = Counter(ch for p in pages_av for l in p for w in l for ch in w)
    av_syms = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
    all_chars = set(cnt)
    for pg in (pages_base, pages_a):
        for p in pg:
            for l in p:
                for w in l:
                    all_chars.update(w)
    extra = sorted(all_chars - set(cnt))
    return av_syms, extra


def choose_length_counts(av_syms, n_extra, n_words, cap_fn, target=5.0):
    """Choose (k1, k2) assigning top k1 symbols to len 1, next k2 to len 2, rest to len 3.
    cap_fn(k1, k2, k3) -> bool checks whether the table architecture can hold (k1, k2, k3).
    Minimizes |mean_len - target|; ties prefer smaller k1 (more uniform expansion)."""
    m = len(av_syms)
    total_syms = m + n_extra
    pref = [0]
    for _, c in av_syms:
        pref.append(pref[-1] + c)
    total_c = pref[-1]
    best = None
    for k1 in range(0, min(m, 14) + 1):
        for k2 in range(0, m - k1 + 1):
            k3 = total_syms - k1 - k2
            if not cap_fn(k1, k2, k3):
                continue
            c1 = pref[k1]
            c2 = pref[k1 + k2] - c1
            c3 = total_c - pref[k1 + k2]
            mean_len = (c1 + 2 * c2 + 3 * c3) / n_words
            err = abs(mean_len - target)
            key = (round(err, 6), k1, k3)
            if best is None or key < best[0]:
                best = (key, k1, k2, k3, mean_len)
    if best is None:
        raise RuntimeError('No valid (k1, k2, k3) found for table capacity')
    _, k1, k2, k3, mean_len = best
    return k1, k2, k3, mean_len


def _positional_split(k1, k2, k3, n_end, n_mid):
    """Find (r2, r3) splitting R = 26 - k1 - n_end - n_mid heads so len-2 and len-3 fit with minimal branching."""
    rem = 26 - k1 - n_end - n_mid
    if rem < 0:
        return None
    best = None
    for r2 in range(0, rem + 1):
        r3 = rem - r2
        if k2 > 0 and r2 == 0:
            continue
        if k3 > 0 and r3 == 0:
            continue
        if r2 * n_end < k2:
            continue
        if r3 * n_mid * n_end < k3:
            continue
        # Prefer tier-0 (1 deterministic middle per h3) whenever possible, then larger r3
        extra_mids = max(0, k3 - r3 * n_end)
        score = (extra_mids, abs(r2 - r3))
        if best is None or score < best[0]:
            best = (score, r2, r3)
    return None if best is None else (best[1], best[2])


def build_positional(av_syms, extra_syms, n_words, n_end=6, n_mid=3, target=5.0):
    """Strictly prefix-free 26-sign table with disjoint H1 / H2 / H3 / MID / END classes."""
    def cap_fn(k1, k2, k3):
        nm = n_mid if (26 - k1 - n_end) >= 8 else min(n_mid, 2)
        return _positional_split(k1, k2, k3, n_end, nm) is not None

    k1, k2, k3, est = choose_length_counts(av_syms, len(extra_syms), n_words, cap_fn, target)
    nm = n_mid if (26 - k1 - n_end) >= 8 else min(n_mid, 2)
    r2, r3 = _positional_split(k1, k2, k3, n_end, nm)

    h1 = list(ALPH[:k1])
    h2 = list(ALPH[k1:k1 + r2])
    h3 = list(ALPH[k1 + r2:k1 + r2 + r3])
    mid = list(ALPH[26 - n_end - nm:26 - n_end])
    end = list(ALPH[26 - n_end:])
    assert len(set(h1) | set(h2) | set(h3) | set(mid) | set(end)) == 26

    # Generate distinct len-2 and len-3 codewords, spreading both heads and endings evenly
    cw1 = list(h1)
    cw2 = []
    if r2:
        for rnd in range(r2):
            for e in range(n_end):
                cw2.append(h2[(e + rnd) % r2] + end[e])
    cw3 = []
    if r3:
        for t in range(nm):
            for rnd in range(r3):
                for e in range(n_end):
                    i = (e + rnd) % r3
                    cw3.append(h3[i] + mid[(i + t) % nm] + end[e])

    ordered_syms = [ch for ch, _ in av_syms] + list(extra_syms)
    codes = cw1[:k1] + cw2[:k2] + cw3[:k3]
    assert len(codes) == len(ordered_syms) == len(set(codes))
    enc = dict(zip(ordered_syms, codes))
    meta = dict(kind=f'позиц.(END={n_end})', prefix_free=True,
                k1=k1, k2=k2, k3=k3, h1=set(h1), h2=set(h2), h3=set(h3),
                mid=set(mid), end=set(end), est_len=est)
    return enc, meta


def build_neutral(av_syms, extra_syms, n_words, target=5.0, prioritize_abbrev=False):
    """Strictly prefix-free 26-sign table (disjoint H1/H2/H3) with endings spread across all 26 signs.
    If prioritize_abbrev=True, abbreviation symbols (A..Z, 0..8) are placed first inside each length bucket
    so they get the most distinct starting and ending signs (best-case control for junction coupling)."""
    def cap_fn(k1, k2, k3):
        rem = 26 - k1
        if rem < (1 if k2 > 0 else 0) + (1 if k3 > 0 else 0):
            return False
        need2 = (k2 + 25) // 26
        need3 = (k3 + 25) // 26
        return need2 + need3 <= rem

    k1, k2, k3, est = choose_length_counts(av_syms, len(extra_syms), n_words, cap_fn, target)
    rem = 26 - k1
    if k2 == 0:
        r2, r3 = 0, rem
    elif k3 == 0:
        r2, r3 = rem, 0
    else:
        r2 = max((k2 + 25) // 26, min(rem - (k3 + 25) // 26, round(rem * k2 / (k2 + k3))))
        r3 = rem - r2

    h1 = list(ALPH[:k1])
    h2 = list(ALPH[k1:k1 + r2])
    h3 = list(ALPH[k1 + r2:k1 + r2 + r3])
    assert len(h1) + len(h2) + len(h3) == 26

    # Spread endings across ALL 26 signs: first 26 items in cw2 and cw3 each get 26 distinct ending signs
    cw1 = list(h1)
    cw2 = []
    if r2:
        for rnd in range(r2):
            for e in range(26):
                cw2.append(h2[(e + rnd) % r2] + ALPH[e])
    cw3 = []
    if r3:
        for rnd in range(r3):
            for step in range(26):
                e = (k2 + step) % 26
                i = (step + rnd) % r3
                m = ALPH[(ALPH.index(h3[i]) + 7) % 26]
                cw3.append(h3[i] + m + ALPH[e])

    ordered_syms = [ch for ch, _ in av_syms] + list(extra_syms)
    if prioritize_abbrev:
        # Keep the exact same length buckets (preserving mean length ~5.0) while giving
        # abbreviation signs (uppercase/digits) priority for distinct start/end signs inside each bucket.
        b1 = ordered_syms[:k1]
        b2 = sorted(ordered_syms[k1:k1 + k2], key=lambda ch: (ch.islower(), ordered_syms.index(ch)))
        b3 = sorted(ordered_syms[k1 + k2:], key=lambda ch: (ch.islower(), ordered_syms.index(ch)))
        ordered_syms = b1 + b2 + b3

    codes = cw1[:k1] + cw2[:k2] + cw3[:k3]
    assert len(codes) == len(ordered_syms) == len(set(codes))
    enc = dict(zip(ordered_syms, codes))
    kind = 'стык-сохр.(26)' if prioritize_abbrev else 'нейтр.(26 конц.)'
    meta = dict(kind=kind, prefix_free=True,
                k1=k1, k2=k2, k3=k3, h1=set(h1), h2=set(h2), h3=set(h3), est_len=est)
    return enc, meta


def build_bpe_voynich(bpe_by_len, av_syms, extra_syms, n_words, target=5.0):
    """Table using real 1-3-sign BPE pieces from Voynich (mirroring verbose.py). Not prefix-free."""
    p1 = [u for u, _ in bpe_by_len[1]]
    p2 = [u for u, _ in bpe_by_len[2]]
    p3 = [u for u, _ in bpe_by_len[3]]

    def cap_fn(k1, k2, k3):
        return k1 <= len(p1) and k2 <= len(p2) and k3 <= len(p3)

    k1, k2, k3, est = choose_length_counts(av_syms, len(extra_syms), n_words, cap_fn, target)
    ordered_syms = [ch for ch, _ in av_syms] + list(extra_syms)
    codes = p1[:k1] + p2[:k2] + p3[:k3]
    assert len(codes) == len(ordered_syms) == len(set(codes))
    enc = dict(zip(ordered_syms, codes))
    meta = dict(kind='BPE-Войнич', prefix_free=False,
                k1=k1, k2=k2, k3=k3, est_len=est)
    return enc, meta


# ---------- encoding & decoding (known-answer round-trip check) ----------

def encode_pages(pages, enc):
    return [[[''.join(enc[ch] for ch in w) for w in l] for l in p] for p in pages]


def decode_word_prefix(word, dec, meta):
    """Exact left-to-right decoder for prefix-free tables with disjoint H1/H2/H3."""
    h1, h2, h3 = meta['h1'], meta['h2'], meta['h3']
    out = []
    i = 0
    n = len(word)
    while i < n:
        c = word[i]
        if c in h1:
            step = 1
        elif c in h2:
            step = 2
        elif c in h3:
            step = 3
        else:
            return None
        tok = word[i:i + step]
        if tok not in dec:
            return None
        out.append(dec[tok])
        i += step
    return ''.join(out)


def decode_word_greedy(word, dec):
    """Greedy longest-match left-to-right decoder (for non-prefix-free BPE table)."""
    out = []
    i = 0
    n = len(word)
    while i < n:
        matched = False
        for step in (3, 2, 1):
            tok = word[i:i + step]
            if len(tok) == step and tok in dec:
                out.append(dec[tok])
                i += step
                matched = True
                break
        if not matched:
            return None
    return ''.join(out)


def verify_roundtrip(src_pages, enc_pages, enc, meta):
    """Check exact invertibility and word-level collisions."""
    dec = {v: k for k, v in enc.items()}
    src_ws = [w for p in src_pages for l in p for w in l]
    enc_ws = [w for p in enc_pages for l in p for w in l]
    assert len(src_ws) == len(enc_ws)

    exact = 0
    for sw, ew in zip(src_ws, enc_ws):
        dw = decode_word_prefix(ew, dec, meta) if meta['prefix_free'] else decode_word_greedy(ew, dec)
        if dw == sw:
            exact += 1

    # Word-level collisions: distinct source types mapped to the same encoded string
    by_enc = defaultdict(set)
    for sw, ew in zip(src_ws, enc_ws):
        by_enc[ew].add(sw)
    colliding_types = sum(len(s) - 1 for s in by_enc.values() if len(s) > 1)
    colliding_tokens = sum(1 for sw, ew in zip(src_ws, enc_ws) if len(by_enc[ew]) > 1)
    return dict(total=len(src_ws), exact=exact, rate=exact / len(src_ws),
                colliding_types=colliding_types, colliding_tokens=colliding_tokens)


# ---------- measures ----------

def spread_median(ws, voy_strata_pages=None):
    """Median page spread of words with frequency 50-149 (test 20 / burst.py)."""
    if voy_strata_pages is not None:
        s = bu.spread(voy_strata_pages)
        n_pages = len(voy_strata_pages)
    else:
        pgs = bu.chop(ws, per=300, key='X')
        s = bu.spread(pgs)
        n_pages = len(pgs)
    r = [o / e for w, (c, o, e) in s.items() if 50 <= c <= 149 and e < 0.9 * n_pages]
    return bu.q(r, 0.5) if len(r) >= 5 else float('nan'), len(r)


def measure(pages, seed=24, voy_strata_pages=None):
    """Compute all test-24 metrics plus '=' profile (d=1, 2, 10) and page spread (freq 50-149)."""
    rng = random.Random(seed)
    ls = [l for p in pages for l in p if l]
    ws = [w for l in ls for w in l]
    f = voy.fingerprint(ws)
    cr, ck = sm.chain_ratio(pages, rng)
    e, h = un.excess([l for l in ls if len(l) >= 2], lambda a, b: (a[-1], b[0]), rng)
    T = sc.tokens([
        dict(page=i, section='X', lang='X', par=(j == 0), words=l)
        for i, p in enumerate(pages) for j, l in enumerate(p)
    ])
    L = sc.ladder(T, d_list=[1, 2, 10])
    near_prof = [sc.ratio(L[('страница', d)][0], 1, 3) for d in (1, 2, 10)]
    eq_prof = [sc.ratio(L[('страница', d)][0], 0, 2) for d in (1, 2, 10)]
    sp_med, sp_n = spread_median(ws, voy_strata_pages=voy_strata_pages)

    hits = []
    if TARGET_H2[0] <= f['h2'] <= TARGET_H2[1]:
        hits.append('H')
    if TARGET_LEN[0] <= f['mean'] <= TARGET_LEN[1]:
        hits.append('L')
    if TARGET_HAPAX[0] <= f['hapax'] <= TARGET_HAPAX[1]:
        hits.append('Г')
    if TARGET_EDGE[0] <= e <= TARGET_EDGE[1]:
        hits.append('С')

    return dict(
        n=f['n'], ttr=f['ttr'], hapax=f['hapax'], h2=f['h2'], mean=f['mean'], sd=f['sd'],
        reps=f['reps'], near=f['near'], locked=f['locked'],
        cr=cr, ck=ck, edge=e, edge_share=(e / h if h else float('nan')),
        near_d=near_prof, eq_d=eq_prof, spread=sp_med, spread_n=sp_n,
        hits=''.join(hits) or '—', n_hits=len(hits),
    )


def header():
    return (f"  {'текст':38s}{'слов':>6s}{'разн':>6s}{'гап':>5s}{'h2':>5s}{'дл':>6s}{'σ':>5s}"
            f"{'повт':>5s}{'±1':>5s}{'цеп×':>5s}{'есть':>5s}{'стык':>6s}"
            f"{'±1:1':>5s}{'2':>5s}{'10':>5s}{'=1':>5s}{'=2':>5s}{'=10':>5s}{'разб':>5s} {'кор'}")


def fmt_row(name, m):
    def f2(x):
        return f"{x:5.2f}" if x == x else f"{'—':>5s}"
    return (f"  {name:38s}{m['n']:6d}{m['ttr']:6.1%}{m['hapax']:5.0%}{m['h2']:5.2f}{m['mean']:6.2f}{m['sd']:5.2f}"
            f"{m['reps']:5.1f}{m['near']:5.1f}{m['cr']:5.2f}{m['ck']:5.0%}{m['edge']:6.3f}"
            + ''.join(f2(x) for x in m['near_d'])
            + ''.join(f2(x) for x in m['eq_d'])
            + f"{f2(m['spread'])} {m['n_hits']}/4({m['hits']})")


def main():
    P = voy.load(sys.argv[1])
    VL = voy.lines(P)
    V = [w for l in VL for w in l['words']]

    # Voynich pages for test-24 metrics and strata for burst.spread (exact parity with simple.py & burst.py)
    vp = []
    last = None
    pg_words = defaultdict(list)
    pg_key = {}
    for l in VL:
        if l['page'] != last:
            vp.append([])
            last = l['page']
        vp[-1].append(l['words'])
        pg_words[l['page']] += l['words']
        pg_key[l['page']] = (l['section'], l['lang'])
    voy_strata = [(pg_key[p], ws) for p, ws in pg_words.items() if len(ws) >= 50]

    caesar = open(sys.argv[2]).read().split()
    texts = [
        ('Цезарь', sm.paged(un.chop([caesar]))),
        ('Данте', sm.paged(un.chapters(sys.argv[3], True))),
        ('Боккаччо', sm.paged(un.chop([l for l in un.chapters(sys.argv[4]) if len(l) >= 5]))),
    ]

    bpe_by_len = voynich_bpe_pieces(V, merges=120)
    print(f"BPE Войнича (120 слияний): 1-знак={len(bpe_by_len[1])}, 2-знак={len(bpe_by_len[2])}, 3-знак={len(bpe_by_len[3])}")
    print("Топ-10 BPE-кусочков по длинам:")
    for L in (1, 2, 3):
        print(f"  длина {L}: " + ', '.join(f"{u}({c})" for u, c in bpe_by_len[L][:10]))

    print("\n== 1. Полный факторный разбор (база -> по одному -> попарно -> все три; таблица M = позиц., END=6)")
    print(header())
    mv = measure(sm.take_pages(vp), voy_strata_pages=voy_strata)
    print(fmt_row('Войнич (оригинал)', mv))
    print(f"     привязанные знаки Войнича: {mv['locked'] or '—'}  (слов для разброса 50–149: {mv['spread_n']})")

    tables = {}
    prepared = {}
    for name, pages in texts:
        base = sm.take_pages(pages)
        pA = sm.abbrev(base)
        pV = sm.take_pages(sm.novowels(pages))
        pAV = sm.take_pages(sm.novowels(sm.abbrev(pages)))
        av_syms, extra_syms = symbol_inventory(pAV, base, pA)
        enc_pos, meta_pos = build_positional(av_syms, extra_syms, un.N, n_end=6, n_mid=3, target=5.0)
        enc_neu, meta_neu = build_neutral(av_syms, extra_syms, un.N, target=5.0, prioritize_abbrev=False)
        enc_edg, meta_edg = build_neutral(av_syms, extra_syms, un.N, target=5.0, prioritize_abbrev=True)
        enc_bpe, meta_bpe = build_bpe_voynich(bpe_by_len, av_syms, extra_syms, un.N, target=5.0)
        tables[name] = dict(pos=(enc_pos, meta_pos), neu=(enc_neu, meta_neu),
                            edg=(enc_edg, meta_edg), bpe=(enc_bpe, meta_bpe))
        prepared[name] = dict(base=base, A=pA, V=pV, AV=pAV, av_syms=av_syms, extra_syms=extra_syms)

        print(f"\n--- {name} (символов в A+V: {len(av_syms)}, доп.: {len(extra_syms)}; "
              f"позиц.: k1={meta_pos['k1']}, k2={meta_pos['k2']}, k3={meta_pos['k3']}, "
              f"ожид.дл={meta_pos['est_len']:.2f})")
        combos = [
            (f"{name}: база", base),
            (f"{name}: A (сокращения)", pA),
            (f"{name}: V (без гласных)", pV),
            (f"{name}: M (многосл., позиц.)", encode_pages(base, enc_pos)),
            (f"{name}: A+V", pAV),
            (f"{name}: A+M (позиц.)", encode_pages(pA, enc_pos)),
            (f"{name}: V+M (позиц.)", encode_pages(pV, enc_pos)),
            (f"{name}: A+V+M (позиц.)", encode_pages(pAV, enc_pos)),
        ]
        for label, pg in combos:
            m = measure(pg)
            print(fmt_row(label, m))
            if label.endswith('A+V+M (позиц.)'):
                print(f"     привязанные знаки: {m['locked'] or '—'}  (слов для разброса 50–149: {m['spread_n']})")

    print("\n== 2. Сравнение вариантов таблицы M на тройном сочетании A+V+M")
    print(header())
    print(fmt_row('Войнич (оригинал)', mv))
    for name, _ in texts:
        print()
        pAV = prepared[name]['AV']
        for key, label in [('pos', 'позиц.(END=6)'), ('neu', 'нейтр.(26 конц.)'),
                           ('edg', 'стык-сохр.(26)'), ('bpe', 'BPE-Войнич')]:
            enc, meta = tables[name][key]
            pg = encode_pages(pAV, enc)
            m = measure(pg)
            print(fmt_row(f"{name}: A+V+M [{label}]", m))
            print(f"     k1={meta['k1']} k2={meta['k2']} k3={meta['k3']}  привязанные: {m['locked'] or '—'}")

    print("\n== 3. Компромисс h2 <-> стык: чувствительность позиционной таблицы к числу конечных знаков END (A+V+M)")
    print(header())
    for name, _ in texts:
        print()
        pAV = prepared[name]['AV']
        av_syms = prepared[name]['av_syms']
        extra_syms = prepared[name]['extra_syms']
        for n_end in (4, 6, 8, 12):
            enc, meta = build_positional(av_syms, extra_syms, un.N, n_end=n_end, n_mid=3, target=5.0)
            pg = encode_pages(pAV, enc)
            m = measure(pg)
            print(fmt_row(f"{name}: A+V+M [позиц. END={n_end}]", m))

    print("\n== 4. Проверка на известном ответе: обратное декодирование и коллизии слов")
    print(f"  {'текст и таблица':44s}{'преф.':>6s}{'декод. точно':>18s}{'колл.типов':>11s}{'колл.слов':>10s}")
    for name, _ in texts:
        p = prepared[name]
        for key, label in [('pos', 'позиц.'), ('neu', 'нейтр.'), ('edg', 'стык-сохр.'), ('bpe', 'BPE-Войнич')]:
            enc, meta = tables[name][key]
            for stage, src in [('база', p['base']), ('A', p['A']), ('V', p['V']), ('A+V', p['AV'])]:
                if key != 'pos' and stage != 'A+V':
                    continue
                enc_pg = encode_pages(src, enc)
                rt = verify_roundtrip(src, enc_pg, enc, meta)
                pf = 'да' if meta['prefix_free'] else 'нет'
                tag = f"{name} [{label}] {stage}"
                acc = f"{rt['exact']}/{rt['total']} ({rt['rate']:.1%})"
                print(f"  {tag:44s}{pf:>6s}{acc:>18s}"
                      f"{rt['colliding_types']:11d}{rt['colliding_tokens']:10d}")

    print("\n== 5. Примеры кодирования (первые 12 слов A+V и A+V+M)")
    for name, _ in texts:
        pAV = prepared[name]['AV']
        ws_av = [w for pg in pAV for l in pg for w in l][:12]
        enc_pos, _ = tables[name]['pos']
        enc_bpe, _ = tables[name]['bpe']
        ws_pos = [''.join(enc_pos[c] for c in w) for w in ws_av]
        ws_bpe = [''.join(enc_bpe[c] for c in w) for w in ws_av]
        print(f"  {name} A+V:        {' '.join(ws_av)}")
        print(f"  {name} позиц.:     {' '.join(ws_pos)}")
        print(f"  {name} BPE-Войнич: {' '.join(ws_bpe)}")

    print("\n(Целевые коридоры: H = h2 2,0–2,3; L = длина 4,5–5,5; Г = гапаксы 60–75 %; С = стык 0,12–0,25 бит."
          " ±1:1/2/10 и =1/=2/=10 — отношение к словарю страницы; разб — медиана разброса слов частоты 50–149.)")


if __name__ == '__main__':
    main()
