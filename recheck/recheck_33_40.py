#!/usr/bin/env python3
"""Independent, standard-library audit of findings sections 33–40.

Run from any directory with: python3 -I recheck/recheck_33_40.py
This file reads only the documented data files and docs/findings.md.
"""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import hashlib
import json
import math
import random
import re
import statistics
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SEED = 3340
PERMUTATIONS = 200
PCA_PERMUTATIONS = 30
WORD_RE = re.compile(r"[a-z']+\Z")


def words_from_page(page):
    return [
        word for line in page["lines"] if line.get("loc", "").startswith("P")
        for word in line.get("words", []) if WORD_RE.fullmatch(word)
    ]


def read_pages():
    pages = json.loads((ROOT / "data/pages.json").read_text(encoding="utf-8"))
    for i, page in enumerate(pages):
        page["_index"] = i
        page["_tokens"] = words_from_page(page)
        m = re.fullmatch(r"f(\d+)([rv])(\d+)?", page["page"])
        page["_folio_num"] = int(m.group(1)) if m else None
        page["_folio"] = (int(m.group(1)), m.group(3) or "") if m else None
        page["_side"] = m.group(2) if m else None
        page["_layer"] = (page["meta"].get("I"), page["meta"].get("L"))
    return pages


class Stratum:
    def __init__(self, layer, pages, transform=lambda x: x):
        self.layer = layer
        self.pages = pages
        self.names = [p["page"] for p in pages]
        self.tokens = [[transform(w) for w in p["_tokens"]] for p in pages]
        self.n = [len(row) for row in self.tokens]
        self.N = sum(self.n)
        self.T = len(self.pages)
        self.p = [n / self.N for n in self.n]
        self.sp2 = sum(x*x for x in self.p)
        self.Y = defaultdict(lambda: [0] * self.T)
        for i, row in enumerate(self.tokens):
            for word in row:
                self.Y[word][i] += 1
        self.C = {word: sum(counts) for word, counts in self.Y.items()}


def build_strata(pages, transform=lambda x: x):
    grouped = defaultdict(list)
    for page in pages:
        if page["_layer"][1] is not None and len(page["_tokens"]) >= 50:
            grouped[page["_layer"]].append(page)
    return [Stratum(layer, ps, transform) for layer, ps in grouped.items() if len(ps) >= 2]


def g1_pair(stratum, unit, pair_indices):
    counts = stratum.Y.get(unit)
    total = stratum.C.get(unit, 0)
    if counts is None or total < 2:
        return 0.0, 0.0
    N, p = stratum.N, stratum.p
    residual = [counts[i] - total * p[i] for i in range(stratum.T)]
    B = D = 0.0
    correction = (N - total) / (N - 1) if N > 1 else 0
    for i, j in pair_indices:
        B += residual[i] * residual[j] + total * p[i] * p[j] * correction
        D += total * (total - 1) * p[i] * p[j]
    return B, D


def g1_pair_profile(stratum, units, pair_indices):
    B = D = 0.0
    for unit in units:
        b, d = g1_pair(stratum, unit, pair_indices)
        B += b
        D += d
    return B / D if D else 0.0


def category_pairs(strata):
    result = []
    for s in strata:
        categories = defaultdict(list)
        pages = s.pages
        for i, a in enumerate(pages):
            ma = a["meta"]
            fa, sa = a["_folio"], a["_side"]
            for j in range(i + 1, len(pages)):
                b = pages[j]
                mb = b["meta"]
                if ma.get("Q") != mb.get("Q"):
                    continue
                fb, sb = b["_folio"], b["_side"]
                if fa is not None and fa == fb:
                    kind = "leaf"
                elif (sa == "v" and sb == "r" and a.get("_folio_num") is not None
                      and b.get("_folio_num") == a["_folio_num"] + 1):
                    kind = "spread"
                elif ma.get("B") is not None and ma.get("B") == mb.get("B"):
                    kind = "same-side" if sa != sb else "opposite-side"
                else:
                    kind = "quire"
                categories[kind].append((i, j))
        result.append((s, categories))
    return result


def class_g1(pair_data, units, kind):
    values = []
    for unit in units:
        B = D = 0.0
        for s, categories in pair_data:
            b, d = g1_pair(s, unit, categories.get(kind, ()))
            B += b
            D += d
        if D:
            values.append(B / D)
    return statistics.median(values) if values else float("nan")


def top_units(strata, limit=31):
    counts = Counter()
    for s in strata:
        counts.update(s.C)
    return [w for w, _ in counts.most_common(limit)]


