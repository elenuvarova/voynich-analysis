"""Run from the root of voynich-analysis with python3 -I recheck/heldout_codes/experiment.py."""

import argparse
import hashlib
import json
import multiprocessing
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data/heldout-codes-2026-12-13"
sys.path[:0] = [str(HERE), str(ROOT / "scripts")]
import metrics as met
import oracle_handout as bases
import voy

SOURCES = ["ref-rub/F229", "ref-mlu/F120"]
NSEEDS = 5
MASTER = 13122026
# (h, b, m, shuffle the base, postprocessing)
ARMS = {
    "fixed": (0, 0, 0, False, None),
    "blind": (1, 0, 0, False, None),
    "look03": (0.3, 0.9, 0, False, None),
    "look": (1, 0.9, 0, False, None),
    "mis05": (1, 0.9, 0.05, False, None),
    "mis20": (1, 0.9, 0.20, False, None),
    "previous": (1, 0.9, 0, False, "previous"),
    "anywhere": (1, 0.9, 0, False, "anywhere"),
    "padding": (1, 0.9, 0, False, "padding"),
    "shblind": (1, 0, 0, True, None),
    "shlook": (1, 0.9, 0, True, None),
}


def save(filename, data):
    (OUT / filename).write_text(
        json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    )


def flat(pages):
    return [w for p in pages for line in p for w in line]


def manuscript():
    raw = voy.load("data/pages.json")
    ids = {p["page"]: (p["meta"].get("Q"), p["meta"].get("B")) for p in raw}
    pg, starts, languages, masses = {}, {}, {}, defaultdict(Counter)
    pending = False
    for line in voy.lines(raw):
        page, lang, words = line["page"], line["lang"], line["words"]
        if lang not in ("A", "B"):
            continue
        pending |= line["par"]
        if not words:
            continue
        sheet = ids[page]
        assert all(sheet) and lang == languages.setdefault(page, lang)
        masses[sheet][lang] += len(words)
        starts.setdefault(page, []).append(page not in pg or pending)
        pg.setdefault(page, []).append(words)
        pending = False
    assert (
        len(masses) == 48
        and len(pg) == 197
        and all(len(c) == 1 for c in masses.values())
    )
    folds = {}
    for lang in "AB":
        snake = (0, 1, 2, 2, 1, 0) if lang == "A" else (2, 1, 0, 0, 1, 2)
        for j, k in enumerate(
            sorted(
                (k for k in masses if masses[k][lang]),
                key=lambda k: (-masses[k][lang], k),
            )
        ):
            folds[k] = snake[j % 6]
    return [
        {
            "page": name,
            "lang": languages[name],
            "sheet": ids[name],
            "fold": folds[ids[name]],
            "starts": starts[name],
            "lines": lines,
        }
        for name, lines in pg.items()
    ]


def base(name):
    p, _ = bases.load_base(name)
    k, n = 0, 0
    for page in p:
        size = sum(map(len, page))
        if n + size > 7000:
            break
        k += 1
        n += size
    assert n > 0
    return p[:k], p[k:]


def native_lines(pages, n):
    lines = []
    for page in pages:
        for line in page:
            lines.append(line[:n])
            n -= len(lines[-1])
            if not n:
                return lines
    raise ValueError("not enough source tokens")


def book_for(source, target, h, near, seed):
    """Only training pages enter. Reserve a fixed extension for previously unseen words."""
    words, sf = bases.ranked(source)
    codes, tf = bases.ranked(target)
    assert len(words) + 2000 <= len(codes)
    main = bases.quantile_map(len(words), codes)
    used = set(main)
    spare = [x for x in codes if x not in used][-2000:]
    random.Random(seed).shuffle(spare)
    used.update(spare)
    book = {}
    for w, c in zip(words, main, strict=True):
        choices = [c]
        while len(choices) < 1 + int(h * sf[w] ** 0.5):
            options = {y for x in choices for y in near.get(x, ()) if y not in used}
            if not options:
                break
            extra = min(options, key=lambda y: (-tf[y], y))
            assert any(voy.near(extra, a) for a in choices)
            choices.append(extra)
            used.add(extra)
        book[w] = choices
    assert sum(map(len, book.values())) + len(spare) == len(used)
    return book, spare


def complete(initial, spare, stream):
    book = initial.copy()
    for word in stream:
        if word not in book:
            book[word] = [spare[len(book) - len(initial)]]
    return book


def lookup(book, all_neighbours):
    """The FIRST code in the word's list within one edit of the viewed token wins."""
    index = {}
    for w, variants in book.items():
        if len(variants) == 1:
            continue
        d = {}
        for x in variants:
            d.setdefault(x, x)
            for y in all_neighbours.get(x, ()):
                d.setdefault(y, x)
        index[w] = d
    return index


