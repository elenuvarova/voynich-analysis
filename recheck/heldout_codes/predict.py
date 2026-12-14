"""Out-of-fold, junction-weighted permutations with fixed first and last words."""

import itertools
import math
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import conditional as cond
import experiment as e
import repeat_context as rc


def edge(x, y, score):
    # score uses only the last and first characters of its argument.
    return score(y[0] + x[-1])


def matrix(line, score):
    # Singleton types with identical boundaries can be pooled. They cannot score
    # a repeat. The number of orders represented by each path is then constant.
    count = Counter(line)
    middle = Counter(w if count[w] > 1 else (w[0], w[-1]) for w in line[1:-1])
    nodes = [*middle, line[0], line[-1]]
    parts = [str(len(middle)), *map(str, middle.values())]
    for x, y in itertools.product(nodes, repeat=2):
        hit = isinstance(x, str) and x == y
        parts += [str(edge(x, y, score)), str(int(hit)), str(int(hit and cond.qy(x)))]
    return " ".join(parts)


def solve(binary, lines):
    raw = "\n".join(matrix(line, s) for line, s in lines) + "\n"
    run = subprocess.run(
        [binary], input=raw, text=True, capture_output=True, check=True
    )
    out = [list(map(float, row.split())) for row in run.stdout.splitlines()]
    assert len(out) == len(lines) and all(len(row) == 7 for row in out)
    return out


def observed(line, score):
    hits = [x for x, y in itertools.pairwise(line) if x == y]
    return len(hits), sum(map(score, hits)), sum(map(cond.qy, hits))


def brute(line, score):
    vals = []
    for p in itertools.permutations(line[1:-1]):
        order = (line[0], *p, line[-1])
        w = 2 ** sum(edge(x, y, score) for x, y in itertools.pairwise(order))
        n, t, q = observed(order, score)
        vals.append([w * v for v in (1, n, t, q, n * n, t * t, n * t)])
    z, *sums = rc.join(vals)
    return [v / z for v in sums]


def checks(binary):
    rng = random.Random(31416)
    samples = []
    for size in range(2, 9):
        for _ in range(28):
            words = rng.choices(
                [
                    "ax",
                    "ax",
                    "ay",
                    "ax",
                    "aay",
                    "qoy",
                    "qy",
                    "qy",
                    "qy",
                    "by",
                    "bx",
                    "bxx",
                ],
                k=size,
            )
            s = {(x, y): rng.uniform(-2, 2) for x in "xy" for y in "abq"}
            samples.append((words, lambda w, s=s: s[w[-1], w[0]]))
    for (line, fn), v in zip(samples, solve(binary, samples), strict=True):
        assert all(
            abs(x - y) < 1e-8 for x, y in zip(v[1:], brute(line, fn), strict=True)
        )
    return len(samples)


def group_rows(rows, group, part=None):
    sub = [
        r for r in rows if r["lang"] in group and (part is None or r["fold"] == part)
    ]
    n, t, q, m, b, p, v, c, u, n0, b0, p0 = rc.join(r["v"] for r in sub)
    s = b / m
    contrast_var = u - 2 * s * c + s * s * v
    return {
        "observed": n,
        "uniform": n0,
        "predicted": m,
        "sd": math.sqrt(v),
        "z": (n - m) / math.sqrt(v),
        "observed_score": t / n,
        "uniform_score": b0 / n0,
        "predicted_score": s,
        "score_gap": t / n - s,
        "score_z": (t - n * s) / math.sqrt(contrast_var),
        "observed_qy": q,
        "uniform_qy": p0,
        "predicted_qy": p,
        "lines_with_repeated_type": len(sub),
    }


def predict(data, split, trained, binary):
    entries = [
        (split[k], line, trained[split[k]])
        for k, ls in data.items()
        for line in ls
        if len(set(line)) < len(line)
    ]
    output = solve(binary, [(line, s) for _, line, s in entries])
    rows = []
    for ((fold, lang), line, score), (_, m, b, p, nn, tt, nt) in zip(
        entries, output, strict=True
    ):
        fixed = rc.fixed_expectation(line)
        n0 = sum(fixed.values())
        b0 = sum(score(x) * v for x, v in fixed.items())
        p0 = sum(v for x, v in fixed.items() if cond.qy(x))
        n, t, q = observed(line, score)
        assert nn >= m * m - 1e-9 and tt >= b * b - 1e-9 and m >= p - 1e-9
        rows.append(
            {
                "fold": fold,
                "lang": lang,
                "v": [n, t, q, m, b, p, nn - m * m, nt - m * b, tt - b * b, n0, b0, p0],
            }
        )
    result = {}
    for g in ("AB", "A", "B"):
        result[g] = a = group_rows(rows, g)
        a["parts"] = [group_rows(rows, g, f) for f in range(3)]
    return result


def main():
    ms = e.manuscript()
    split = {p["sheet"]: (p["fold"], p["lang"]) for p in ms}
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "order_dp"
        subprocess.run(
            ["c++", "-std=c++17", "-O3", HERE / "order_dp.cpp", "-o", binary],
            check=True,
        )
        n = checks(binary)
        print("DP versus brute force:", n, "cases", flush=True)
        for name in rc.FILES:
            for clear in (False, True):
                key = name + ("_clear" if clear else "")
                data = rc.read(name, clear, split)
                trained = rc.scorers(data, split)
                result[key] = r = predict(data, split, trained, binary)
                for g, v in r.items():
                    print(
                        key,
                        g,
                        *(round(x, 3) for k, x in v.items() if k != "parts"),
                        flush=True,
                    )
    e.save("prediction.json", {"checks": n, "results": result})


if __name__ == "__main__":
    main()