def choice_class_g1(strata, pair_data, kind):
    observed = defaultdict(lambda: [0.0, 0.0])
    for s, categories in pair_data:
        family_totals = defaultdict(int)
        forms = defaultdict(list)
        for word, count in s.C.items():
            base = family(word)
            family_totals[base] += count
            forms[base].append(word)
        for base, words in forms.items():
            eligible = [w for w in words if s.C[w] >= 50]
            if len(eligible) < 2:
                continue
            total = family_totals[base]
            for word in eligible:
                pi = s.C[word] / total
                if pi <= 0 or pi >= 1:
                    continue
                den = 0.0
                num = 0.0
                for i, j in categories.get(kind, ()):
                    nf_i = sum(s.Y[w][i] for w in words)
                    nf_j = sum(s.Y[w][j] for w in words)
                    e_i = s.Y[word][i] - nf_i * pi
                    e_j = s.Y[word][j] - nf_j * pi
                    num += e_i * e_j
                    den += nf_i * nf_j * pi * (1 - pi)
                if den:
                    observed[word][0] += num
                    observed[word][1] += den
    vals = [n / d for n, d in observed.values() if d]
    return statistics.median(vals) if vals else float("nan")


def exact_sections_33_36(pages):
    strata = build_strata(pages)
    pair_data = category_pairs(strata)
    for _, categories in pair_data:
        categories["bifolium"] = categories.get("same-side", []) + categories.get("opposite-side", [])
    units = top_units(strata)
    print("S33 exact g1 (31 common words; pair counts and median by word)")
    for kind in ("leaf", "same-side", "opposite-side", "spread", "quire"):
        n = sum(len(c.get(kind, ())) for _, c in pair_data)
        score = class_g1(pair_data, units, kind)
        print(f"  {kind}: pairs={n} g1={score:+.4f}")
    one_side, other_side = class_g1(pair_data, units, "same-side"), class_g1(pair_data, units, "opposite-side")
    print(f"  same-side minus opposite-side={one_side-other_side:+.4f}")
    print("S34 exact g1 (double-leaf minus same-quire control)")
    for name, subset in (
        ("bath+recipes Q=M,T", [p for p in pages if p["meta"].get("Q") in ("M", "T")]),
        ("herbarium", [p for p in pages if p["meta"].get("I") == "H" and p["meta"].get("L") in ("A", "B")]),
        ("herbarium hand 1", [p for p in pages if p["meta"].get("I") == "H"
                              and p["meta"].get("L") in ("A", "B") and p["meta"].get("H") == "1"]),
    ):
        ss = build_strata(subset)
        pp = category_pairs(ss)
        for _, categories in pp:
            categories["bifolium"] = categories.get("same-side", []) + categories.get("opposite-side", [])
        ww = top_units(ss)
        bif = class_g1(pp, ww, "bifolium")
        control = class_g1(pp, ww, "quire")
        print(f"  {name}: pages={sum(len(s.pages) for s in ss)} double-leaf={bif:+.4f} "
              f"quire={control:+.4f} difference={bif-control:+.4f}")
    family_strata = build_strata(pages, family)
    family_pairs = category_pairs(family_strata)
    for _, categories in family_pairs:
        categories["bifolium"] = categories.get("same-side", []) + categories.get("opposite-side", [])
    family_units = top_units(family_strata)
    print("S36 exact g1 narrow-family frequency and within-family choice")
    for kind in ("leaf", "same-side", "opposite-side", "bifolium", "spread", "quire"):
        n = sum(len(c.get(kind, ())) for _, c in family_pairs)
        rate = class_g1(family_pairs, family_units, kind)
        choice = choice_class_g1(strata, pair_data, kind)
        print(f"  {kind}: pairs={n} family={rate:+.4f} choice={choice:+.4f}")


def family(word):
    """Canonicalize the narrow section-36 spelling families."""
    word = re.sub(r"^q", "", word)
    word = re.sub(r"c(?:kh|th|ph|fh)", "C", word)
    word = word.replace("sh", "C")
    word = re.sub(r"[tpf]", "k", word)
    word = re.sub(r"e{2,}", "e", word)
    return word


def feature_pairs(pages):
    by_quire_bifolium = defaultdict(list)
    by_quire_folio = defaultdict(list)
    for page in pages:
        meta = page["meta"]
        if page["_folio"] is None:
            continue
        q, b = meta.get("Q"), meta.get("B")
        by_quire_folio[(q, page["_folio"])].append(page)
        if q is not None and b is not None:
            by_quire_bifolium[(q, b)].append(page)

    labels = {}
    for group in by_quire_folio.values():
        if len(group) == 2:
            labels[frozenset(p["_index"] for p in group)] = "leaf"
    for group in by_quire_bifolium.values():
        for a, b in combinations(group, 2):
            key = frozenset((a["_index"], b["_index"]))
            if key not in labels:
                labels[key] = "bifolium-same" if a["_side"] == b["_side"] else "bifolium-opposite"

    # A current spread is the verso of a folio and the recto of the next one.
    for i, a in enumerate(pages[:-1]):
        b = pages[i + 1]
        if (a["_side"], b["_side"]) == ("v", "r") and a["meta"].get("Q") == b["meta"].get("Q"):
            key = frozenset((a["_index"], b["_index"]))
            labels.setdefault(key, "spread")

    pairs = []
    for i, a in enumerate(pages):
        if a["_folio"] is None or a["meta"].get("Q") is None:
            continue
        for b in pages[i + 1:]:
            if b["meta"].get("Q") != a["meta"].get("Q") or b["_layer"] != a["_layer"]:
                continue
            key = frozenset((a["_index"], b["_index"]))
            pairs.append((a, b, labels.get(key, "quire")))
    return pairs


