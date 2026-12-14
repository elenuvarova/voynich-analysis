"""Independent spot checks, calibration sanity, and examples for the report."""

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus as C
import exchange as X
import forecast as F
from analysis_utils import save


def read(key):
    return json.loads((C.OUT / f"{key}.json").read_text())


def check(name):
    pages = C.load(name)
    n = 0
    table = read("forecast_" + name)
    guesses = read("guesses_" + name)
    groups = read(f"exchange_{name}_main")
    joint = read("joint_" + name)
    novel = read("novel_" + name)
    byid = {(p["pid"], p["index"]): p for p in guesses}
    assert len(guesses) == len(byid)
    assert len({p["sheet"] for p in pages}) == 48
    hits = {"base": 0, "page": 0}
    outside = 0
    examples = {}
    n_orders = equal = right = wrong = n_shared = 0
    slots = 0
    for fold in range(3):
        train = [p for p in pages if p["fold"] != fold]
        test = [p for p in pages if p["fold"] == fold]
        lex = {w for p in train for line in p["lines"] for w in line}
        assert not {p["sheet"] for p in train} & {p["sheet"] for p in test}
        rule = {g: X.junction([p for p in train if p["lang"] == g]) for g in "AB"}
        for p in test:
            score = rule[p["lang"]]
            past = set()
            for j, line in enumerate(p["lines"]):
                if len(line) > 2:
                    n += 1
                    slots += len(line) - 2
                    z = byid[p["pid"], j]
                    for m, guess in z["expected"].items():
                        assert (
                            len(guess) == len(set(guess)) == 5
                            and set(guess) <= lex | past
                        )
                        hits[m] += int(bool(set(guess) & set(line[1:-1])))
                    outside += int(bool(set(z["expected"]["page"]) - lex))
                    original = math.fsum(
                        score(x[-1], y[0]) for x, y in itertools.pairwise(line)
                    )
                    for a, b in itertools.combinations(range(1, len(line) - 1), 2):
                        if line[a] == line[b]:
                            continue
                        n_orders += 1
                        option = line[:]
                        option[a], option[b] = line[b], line[a]
                        swapped = math.fsum(
                            score(x[-1], y[0]) for x, y in itertools.pairwise(option)
                        )
                        diff = original - swapped
                        assert abs(diff - X.delta(line, a, b, score)) < 1e-10
                        if abs(diff) < 1e-10:
                            equal += 1
                        elif diff > 0:
                            right += 1
                        else:
                            wrong += 1
                        # First positive and negative illustration with an adjacent exchange and a y-to-q edge.
                        if (
                            b == a + 1
                            and 6 <= len(line) <= 10
                            and 1 < abs(diff) < 3
                            and all(sep == "." for sep in p["seps"][j][1:])
                        ) and (
                            {line[a][0], line[b][0]} & {"q"} and line[a - 1][-1] == "y"
                        ):
                            label = p["lang"] + ("right" if diff > 0 else "wrong")
                            examples.setdefault(
                                label,
                                {
                                    "page": p["pid"],
                                    "line": j + 1,
                                    "fold": fold,
                                    "words": line,
                                    "at": a,
                                    "odds": math.exp(diff),
                                    "group": p["lang"],
                                },
                            )
                past.update(line)
        book = F.Book(train)
        weights = {
            g: {m: np.array(v) for m, v in pars.items()}
            for g, pars in table["weights"][str(fold)].items()
        }
        for p in test:
            j = next(
                (k for k, line in enumerate(p["lines"]) if k >= 1 and len(line) > 2),
                None,
            )
            if j is None:
                continue
            masked = {
                **p,
                "lines": [l[::-1] for l in p["lines"][:j]]
                + [["z"] * len(p["lines"][j])],
            }
            # Replace every word on the target line, remove all future lines and reverse each prior line.
            z = list(F.proposals(book, [masked], weights))[-1]
            assert z[-1] == byid[p["pid"], j]["expected"]
            n_shared += 1
    assert n_orders == groups["order"]["summary"]["AB"]["n"]
    assert n == table["line"]["summary"]["AB"]["n"]
    assert slots == joint["summary"]["AB"]["n"]
    for k, v in hits.items():
        assert v == sum(p["sums"][k] for p in table["line"]["pages"])
    for g in ["AB", "A", "B"]:
        d = joint["summary"][g]["stats"]
        assert (
            abs(d["joint"]["mean"] - d["edge_over_page"]["mean"] - d["page"]["mean"])
            < 1e-9
        )
        for key in ("new", "old", "all"):
            r = novel[key]["summary"][g]["stats"]
            assert (
                abs(r["raw"]["mean"] - r["conditioned"]["mean"] - r["event"]["mean"])
                < 1e-10
            )
    assert equal + right + wrong == n_orders
    rate = (right + 0.5 * equal) / n_orders
    old = groups["order"]["summary"]["AB"]["stats"]["edge_acc"]["mean"]
    assert abs(rate - old) < 1e-10
    return {
        "pages_checked_for_leakage": n_shared,
        "words": slots,
        "lines": n,
        "top5": hits,
        "lines_with_a_top5_outside_training": outside,
        "pairs": n_orders,
        "equal": equal,
        "correct": right,
        "incorrect": wrong,
        "accuracy_half_ties": rate,
        "difference_with_float_ties": rate - old,
        "examples": examples,
    }


def run():
    x = np.array([[0.25, 0.75], [0.75, 0.25]] * 10)
    assert np.allclose(F.mixture(x), [0.5, 0.5], atol=1e-6)
    d = {}
    for name in C.FILES:
        d[name] = check(name)
        print(name, {k: v for k, v in d[name].items() if k != "examples"}, flush=True)
    save("verification", d)


if __name__ == "__main__":
    run()
