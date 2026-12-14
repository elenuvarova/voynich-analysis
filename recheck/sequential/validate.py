"""Cross-check the sampling law, page isolation, measured scores and role of held-out metadata."""

import itertools
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import joint as J
import score as S


def point(table, w):
    vals, cum = table
    if w not in vals:
        return 0.0
    k = vals.index(w)
    return (cum[k] - (cum[k - 1] if k else 0)) / cum[-1]


def markov(gen, g, a, w):
    # Force the exact path of the observed word through the sampler, accumulating
    # the conditional probability of each forced draw, including end of word.
    it = iter(w + E.ceiling.END)
    terms = []

    def force(table, r):
        b = next(it)
        terms.append(point(table, b))
        return b

    save = E.draw
    try:
        E.draw = force
        assert gen.markov(g, a, None) == w
    finally:
        E.draw = save
    return math.prod(terms)


def components(gen, g, a, keys, hist, w):
    probs = [markov(gen, g, a, w)]
    for key in keys:
        gen.empirical(g, a, key, E.random.Random(1))
        probs.append(point(gen.freqs[g, a, key], w))
    for k in (0, 3, 8, 20):
        pool = hist[-k:]
        weights = [gen.lift[g][a][v[0]] for v in pool]
        probs.append(sum(s for u, s in zip(pool, weights) if u == w) / sum(weights))
        tables = [t for u in pool if (t := gen.near(g, a, u))]
        weight = sum(t[1][-1] for t in tables)
        probs.append(
            sum(point(t, w) * t[1][-1] for t in tables) / weight if weight else probs[2]
        )
    return np.array(probs)


def validate(name):
    errors = []
    count = 0
    testpages = 0
    for fold in range(3):
        gen, test = E.model(name, fold)
        train = [p for p in E.corpus.load(name) if p["fold"] != fold]
        old = J.Tables(train)
        _, _, sample = next(itertools.islice(S.texts(name, fold, test), 1, None))
        for p in test:
            # Replace every test token, preserving only permitted metadata and sizes.
            masked = {**p, "lines": [["#"] * len(l) for l in p["lines"]]}
            assert E.layout(p) == E.layout(masked)
            out = gen.page(name, E.layout(masked), "full", 0)
            assert out == sample[p["pid"]]
            testpages += 1
        for g in "AB":
            p = max(
                (q for q in test if q["lang"] == g),
                key=lambda q: sum(map(len, q["lines"])),
            )
            features = iter(J.features(old, [p], True))
            hist = []
            checks = 0
            for line, start in zip(p["lines"], p["starts"]):
                keys = gen.book.info(p, len(line), start)
                for j, w in enumerate(line):
                    if 0 < j < len(line) - 1:
                        _, reference, *_ = next(features)
                        if checks < 25 or checks % 17 == 0:
                            a = hist[-1][-1]
                            values = components(gen, g, a, keys, hist, w)
                            assert np.allclose(
                                values, reference[:16], atol=2e-12, rtol=1e-10
                            )
                            errors.append(float(np.max(abs(values - reference[:16]))))
                            count += 1
                        checks += 1
                    hist.append(w)
            assert next(features, None) is None
            # Explicitly test the edit-pair count, including repeated letters.
            for stream in (
                hist[:165],
                list(itertools.chain.from_iterable(sample[p["pid"]]))[:165],
                ["aaa", "aaaa", "aaa", "aab", "abc", "ab", "aac", "aaac"],
            ):
                assert S.page_near(Counter(stream)) == sum(
                    S.voy.near(u, v) for u, v in itertools.combinations(stream, 2)
                )
    return {
        "pages": testpages,
        "positions": count,
        "channels": 16,
        "maximum_absolute_error": max(errors),
    }


if __name__ == "__main__":
    data = {}
    for name in E.READINGS:
        data[name] = validate(name)
        print(name, data[name], flush=True)
    (E.OUT / "checks.json").write_text(json.dumps(data, indent=2) + "\n")