def pearson(xs, ys):
    if len(xs) < 2:
        return 0.0
    mx, my = statistics.mean(xs), statistics.mean(ys)
    dx, dy = [x - mx for x in xs], [y - my for y in ys]
    den = math.sqrt(sum(x * x for x in dx) * sum(y * y for y in dy))
    return sum(x * y for x, y in zip(dx, dy)) / den if den else 0.0


def top_by_layer(pages, transform=lambda x: x, limit=31):
    totals = defaultdict(Counter)
    for page in pages:
        if page["_layer"][1] is None:
            continue
        totals[page["_layer"]].update(transform(w) for w in page["_tokens"])
    return {layer: [w for w, _ in counts.most_common(limit)] for layer, counts in totals.items()}


def pair_profile(pair, vocab_by_layer, transform=lambda x: x):
    a, b, _ = pair
    vocab = vocab_by_layer.get(a["_layer"], [])
    ca, cb = Counter(map(transform, a["_tokens"])), Counter(map(transform, b["_tokens"]))
    xa = [ca[w] / max(1, len(a["_tokens"])) for w in vocab]
    xb = [cb[w] / max(1, len(b["_tokens"])) for w in vocab]
    return pearson(xa, xb)


def pair_summary(pairs, pages, vocab_by_layer, label):
    selected = [(a, b, kind) for a, b, kind in pairs
                if label(a, b, kind)]
    result = defaultdict(list)
    for pair in selected:
        result[pair[2]].append(pair_profile(pair, vocab_by_layer))
    return {k: (len(v), statistics.mean(v) if v else 0.0) for k, v in result.items()}


def family_choice_score(a, b, layer, variant_pages, family_counts, variants):
    scores = []
    for base, forms in variants[layer].items():
        if len(forms) < 2 or sum(forms.values()) < 50:
            continue
        for variant, total in forms.items():
            if total < 50:
                continue
            pi = total / sum(forms.values())
            fa = family_counts[layer, base]
            na, nb = fa[a["_index"]], fa[b["_index"]]
            va = variant_pages[layer, base, variant][a["_index"]]
            vb = variant_pages[layer, base, variant][b["_index"]]
            den = na * nb * pi * (1 - pi)
            if den > 0:
                scores.append(((va - na * pi) * (vb - nb * pi)) / den)
    return statistics.median(scores) if scores else 0.0


def get_variant_data(pages):
    totals = defaultdict(Counter)
    family_pages = defaultdict(Counter)
    variant_pages = defaultdict(Counter)
    variants = defaultdict(lambda: defaultdict(Counter))
    for page in pages:
        layer = page["_layer"]
        if layer[1] is None:
            continue
        local = Counter(page["_tokens"])
        for word, count in local.items():
            base = family(word)
            totals[layer][base] += count
            family_pages[layer, base][page["_index"]] += count
            variant_pages[layer, base, word][page["_index"]] += count
            variants[layer][base][word] += count
    return totals, family_pages, variant_pages, variants


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def eigenvalues(matrix):
    a = [row[:] for row in matrix]
    n = len(a)
    for _ in range(max(1, 5 * n * n)):
        p, q, largest = 0, 0, 0.0
        for i in range(n):
            for j in range(i + 1, n):
                if abs(a[i][j]) > largest:
                    p, q, largest = i, j, abs(a[i][j])
        if largest < 1e-10:
            break
        angle = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p])
        c, s = math.cos(angle), math.sin(angle)
        app, aqq, apq = a[p][p], a[q][q], a[p][q]
        a[p][p] = c*c*app - 2*s*c*apq + s*s*aqq
        a[q][q] = s*s*app + 2*s*c*apq + c*c*aqq
        a[p][q] = a[q][p] = 0.0
        for k in range(n):
            if k not in (p, q):
                akp, akq = a[k][p], a[k][q]
                a[k][p] = a[p][k] = c*akp - s*akq
                a[k][q] = a[q][k] = s*akp + c*akq
    return sorted((a[i][i] for i in range(n)), reverse=True)


def covariance(rows):
    if not rows:
        return []
    n, m = len(rows), len(rows[0])
    means = [sum(row[j] for row in rows) / n for j in range(m)]
    return [[sum((r[i]-means[i]) * (r[j]-means[j]) for r in rows) / max(1, n-1)
             for j in range(m)] for i in range(m)]