def recut(ws, shape, mode, seed):
    """None marks a slot that carries no source token. Never pad a whole line."""
    rng = random.Random(seed + 1)
    stream = iter(ws)
    output = []
    for p in shape:
        page = []
        for n in p:
            mask = [
                mode == "padding" and n > 1 and rng.random() < 0.03 for _ in range(n)
            ]
            if all(mask):
                mask[0] = False
            page.append([None if pad else next(stream) for pad in mask])
        output.append(page)
    return output


def write(source, book, weights, near, view, b, m, seed):
    rng_b, rng_w, rng_m, rng_err = [random.Random(seed + i) for i in range(2, 6)]
    pages = []
    looked = changed = 0
    for p in source:
        page, history, prev = [], [], []
        for line in p:
            coded = []
            for j, w in enumerate(line):
                if w is None:
                    coded.append(None)
                    continue
                choices = book[w]
                x = choices[0]
                if len(choices) > 1:
                    # Draw the fallback even when looking, for paired random streams.
                    x = rng_w.choices(choices, weights=[weights[c] for c in choices])[0]
                    if rng_b.random() < b:
                        found = view[w].get(prev[j]) if j < len(prev) else None
                        if not found:
                            for y in reversed(history[-100:]):
                                found = view[w].get(y)
                                if found:
                                    break
                        if found:
                            x = found
                            looked += 1
                if rng_m.random() < m and near.get(x):
                    x = rng_err.choice(near[x])
                    changed += 1
                coded.append(x)
                history.append(x)
            page.append(coded)
            prev = coded
        pages.append(page)
    return pages, looked, changed


def copy_slots(coded, mode, seed):
    if mode is None:
        return coded
    rng, choice = random.Random(seed + 6), random.Random(seed + 7)
    output = []
    for pg in coded:
        page = []
        for line in pg:
            ready = [j for j, x in enumerate(line) if x is not None]
            out = list(line)
            for j, x in enumerate(line):
                if mode == "previous" and j > 0 and rng.random() < 0.008:
                    out[j] = line[j - 1]
                elif mode == "anywhere" and len(line) > 1 and rng.random() < 0.03:
                    i = choice.randrange(len(line) - 1)
                    out[j] = line[i + (i >= j)]
                elif mode == "padding" and x is None:
                    out[j] = line[choice.choice(ready)]
            assert all(out)
            page.append(out)
        output.append(page)
    return output


def accuracy(source, coded, langs, initial, inv):
    """The reference is used only AFTER decoding with the full table and the padding mask."""
    out = {}
    for group in ("AB", "A", "B"):
        n = slots = correct = wrong = unknown = exact = nl = 0
        new = known_correct = 0
        new_types = set()
        for ref, pg, lang in zip(source, coded, langs, strict=True):
            if lang not in group:
                continue
            for line, output in zip(ref, pg, strict=True):
                slots += len(line)
                nl += 1
                ok = True
                for w, c in zip(line, output, strict=True):
                    if w is None:
                        continue
                    n += 1
                    decoded = inv.get(c)
                    if w not in initial:
                        new += 1
                        new_types.add(w)
                    if decoded == w:
                        correct += 1
                        known_correct += w in initial
                    else:
                        ok = False
                        if decoded is None:
                            unknown += 1
                        else:
                            wrong += 1
                exact += ok
        assert n == correct + unknown + wrong
        out[group] = {
            "input": n,
            "slots": slots,
            "correct": correct,
            "wrong": wrong,
            "unknown": unknown,
            "accuracy": correct / n,
            "prior_accuracy": known_correct / n,
            "new_tokens": new,
            "new_types": len(new_types),
            "exact_lines": exact,
            "line_accuracy": exact / nl,
            "payload": n / slots,
            "correct_per_slot": correct / slots,
        }
    return out


def checks():
    met.checks()
    ms = manuscript()
    assert len({p["page"] for p in ms}) == len(ms)
    full = met.evaluate(
        [p["lines"] for p in ms], [p["lang"] for p in ms], [p["starts"] for p in ms]
    )
    a = full["AB"]
    assert (
        a["n"],
        a["same_hits"],
        a["same_total"],
        a["other_hits"],
        a["other_total"],
        a["copies"],
        a["adjacent"],
    ) == (34309, 104287, 5034478, 5075886, 324313090, 283, 30274)
    assert abs(a["FF20"] - 0.7468283915234044) < 1e-10
    for fold in range(3):
        train = [p["lines"] for p in ms if p["fold"] != fold]
        test = [p for p in ms if p["fold"] == fold]
        assert not {p["sheet"] for p in test} & {
            p["sheet"] for p in ms if p["fold"] != fold
        }
        print(
            "held out",
            fold,
            len(test),
            "pages",
            len(flat([p["lines"] for p in test])),
            "tokens, training vocab",
            len(set(flat(train))),
            flush=True,
        )
    save("reference.json", full)
    save(
        "split.json",
        [
            {
                **{k: v for k, v in p.items() if k != "lines"},
                "lengths": list(map(len, p["lines"])),
            }
            for p in ms
        ],
    )
    print(
        "Checks passed. Reference n, on, off, copies:",
        a["n"],
        a["same"],
        a["other"],
        a["copies"],
        flush=True,
    )


