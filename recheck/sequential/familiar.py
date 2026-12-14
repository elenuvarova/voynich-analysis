"""One-sided test of selective copying. All vocabulary membership is relative to the fitting split."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import joint as J
from analysis_utils import meta, summarize


def trials(train, test, weights, events):
    tab = J.Tables(train)
    lex = tab.book.index
    assert tab.book.sheets.isdisjoint(p["sheet"] for p in test)
    result = []
    for p in test:
        g = p["lang"]
        wt = np.array(weights[g]["windows"])
        beta = wt[8::2]
        channels = iter(J.features(tab, [p], False))
        memory = []
        prev_unknown = set()
        char = np.zeros(len(J.LETTERS))
        data = []
        for i, line in enumerate(p["lines"]):
            before = len(memory)
            for t, w in enumerate(line):
                if 0 < t < len(line) - 1:
                    _, x, *_ = next(channels)
                    row = x[:16]
                    a = J.IDX[line[t - 1][-1]]
                    lift = tab.r[g][a]
                    char_event = (char @ lift) / (tab.first["char", g] @ lift)
                    char_event *= wt[0]
                    before_prob = row @ wt
                    alt_prob = row[:8] @ wt[:8] + row[9::2] @ wt[9::2]
                    extra = 0.0
                    for k, co in enumerate(beta):
                        if co <= 0:
                            continue
                        size = (0, 3, 8, 20)[k]
                        pool = memory[-size:] if size else memory
                        mass = permitted = match = rare = 0.0
                        for v, idx, known in pool:
                            r = lift[idx]
                            mass += r
                            if known:
                                permitted += r
                            elif events and v in prev_unknown:
                                rare += r
                            if v == w:
                                match += r
                        assert mass > 0 and abs(match / mass - row[8 + 2 * k]) < 1e-10
                        alt_prob += co * (
                            (match / permitted if w in lex else 0.0)
                            if permitted
                            else row[2]
                        )
                        extra += co * rare / mass
                    real_event = int(w in prev_unknown)
                    assert 0 < before_prob <= 1 and 0 < alt_prob <= 1
                    assert 0 <= char_event + extra <= 1 + 1e-9
                    if real_event:
                        assert abs(row[0] * wt[0] - alt_prob) < 1e-13
                        assert before_prob <= char_event + extra + 1e-12
                    data.append(
                        [
                            before_prob,
                            alt_prob,
                            real_event,
                            char_event,
                            extra,
                            int(i > 0),
                        ]
                    )
                memory.append((w, J.IDX[w[0]], w in lex))
            if events:
                for v, idx, known in memory[before:]:
                    if not known and v not in prev_unknown:
                        char[idx] += tab.book.char(g, v)
                        prev_unknown.add(v)
        assert next(channels, None) is None
        if data:
            result.append((p, np.array(data)))
    return result


def estimate(blocks, f, weights):
    a, b = [j for j in blocks if j != f]
    x = np.vstack(
        [
            d[:, :2]
            for train, val in ((a, b), (b, a))
            for p, d in trials(blocks[train], blocks[val], weights, False)
        ]
    )

    def loss(k):
        return -np.mean(np.log(k * x[:, 0] + (1 - k) * x[:, 1]))

    opt = minimize_scalar(
        loss, bounds=(0, 1), method="bounded", options={"xatol": 1e-10}
    )
    assert opt.success
    return min((0.0, opt.x, 1.0), key=loss)


def run(name):
    old = E.read_old("joint_" + name)
    pages = E.corpus.load(name)
    blocks = {f: [p for p in pages if p["fold"] == f] for f in range(3)}
    res = []
    learned = {}
    for f, test in blocks.items():
        wt = old["weights"][str(f)]
        k = estimate(blocks, f, wt)
        learned[f] = float(k)
        train = [p for p in pages if p["fold"] != f]
        for p, arr in trials(train, test, wt, True):
            base, limited, actual, chars, extra, eligible = arr.T
            improved = k * base + (1 - k) * limited
            sums = {
                "actual": actual.sum(),
                "eligible": eligible.sum(),
                "base": (chars + extra).sum(),
                "copy": extra.sum(),
                "partial": (chars + k * extra).sum(),
                "limited": chars.sum(),
                "loss": -np.log2(base).sum(),
                "soft_gain": np.log2(improved / base).sum(),
                "hard_gain": np.log2(limited / base).sum(),
                "soft_rare": (np.log2(improved / base) * actual).sum(),
                "soft_else": (np.log2(improved / base) * (1 - actual)).sum(),
            }
            res.append(
                {
                    **meta(p),
                    "n": len(arr),
                    "sums": {s: float(v) for s, v in sums.items()},
                }
            )
    stats = summarize(res)
    for g in ("AB", "A", "B"):
        assert stats[g]["n"] == old["summary"][g]["n"]
        assert (
            abs(
                stats[g]["stats"]["loss"]["mean"]
                - old["summary"][g]["stats"]["windows_loss"]["mean"]
            )
            < 1e-9
        )
    totals = {
        g: {
            key: sum(r["sums"][key] for r in res if r["lang"] in g)
            for key in res[0]["sums"]
        }
        for g in ("AB", "A", "B")
    }
    if name == "ZL":
        assert totals["AB"]["eligible"] == 24939 and totals["AB"]["actual"] == 24
    saved = {
        "reading": name,
        "unrestricted": learned,
        "totals": totals,
        "summary": stats,
        "pages": res,
    }
    (E.OUT / f"familiar_{name}.json").write_text(
        json.dumps(saved, indent=1, allow_nan=False) + "\n"
    )
    print(
        name,
        learned,
        totals["AB"],
        {k: stats["AB"]["stats"][k] for k in ("soft_gain", "hard_gain")},
        flush=True,
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(run, E.READINGS))