def section_33_36(pages, pairs):
    vocab = top_by_layer(pages)
    relation = defaultdict(list)
    for pair in pairs:
        relation[pair[2]].append(pair_profile(pair, vocab))
    print("S33 page-pair rate-profile Pearson proxy (pairs, mean)")
    for kind in ("leaf", "bifolium-same", "bifolium-opposite", "spread", "quire"):
        vals = relation[kind]
        print(f"  {kind}: {len(vals)}, {statistics.mean(vals):+.4f}" if vals else f"  {kind}: 0, n/a")
    same = relation["bifolium-same"]
    opposite = relation["bifolium-opposite"]
    if same and opposite:
        print(f"  same-side minus opposite-side: {statistics.mean(same)-statistics.mean(opposite):+.4f}")
    no_plant = [p for p in pages if p["meta"].get("Q") in ("M", "T")]
    herb = [p for p in pages if p["meta"].get("I") == "H" and p["meta"].get("L") in ("A", "B")]
    print("S34 strata (raw rate-profile means, subset pairs)")
    for name, subset in (("bath+recipes Q=M,T", no_plant), ("herbarium", herb),
                         ("herbarium hand 1", [p for p in herb if p["meta"].get("H") == "1"])):
        ids = {p["_index"] for p in subset}
        by = defaultdict(list)
        for a, b, kind in pairs:
            if a["_index"] in ids and b["_index"] in ids and kind in ("leaf", "bifolium-same", "bifolium-opposite", "spread", "quire"):
                by[kind].append(pair_profile((a, b, kind), vocab))
        mean = lambda k: statistics.mean(by[k]) if by[k] else 0.0
        bif = by["bifolium-same"] + by["bifolium-opposite"]
        print(f"  {name}: pages={len(subset)}, bifolium={statistics.mean(bif) if bif else 0:+.4f}, "
              f"quire={mean('quire'):+.4f}, spread={mean('spread'):+.4f}")

    drawings = json.loads((ROOT / "data/drawings_gr.json").read_text(encoding="utf-8"))
    feature = {k: set(v) for k, v in drawings.items()}
    d_by = defaultdict(list)
    for a, b, kind in pairs:
        if a["page"] in feature and b["page"] in feature and feature[a["page"]] and feature[b["page"]]:
            d_by[kind].append(jaccard(feature[a["page"]], feature[b["page"]]))
    print("S35 drawing-feature Jaccard (pages with nonempty annotations; mean)")
    for kind in ("leaf", "bifolium-same", "bifolium-opposite", "spread", "quire"):
        vals = d_by[kind]
        print(f"  {kind}: {len(vals)}, {statistics.mean(vals):.4f}" if vals else f"  {kind}: 0, n/a")
    print(f"  annotated pages: {sum(bool(v) for v in feature.values())}; keys: {len(feature)}")

    totals, family_pages, variant_pages, variants = get_variant_data(pages)
    freq_layer = defaultdict(list)
    selected = {}
    for layer, counter in totals.items():
        selected[layer] = [f for f, _ in counter.most_common(31)]
    family_vocab = top_by_layer(pages, family)
    for a, b, kind in pairs:
        freq_layer[kind].append(pair_profile((a, b, kind), family_vocab, family))
    print("S36 narrow-family scores (custom rate-profile proxy, mean by pair class)")
    for kind in ("leaf", "bifolium-same", "bifolium-opposite", "spread", "quire"):
        values = freq_layer[kind]
        print(f"  family frequency {kind}: {len(values)}, {statistics.mean(values):+.4f}" if values else f"  family frequency {kind}: 0, n/a")
    choice_by = defaultdict(list)
    for a, b, kind in pairs:
        choice_by[kind].append(family_choice_score(
            a, b, a["_layer"], variant_pages, family_pages, variants))
    for kind in ("leaf", "bifolium-same", "bifolium-opposite", "spread", "quire"):
        vals = choice_by[kind]
        print(f"  within-family choice {kind}: {len(vals)}, {statistics.mean(vals):+.4f}" if vals else f"  within-family choice {kind}: 0, n/a")
    return totals, family_pages, variant_pages, variants, selected


