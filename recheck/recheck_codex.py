#!/usr/bin/env python3
"""Independent, standard-library recheck of five numbers from the Codex explorations of 13-14 December 2026
(findings section 149).

Run from the project root:
    python3 -I recheck/recheck_codex.py
No files under scripts/ or under the Codex folders are imported. Inputs: data/pages.json (ZL3b) and, for
the fold of each page only, data/heldout-codes-2026-12-13/split.json; the split is checked here to keep
whole bifolia together and is rebuilt from the page metadata with the rule Codex describes.

Numbers checked (Codex value in brackets):
 1. equal neighbouring words in a line and the exact expectation under shuffling each line (283 / 282.12);
 2. pairs one sign apart, per 1000 pairs of tokens on the same page and on other pages of the same
    language (20.71 / 15.65, ratio 1.3235);
 3. share of inner words absent from the vocabulary of the two other folds (12.787 %), and share of inner
    words of lines after the first already seen on the page (35.695 %);
 4. local_forms: triples X - Y - X' around a new form Y, matches on the left and right against the exact
    expectation within the page (7890 triples, 3006 centres, left 58 / 42.75, right 64 / 52.15);
 5. the junction: mutual information of last sign -> next first sign inside lines and across line breaks
    within a paragraph (the project's 0.18 bit and about 5 % across the break).
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]


def bad(w):
    return "?" in w or "*" in w


def load():
    """Paragraph lines (locus P) of languages A and B, unreadable words dropped, empty lines dropped.
    Uncertain spaces (',') separate words, as in the project's default reading."""
    pages = []
    for row in json.loads((ROOT / "data/pages.json").read_text(encoding="utf-8")):
        m = row["meta"]
        lines, starts = [], []
        for l in row["lines"]:
            if not l["loc"].startswith("P"):
                continue
            ws = [w for w in re.split(r"[.,]+", l["raw"]) if w and not bad(w)]
            if not ws:
                continue
            lines.append(ws)
            starts.append(l.get("type", "") in ("@", "*"))
        if m.get("L") in ("A", "B") and lines:
            pages.append(dict(page=row["page"], lang=m["L"], sheet=(m.get("Q"), m.get("B")),
                              lines=lines, starts=starts))
    return pages


def folds(pages):
    """Rebuild the split: per language, bifolia sorted by word count (desc), dealt 0,1,2,2,1,0 (A) or
    2,1,0,0,1,2 (B). Compared with Codex's split.json."""
    size = Counter()
    for p in pages:
        size[p["sheet"], p["lang"]] += sum(map(len, p["lines"]))
    out = {}
    for lang, snake in (("A", (0, 1, 2, 2, 1, 0)), ("B", (2, 1, 0, 0, 1, 2))):
        keys = sorted([s for s, g in size if g == lang], key=lambda s: (-size[s, lang], s))
        for i, s in enumerate(keys):
            out[s] = snake[i % 6]
    return out


def ed1(a, b):
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def near(a, b):
    return len(a) >= 3 and len(b) >= 3 and ed1(a, b)


def check_repeats(pages):
    hits = edges = 0
    mu = 0.0
    for p in pages:
        for line in p["lines"]:
            n = len(line)
            edges += n - 1
            hits += sum(a == b for a, b in zip(line, line[1:]))
            if n >= 2:
                mu += sum(f * (f - 1) for f in Counter(line).values()) / n
    return dict(adjacent=edges, copies=hits, expected=mu, per1000=1000 * hits / edges)


def neighbours(types):
    types = sorted(t for t in types if len(t) >= 3)
    bins = defaultdict(list)
    for t in types:
        for i in range(len(t)):
            bins[i, t[:i] + t[i + 1:]].append(t)   # substitution at i
    tset = set(types)
    pairs = set()
    for group in bins.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                pairs.add((min(a, b), max(a, b)))
    for t in types:                                 # insertion / deletion
        for i in range(len(t)):
            s = t[:i] + t[i + 1:]
            if s in tset:
                pairs.add((min(s, t), max(s, t)))
    assert all(near(a, b) for a, b in pairs)
    return pairs


def check_pairs(pages):
    allw = Counter(w for p in pages for l in p["lines"] for w in l)
    pairs = neighbours(allw)
    adj = defaultdict(list)
    for a, b in pairs:
        adj[a].append(b)
    same_hits = same_tot = 0
    lang_bag = defaultdict(Counter)
    for p in pages:
        bag = Counter(w for l in p["lines"] for w in l)
        lang_bag[p["lang"]].update(bag)
        same_tot += math.comb(sum(bag.values()), 2)
        same_hits += sum(n * bag[b] for a, n in bag.items() for b in adj.get(a, ()) if b in bag)
    all_hits = all_tot = 0
    for bag in lang_bag.values():
        all_tot += math.comb(sum(bag.values()), 2)
        all_hits += sum(n * bag[b] for a, n in bag.items() for b in adj.get(a, ()) if b in bag)
    oh, ot = all_hits - same_hits, all_tot - same_tot
    return dict(same=1000 * same_hits / same_tot, other=1000 * oh / ot,
                ratio=(same_hits / same_tot) / (oh / ot))


def check_unknown(pages, fold):
    vocab = {f: set() for f in range(3)}
    for p in pages:
        vocab[fold[p["sheet"]]].update(w for l in p["lines"] for w in l)
    target = unknown = after = seen_n = 0
    for p in pages:
        f = fold[p["sheet"]]
        known = set().union(*(vocab[g] for g in range(3) if g != f))
        seen = set()
        for j, line in enumerate(p["lines"]):
            mid = line[1:-1]
            target += len(mid)
            unknown += sum(w not in known for w in mid)
            if j:
                after += len(mid)
                seen_n += sum(w in seen for w in mid)
            seen.update(line)
    return dict(target=target, unknown=100 * unknown / target, seen=100 * seen_n / after)


