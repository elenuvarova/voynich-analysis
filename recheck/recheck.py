#!/usr/bin/env python3
"""Independent statistical recheck of Voynich manuscript metrics on ZL3b-n.txt.

Uses only the Python 3 standard library and parses the raw IVTFF 2.0 transcription
from scratch, without importing anything from scripts/.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import math
from pathlib import Path
import random
import re
from typing import Iterable


SEED_SHUFFLE = 42
SEED_SUBSAMPLE = 42

HEADER_RE = re.compile(r"^<(f\w+)>\s*<!(.*)>")
META_VAR_RE = re.compile(r"\$([A-Z])=([^\s>]+)")
LINE_RE = re.compile(r"^<(f\w+)\.(\d+),([^>]+)>\s*(.*)")
INLINE_COMMENT_RE = re.compile(r"<![^>]*>")
INLINE_META_RE = re.compile(r"<@[A-Za-z0-9=]+>")
ALT_BRACKET_RE = re.compile(r"\[([^:\]]*):[^\]]*\]")
AT_CODE_RE = re.compile(r"@(\d+);")


@dataclass(frozen=True)
class ParsedLine:
    """Single parsed paragraph line from IVTFF."""

    line_num: int
    locator: str
    is_para_start_tag: bool
    is_para_start_loc: bool
    items: tuple[tuple[str | None, str | None], ...]


@dataclass(frozen=True)
class ParsedPage:
    """Single folio page with IVTFF header variables and paragraph lines."""

    folio: str
    meta: dict[str, str]
    lines: tuple[ParsedLine, ...]


def parse_ivtff(
    raw_lines: Iterable[str],
    *,
    tilde_as_space: bool = True,
    at_mode: str = "drop",
    check_q_before_alt: bool = False,
    strip_apostrophe: bool = True,
    exclude_pt: bool = False,
) -> list[ParsedPage]:
    """Parse raw IVTFF lines into paragraph-only pages and word/separator items."""
    pages: list[ParsedPage] = []
    cur_folio: str | None = None
    cur_meta: dict[str, str] = {}
    cur_lines: list[ParsedLine] = []

    def flush_page() -> None:
        if cur_folio is not None:
            pages.append(
                ParsedPage(
                    folio=cur_folio,
                    meta=dict(cur_meta),
                    lines=tuple(cur_lines),
                )
            )

    for raw in raw_lines:
        line = raw.rstrip("\r\n")
        hm = HEADER_RE.match(line)
        if hm:
            flush_page()
            cur_folio = hm.group(1)
            cur_meta = dict(META_VAR_RE.findall(hm.group(2)))
            cur_lines = []
            continue

        lm = LINE_RE.match(line)
        if not lm:
            continue

        folio, lnum_str, loc, text = lm.group(1), lm.group(2), lm.group(3), lm.group(4)
        if len(loc) < 2 or loc[1] != "P":
            continue
        if exclude_pt and loc == "=Pt":
            continue
        if cur_folio != folio:
            flush_page()
            cur_folio = folio
            cur_meta = {}
            cur_lines = []

        is_para_tag = "<%>" in text
        is_para_loc = loc[0] in ("@", "*")

        cleaned = INLINE_COMMENT_RE.sub("", text)
        cleaned = INLINE_META_RE.sub("", cleaned)
        cleaned = cleaned.replace("<%>", "").replace("<$>", "")
        cleaned = cleaned.replace("<->", ".")
        cleaned = cleaned.replace("<~>", "." if tilde_as_space else "")
        if not check_q_before_alt:
            cleaned = ALT_BRACKET_RE.sub(r"\1", cleaned)
        cleaned = cleaned.replace("{", "").replace("}", "")
        if strip_apostrophe:
            cleaned = cleaned.replace("'", "")

        parts = re.split(r"([.,])", cleaned)
        items: list[tuple[str | None, str | None]] = []
        sep_before: str | None = None
        for part in parts:
            if part in (".", ","):
                sep_before = part
                continue
            if part == "":
                continue
            if "?" in part or "*" in part:
                items.append((None, sep_before))
            else:
                tok = ALT_BRACKET_RE.sub(r"\1", part) if check_q_before_alt else part
                if "@" in tok:
                    if at_mode == "drop":
                        items.append((None, sep_before))
                        sep_before = None
                        continue
                    if at_mode == "char":
                        tok = AT_CODE_RE.sub(
                            lambda m: chr(0xE000 + int(m.group(1))), tok
                        )
                    else:
                        raise ValueError(f"Unsupported at_mode: {at_mode}")
                if tok:
                    items.append((tok, sep_before))
            sep_before = None

        cur_lines.append(
            ParsedLine(
                line_num=int(lnum_str),
                locator=loc,
                is_para_start_tag=is_para_tag,
                is_para_start_loc=is_para_loc,
                items=tuple(items),
            )
        )

    flush_page()
    return pages


def extract_words(pages: Iterable[ParsedPage]) -> list[str]:
    """Return flat list of valid words across pages."""
    return [
        w
        for page in pages
        for line in page.lines
        for w, _ in line.items
        if w is not None
    ]


def is_edit1(a: str, b: str) -> bool:
    """Return True iff Levenshtein distance between a and b is exactly 1."""
    if a == b:
        return False
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        diffs = 0
        for ca, cb in zip(a, b):
            if ca != cb:
                diffs += 1
                if diffs > 1:
                    return False
        return diffs == 1
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    i = 0
    j = 0
    diffs = 0
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diffs += 1
            if diffs > 1:
                return False
            j += 1
    return True


def calc_vocab_stats(words: list[str]) -> dict[str, float | int]:
    """Compute token count, vocabulary size, type-token ratio, and hapax share."""
    n = len(words)
    counts = Counter(words)
    v = len(counts)
    hapax = sum(1 for c in counts.values() if c == 1)
    return {
        "n": n,
        "vocab": v,
        "vocab_pct": 100.0 * v / n if n else 0.0,
        "hapax": hapax,
        "hapax_pct": 100.0 * hapax / v if v else 0.0,
    }


def calc_neighbor_rates(pages: list[ParsedPage]) -> dict[str, float | int]:
    """Compute consecutive repeat and +/-1 edit-distance rates (per 1000 pairs)."""
    flat_words = extract_words(pages)
    n_flat = len(flat_words) - 1
    flat_rep = 0
    flat_ed1 = 0
    for i in range(n_flat):
        w1, w2 = flat_words[i], flat_words[i + 1]
        if w1 == w2:
            flat_rep += 1
        elif len(w1) >= 3 and len(w2) >= 3 and is_edit1(w1, w2):
            flat_ed1 += 1

    page_pairs = 0
    page_rep = 0
    page_ed1 = 0
    page_nocross_pairs = 0
    page_nocross_rep = 0
    page_nocross_ed1 = 0

    for page in pages:
        pw = [w for line in page.lines for w, _ in line.items if w is not None]
        for i in range(len(pw) - 1):
            page_pairs += 1
            w1, w2 = pw[i], pw[i + 1]
            if w1 == w2:
                page_rep += 1
            elif len(w1) >= 3 and len(w2) >= 3 and is_edit1(w1, w2):
                page_ed1 += 1

        raw_pw = [w for line in page.lines for w, _ in line.items]
        for i in range(len(raw_pw) - 1):
            w1, w2 = raw_pw[i], raw_pw[i + 1]
            if w1 is not None and w2 is not None:
                page_nocross_pairs += 1
                if w1 == w2:
                    page_nocross_rep += 1
                elif len(w1) >= 3 and len(w2) >= 3 and is_edit1(w1, w2):
                    page_nocross_ed1 += 1

    return {
        "flat_pairs": n_flat,
        "flat_rep": flat_rep,
        "flat_rep_1000": 1000.0 * flat_rep / n_flat if n_flat else 0.0,
        "flat_ed1": flat_ed1,
        "flat_ed1_1000": 1000.0 * flat_ed1 / n_flat if n_flat else 0.0,
        "page_pairs": page_pairs,
        "page_rep_1000": 1000.0 * page_rep / page_pairs if page_pairs else 0.0,
        "page_ed1_1000": 1000.0 * page_ed1 / page_pairs if page_pairs else 0.0,
        "page_nocross_pairs": page_nocross_pairs,
        "page_nocross_rep_1000": (
            1000.0 * page_nocross_rep / page_nocross_pairs if page_nocross_pairs else 0.0
        ),
        "page_nocross_ed1_1000": (
            1000.0 * page_nocross_ed1 / page_nocross_pairs if page_nocross_pairs else 0.0
        ),
    }


def calc_h2_and_length(words: list[str]) -> dict[str, float]:
    """Compute h2 (with space as boundary symbol), mean word length, and pop std."""
    n = len(words)
    lengths = [len(w) for w in words]
    mean_len = sum(lengths) / n
    var_len = sum((x - mean_len) ** 2 for x in lengths) / n
    std_len = math.sqrt(var_len)

    stream = " ".join(words) + " "
    bigrams = Counter(zip(stream, stream[1:]))
    unigrams = Counter(stream[:-1])
    total = len(stream) - 1
    h2 = -sum(
        (cnt / total) * math.log2(cnt / unigrams[a])
        for (a, _), cnt in bigrams.items()
    )
    return {
        "h2": h2,
        "mean_len": mean_len,
        "std_len": std_len,
    }


def calc_page_vocab_ratio(pages: list[ParsedPage]) -> dict[str, float | int]:
    """Compute d=1 +/-1 and identical pair ratios vs exact page-vocab expectation."""
    obs_ed1 = 0
    exp_ed1 = 0.0
    obs_rep = 0
    exp_rep = 0.0
    total_pairs = 0

    for page in pages:
        pw = [w for line in page.lines for w, _ in line.items if w is not None]
        n = len(pw)
        if n < 2:
            continue
        for i in range(n - 1):
            total_pairs += 1
            if pw[i] == pw[i + 1]:
                obs_rep += 1
            elif len(pw[i]) >= 3 and len(pw[i + 1]) >= 3 and is_edit1(pw[i], pw[i + 1]):
                obs_ed1 += 1

        counts = Counter(pw)
        same_ordered = sum(c * (c - 1) for c in counts.values())
        exp_rep += (n - 1) * (same_ordered / (n * (n - 1)))

        w3 = sorted((w, c) for w, c in counts.items() if len(w) >= 3)
        ed1_ordered = 0
        for i in range(len(w3)):
            wi, ci = w3[i]
            for j in range(i + 1, len(w3)):
                wj, cj = w3[j]
                if is_edit1(wi, wj):
                    ed1_ordered += 2 * ci * cj
        exp_ed1 += (n - 1) * (ed1_ordered / (n * (n - 1)))

    return {
        "total_pairs": total_pairs,
        "obs_ed1": obs_ed1,
        "exp_ed1": exp_ed1,
        "ratio_ed1": obs_ed1 / exp_ed1 if exp_ed1 else 0.0,
        "obs_rep": obs_rep,
        "exp_rep": exp_rep,
        "ratio_rep": obs_rep / exp_rep if exp_rep else 0.0,
    }


def mi_bits(pairs: list[tuple[str, str]]) -> float:
    """Mutual information I(X; Y) in bits for a list of character pairs."""
    n = len(pairs)
    if n == 0:
        return 0.0
    c_xy = Counter(pairs)
    c_x = Counter(x for x, _ in pairs)
    c_y = Counter(y for _, y in pairs)
    return sum(
        (c / n) * math.log2((c * n) / (c_x[x] * c_y[y]))
        for (x, y), c in c_xy.items()
    )


def quantile_sorted(sorted_vals: list[float], q: float) -> float:
    """Return index-based quantile on a pre-sorted list."""
    idx = min(max(int(q * len(sorted_vals)), 0), len(sorted_vals) - 1)
    return sorted_vals[idx]


def calc_junction_mi(pages: list[ParsedPage]) -> dict[str, float | int]:
    """Compute within-line junction MI excess (overall and dot/comma subsamples)."""
    lines_items = [line.items for page in pages for line in page.lines]

    pairs_all: list[tuple[str, str]] = []
    pairs_dot: list[tuple[str, str]] = []
    pairs_comma: list[tuple[str, str]] = []
    for items in lines_items:
        for i in range(len(items) - 1):
            w1, _ = items[i]
            w2, sep2 = items[i + 1]
            if w1 is not None and w2 is not None:
                pair = (w1[-1], w2[0])
                pairs_all.append(pair)
                if sep2 == ".":
                    pairs_dot.append(pair)
                elif sep2 == ",":
                    pairs_comma.append(pair)

    raw_mi = mi_bits(pairs_all)

    rng_shuf = random.Random(SEED_SHUFFLE)
    shuf_mis: list[float] = []
    for _ in range(20):
        shuf_pairs: list[tuple[str, str]] = []
        for items in lines_items:
            ws = [w for w, _ in items if w is not None]
            if len(ws) < 2:
                continue
            rng_shuf.shuffle(ws)
            for i in range(len(ws) - 1):
                shuf_pairs.append((ws[i][-1], ws[i + 1][0]))
        shuf_mis.append(mi_bits(shuf_pairs))
    shuf_mean = sum(shuf_mis) / len(shuf_mis)
    shuf_std = math.sqrt(sum((x - shuf_mean) ** 2 for x in shuf_mis) / len(shuf_mis))
    excess_all = raw_mi - shuf_mean

    k_sub = int(0.8 * min(len(pairs_dot), len(pairs_comma)))

    def subsample_excess(pairs: list[tuple[str, str]], seed: int) -> tuple[float, float, float]:
        rng = random.Random(seed)
        vals: list[float] = []
        for _ in range(200):
            sub = rng.sample(pairs, k_sub)
            obs = mi_bits(sub)
            xs = [x for x, _ in sub]
            ys = [y for _, y in sub]
            rng.shuffle(ys)
            base = mi_bits(list(zip(xs, ys)))
            vals.append(obs - base)
        vals.sort()
        return (
            sum(vals) / len(vals),
            quantile_sorted(vals, 0.025),
            quantile_sorted(vals, 0.975),
        )

    dot_mean, dot_lo, dot_hi = subsample_excess(pairs_dot, SEED_SUBSAMPLE)
    comma_mean, comma_lo, comma_hi = subsample_excess(pairs_comma, SEED_SUBSAMPLE)

    return {
        "pairs_all": len(pairs_all),
        "pairs_dot": len(pairs_dot),
        "pairs_comma": len(pairs_comma),
        "raw_mi": raw_mi,
        "shuf_mean": shuf_mean,
        "shuf_std": shuf_std,
        "excess_all": excess_all,
        "k_sub": k_sub,
        "dot_mean": dot_mean,
        "dot_lo": dot_lo,
        "dot_hi": dot_hi,
        "comma_mean": comma_mean,
        "comma_lo": comma_lo,
        "comma_hi": comma_hi,
    }


def eval_oqo_twins(
    pages: list[ParsedPage],
    counts: Counter[str],
    *,
    min_each: int = 1,
    min_sum: int = 0,
    use_para_loc: bool = False,
) -> dict[str, object]:
    """Compute q-form share in o.../qo... twins by left context."""
    twins = sorted(
        w[1:]
        for w, c in counts.items()
        if w.startswith("qo")
        and c >= min_each
        and counts.get(w[1:], 0) >= min_each
        and (c + counts[w[1:]]) >= min_sum
    )
    twin_set = set(twins)
    ctx: dict[str, list[int]] = defaultdict(lambda: [0, 0])

    for page in pages:
        for line in page.lines:
            is_para = line.is_para_start_loc if use_para_loc else line.is_para_start_tag
            for idx, (w, _) in enumerate(line.items):
                if w is None:
                    continue
                is_q = w.startswith("qo") and w[1:] in twin_set
                is_o = w.startswith("o") and w in twin_set
                if not (is_q or is_o):
                    continue
                if idx == 0:
                    key = "para_start" if is_para else "line_start"
                else:
                    prev = line.items[idx - 1][0]
                    if prev is None:
                        key = "after_unreadable"
                    elif prev.endswith("y"):
                        key = "after_y"
                    else:
                        key = "after_other"
                ctx[key][1] += 1
                if is_q:
                    ctx[key][0] += 1

    out: dict[str, object] = {"num_pairs": len(twins)}
    for k in ("after_y", "line_start", "after_other", "para_start", "after_unreadable"):
        q_cnt, tot = ctx[k]
        out[k] = {
            "q": q_cnt,
            "total": tot,
            "pct": 100.0 * q_cnt / tot if tot else 0.0,
        }
    return out


def hyper_prob_absent(n_group: int, n_page: int, k_group: int) -> float:
    """Exact probability that a word with k_group tokens is absent on a page of size n_page."""
    if k_group == 0:
        return 1.0
    if n_group - n_page < k_group:
        return 0.0
    return math.exp(
        math.lgamma(n_group - n_page + 1)
        - math.lgamma(n_group - n_page - k_group + 1)
        - math.lgamma(n_group + 1)
        + math.lgamma(n_group - k_group + 1)
    )


def median_sorted(sorted_vals: list[float]) -> float:
    """Compute exact median of a sorted non-empty list."""
    n = len(sorted_vals)
    mid = n // 2
    if n % 2 == 1:
        return sorted_vals[mid]
    return 0.5 * (sorted_vals[mid - 1] + sorted_vals[mid])


def calc_dispersion(
    pages: list[ParsedPage],
    *,
    only_ab: bool = False,
    skip_single_page_groups: bool = False,
) -> dict[str, object]:
    """Compute exact hypergeometric dispersion within ($I, $L) for freq 50..149."""
    groups: dict[tuple[str, str], list[tuple[str, Counter[str], int]]] = defaultdict(list)
    total_counts: Counter[str] = Counter()

    for page in pages:
        pw = [w for line in page.lines for w, _ in line.items if w is not None]
        if not pw:
            continue
        sec = page.meta.get("I", "")
        lang = page.meta.get("L", "")
        if only_ab and lang not in ("A", "B"):
            continue
        pc = Counter(pw)
        groups[(sec, lang)].append((page.folio, pc, len(pw)))
        total_counts.update(pc)

    mid_freq_vals: list[float] = []
    bursty_20: list[tuple[float, str, int, int, float]] = []

    for word in sorted(total_counts):
        tot_c = total_counts[word]
        if tot_c < 20:
            continue
        obs_pages = 0
        exp_pages = 0.0
        for gkey in sorted(groups):
            gpages = groups[gkey]
            if skip_single_page_groups and len(gpages) < 2:
                continue
            n_g = sum(n_p for _, _, n_p in gpages)
            k_g = sum(pc[word] for _, pc, _ in gpages)
            if k_g == 0:
                continue
            obs_pages += sum(1 for _, pc, _ in gpages if pc[word] > 0)
            for _, _, n_p in gpages:
                exp_pages += 1.0 - hyper_prob_absent(n_g, n_p, k_g)
        if exp_pages <= 0.0:
            continue
        ratio = obs_pages / exp_pages
        if 50 <= tot_c <= 149:
            mid_freq_vals.append(ratio)
        bursty_20.append((ratio, word, tot_c, obs_pages, exp_pages))

    mid_freq_vals.sort()
    bursty_20.sort()
    q25 = quantile_sorted(mid_freq_vals, 0.25)
    q75 = quantile_sorted(mid_freq_vals, 0.75)

    return {
        "n_words": len(mid_freq_vals),
        "median": median_sorted(mid_freq_vals),
        "q25": q25,
        "q75": q75,
        "top_bursty": bursty_20[:5],
    }


def format_rel_diff(mine: float, ref: float) -> tuple[float, bool]:
    """Return signed relative difference in percent and PASS/FAIL (|err| <= 2.0%)."""
    rel_pct = 100.0 * (mine - ref) / ref
    return rel_pct, abs(rel_pct) <= 2.0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Independent recheck of Voynich manuscript statistics on ZL3b-n.txt"
    )
    default_data = Path(__file__).resolve().parent.parent / "data" / "ZL3b-n.txt"
    parser.add_argument(
        "--data",
        type=Path,
        default=default_data,
        help="Path to ZL3b-n.txt (default: data/ZL3b-n.txt)",
    )
    args = parser.parse_args()

    with args.data.open("r", encoding="latin-1") as fh:
        raw_lines = fh.readlines()

    print(f"=== Independent Voynich Recheck ({args.data.name}) ===")
    print(f"Fixed RNG seeds: shuffle={SEED_SHUFFLE}, subsample={SEED_SUBSAMPLE}")

    # Primary strict IVTFF 2.0 parse (<~> treated as word break, @nnn; dropped)
    pages = parse_ivtff(raw_lines, tilde_as_space=True, at_mode="drop")
    words = extract_words(pages)
    counts = Counter(words)

    # 1. Word count, vocab share, hapax share
    m1 = calc_vocab_stats(words)
    # 2. Repeats and +/-1 neighbors
    m2 = calc_neighbor_rates(pages)
    # 3. h2 and mean word length
    m3 = calc_h2_and_length(words)

    # 4. Language A and B separately
    pages_a = [p for p in pages if p.meta.get("L") == "A"]
    pages_b = [p for p in pages if p.meta.get("L") == "B"]
    words_a = extract_words(pages_a)
    words_b = extract_words(pages_b)
    m4_a_v = calc_vocab_stats(words_a)
    m4_a_n = calc_neighbor_rates(pages_a)
    m4_a_h = calc_h2_and_length(words_a)
    m4_b_v = calc_vocab_stats(words_b)
    m4_b_n = calc_neighbor_rates(pages_b)
    m4_b_h = calc_h2_and_length(words_b)

    # 5. +/-1 at d=1 vs page vocab expectation
    m5 = calc_page_vocab_ratio(pages)

    # 6. Junction MI excess
    m6 = calc_junction_mi(pages)

    # 7. o.../qo... twins (both literal no-cutoff and total >= 30 matching 62 pairs)
    m7_all = eval_oqo_twins(pages, counts, min_each=1, min_sum=0)
    m7_62 = eval_oqo_twins(pages, counts, min_each=1, min_sum=30)
    m7_61 = eval_oqo_twins(pages, counts, min_each=10, min_sum=0)

    # 8. Dispersion for freq 50-149 within ($I, $L)
    m8 = calc_dispersion(pages)

    print("\n--- 1. Corpus, Vocabulary, Hapaxes ---")
    print(f"Words: {m1['n']} | Vocab: {m1['vocab']} ({m1['vocab_pct']:.2f}%) | Hapax: {m1['hapax']} ({m1['hapax_pct']:.2f}%)")

    print("\n--- 2. Adjacent Pairs (per 1000) ---")
    print(f"Flat valid (N-1={m2['flat_pairs']}): rep={m2['flat_rep_1000']:.2f} ({m2['flat_rep']}), +/-1={m2['flat_ed1_1000']:.2f} ({m2['flat_ed1']})")
    print(f"Within-page (pairs={m2['page_pairs']}): rep={m2['page_rep_1000']:.2f}, +/-1={m2['page_ed1_1000']:.2f}")
    print(f"Within-page no-cross-? (pairs={m2['page_nocross_pairs']}): rep={m2['page_nocross_rep_1000']:.2f}, +/-1={m2['page_nocross_ed1_1000']:.2f}")

    print("\n--- 3. Entropy h2 and Word Length ---")
    print(f"h2 (space as symbol): {m3['h2']:.4f} bits | mean_len: {m3['mean_len']:.4f} | std_len: {m3['std_len']:.4f}")

    print("\n--- 4. Languages A and B Separately (sec 8) ---")
    print(
        f"Lang A: N={m4_a_v['n']}, V={m4_a_v['vocab']} ({m4_a_v['vocab_pct']:.2f}%), "
        f"hapax={m4_a_v['hapax_pct']:.2f}%, rep={m4_a_n['flat_rep_1000']:.2f}, "
        f"+/-1={m4_a_n['flat_ed1_1000']:.2f}, h2={m4_a_h['h2']:.4f}, mean_len={m4_a_h['mean_len']:.4f}"
    )
    print(
        f"Lang B: N={m4_b_v['n']}, V={m4_b_v['vocab']} ({m4_b_v['vocab_pct']:.2f}%), "
        f"hapax={m4_b_v['hapax_pct']:.2f}%, rep={m4_b_n['flat_rep_1000']:.2f}, "
        f"+/-1={m4_b_n['flat_ed1_1000']:.2f}, h2={m4_b_h['h2']:.4f}, mean_len={m4_b_h['mean_len']:.4f}"
    )

    print("\n--- 5. +/-1 Pairs at d=1 vs Page Vocabulary Expectation (sec 9) ---")
    print(
        f"pairs={m5['total_pairs']}, obs_ed1={m5['obs_ed1']}, exp_ed1={m5['exp_ed1']:.2f}, "
        f"ratio={m5['ratio_ed1']:.4f} (rep: {m5['obs_rep']}/{m5['exp_rep']:.2f} = {m5['ratio_rep']:.4f})"
    )

    print("\n--- 6. Within-Line Junction MI Excess (sec 11 & 18) ---")
    print(
        f"All valid pairs={m6['pairs_all']} (dot={m6['pairs_dot']}, comma={m6['pairs_comma']}): "
        f"raw={m6['raw_mi']:.4f}, shuf={m6['shuf_mean']:.4f} (sigma={m6['shuf_std']:.4f}), excess={m6['excess_all']:.4f} bits"
    )
    print(
        f"Equal subsamples (k={m6['k_sub']}, 200 reps): "
        f"dot={m6['dot_mean']:.4f} [{m6['dot_lo']:.3f}-{m6['dot_hi']:.3f}], "
        f"comma={m6['comma_mean']:.4f} [{m6['comma_lo']:.3f}-{m6['comma_hi']:.3f}]"
    )

    print("\n--- 7. o.../qo... Twins q-Share by Left Context (sec 18g) ---")
    for label, res in [
        ("Literal all pairs (min>=1)", m7_all),
        ("Total>=30 (matches 62 pairs)", m7_62),
        ("Min_each>=10 (61 pairs)", m7_61),
    ]:
        ay = res["after_y"]
        ls = res["line_start"]
        ao = res["after_other"]
        ps = res["para_start"]
        print(
            f"{label} [pairs={res['num_pairs']}]: "
            f"after_-y={ay['pct']:.1f}% ({ay['q']}/{ay['total']}), "
            f"line_start={ls['pct']:.1f}% ({ls['q']}/{ls['total']}), "
            f"after_other={ao['pct']:.1f}% ({ao['q']}/{ao['total']}), "
            f"para_start={ps['pct']:.1f}% ({ps['q']}/{ps['total']})"
        )

    print("\n--- 8. Word Dispersion (freq 50-149) within ($I, $L) (sec 20) ---")
    print(
        f"Words (50-149): {m8['n_words']}, median={m8['median']:.4f} "
        f"[IQR {m8['q25']:.2f}-{m8['q75']:.2f}]"
    )
    top_str = ", ".join(
        f"{w}={r:.3f} ({obs}/{exp:.1f})" for r, w, _, obs, exp in m8["top_bursty"]
    )
    print(f"Top bursty (freq>=20): {top_str}")

    print("\n--- IVTFF Parsing Sensitivity Diagnostics ---")
    variants = [
        ("Primary (<~> -> '.', @nnn; drop)", dict(tilde_as_space=True, at_mode="drop")),
        ("<~> removed without space", dict(tilde_as_space=False, at_mode="drop")),
        ("@nnn; kept as single char", dict(tilde_as_space=True, at_mode="char")),
        ("? checked before [a:b]", dict(tilde_as_space=True, at_mode="drop", check_q_before_alt=True)),
        ("Apostrophe ' kept", dict(tilde_as_space=True, at_mode="drop", strip_apostrophe=False)),
        ("=Pt lines excluded", dict(tilde_as_space=True, at_mode="drop", exclude_pt=True)),
    ]
    for name, kw in variants:
        vp = parse_ivtff(raw_lines, **kw)
        vw = extract_words(vp)
        va = extract_words([p for p in vp if p.meta.get("L") == "A"])
        vb = extract_words([p for p in vp if p.meta.get("L") == "B"])
        vh = extract_words([p for p in vp if p.meta.get("I") == "H"])
        print(f"  {name:34s}: N={len(vw):5d}, V={len(set(vw)):4d}, A={len(va):5d}, B={len(vb):5d}, H={len(vh):5d}")

    print("\n--- Summary Comparison Table (tolerance +/-2.0% relative) ---")
    rows = [
        ("1. Число слов", float(m1["n"]), 34857.0, "Введение / 8", f"{m1['n']}", "34 857"),
        ("1. Доля разных слов (%)", float(m1["vocab_pct"]), 20.2, "19", f"{m1['vocab_pct']:.2f}%", "20,2%"),
        ("1. Доля гапаксов в словаре (%)", float(m1["hapax_pct"]), 68.0, "19", f"{m1['hapax_pct']:.2f}%", "68%"),
        ("2. Повторов подряд на 1000", float(m2["flat_rep_1000"]), 8.4, "1 / 8", f"{m2['flat_rep_1000']:.2f}", "8,4"),
        ("2. Пар +/-1 (дл.>=3) на 1000", float(m2["flat_ed1_1000"]), 25.5, "7 / 8", f"{m2['flat_ed1_1000']:.2f}", "25,5"),
        ("3. h2 с границей слова", m3["h2"], 2.11, "2 / 8", f"{m3['h2']:.3f}", "2,11"),
        ("3. Средняя длина слова", m3["mean_len"], 4.99, "1 / 2", f"{m3['mean_len']:.3f}", "4,99"),
        ("4. Язык A: число слов", float(m4_a_v["n"]), 11231.0, "8", f"{m4_a_v['n']}", "11 231"),
        ("4. Язык A: повторов/1000", float(m4_a_n["flat_rep_1000"]), 8.6, "8", f"{m4_a_n['flat_rep_1000']:.2f}", "8,6"),
        ("4. Язык A: +/-1/1000", float(m4_a_n["flat_ed1_1000"]), 28.6, "8", f"{m4_a_n['flat_ed1_1000']:.2f}", "28,6"),
        ("4. Язык A: h2", m4_a_h["h2"], 2.15, "8", f"{m4_a_h['h2']:.3f}", "2,15"),
        ("4. Язык B: число слов", float(m4_b_v["n"]), 23078.0, "8", f"{m4_b_v['n']}", "23 078"),
        ("4. Язык B: повторов/1000", float(m4_b_n["flat_rep_1000"]), 8.3, "8", f"{m4_b_n['flat_rep_1000']:.2f}", "8,3"),
        ("4. Язык B: +/-1/1000", float(m4_b_n["flat_ed1_1000"]), 24.4, "8", f"{m4_b_n['flat_ed1_1000']:.2f}", "24,4"),
        ("4. Язык B: h2", m4_b_h["h2"], 2.00, "8", f"{m4_b_h['h2']:.3f}", "2,00"),
        ("5. Отношение +/-1 (d=1) к словарю стр.", float(m5["ratio_ed1"]), 1.24, "9", f"{m5['ratio_ed1']:.3f}", "1,24"),
        ("6. Связь стыка (внутри строки), бит", float(m6["excess_all"]), 0.181, "11 / 18", f"{m6['excess_all']:.4f}", "0,181 (0,182)"),
        ("6. Стык на уверенных (.), подвыб.", float(m6["dot_mean"]), 0.155, "18а", f"{m6['dot_mean']:.4f}", "0,155"),
        ("6. Стык на сомнительных (,), подвыб.", float(m6["comma_mean"]), 0.477, "18а", f"{m6['comma_mean']:.4f}", "0,477"),
        ("7. Доля q (все 389 пар): после -y (%)", float(m7_all["after_y"]["pct"]), 64.0, "18г", f"{m7_all['after_y']['pct']:.1f}%", "64%"),
        ("7. Доля q (все 389 пар): нач. стр. (%)", float(m7_all["line_start"]["pct"]), 57.0, "18г", f"{m7_all['line_start']['pct']:.1f}%", "57%"),
        ("7. Доля q (все 389 пар): др. оконч. (%)", float(m7_all["after_other"]["pct"]), 24.0, "18г", f"{m7_all['after_other']['pct']:.1f}%", "24%"),
        ("7. Доля q (sum>=30, 62 п.): после -y (%)", float(m7_62["after_y"]["pct"]), 64.0, "18г", f"{m7_62['after_y']['pct']:.1f}%", "64%"),
        ("7. Доля q (sum>=30, 62 п.): нач. стр. (%)", float(m7_62["line_start"]["pct"]), 57.0, "18г", f"{m7_62['line_start']['pct']:.1f}%", "57%"),
        ("7. Доля q (sum>=30, 62 п.): др. оконч. (%)", float(m7_62["after_other"]["pct"]), 24.0, "18г", f"{m7_62['after_other']['pct']:.1f}%", "24%"),
        ("8. Медиана разброса (50-149, разд.+яз.)", float(m8["median"]), 0.90, "20", f"{m8['median']:.3f}", "0,90"),
    ]
    for name, mine_val, ref_val, sec, mine_s, ref_s in rows:
        rel, ok = format_rel_diff(mine_val, ref_val)
        status = "PASS" if ok else "FAIL"
        print(f"  {name:42s} | {mine_s:10s} | {ref_s:14s} | sec {sec:8s} | {rel:+6.2f}% | {status}")


if __name__ == "__main__":
    main()