def section_37(pages, *_):
    strata = build_strata(pages, family)
    bases = top_units(strata, 31)
    grouped = defaultdict(Counter)
    totals = defaultdict(Counter)
    for s in strata:
        for word, count in s.C.items():
            totals[s.layer][word] += count
        for i, page in enumerate(s.pages):
            if page["meta"].get("B") is not None:
                key = (s.layer, page["meta"].get("Q"), page["meta"].get("B"))
                for word, count in Counter(s.tokens[i]).items():
                    grouped[key][word] += count

    def make_rows(counts):
        rows = []
        keys = []
        for key, values in sorted(counts.items()):
            layer = key[0]
            n = sum(values.values())
            total = sum(totals[layer].values())
            rows.append([(values[base] - n * totals[layer][base] / max(1, total))
                         / math.sqrt(max(n * totals[layer][base] / max(1, total), 1e-9))
                         for base in bases])
            keys.append((key, n))
        return rows, keys

    rows, keys = make_rows(grouped)
    eig = eigenvalues(covariance(rows)) if rows else []
    excess = [max(0.0, value - 1.0) for value in eig]
    share = sum(excess[:2]) / sum(excess) if sum(excess) else 0.0
    rng = random.Random(SEED)
    null_shares = []
    for _ in range(PCA_PERMUTATIONS):
        permuted = defaultdict(Counter)
        by_layer = defaultdict(list)
        for (layer, q, b), values in grouped.items():
            by_layer[layer].append(((layer, q, b), list(values.elements())))
        for layer, units in by_layer.items():
            flat = [word for _, values in units for word in values]
            rng.shuffle(flat)
            cursor = 0
            for key, original in units:
                permuted[key].update(flat[cursor:cursor + len(original)])
                cursor += len(original)
        null_rows, _ = make_rows(permuted)
        null_eig = eigenvalues(covariance(null_rows))
        null_excess = [max(0.0, value - 1.0) for value in null_eig]
        null_shares.append(sum(null_excess[:2]) / sum(null_excess) if sum(null_excess) else 0.0)
    threshold = sorted(null_shares)[int(.95 * (len(null_shares) - 1))] if null_shares else 0.0
    print(f"S37 units={len(rows)} families={len(bases)} eigen1-4="
          + ",".join(f"{x:.3f}" for x in eig[:4])
          + f" excess-share-first2={share:.3f} null95={threshold:.3f}")
    if eig and rows:
        matrix = covariance(rows)
        vector = [1 / math.sqrt(len(bases))] * len(bases)
        for _ in range(150):
            nxt = [sum(matrix[i][j] * vector[j] for j in range(len(bases))) for i in range(len(bases))]
            norm = math.sqrt(sum(x*x for x in nxt)) or 1
            vector = [x / norm for x in nxt]
        rank = sorted(zip(vector, bases), reverse=True)
        print("  PC1 high:", " ".join(f"{b}:{v:+.3f}" for v, b in rank[:6]))
        print("  PC1 low: ", " ".join(f"{b}:{v:+.3f}" for v, b in rank[-6:]))
        fa = Counter()
        fb = Counter()
        na = nb = 0
        for s in strata:
            if s.layer == ("H", "A"):
                fa.update(s.C); na += s.N
            elif s.layer == ("H", "B"):
                fb.update(s.C); nb += s.N
        axis = [math.log((fb[w] + .5) / max(.5, nb) / ((fa[w] + .5) / max(.5, na)))
                for w in bases]
        print(f"  |PC1, herbarium A/B axis|={abs(pearson(vector, axis)):.3f}")


def solve_linear(matrix, rhs):
    a = [row[:] + [value] for row, value in zip(matrix, rhs)]
    n = len(rhs)
    for i in range(n):
        pivot = max(range(i, n), key=lambda r: abs(a[r][i]))
        if abs(a[pivot][i]) < 1e-12:
            return [0.0] * n
        a[i], a[pivot] = a[pivot], a[i]
        scale = a[i][i]
        a[i] = [x / scale for x in a[i]]
        for j in range(n):
            if j != i:
                scale = a[j][i]
                a[j] = [x - scale * y for x, y in zip(a[j], a[i])]
    return [a[i][-1] for i in range(n)]


def ols(rows, columns):
    if not rows:
        return []
    x = [[1.0] + [row[i] for i in columns] for row in rows]
    y = [row[0] for row in rows]
    xtx = [[sum(a[i] * a[j] for a in x) for j in range(len(x[0]))]
           for i in range(len(x[0]))]
    xty = [sum(a[i] * b for a, b in zip(x, y)) for i in range(len(x[0]))]
    return solve_linear(xtx, xty)


