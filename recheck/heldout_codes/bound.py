"""Upper limit on literal word accuracy from disjoint adjacent equal pairs."""

import itertools
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiment as e


def disjoint(lines):
    return sum(
        len(list(run)) // 2 for line in lines for _, run in itertools.groupby(line)
    )


def check():
    for length in range(1, 8):
        for line in itertools.product("ab", repeat=length):
            edges = [i for i in range(length - 1) if line[i] == line[i + 1]]
            best = max(
                len(sub)
                for n in range(len(edges) + 1)
                for sub in itertools.combinations(edges, n)
                if all(j - i > 1 for i, j in itertools.pairwise(sub))
            )
            assert disjoint([line]) == best
            # One edit changes the maximum by at most one, then apply repeatedly.
            for j in range(len(line)):
                other = line[:j] + ("c",) + line[j + 1 :]
                assert abs(best - disjoint([other])) <= 1


def main():
    check()
    ms = e.manuscript()
    runs = []
    for name in e.SOURCES:
        _, source = e.base(name)
        for fold in range(3):
            pages = [p["lines"] for p in ms if p["fold"] == fold]
            shape = [list(map(len, p)) for p in pages]
            n = len(e.flat(pages))
            sample = e.recut(e.flat(source)[:n], shape, None, 0)
            target = disjoint(line for pg in pages for line in pg)
            original = disjoint(line for pg in sample for line in pg)
            row = {
                "source": name,
                "fold": fold,
                "n": n,
                "required": target,
                "available": original,
                "min_wrong": max(0, target - original),
                "max_accuracy": 1 - max(0, target - original) / n,
            }
            print(row)
            runs.append(row)
    ceiling = mean(r["max_accuracy"] for r in runs)
    total = disjoint(line for p in ms for line in p["lines"])
    assert total == sum(r["required"] for r in runs[:3])
    print(total, ceiling)
    e.save("bound.json", {"all_AB": total, "max_accuracy_mean": ceiling, "cases": runs})


if __name__ == "__main__":
    main()
