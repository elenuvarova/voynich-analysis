"""Exploratory follow-up after the 11-arm run. Plan in plan_repeats.md."""

import hashlib
import itertools
import json
import math
import random
import sys
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))

import experiment as e
import summarize_codes as compare
import voy

FILES = {"ZL": "pages", "RF": "pages_rf", "IT": "pages_it"}
N_BOOT = 5000


def read(name, clear, split):
    """Split at a doubtful space or unreadable token. Never bridge an excluded slot."""
    pages = voy.load("data/" + FILES[name] + ".json")
    meta = {p["page"]: (p["meta"].get("Q"), p["meta"].get("B")) for p in pages}
    out = defaultdict(list)
    for row in voy.lines(pages):
        if row["lang"] not in ("A", "B"):
            continue
        if not row["words"]:
            continue
        sheet = meta[row["page"]]
        assert split[sheet][1] == row["lang"]
        if not clear:
            out[sheet].append(row["words"])
        else:
            for j, (word, sep) in enumerate(
                zip(row["words"], row["seps"], strict=True)
            ):
                if not j or sep != ".":
                    out[sheet].append([])
                out[sheet][-1].append(word)
    assert set(out) == set(split)
    return out


def train(lines):
    ends, starts, joint = Counter(), Counter(), Counter()
    for line in lines:
        for x, y in itertools.pairwise(line):
            if x != y:
                ends[x[-1]] += 1
                starts[y[0]] += 1
                joint[x[-1], y[0]] += 1
    n = sum(starts.values())

    @cache
    def score(w):
        a, b = w[-1], w[0]
        bg = (starts[b] + 1) / (n + len(starts) + 1)
        return math.log2((joint[a, b] / bg + 20) / (ends[a] + 20))

    return score


def fixed_expectation(line):
    n = len(line)
    if n < 3:
        return Counter(x for x, y in itertools.pairwise(line) if x == y)
    c = Counter(line[1:-1])
    return {
        x: v * (v - 1 + (x == line[0]) + (x == line[-1])) / (n - 2)
        for x, v in c.items()
    }


def totals(lines, score):
    obs, eligible, perm, fixed = Counter(), Counter(), Counter(), Counter()
    for line in lines:
        n = len(line)
        if n < 2 or len(set(line)) == n:
            continue
        hits = [x for x, y in itertools.pairwise(line) if x == y]
        obs.update(hits)
        if hits:
            for x in line[:-1]:
                eligible[x] += len(hits) / (n - 1)
        for x, c in Counter(line).items():
            if c >= 2:
                perm[x] += c * (c - 1) / n
        fixed.update(fixed_expectation(line))

    def row(counter):
        return [
            sum(counter.values()),
            math.fsum(score(x) * v for x, v in counter.items()),
            sum(v for x, v in counter.items() if score(x) < 0),
        ]

    v = [v for c in (obs, eligible, perm, fixed) for v in row(c)]
    assert abs(v[0] - v[3]) < 1e-8
    return v, obs


def join(vs):
    return [math.fsum(t) for t in zip(*vs)]


def measures(v):
    out = {}
    for i, k in enumerate(("actual", "eligible", "permuted", "fixed")):
        count, total, negative = v[i * 3 : i * 3 + 3]
        out[k + "_n"] = count
        out[k] = total / count if count else None
        out[k + "_negative"] = negative / count if count else None
        if i and count and v[0]:
            out["over_" + k] = out["actual"] - out[k]
    return out


def bootstrap(bylang):
    rng = random.Random(13787)
    summary = measures(join(itertools.chain(*bylang)))
    samples = defaultdict(list)
    for _ in range(N_BOOT):
        pick = [rng.choice(group) for group in bylang for _ in range(len(group))]
        cur = measures(join(pick))
        for k in ("over_eligible", "over_permuted", "over_fixed"):
            if k in cur:
                samples[k].append(cur[k])
    for key, vals in samples.items():
        vals.sort()
        assert len(vals) == N_BOOT
        summary[key + "_range"] = [vals[124], vals[4874]]
    return summary


def scorers(out, split):
    return {
        (fold, lang): train(
            line
            for sheet, ls in out.items()
            if split[sheet][0] != fold and split[sheet][1] == lang
            for line in ls
        )
        for fold in range(3)
        for lang in "AB"
    }