def section_35(pages):
    drawings = json.loads((ROOT / "data/drawings_gr.json").read_text(encoding="utf-8"))
    features = {key: set(value) for key, value in drawings.items()}
    herbarium = [p for p in pages if p["meta"].get("I") == "H"
                 and p["meta"].get("L") in ("A", "B")]
    strata = build_strata(herbarium)
    pair_data = category_pairs(strata)
    words = top_units(strata)
    rows = []
    drawing_by_class = defaultdict(list)
    for s, categories in pair_data:
        for kind, pairs in categories.items():
            for i, j in pairs:
                a, b = s.pages[i], s.pages[j]
                if a["page"] not in features or b["page"] not in features:
                    continue
                score = g1_pair_profile(s, words, [(i, j)])
                draw = jaccard(features[a["page"]], features[b["page"]])
                rows.append((score,
                             kind in ("same-side", "opposite-side"),
                             kind == "leaf", kind == "spread", draw))
                drawing_by_class[kind].append(draw)
    print("S35 drawing Jaccard (all annotated pages, including empty feature lists)")
    for kind in ("leaf", "same-side", "opposite-side", "spread", "quire"):
        vals = drawing_by_class[kind]
        print(f"  {kind}: pairs={len(vals)} mean={statistics.mean(vals):.4f}" if vals else f"  {kind}: pairs=0")
    without_draw = ols(rows, (1, 2, 3))
    with_draw = ols(rows, (1, 2, 3, 4))
    print(f"  word-similarity pairs={len(rows)} beta-bifolium without/with drawing="
          f"{without_draw[1]:+.4f}/{with_draw[1]:+.4f} beta-drawing={with_draw[4]:+.4f}")


