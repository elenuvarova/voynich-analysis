#!/usr/bin/env python3
"""Independent verification of Section 27 (active vocabulary model) on ZL3b-n.txt.

Standard library only. Self-contained so it runs cleanly under `python3 -I`.
Does not read or import anything from scripts/.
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


LAGS: tuple[int, ...] = (1, 2, 3, 5, 10, 20, 30)
GRID_C: tuple[float, ...] = (0.1, 0.2, 0.3, 0.4)
GRID_S: tuple[int, ...] = (3, 5, 15)
GRID_T: tuple[int, ...] = (30, 100, 300)
GRID_EPS: tuple[float, ...] = (0.0, 0.5)
N_SEEDS: int = 5
SHUFFLE_SEEDS: tuple[int, ...] = (11, 12, 13, 14, 15)

HEADER_RE = re.compile(r"^<(f\w+)>\s*<!(.*)>")
META_VAR_RE = re.compile(r"\$([A-Z])=([^\s>]+)")
LINE_RE = re.compile(r"^<(f\w+)\.(\d+),([^>]+)>\s*(.*)")
INLINE_COMMENT_RE = re.compile(r"<![^>]*>")
INLINE_META_RE = re.compile(r"<@[A-Za-z0-9=]+>")
ALT_BRACKET_RE = re.compile(r"\[([^:\]]*):[^\]]*\]")


@dataclass(frozen=True)
class PageStructure:
    """Paragraph-only page structure from ZL3b-n.txt."""

    folio: str
    section: str
    lang: str
    lines: tuple[tuple[str, ...], ...]

    @property
    def words(self) -> tuple[str, ...]:
        return tuple(w for line in self.lines for w in line)

    @property
    def line_lengths(self) -> tuple[int, ...]:
        return tuple(len(line) for line in self.lines)


def parse_ivtff_pages(raw_lines: Iterable[str]) -> list[PageStructure]:
    """Parse raw IVTFF 2.0 lines into paragraph-only pages (matching recheck.py)."""
    pages: list[PageStructure] = []
    cur_folio: str | None = None
    cur_meta: dict[str, str] = {}
    cur_lines: list[tuple[str, ...]] = []

    def flush_page() -> None:
        if cur_folio is not None:
            pages.append(
                PageStructure(
                    folio=cur_folio,
                    section=cur_meta.get("I", ""),
                    lang=cur_meta.get("L", ""),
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

        folio, _, loc, text = lm.group(1), lm.group(2), lm.group(3), lm.group(4)
        if len(loc) < 2 or loc[1] != "P":
            continue
        if cur_folio != folio:
            flush_page()
            cur_folio = folio
            cur_meta = {}
            cur_lines = []

        cleaned = INLINE_COMMENT_RE.sub("", text)
        cleaned = INLINE_META_RE.sub("", cleaned)
        cleaned = cleaned.replace("<%>", "").replace("<$>", "")
        cleaned = cleaned.replace("<->", ".")
        cleaned = cleaned.replace("<~>", ".")
        cleaned = ALT_BRACKET_RE.sub(r"\1", cleaned)
        cleaned = cleaned.replace("{", "").replace("}", "").replace("'", "")

        parts = re.split(r"([.,])", cleaned)
        words_in_line: list[str] = []
        for part in parts:
            if part in (".", ",", ""):
                continue
            if "?" in part or "*" in part or "@" in part:
                continue
            words_in_line.append(part)

        cur_lines.append(tuple(words_in_line))

    flush_page()
    return pages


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


def calc_page_lag_profiles(
    page_word_lists: Iterable[tuple[str, ...] | list[str]],
    lags: tuple[int, ...] = LAGS,
) -> tuple[dict[int, float], dict[int, float]]:
    """Compute exact '=' and '+/-1' ratios vs page vocabulary expectation for all lags.

    Uses exact O(V * L) wildcard/deletion-neighborhood indexing per page so that
    both expectations and observed pair counts match brute-force Levenshtein=1 exactly.
    """
    obs_eq: dict[int, int] = {d: 0 for d in lags}
    exp_eq: dict[int, float] = {d: 0.0 for d in lags}
    obs_ed1: dict[int, int] = {d: 0 for d in lags}
    exp_ed1: dict[int, float] = {d: 0.0 for d in lags}

    for pw in page_word_lists:
        n = len(pw)
        if n < 2:
            continue

        counts = Counter(pw)
        denom = n * (n - 1)
        same_ord = sum(c * (c - 1) for c in counts.values())
        p_eq = same_ord / denom

        # Exact +/-1 neighbor graph and ordered pair count for words with len >= 3.
        masks: dict[str, list[str]] = defaultdict(list)
        ed1_adj: dict[str, set[str]] = defaultdict(set)
        ed1_ord = 0

        for w in counts:
            lw = len(w)
            if lw >= 3:
                for idx in range(lw):
                    masks[w[:idx] + "*" + w[idx + 1 :]].append(w)

        for ws in masks.values():
            if len(ws) < 2:
                continue
            tot_c = 0
            sum_sq = 0
            for w in ws:
                cw = counts[w]
                tot_c += cw
                sum_sq += cw * cw
            ed1_ord += tot_c * tot_c - sum_sq
            k = len(ws)
            for i in range(k):
                wi = ws[i]
                adj_i = ed1_adj[wi]
                for j in range(i + 1, k):
                    wj = ws[j]
                    adj_i.add(wj)
                    ed1_adj[wj].add(wi)

        for w, cw in counts.items():
            lw = len(w)
            if lw >= 4:
                dels = {w[:idx] + w[idx + 1 :] for idx in range(lw)}
                adj_w = ed1_adj[w]
                for dw in dels:
                    cd = counts.get(dw, 0)
                    if cd:
                        ed1_ord += 2 * cw * cd
                        adj_w.add(dw)
                        ed1_adj[dw].add(w)

        p_ed1 = ed1_ord / denom
        adj_get = ed1_adj.get

        for d in lags:
            if n <= d:
                continue
            m = n - d
            exp_eq[d] += m * p_eq
            exp_ed1[d] += m * p_ed1
            oeq = 0
            oed = 0
            for i in range(m):
                a = pw[i]
                b = pw[i + d]
                if a == b:
                    oeq += 1
                else:
                    nbrs = adj_get(a)
                    if nbrs is not None and b in nbrs:
                        oed += 1
            obs_eq[d] += oeq
            obs_ed1[d] += oed

    ratio_eq = {d: (obs_eq[d] / exp_eq[d] if exp_eq[d] > 0 else 0.0) for d in lags}
    ratio_ed1 = {d: (obs_ed1[d] / exp_ed1[d] if exp_ed1[d] > 0 else 0.0) for d in lags}
    return ratio_eq, ratio_ed1


def calc_page_lag_profiles_bruteforce(
    page_word_lists: Iterable[tuple[str, ...] | list[str]],
    lags: tuple[int, ...] = LAGS,
) -> tuple[dict[int, float], dict[int, float]]:
    """Reference O(V^2) brute-force computation used only to verify exactness."""
    obs_eq: dict[int, int] = {d: 0 for d in lags}
    exp_eq: dict[int, float] = {d: 0.0 for d in lags}
    obs_ed1: dict[int, int] = {d: 0 for d in lags}
    exp_ed1: dict[int, float] = {d: 0.0 for d in lags}

    for pw in page_word_lists:
        n = len(pw)
        if n < 2:
            continue
        counts = Counter(pw)
        denom = n * (n - 1)
        p_eq = sum(c * (c - 1) for c in counts.values()) / denom
        w3 = sorted((w, c) for w, c in counts.items() if len(w) >= 3)
        ed1_ord = 0
        for i in range(len(w3)):
            wi, ci = w3[i]
            for j in range(i + 1, len(w3)):
                wj, cj = w3[j]
                if is_edit1(wi, wj):
                    ed1_ord += 2 * ci * cj
        p_ed1 = ed1_ord / denom
        for d in lags:
            if n <= d:
                continue
            m = n - d
            exp_eq[d] += m * p_eq
            exp_ed1[d] += m * p_ed1
            for i in range(m):
                a = pw[i]
                b = pw[i + d]
                if a == b:
                    obs_eq[d] += 1
                elif len(a) >= 3 and len(b) >= 3 and is_edit1(a, b):
                    obs_ed1[d] += 1

    return (
        {d: (obs_eq[d] / exp_eq[d] if exp_eq[d] > 0 else 0.0) for d in lags},
        {d: (obs_ed1[d] / exp_ed1[d] if exp_ed1[d] > 0 else 0.0) for d in lags},
    )


def edit_one_char(word: str, alphabet: tuple[str, ...], rng: random.Random) -> str:
    """Apply one random edit (sub/ins/del with equal prob; no del on len==1)."""
    lw = len(word)
    n_alpha = len(alphabet)
    if lw <= 1:
        op = rng.randrange(2)  # 0=sub, 1=ins
    else:
        op = rng.randrange(3)  # 0=sub, 1=ins, 2=del

    if op == 0:  # substitution with a strictly different character
        pos = rng.randrange(lw)
        old = word[pos]
        idx = rng.randrange(n_alpha - 1)
        ch = alphabet[idx]
        if ch == old:
            ch = alphabet[-1]
        return word[:pos] + ch + word[pos + 1 :]

    if op == 1:  # insertion
        pos = rng.randrange(lw + 1)
        ch = alphabet[rng.randrange(n_alpha)]
        return word[:pos] + ch + word[pos:]

    # deletion (lw >= 2)
    pos = rng.randrange(lw)
    return word[:pos] + word[pos + 1 :]


def generate_active_vocab_corpus(
    pages: list[PageStructure],
    corpus_words: tuple[str, ...],
    alphabet: tuple[str, ...],
    *,
    c: float,
    s_size: int,
    t_life: int,
    eps: float,
    seed: int,
) -> list[list[str]]:
    """Generate a synthetic corpus with the exact page/line/word shape of the manuscript.

    Active vocabulary of size `s_size` persists across pages within each (section, lang)
    group in book order. Fresh words are sampled with manuscript frequencies.
    No junction rules and no line rules are applied.
    """
    rng = random.Random(seed)
    n_corpus = len(corpus_words)
    inv_t = 1.0 / t_life
    rand = rng.random
    randrange = rng.randrange

    # Group page indices by (section, lang) preserving book order within each group.
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for idx, page in enumerate(pages):
        groups[(page.section, page.lang)].append(idx)

    generated_pages: list[list[str]] = [[] for _ in pages]

    for gkey in sorted(groups):
        active = [corpus_words[randrange(n_corpus)] for _ in range(s_size)]
        for page_idx in groups[gkey]:
            page = pages[page_idx]
            page_out: list[str] = []
            for line_len in page.line_lengths:
                for _ in range(line_len):
                    if rand() < c:
                        w = active[randrange(s_size)]
                        if eps > 0.0 and rand() < eps:
                            w = edit_one_char(w, alphabet, rng)
                    else:
                        w = corpus_words[randrange(n_corpus)]
                    page_out.append(w)

                    for j in range(s_size):
                        if rand() < inv_t:
                            active[j] = corpus_words[randrange(n_corpus)]
            generated_pages[page_idx] = page_out

    return generated_pages


def mean_std(vals: list[float]) -> tuple[float, float]:
    """Return mean and population standard deviation."""
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / len(vals)
    return m, math.sqrt(v)


def fmt_profile(prof: dict[int, float]) -> str:
    return " ".join(f"{prof[d]:5.2f}" for d in LAGS)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Independent recheck of Section 27 active-vocabulary model."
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

    pages = parse_ivtff_pages(raw_lines)
    nonempty_pages = [p for p in pages if p.words]
    corpus_words = tuple(w for p in nonempty_pages for w in p.words)
    alphabet = tuple(sorted(set("".join(corpus_words))))
    total_lines = sum(len(p.lines) for p in nonempty_pages)

    print(f"=== Independent Active-Vocabulary Recheck ({args.data.name}) ===")
    print(
        f"Pages (non-empty/total): {len(nonempty_pages)}/{len(pages)} | "
        f"Lines: {total_lines} | Words: {len(corpus_words)} | "
        f"Vocab: {len(set(corpus_words))} | Alphabet ({len(alphabet)}): {''.join(alphabet)}"
    )
    print(f"Lags: {list(LAGS)} | Seeds per grid point: {N_SEEDS}")

    # 1. Exactness self-check of fast metric vs brute force on the manuscript
    ms_page_words = [p.words for p in nonempty_pages]
    ms_eq, ms_ed1 = calc_page_lag_profiles(ms_page_words)
    bf_eq, bf_ed1 = calc_page_lag_profiles_bruteforce(ms_page_words)
    max_diff_eq = max(abs(ms_eq[d] - bf_eq[d]) for d in LAGS)
    max_diff_ed1 = max(abs(ms_ed1[d] - bf_ed1[d]) for d in LAGS)
    print(
        f"\n--- 0. Metric Exactness Self-Check (fast vs brute-force on manuscript) ---\n"
        f"max |diff_eq| = {max_diff_eq:.2e}, max |diff_ed1| = {max_diff_ed1:.2e}"
    )
    assert max_diff_eq < 1e-12 and max_diff_ed1 < 1e-12, "Fast metric mismatch!"

    # 2. Manuscript baseline & within-page shuffle control (5 seeds)
    shuf_eq_runs: list[dict[int, float]] = []
    shuf_ed1_runs: list[dict[int, float]] = []
    for s in SHUFFLE_SEEDS:
        rng = random.Random(s)
        shuf_pages: list[list[str]] = []
        for pw in ms_page_words:
            lst = list(pw)
            rng.shuffle(lst)
            shuf_pages.append(lst)
        req, red = calc_page_lag_profiles(shuf_pages)
        shuf_eq_runs.append(req)
        shuf_ed1_runs.append(red)

    shuf_eq_mean = {d: mean_std([r[d] for r in shuf_eq_runs])[0] for d in LAGS}
    shuf_ed1_mean = {d: mean_std([r[d] for r in shuf_ed1_runs])[0] for d in LAGS}
    shuf_eq_sd = {d: mean_std([r[d] for r in shuf_eq_runs])[1] for d in LAGS}
    shuf_ed1_sd = {d: mean_std([r[d] for r in shuf_ed1_runs])[1] for d in LAGS}

    print("\n--- 1. Manuscript Baseline & Within-Page Shuffle Control (5 seeds) ---")
    print("Series                       |  d=1   d=2   d=3   d=5  d=10  d=20  d=30")
    print(f"Voynich '='                  | {fmt_profile(ms_eq)}")
    print(f"Voynich '+/-1'               | {fmt_profile(ms_ed1)}")
    print(f"Shuffled in-page '='  (mean) | {fmt_profile(shuf_eq_mean)}")
    print(f"Shuffled in-page '='  (sd)   | {fmt_profile(shuf_eq_sd)}")
    print(f"Shuffled in-page '+/-1'(mean)| {fmt_profile(shuf_ed1_mean)}")
    print(f"Shuffled in-page '+/-1'(sd)  | {fmt_profile(shuf_ed1_sd)}")

    # 3. Full parameter grid (4 x 3 x 3 x 2 = 72 points, 5 seeds each)
    print("\n--- 2. Active-Vocabulary Parameter Grid (72 points x 5 seeds) ---")
    header = (
        "  c   S    T  eps | "
        "==:  d=1   d=2   d=3   d=5  d=10  d=20  d=30 | "
        "+-1: d=1   d=2   d=3   d=5  d=10  d=20  d=30 | "
        "d2>=d1  d1-d10  dec30  MATCH"
    )
    print(header)
    print("-" * len(header))

    matching_points: list[dict[str, object]] = []
    near_matches: list[dict[str, object]] = []
    c1_count = 0
    c2_count = 0
    c3_count = 0
    c23_count = 0

    grid_idx = 0
    for eps in GRID_EPS:
        for c in GRID_C:
            for s_size in GRID_S:
                for t_life in GRID_T:
                    grid_idx += 1
                    eq_runs: list[dict[int, float]] = []
                    ed1_runs: list[dict[int, float]] = []
                    seed_matches = 0
                    seed_c1 = 0
                    seed_c23 = 0

                    for k in range(N_SEEDS):
                        seed = 1000 * grid_idx + k + 1
                        gen_pages = generate_active_vocab_corpus(
                            nonempty_pages,
                            corpus_words,
                            alphabet,
                            c=c,
                            s_size=s_size,
                            t_life=t_life,
                            eps=eps,
                            seed=seed,
                        )
                        req, red = calc_page_lag_profiles(gen_pages)
                        eq_runs.append(req)
                        ed1_runs.append(red)

                        sc1 = req[2] >= req[1]
                        sc2 = (red[1] - red[10]) >= 0.1
                        sc3 = red[30] < red[10]
                        if sc1:
                            seed_c1 += 1
                        if sc2 and sc3:
                            seed_c23 += 1
                        if sc1 and sc2 and sc3:
                            seed_matches += 1

                    eq_m = {d: mean_std([r[d] for r in eq_runs])[0] for d in LAGS}
                    ed1_m = {d: mean_std([r[d] for r in ed1_runs])[0] for d in LAGS}
                    eq_sd = {d: mean_std([r[d] for r in eq_runs])[1] for d in LAGS}
                    ed1_sd = {d: mean_std([r[d] for r in ed1_runs])[1] for d in LAGS}

                    cond_eq = eq_m[2] >= eq_m[1]
                    diff_1_10 = ed1_m[1] - ed1_m[10]
                    cond_peak = diff_1_10 >= 0.1
                    cond_dec30 = ed1_m[30] < ed1_m[10]
                    cond_all = cond_eq and cond_peak and cond_dec30

                    if cond_eq:
                        c1_count += 1
                    if cond_peak:
                        c2_count += 1
                    if cond_dec30:
                        c3_count += 1
                    if cond_peak and cond_dec30:
                        c23_count += 1

                    row_str = (
                        f"{c:3.1f} {s_size:3d} {t_life:4d} {eps:4.1f} | "
                        f"    {fmt_profile(eq_m)} | "
                        f"    {fmt_profile(ed1_m)} | "
                        f"{'YES' if cond_eq else 'no ':6s}  "
                        f"{diff_1_10:+6.3f}  "
                        f"{'YES' if cond_dec30 else 'no ':5s}  "
                        f"{'MATCH' if cond_all else '-'}"
                    )
                    print(row_str)

                    info = {
                        "c": c,
                        "S": s_size,
                        "T": t_life,
                        "eps": eps,
                        "eq_m": eq_m,
                        "eq_sd": eq_sd,
                        "ed1_m": ed1_m,
                        "ed1_sd": ed1_sd,
                        "diff_1_10": diff_1_10,
                        "cond_eq": cond_eq,
                        "cond_peak": cond_peak,
                        "cond_dec30": cond_dec30,
                        "seed_c1": seed_c1,
                        "seed_c23": seed_c23,
                        "seed_matches": seed_matches,
                    }
                    if cond_all:
                        matching_points.append(info)
                    elif cond_peak and cond_dec30:
                        near_matches.append(info)

    print("\n--- 3. Criterion Summary Across All 72 Grid Points ---")
    print(f"C1 (= d=2 >= = d=1):                       {c1_count}/72")
    print(f"C2 (+/-1 d=1 - +/-1 d=10 >= 0.10):         {c2_count}/72")
    print(f"C3 (+/-1 d=30 < +/-1 d=10):                {c3_count}/72")
    print(f"C2 & C3 (+/-1 peak >= 0.10 & decay to 30): {c23_count}/72")
    print(f"ALL THREE (C1 & C2 & C3):                  {len(matching_points)}/72")

    if matching_points:
        print("\nPoints satisfying ALL THREE criteria (on 5-seed means):")
        for p in matching_points:
            eq_m, eq_sd = p["eq_m"], p["eq_sd"]
            ed1_m, ed1_sd = p["ed1_m"], p["ed1_sd"]
            print(
                f"  c={p['c']:.1f}, S={p['S']:2d}, T={p['T']:3d}, eps={p['eps']:.1f} | "
                f"= d1={eq_m[1]:.3f}+/-{eq_sd[1]:.3f}, d2={eq_m[2]:.3f}+/-{eq_sd[2]:.3f} | "
                f"+/-1 d1={ed1_m[1]:.3f}+/-{ed1_sd[1]:.3f}, d10={ed1_m[10]:.3f}+/-{ed1_sd[10]:.3f}, "
                f"d30={ed1_m[30]:.3f}+/-{ed1_sd[30]:.3f} (d1-d10={p['diff_1_10']:+.3f}) | "
                f"seeds: C1={p['seed_c1']}/5, C2&3={p['seed_c23']}/5, ALL={p['seed_matches']}/5"
            )
    else:
        print("\nPoints satisfying ALL THREE criteria (on 5-seed means): NONE (0/72).")

    if near_matches:
        print("\nPoints satisfying C2 & C3 (+/-1 peak >= 0.10 & decay to d=30) but NOT C1:")
        for p in near_matches:
            eq_m, eq_sd = p["eq_m"], p["eq_sd"]
            ed1_m, ed1_sd = p["ed1_m"], p["ed1_sd"]
            print(
                f"  c={p['c']:.1f}, S={p['S']:2d}, T={p['T']:3d}, eps={p['eps']:.1f} | "
                f"= d1={eq_m[1]:.3f}+/-{eq_sd[1]:.3f}, d2={eq_m[2]:.3f}+/-{eq_sd[2]:.3f} | "
                f"+/-1 d1={ed1_m[1]:.3f}+/-{ed1_sd[1]:.3f}, d10={ed1_m[10]:.3f}+/-{ed1_sd[10]:.3f}, "
                f"d30={ed1_m[30]:.3f}+/-{ed1_sd[30]:.3f} (d1-d10={p['diff_1_10']:+.3f}) | "
                f"seeds: C1={p['seed_c1']}/5, C2&3={p['seed_c23']}/5, ALL={p['seed_matches']}/5"
            )

    # 4. High-precision 30-seed stability check on all C2&C3 candidates + Sec. 27 reference points
    n_check = 30
    check_keys: list[tuple[float, int, int, float]] = []
    for p in matching_points + near_matches:
        key = (float(p["c"]), int(p["S"]), int(p["T"]), float(p["eps"]))
        if key not in check_keys:
            check_keys.append(key)
    for ref_key in ((0.3, 5, 100, 0.5), (0.3, 5, 300, 0.5)):
        if ref_key not in check_keys:
            check_keys.append(ref_key)

    print(f"\n--- 4. Post-Hoc Stability Check ({n_check} seeds) on Candidates & Sec. 27 Points ---")
    print(
        "  c   S    T  eps | = d1 +/-sd    = d2 +/-sd  (d2-d1) | "
        "+-1 d1  +-1 d10 +-1 d30 (d1-d10) | seeds C1  C2&3   ALL"
    )
    print("-" * 116)
    for idx_k, (c, s_size, t_life, eps) in enumerate(check_keys):
        eq_runs = []
        ed1_runs = []
        sc1 = 0
        sc23 = 0
        sall = 0
        for k in range(n_check):
            seed = 900000 + 1000 * idx_k + k + 1
            gp = generate_active_vocab_corpus(
                nonempty_pages,
                corpus_words,
                alphabet,
                c=c,
                s_size=s_size,
                t_life=t_life,
                eps=eps,
                seed=seed,
            )
            req, red = calc_page_lag_profiles(gp)
            eq_runs.append(req)
            ed1_runs.append(red)
            ok1 = req[2] >= req[1]
            ok23 = (red[1] - red[10] >= 0.1) and (red[30] < red[10])
            if ok1:
                sc1 += 1
            if ok23:
                sc23 += 1
            if ok1 and ok23:
                sall += 1
        m_eq1, sd_eq1 = mean_std([r[1] for r in eq_runs])
        m_eq2, sd_eq2 = mean_std([r[2] for r in eq_runs])
        m_ed1, _ = mean_std([r[1] for r in ed1_runs])
        m_ed10, _ = mean_std([r[10] for r in ed1_runs])
        m_ed30, _ = mean_std([r[30] for r in ed1_runs])
        print(
            f"{c:3.1f} {s_size:3d} {t_life:4d} {eps:4.1f} | "
            f"{m_eq1:5.3f}+/-{sd_eq1:5.3f} {m_eq2:5.3f}+/-{sd_eq2:5.3f} ({m_eq2 - m_eq1:+6.3f}) | "
            f"  {m_ed1:5.3f}   {m_ed10:5.3f}   {m_ed30:5.3f} ({m_ed1 - m_ed10:+6.3f}) | "
            f"{sc1:2d}/{n_check}  {sc23:2d}/{n_check}  {sall:2d}/{n_check}"
        )


if __name__ == "__main__":
    main()