def check_local(pages, fold):
    counts = {f: Counter() for f in range(3)}
    for p in pages:
        counts[fold[p["sheet"]]].update(w for l in p["lines"] for w in l)
    N = L = R = 0
    EL = ER = 0.0
    centres = set()
    for p in pages:
        f = fold[p["sheet"]]
        ref = counts[(f + 1) % 3] + counts[(f + 2) % 3]
        words, source, target = [], set(), []
        for line in p["lines"]:
            for t, w in enumerate(line):
                i = len(words)
                words.append(w)
                if len(w) < 3 or not 0 < t < len(line) - 1:
                    continue
                if ref[w] >= 1:
                    source.add(i)
                else:
                    target.append(i)
        group = defaultdict(list)
        for i in source:
            group[words[i][0], words[i][-1]].append(words[i])

        def mean(j, y):
            g = group[words[j][0], words[j][-1]]
            return sum(near(y, x) for x in g) / len(g)

        for i in target:
            y = words[i]
            for d in range(1, min(i + 1, len(words) - i, 9)):
                a, b = i - d, i + d
                if a not in source or b not in source:
                    continue
                N += 1
                centres.add((p["page"], i))
                L += near(y, words[a])
                R += near(y, words[b])
                EL += mean(a, y)
                ER += mean(b, y)
    l, r = 1000 * (L - EL) / N, 1000 * (R - ER) / N
    return dict(triples=N, centres=len(centres), left=L, null_left=EL, right=R, null_right=ER,
                S=(l + r) / 2, D=l - r)


def mi(pairs):
    pairs = list(pairs)
    n = len(pairs)
    c, a, b = Counter(pairs), Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    return sum(v / n * math.log2(v * n / (a[x] * b[y])) for (x, y), v in c.items()), n


def check_junction(pages, shuffles=200, seed=149):
    """Plug-in MI minus the mean MI after shuffling the second signs (the project's correction)."""
    import random
    inside = [(u[-1], v[0]) for p in pages for l in p["lines"] for u, v in zip(l, l[1:])]
    across = []
    for p in pages:
        for j in range(1, len(p["lines"])):
            if not p["starts"][j]:
                across.append((p["lines"][j - 1][-1][-1], p["lines"][j][0][0]))
    rng = random.Random(seed)
    out = {}
    for name, pairs in (("inside", inside), ("across", across)):
        raw, n = mi(pairs)
        xs, ys = [x for x, _ in pairs], [y for _, y in pairs]
        null = []
        for _ in range(shuffles):
            rng.shuffle(ys)
            null.append(mi(zip(xs, ys))[0])
        out[name] = dict(raw=raw, n=n, null=sum(null) / len(null), net=raw - sum(null) / len(null))
    return out


def main():
    pages = load()
    nwords = sum(len(l) for p in pages for l in p["lines"])
    nlines = sum(len(p["lines"]) for p in pages)
    print(f"ZL3b, paragraph lines of A and B: {len(pages)} pages, {nlines} lines, {nwords} words"
          f" (Codex: 197, 4035, 34309)")

    fold = folds(pages)
    split = json.loads((ROOT / "data/heldout-codes-2026-12-13/split.json").read_text(encoding="utf-8"))
    theirs = {s["page"]: s["fold"] for s in split}
    mine = {p["page"]: fold[p["sheet"]] for p in pages}
    same = sum(theirs.get(k) == v for k, v in mine.items())
    print(f"split: {len(fold)} bifolia; rebuilt fold equals split.json on {same} of {len(mine)} pages")
    per_sheet = defaultdict(set)
    for k, v in theirs.items():
        per_sheet[next(p["sheet"] for p in pages if p["page"] == k)].add(v)
    print(f"split.json keeps every bifolium in one fold: {all(len(v) == 1 for v in per_sheet.values())}")

    r = check_repeats(pages)
    print(f"\n1. equal neighbours in a line: {r['copies']} of {r['adjacent']} pairs"
          f" ({r['per1000']:.2f} per 1000); expected under shuffling each line {r['expected']:.2f}"
          f"  [Codex 283 / 282.12]")

    r = check_pairs(pages)
    print(f"2. pairs one sign apart per 1000: same page {r['same']:.3f}, other pages of the language"
          f" {r['other']:.3f}, ratio {r['ratio']:.4f}  [Codex 20.715 / 15.651 / 1.3235]")

    r = check_unknown(pages, fold)
    print(f"3. inner words: {r['target']}; absent from the two other folds {r['unknown']:.3f} %;"
          f" seen earlier on the page (lines after the first) {r['seen']:.3f} %  [Codex 12.787 / 35.695]")

    r = check_local(pages, fold)
    print(f"4. local_forms: {r['triples']} triples, {r['centres']} centres; left {r['left']} / {r['null_left']:.2f},"
          f" right {r['right']} / {r['null_right']:.2f}; S {r['S']:+.2f}, D {r['D']:+.2f}"
          f"  [Codex 7890, 3006; 58 / 42.75, 64 / 52.15; S +1.72, D +0.43]")

    r = check_junction(pages)
    i, x = r["inside"], r["across"]
    print(f"5. junction MI, bits (plug-in minus mean of 200 shuffles): inside lines {i['net']:.4f}"
          f" (raw {i['raw']:.4f}, n {i['n']}); across a line break in a paragraph {x['net']:.4f}"
          f" (raw {x['raw']:.4f}, n {x['n']}); share across {x['net'] / i['net']:.2f}"
          f"  [project: 0.18 bit, about 5 % across]")


if __name__ == "__main__":
    main()
