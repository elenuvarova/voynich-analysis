"""Decompose the anticipatory forecast by recurrence, with probability renormalisation."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus
import forecast as F
from analysis_utils import meta, print_stats, save


def train_ablations(blocks, test):
    by = defaultdict(list)
    a, b = sorted(j for j in blocks if j != test)
    for i, j in [(a, b), (b, a)]:
        book = F.Book(blocks[i])
        for p, _, x, _, _ in F.proposals(book, blocks[j]):
            by[p["lang"]].append(x)
    return {
        g: [F.mixture(np.vstack(v)[:, [*range(8), k]]) for k in (8, 9)]
        for g, v in by.items()
    }


def run(name):
    old = json.loads((corpus.OUT / f"forecast_{name}.json").read_text())
    pages = corpus.load(name)
    blocks = {f: [p for p in pages if p["fold"] == f] for f in range(3)}
    tables = defaultdict(dict)
    for f, held in blocks.items():
        ablate = train_ablations(blocks, f)
        book = F.Book([p for p in pages if p["fold"] != f])
        for p in held:
            g = p["lang"]
            wt = old["weights"][str(f)][g]
            c0, c1 = [np.array(wt[k]) for k in ["base", "page"]]
            alone, near = ablate[g]
            mem = F.Memory(book)

            def record(key, n, stats, p=p):
                if not n:
                    return
                row = tables[key].setdefault(
                    p["pid"], {**meta(p), "n": 0, "sums": Counter()}
                )
                row["n"] += int(n)
                row["sums"].update({k: float(v) for k, v in stats.items()})

            for j, line in enumerate(p["lines"]):
                if len(line) > 2:
                    keys = book.info(p, len(line), p["starts"][j])

                    def vec(w, book=book, g=g, keys=keys, mem=mem):
                        base = book.prior(g, w, keys)
                        return [*base, *mem.probabilities(w, base[2])]

                    x = np.array([vec(w) for w in line[1:-1]])
                    base = x[:, :8] @ c0
                    page = x @ c1
                    pc = x[:, :9] @ alone
                    pn = x[:, [*range(8), 9]] @ near
                    raw = np.log2(page / base)
                    record(
                        "ablation",
                        len(x),
                        {
                            "copy_vs_base": np.log2(pc / base).sum(),
                            "near_vs_base": np.log2(pn / base).sum(),
                            "both_vs_copy": np.log2(page / pc).sum(),
                            "both_vs_near": np.log2(page / pn).sum(),
                            "both_vs_base": raw.sum(),
                        },
                    )
                    if j:
                        past = sorted(w for w, (v, _) in mem.values.items() if v > 0)
                        mass = np.sum(np.array([vec(w) for w in past]), axis=0)
                        before = mass[:8] @ c0
                        after = mass @ c1
                        assert (
                            0 < before < 1 and 0 < after < 1 and abs(mass[8] - 1) < 1e-8
                        )
                        seen = x[:, 8] > 0
                        event = np.log2(
                            np.where(seen, after / before, (1 - after) / (1 - before))
                        )
                        residual = raw - event
                        assert abs(raw.sum() - residual.sum() - event.sum()) < 1e-8
                        for kind, idx in [
                            ("new", ~seen),
                            ("old", seen),
                            ("all", np.ones(len(x), bool)),
                        ]:
                            record(
                                kind,
                                idx.sum(),
                                {
                                    "raw": raw[idx].sum(),
                                    "event": event[idx].sum(),
                                    "conditioned": residual[idx].sum(),
                                    "seen": seen[idx].sum(),
                                    "expected_seen_base": before * idx.sum(),
                                    "expected_seen_page": after * idx.sum(),
                                },
                            )
                mem.add(line)
    out = {}
    for k, d in tables.items():
        out[k] = a = F.totals(d, list(next(iter(d.values()))["sums"]))
        print_stats(
            name + " " + k, a["summary"], list(next(iter(d.values()))["sums"])[:5]
        )
    for g in ("AB", "A", "B"):
        for tbl, oldtbl, s1, s0 in [
            ("ablation", "word", "both_vs_base", "page_gain"),
            ("new", "novel", "raw", "page_gain"),
        ]:
            new = out[tbl]["summary"][g]
            prev = old[oldtbl]["summary"][g]
            assert (
                new["n"] == prev["n"]
                and abs(new["stats"][s1]["mean"] - prev["stats"][s0]["mean"]) < 1e-9
            )
    save("novel_" + name, out)


if __name__ == "__main__":
    for name in corpus.FILES:
        run(name)