def real(out, split, trained):
    stats = {}
    for sheet, lines in out.items():
        stats[sheet] = totals(lines, trained[split[sheet]])
    result = {}
    for group in ("AB", "A", "B"):
        rows = [
            [stats[k][0] for k, (_, g) in split.items() if g == lang] for lang in group
        ]
        r = bootstrap(rows)
        obs = Counter()
        values = Counter()
        for k, (fold, g) in split.items():
            if g in group:
                obs.update(stats[k][1])
                values.update(
                    {w: trained[fold, g](w) * n for w, n in stats[k][1].items()}
                )
        assert sum(obs.values()) == r["actual_n"]
        r["types"] = len(obs)
        r["top"] = [
            [w, obs[w], values[w] / obs[w]]
            for w in sorted(obs, key=lambda w: (-obs[w], w))[:12]
        ]
        r["parts"] = [
            measures(
                join(
                    stats[k][0]
                    for k, (f, g) in split.items()
                    if g in group and f == fold
                )
            )
            for fold in range(3)
        ]
        result[group] = r
    return result


def models(trained, ms):
    by = defaultdict(list)
    runs = compare.read()
    for bi, name in enumerate(e.SOURCES):
        ref, rest = e.base(name)
        for fold in range(3):
            run = next(
                d
                for d in runs
                if d["source"] == name.split("/")[-1] and d["fold"] == fold
            )
            held = [p for p in ms if p["fold"] == fold]
            shape = [list(map(len, p["lines"])) for p in held]
            target = [p["lines"] for p in ms if p["fold"] != fold]
            weights = Counter(e.flat(target))
            near = e.met.graph(weights)
            seed = e.MASTER + 100000 * fold + 10000 * bi
            initial, spare = e.book_for(ref, target, 1, near, seed)
            view = e.lookup(initial, e.met.graph(weights, 1))
            stream = e.flat(rest)[: run["held_n"]]
            source = e.recut(stream, shape, None, seed)
            book = e.complete(initial, spare, stream)
            for i in range(e.NSEEDS):
                rseed = seed + 100 * i
                before, _, _ = e.write(source, book, weights, near, view, 0.9, 0, rseed)
                for arm in ("look", "previous"):
                    coded = e.copy_slots(before, e.ARMS[arm][-1], rseed)
                    assert (
                        hashlib.sha256(json.dumps(coded).encode()).hexdigest()
                        == run["runs"][arm][i]["checksum"]
                    )
                    rows = {}
                    for g in "AB":
                        lines = [
                            line
                            for p, pg in zip(held, coded)
                            if p["lang"] == g
                            for line in pg
                        ]
                        rows[g] = totals(lines, trained[fold, g])[0]
                    for group in ("AB", "A", "B"):
                        by[group, arm].append(measures(join(rows[g] for g in group)))
    return {
        group: {arm: compare.average(by[group, arm]) for arm in ("look", "previous")}
        for group in ("AB", "A", "B")
    }


def checks():
    for s in ("aa", "abc", "abba", "aabaab", "aabbcc", "ababcba"):
        perms = [s[0] + "".join(p) + s[-1] for p in itertools.permutations(s[1:-1])]
        pred = fixed_expectation(s)
        for w in set(s):
            assert (
                abs(
                    mean(
                        sum(x == y == w for x, y in itertools.pairwise(t))
                        for t in perms
                    )
                    - pred.get(w, 0)
                )
                < 1e-9
            )
    f = train([["ay", "qa"], ["ay", "qa"], ["qa", "ay"]])
    g = train([["ay", "ay", "qa"], ["ay", "qa"], ["qa", "qa", "ay"]])
    assert f("qy") == g("qy") and f("qy") > 0 > f("ay")


def main():
    checks()
    ms = e.manuscript()
    split = {p["sheet"]: (p["fold"], p["lang"]) for p in ms}
    result = {}
    for name in FILES:
        for clear in (False, True):
            key = name + ("_clear" if clear else "")
            data = read(name, clear, split)
            trained = scorers(data, split)
            result[key] = r = real(data, split, trained)
            if key == "ZL":
                assert (
                    r["AB"]["actual_n"] == 283
                    and abs(r["AB"]["permuted_n"] - 282.1213971563352) < 1e-8
                )
                result["models"] = models(trained, ms)
            print(key, flush=True)
            for group, row in r.items():
                print(
                    group,
                    int(row["actual_n"]),
                    *(
                        round(row[k], 3)
                        for k in (
                            "actual",
                            "eligible",
                            "permuted",
                            "fixed",
                            "actual_negative",
                            "eligible_negative",
                            "permuted_negative",
                        )
                    ),
                    *(
                        tuple(round(x, 3) for x in row["over_" + h + "_range"])
                        for h in ("eligible", "permuted", "fixed")
                    ),
                    flush=True,
                )
    e.save("repeat_context.json", result)


if __name__ == "__main__":
    main()