def job(task):
    fold, bi = task
    start = time.monotonic()
    name = SOURCES[bi]
    bid = name.split("/")[-1]
    seed = MASTER + 100000 * fold + 10000 * bi
    ms = manuscript()
    target_train = [p["lines"] for p in ms if p["fold"] != fold]
    held = [p for p in ms if p["fold"] == fold]
    target = [p["lines"] for p in held]
    shape = [list(map(len, p)) for p in target]
    groups = [p["lang"] for p in held]
    starts = [p["starts"] for p in held]
    target_n = sum(map(sum, shape))
    source_train, source_rest = base(name)
    native = native_lines(source_rest, target_n)
    plain = [w for line in native for w in line]
    assert plain == flat(source_rest)[:target_n]
    weights = Counter(flat(target_train))
    near = met.graph(weights)
    all_near = met.graph(weights, 1)
    result = {
        "source": bid,
        "fold": fold,
        "train_pages": len(source_train),
        "train_n": len(flat(source_train)),
        "train_types": len(set(flat(source_train))),
        "train_codes": len(weights),
        "held_sheets": len({p["sheet"] for p in held}),
        "held_n": target_n,
        "native": met.repeats(native),
        "ms": met.evaluate(target, groups, starts),
        "books": {},
        "runs": {},
    }
    books = {}
    for h in (0, 0.3, 1):
        book, spare = book_for(source_train, target_train, h, near, seed)
        books[h] = (book, spare, lookup(book, all_near))
        result["books"][str(h)] = {
            "multi": sum(len(v) > 1 for v in book.values()),
            "assigned": sum(map(len, book.values())),
        }
    src = recut(plain, shape, None, seed)
    assert flat(src) == plain
    result["recut"] = met.repeats([line for pg in src for line in pg])
    for arm, (h, b, m, shuffle, mode) in ARMS.items():
        initial, spare, view = books[h]
        trials = []
        for rep in range(1 if arm == "fixed" else NSEEDS):
            rseed = seed + 100 * rep
            ws = plain[:]
            if shuffle:
                random.Random(rseed).shuffle(ws)
            source = recut(ws, shape, mode, rseed)
            stream = [w for w in flat(source) if w is not None]
            assert stream == ws[: len(stream)]
            book = complete(initial, spare, stream)
            inv = {c: w for w, cs in book.items() for c in cs}
            assert (
                len(inv) == sum(map(len, book.values())) and set(inv) <= weights.keys()
            )
            before, nlook, nmis = write(source, book, weights, near, view, b, m, rseed)
            if not m:
                assert all(
                    inv[c] == w
                    for w, c in zip(flat(source), flat(before), strict=True)
                    if w is not None
                )
            coded = copy_slots(before, mode, rseed)
            assert [list(map(len, p)) for p in coded] == shape
            measures = met.evaluate(coded, groups, starts)
            decoded = accuracy(source, coded, groups, initial, inv)
            for key, stats in measures.items():
                stats.update(decoded[key])
                assert stats["n"] == result["ms"][key]["n"] == stats["slots"]
                if not m and mode in (None, "padding"):
                    assert stats["accuracy"] == 1 and stats["line_accuracy"] == 1
                if mode is None and not m:
                    original = met.repeats(
                        [line for g, p in zip(groups, source) if g in key for line in p]
                    )
                    assert stats["copies"] <= original["copies"]
                    assert stats["expected"] <= original["expected"] + 1e-10
                    if not h:
                        assert stats["copies"] == original["copies"]
                        assert abs(stats["expected"] - original["expected"]) < 1e-10
            trials.append(
                {
                    "seed": rseed,
                    "looked": nlook,
                    "errors": nmis,
                    "checksum": hashlib.sha256(json.dumps(coded).encode()).hexdigest(),
                    "groups": measures,
                }
            )
        result["runs"][arm] = trials
        print(f"{bid} {fold} {arm} done {time.monotonic() - start:.1f}s", flush=True)
    save(f"{bid}-{fold}.json", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    checks()
    if args.check:
        return
    with multiprocessing.get_context("spawn").Pool(args.jobs) as pool:
        pool.map(job, [(f, b) for f in range(3) for b in range(2)])


if __name__ == "__main__":
    main()