def read_timm(seed):
    path = ROOT / f"data/gibberish/timm_4200_s{seed}.txt"
    lines = [line.split() for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    pages = []
    for start in range(0, min(len(lines), 144 * 29), 29):
        tokens = [w for line in lines[start:start + 29] for w in line if WORD_RE.fullmatch(w)]
        pages.append({"page": str(len(pages)), "_tokens": tokens})
    return pages, path


def section_38():
    print("S38 Timm family g1 (4 generated pages per bifolium, 16 per quire)")
    for seed in (19, 55, 7):
        pages, path = read_timm(seed)
        for i, page in enumerate(pages):
            page["_index"] = i
            page["_layer"] = ("Timm", str(seed))
            page["meta"] = {"Q": i // 16, "B": (i // 4) % 4}
            page["_folio"] = (i // 4) * 2 + (i % 4) // 2
            page["_side"] = "r" if i % 2 == 0 else "v"
        strata = build_strata(pages, family)
        if not strata:
            print(f"  seed={seed}: no usable pages")
            continue
        s = strata[0]
        cats = defaultdict(list)
        for i, a in enumerate(pages):
            for j in range(i + 1, len(pages)):
                b = pages[j]
                if a["meta"]["Q"] != b["meta"]["Q"]:
                    continue
                bif_a, bif_b = a["meta"]["B"], b["meta"]["B"]
                if bif_a == bif_b:
                    same_bif = i // 4
                    if a["_folio"] == b["_folio"]:
                        kind = "leaf"
                    elif (i % 4, j % 4) in ((0, 3), (1, 2)):
                        kind = "same-side"
                    else:
                        kind = "opposite-side"
                elif j == i + 1 and i % 4 == 3:
                    kind = "spread"
                else:
                    kind = "quire"
                cats[kind].append((i, j))
        pair_data = [(s, cats)]
        units = top_units(strata)
        leaf = class_g1(pair_data, units, "leaf")
        same = class_g1(pair_data, units, "same-side")
        opposite = class_g1(pair_data, units, "opposite-side")
        spread = class_g1(pair_data, units, "spread")
        other = class_g1(pair_data, units, "quire")
        line_count = sum(1 for x in path.read_text(encoding="utf-8").splitlines()
                         if x.strip() and not x.startswith("#"))
        print(f"  seed={seed} lines={line_count} pages={len(pages)} bifolia={len(pages)//4} "
              f"leaf={leaf:+.4f} same/opposite={same:+.4f}/{opposite:+.4f} "
              f"spread={spread:+.4f} quire={other:+.4f}")


def german_files():
    base = ROOT / "data/ref_de/ex/ReF-v1.0.2"
    return sorted(base.rglob("*.xml"))


def german_headers(path):
    root = ET.parse(path).getroot()
    header = root.find("header")
    fields = {}
    if header is not None:
        for line in (header.text or "").splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip()] = value.strip()
    return root, fields


def german_page_tokens(root):
    tokens = root.findall("./token/tok_dipl")
    token_line = {}
    lines = root.findall("./layoutinfo/line")
    ix = {t.get("id"): i for i, t in enumerate(tokens)}
    line_ids = {}
    for i, line in enumerate(lines):
        rng = line.get("range", "").split("..")
        if len(rng) == 2 and rng[0] in ix and rng[1] in ix:
            for j in range(ix[rng[0]], ix[rng[1]] + 1):
                line_ids[tokens[j].get("id")] = i
    columns = root.findall("./layoutinfo/column")
    col_ix = {c.get("id"): i for i, c in enumerate(columns)}
    line_page = {}
    for pi, page in enumerate(root.findall("./layoutinfo/page")):
        p_rng = page.get("range", "").split("..")
        if not p_rng or p_rng[0] not in col_ix or p_rng[-1] not in col_ix:
            continue
        for col in columns[col_ix[p_rng[0]]:col_ix[p_rng[-1]] + 1]:
            c_rng = col.get("range", "").split("..")
            if len(c_rng) != 2:
                continue
            try:
                first = next(i for i, x in enumerate(lines) if x.get("id") == c_rng[0])
                last = next(i for i, x in enumerate(lines) if x.get("id") == c_rng[1])
            except StopIteration:
                continue
            for i in range(first, last + 1):
                line_page[i] = pi
    rows = defaultdict(list)
    for tok in root.findall("token"):
        dipl = tok.findall("tok_dipl")
        annos = tok.findall("tok_anno")
        locs = {line_ids.get(x.get("id")) for x in dipl}
        if not dipl or len(locs) != 1 or None in locs:
            continue
        page = line_page.get(next(iter(locs)))
        form = "".join(x.get("utf", "") for x in dipl).lower()
        if page is None or not form:
            continue
        anno = annos[0] if annos else None
        tags = []
        if anno is not None:
            for name in ("lemma", "pos", "morph"):
                node = anno.find(name)
                tags.append(node.get("tag", "") if node is not None else "")
        if not any(tags):
            tags = [re.sub(r"[^a-z]", "", form)]
        rows[page].append((tuple(tags), form))
    return rows


def section_39():
    wanted = ("F116", "F283", "F133", "F091", "F067", "F308",
              "F112", "F115", "F092", "F241", "F022", "F332")
    file_by_code = {path.stem: path for path in german_files()}
    all_pages = []
    documents = []
    for code in wanted:
        path = file_by_code.get(code)
        if path is None:
            print(f"S39 MISSING German XML {code}.xml")
            continue
        root, header = german_headers(path)
        entries_by_page = german_page_tokens(root)
        page_layout = root.findall("./layoutinfo/page")
        for page_id, entries in sorted(entries_by_page.items()):
            if page_id >= len(page_layout):
                continue
            layout = page_layout[page_id]
            folio_match = re.search(r"\d+", layout.get("no", ""))
            page = {
                "page": f"{code}:{layout.get('no', page_id)}{layout.get('side', '')}",
                "meta": {"Q": code, "B": None},
                "_index": len(all_pages),
                "_folio": int(folio_match.group()) if folio_match else None,
                "_side": layout.get("side"),
                "_layer": (code, "DE"),
                "_tokens": [base for base, _ in entries],
                "_entries": entries,
            }
            all_pages.append(page)
        documents.append((code, header.get("date", "date unavailable"), len(entries_by_page)))

    strata = build_strata(all_pages)
    pair_data = category_pairs(strata)
    for _, categories in pair_data:
        categories["other"] = categories.get("quire", []) + categories.get("spread", [])
    units = top_units(strata)
    frequency_leaf = class_g1(pair_data, units, "leaf")
    frequency_other = class_g1(pair_data, units, "other")

    choice_values = {"leaf": [], "other": []}
    for s, categories in pair_data:
        forms = defaultdict(Counter)
        family_pages = defaultdict(Counter)
        for i, page in enumerate(s.pages):
            for base, form in page["_entries"]:
                forms[base][form] += 1
                family_pages[base][i] += 1
        for base, choices in forms.items():
            eligible = [form for form, count in choices.items() if count >= 50]
            if len(eligible) < 2:
                continue
            total = sum(choices.values())
            for form in eligible:
                pi = choices[form] / total
                for kind in ("leaf", "other"):
                    num = den = 0.0
                    for i, j in categories.get(kind, ()):
                        ni, nj = family_pages[base][i], family_pages[base][j]
                        fi = sum(1 for _b, _f in s.pages[i]["_entries"] if _b == base and _f == form)
                        fj = sum(1 for _b, _f in s.pages[j]["_entries"] if _b == base and _f == form)
                        num += (fi - ni*pi) * (fj - nj*pi)
                        den += ni * nj * pi * (1-pi)
                    if den:
                        choice_values[kind].append(num / den)
    choice_leaf = statistics.median(choice_values["leaf"]) if choice_values["leaf"] else float("nan")
    choice_other = statistics.median(choice_values["other"]) if choice_values["other"] else float("nan")
    freq_delta = frequency_leaf - frequency_other
    choice_delta = choice_leaf - choice_other
    ratio = choice_delta / freq_delta if math.isfinite(choice_delta) and abs(freq_delta) > 1e-12 else float("nan")
    print(f"S39 ReF selected XMLs={len(documents)} pages={sum(n for _, _, n in documents)} "
          f"family leaf-other={freq_delta:+.4f} choice leaf-other={choice_delta:+.4f} "
          f"choice/frequency={ratio:.3f}")
    print("  selected:", ", ".join(f"{code}({date})" for code, date, _ in documents))


def normalized_alternation(word, mode):
    if mode == "q":
        return re.sub(r"^q", "", word), "q" if word.startswith("q") else "no-q"
    if mode == "ch":
        return word.replace("sh", "ch"), tuple("sh" if x == "sh" else "ch"
                                                  for x in re.findall(r"sh|ch|.", word))
    if mode == "kt":
        return re.sub(r"[kt]", "k", word), tuple(c for c in word if c in "kt")
    # The canonical base collapses each e-run; the signature retains run lengths.
    return re.sub(r"e+", "e", word), tuple(len(x) for x in re.findall(r"e+", word))


def section_40(pages):
    print("S40 conditional MI excess (custom grouping; millibits/token, fixed permutation seed)")
    rng = random.Random(SEED)
    for mode in ("q", "ch", "kt", "ee"):
        observations = []
        for page in pages:
            for li, line in enumerate(page["lines"]):
                if not line.get("loc", "").startswith("P"):
                    continue
                ws = [w for w in line.get("words", []) if WORD_RE.fullmatch(w)]
                for wi, word in enumerate(ws):
                    base, choice = normalized_alternation(word, mode)
                    if mode == "ch" and not any(x in word for x in ("ch", "sh")):
                        continue
                    if mode == "kt" and not any(x in word for x in ("k", "t")):
                        continue
                    if mode == "ee" and not re.search(r"e{2,}", word):
                        continue
                    prev = "START" if wi == 0 else re.sub(r"[^a-z]", "", ws[wi-1])[-1:]
                    nxt = "END" if wi == len(ws)-1 else re.sub(r"[^a-z]", "", ws[wi+1])[:1]
                    position = "first" if wi == 0 else "last" if wi == len(ws)-1 else "middle"
                    layer = (page["meta"].get("I"), page["meta"].get("L"))
                    folio_match = re.fullmatch(r"f(\d+)[rv](\d+)?", page["page"])
                    folio = ((folio_match.group(1), folio_match.group(2) or "")
                             if folio_match else page["page"])
                    first_paragraph_line = li == 0 or line.get("type") in ("@", "*")
                    observations.append((base, choice, layer, page["page"], folio,
                                         prev, nxt, position, first_paragraph_line))
        base_counts = Counter((b, layer) for b, _, layer, *_ in observations)
        eligible = {(b, layer) for b, layer in base_counts
                    if base_counts[b, layer] >= 50 and
                    len({c for bb, c, ll, *_ in observations if bb == b and ll == layer}) >= 2}
        observations = [row for row in observations if (row[0], row[2]) in eligible]
        predictors = (("page", 3), ("leaf", 4), ("previous", 5), ("next", 6),
                      ("position", 7), ("first-paragraph-line", 8))
        def cond_mi(data, ix):
            by = defaultdict(Counter)
            for row in data:
                by[(row[0], row[2])][(row[1], row[ix])] += 1
            total = sum(sum(c.values()) for c in by.values())
            result = 0.0
            for c in by.values():
                n = sum(c.values())
                x, y = Counter(), Counter()
                for (a, b), v in c.items():
                    x[a] += v
                    y[b] += v
                mi = sum(v / n * math.log2(v*n/(x[a]*y[b])) for (a, b), v in c.items())
                result += n / max(1, total) * mi
            return result
        result = []
        for name, ix in predictors:
            obs = cond_mi(observations, ix)
            null = []
            for _ in range(PERMUTATIONS):
                shuffled = list(observations)
                groups = defaultdict(list)
                for i, row in enumerate(shuffled):
                    groups[(row[0], row[2])].append(i)
                for indices in groups.values():
                    values = [shuffled[i][ix] for i in indices]
                    rng.shuffle(values)
                    for i, value in zip(indices, values):
                        row = list(shuffled[i])
                        row[ix] = value
                        shuffled[i] = tuple(row)
                null.append(cond_mi(shuffled, ix))
            result.append((name, (obs - statistics.mean(null)) * 1000))
        print(f"  {mode}: tokens={len(observations)} " + " ".join(f"{n}={v:+.1f}" for n, v in result))


def main():
    print(f"Independent sections 33–40 audit; seed={SEED}; permutations={PERMUTATIONS}; PCA={PCA_PERMUTATIONS}")
    for name in ("data/pages.json", "data/ZL3b-n.txt", "data/drawings_gr.json"):
        path = ROOT / name
        print(f"SHA256 {name} {hashlib.sha256(path.read_bytes()).hexdigest()}")
    pages = read_pages()
    print(f"Voynich pages={len(pages)} text-pages={sum(bool(p['_tokens']) for p in pages)} "
          f"tokens={sum(len(p['_tokens']) for p in pages)}")
    exact_sections_33_36(pages)
    section_35(pages)
    section_37(pages)
    section_38()
    section_39()
    section_40(pages)
    print("Definitions note: pair-profile Pearson and German page-variance figures are independent proxies,")
    print("not the undocumented g1/selection pipeline; see report for comparability limits.")


if __name__ == "__main__":
    main()
