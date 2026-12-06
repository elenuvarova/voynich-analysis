#!/usr/bin/env python3
"""Independent approximate recheck of sections 63-65; standard library only.

Run: python3 -I recheck/recheck_63_65.py
The implementation uses only data/ and does not import from scripts/.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import random
import re
import statistics
import hashlib
import unicodedata as U

ROOT = Path(__file__).resolve().parents[1]
SEED = 6365
SHUFFLES = 20
GRID = (0.0,) + tuple(sorted(set(i / 100 for i in range(1, 51, 5)) | {0.5}))
FEATURES = ("page", "recent", "junction", "edge", "bifolio")


def load_pages():
    pages = []
    for row in json.loads((ROOT / "data/pages.json").read_text(encoding="utf-8")):
        lines = []
        for line in row["lines"]:
            if not line["loc"].startswith("P"):
                continue
            words = [w for w in line["words"] if re.fullmatch(r"[a-z]+", w)]
            if words:
                lines.append(words)
        pages.append({
            "id": row["page"],
            "sheet": (row["meta"].get("Q"), row["meta"].get("B")),
            "lines": lines,
        })
    return pages


def split_pages(pages):
    return (
        [p for i, p in enumerate(pages) if i % 4 == 0],
        [p for i, p in enumerate(pages) if i % 4 == 2],
        [p for i, p in enumerate(pages) if i % 2 == 1],
    )


def edit_one(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


class Ladder:
    def __init__(self, train):
        self.train = train
        self.word_counts = Counter(w for p in train for line in p["lines"] for w in line)
        self.vocab = set(self.word_counts)
        self.vocab.add("<UNK>")
        self.alpha = 0.1
        self.total = sum(self.word_counts.values())
        self.denominator = self.total + self.alpha * len(self.vocab)
        self.pbase = {
            w: (self.word_counts.get(w, 0) + self.alpha) / self.denominator
            for w in self.vocab
        }
        self.sign_first = Counter()
        self.sign_last = Counter()
        self.transitions = defaultdict(Counter)
        self.edge_counts = defaultdict(Counter)
        self.sheet_counts = defaultdict(Counter)
        self.signs = set()
        for page in train:
            self.sheet_counts[page["sheet"]].update(
                w for line in page["lines"] for w in line
            )
            for line in page["lines"]:
                for i, word in enumerate(line):
                    self.signs.add(word[0])
                    self.signs.add(word[-1])
                    self.sign_first[word[0]] += 1
                    self.sign_last[word[-1]] += 1
                    prior = line[i - 1][-1] if i else "^"
                    self.transitions[prior][word[0]] += 1
                    self.edge_counts[i == len(line) - 1][word[-1]] += 1
        self.neighbor_cache = {}
        self.deletions = defaultdict(set)
        for word in self.word_counts:
            for i in range(len(word)):
                self.deletions[word[:i] + word[i + 1:]].add(word)
        self.sheet_totals = {
            sheet: sum(counts.values()) for sheet, counts in self.sheet_counts.items()
        }
        self._build_sign_predictors()

    def _build_sign_predictors(self):
        signs = sorted(self.signs)
        k = max(1, len(signs))
        total_first = sum(self.sign_first.values())
        self.pfirst = {
            c: (self.sign_first[c] + 1) / (total_first + k) for c in signs
        }
        self.char_ratios = {}
        for prior in set(self.transitions) | {"^"}:
            counts = self.transitions[prior]
            n = sum(counts.values())
            conditional = {c: (counts[c] + 1) / (n + k) for c in signs}
            ratios = {c: conditional[c] / self.pfirst[c] for c in signs}
            z = sum(self.pbase[w] * ratios.get(w[0], 1.0) for w in self.vocab)
            self.char_ratios[prior] = {c: r / z for c, r in ratios.items()}
        self.edge_ratios = {}
        for at_end in (False, True):
            counts = self.edge_counts[at_end]
            n = sum(counts.values())
            conditional = {c: (counts[c] + 1) / (n + k) for c in signs}
            z = sum(self.pbase[w] * conditional.get(w[-1], 1 / k) for w in self.vocab)
            self.edge_ratios[at_end] = {c: v / z for c, v in conditional.items()}

    def _word(self, word):
        return word if word in self.word_counts else "<UNK>"

    def _neighbors(self, word):
        if word in self.neighbor_cache:
            return self.neighbor_cache[word]
        candidates = set()
        for i in range(len(word)):
            candidates.update(self.deletions.get(word[:i] + word[i + 1:], ()))
        found = [candidate for candidate in candidates if edit_one(word, candidate)]
        self.neighbor_cache[word] = found
        return found

    def feature_probability(self, name, word, page, history, prior, at_end):
        target = self._word(word)
        p = self.pbase[target]
        if name == "page":
            counts = Counter(history)
            n = sum(counts.values())
            return (counts[target] + 0.1 * p) / (n + 0.1) if n else p
        if name == "recent":
            weights = Counter()
            for old in history[-20:]:
                neighbors = self._neighbors(old)
                if neighbors:
                    weight = 1 / len(neighbors)
                    for candidate in neighbors:
                        weights[candidate] += weight
            z = sum(weights.values())
            return (weights[target] / z) if z else p
        if name == "junction":
            return p * self.char_ratios.get(prior, {}).get(word[0], 1.0)
        if name == "edge":
            return p * self.edge_ratios[at_end].get(word[-1], 1.0)
        if name == "bifolio":
            counts = self.sheet_counts[page["sheet"]]
            n = self.sheet_totals.get(page["sheet"], 0)
            return (counts[target] + 0.1 * p) / (n + 0.1) if n else p
        raise ValueError(name)

    def predict(self, pages, order, lambdas):
        scores = []
        by_page = []
        for page in pages:
            history = []
            score = 0.0
            for line in page["lines"]:
                prior = "^"
                for i, word in enumerate(line):
                    target = self._word(word)
                    prob = self.pbase[target]
                    for name in order:
                        q = self.feature_probability(
                            name, word, page, history, prior, i == len(line) - 1
                        )
                        lam = lambdas[name]
                        prob = (1 - lam) * prob + lam * q
                    score += math.log(max(prob, 1e-300))
                    history.append(word)
                    prior = word[-1]
            scores.append(score)
            by_page.append(score)
        return scores, by_page

    def word_probabilities(self, pages, order, lambdas):
        result = []
        for page in pages:
            history = []
            page_result = []
            for line in page["lines"]:
                prior = "^"
                line_result = []
                for i, word in enumerate(line):
                    target = self._word(word)
                    prob = self.pbase[target]
                    for name in order:
                        q = self.feature_probability(
                            name, word, page, history, prior, i == len(line) - 1
                        )
                        lam = lambdas[name]
                        prob = (1 - lam) * prob + lam * q
                    line_result.append(prob)
                    history.append(word)
                    prior = word[-1]
                page_result.append(line_result)
            result.append(page_result)
        return result

    def fit_order(self, tune, evaluate, order):
        lambdas = {}
        previous, _ = self.predict(tune, (), lambdas)
        gains = {}
        for name in order:
            best = (-math.inf, 0.0)
            for lam in GRID:
                trial = dict(lambdas, **{name: lam})
                current, _ = self.predict(tune, tuple(lambdas) + (name,), trial)
                gain = sum(current) - sum(previous)
                if gain > best[0]:
                    best = gain, lam
            lambdas[name] = best[1]
            previous, _ = self.predict(tune, tuple(lambdas), lambdas)
        _, page_scores = self.predict(evaluate, order, lambdas)
        return lambdas, page_scores


def db_per_word(log_gain, count):
    return 10 * log_gain / (math.log(10) * count)


def ladder_result(train, tune, test, order):
    model = Ladder(train)
    lambdas, _ = model.fit_order(tune, tune, order)
    current_order = []
    current_scores, _ = model.predict(test, (), lambdas)
    previous_total = sum(current_scores)
    gains = {}
    for name in order:
        current_order.append(name)
        current_scores, _ = model.predict(test, current_order, lambdas)
        total = sum(current_scores)
        gains[name] = db_per_word(total - previous_total, sum(
            len(line) for page in test for line in page["lines"]
        ))
        previous_total = total
    return model, lambdas, gains


def mi_contributions(pairs):
    counts = Counter(pairs)
    n = len(pairs)
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    return {
        pair: count / n * math.log2(count * n / (left[pair[0]] * right[pair[1]]))
        for pair, count in counts.items()
    }


def pair_lines(pages):
    return [[w for w in line if w] for page in pages for line in page["lines"]]


def junction(lines, n_shuffle=SHUFFLES, seed=SEED):
    pairs = [(a[-1], b[0]) for line in lines for a, b in zip(line, line[1:])]
    observed = mi_contributions(pairs)
    rng = random.Random(seed)
    null = Counter()
    for _ in range(n_shuffle):
        shuffled = []
        for line in lines:
            words = line[:]
            rng.shuffle(words)
            shuffled.extend((a[-1], b[0]) for a, b in zip(words, words[1:]))
        for pair, value in mi_contributions(shuffled).items():
            null[pair] += value
    positive = []
    for pair, value in observed.items():
        excess = value - null[pair] / n_shuffle
        if excess > 0:
            positive.append((pair, excess))
    total = sum(value for _, value in positive)
    positive.sort(key=lambda row: (-row[1], row[0]))
    def cover(frac):
        running = 0.0
        for i, (_, value) in enumerate(positive, 1):
            running += value
            if running >= frac * total:
                return i
        return len(positive)
    null_mi = []
    rng = random.Random(seed)
    for _ in range(n_shuffle):
        shuffled = []
        for line in lines:
            words = line[:]
            rng.shuffle(words)
            shuffled.extend((a[-1], b[0]) for a, b in zip(words, words[1:]))
        null_mi.append(sum(mi_contributions(shuffled).values()))
    observed_mi = sum(observed.values())
    return observed_mi - statistics.mean(null_mi), {
        pct: cover(pct / 100) for pct in (70, 80, 90)
    }


class WittenBell:
    def __init__(self, pages, order, reset_words=False):
        self.order = order
        self.alphabet = set("abcdefghijklmnopqrstuvwxyz#")
        self.counts = [Counter() for _ in range(order + 1)]
        self.totals = [Counter() for _ in range(order + 1)]
        for page in pages:
            for line in page["lines"]:
                if reset_words:
                    for word in line:
                        self._add(["^"] + list(word) + ["#"])
                else:
                    seq = ["^"]
                    for word in line:
                        seq.extend(word + "#")
                    self._add(seq)
        self.types = [Counter() for _ in range(order + 1)]
        for k in range(order + 1):
            self.types[k].update(key[:-1] for key in self.counts[k])
        self.cache = {}

    def _add(self, seq):
        for i, char in enumerate(seq):
            if i == 0 and char == "^":
                continue
            for k in range(self.order + 1):
                context = tuple(seq[max(0, i - k):i])
                self.counts[k][context + (char,)] += 1
                self.totals[k][context] += 1

    def probability(self, history, char):
        context = tuple(history[-self.order:])
        key = (context, char)
        if key in self.cache:
            return self.cache[key]
        k = len(context)
        total = self.totals[k].get(context, 0)
        types = self.types[k].get(context, 0)
        if not total:
            value = (self.probability(context[1:], char) if k
                     else 1 / len(self.alphabet))
        else:
            count = self.counts[k].get(context + (char,), 0)
            lower = (self.probability(context[1:], char) if k
                     else 1 / len(self.alphabet))
            value = (count + types * lower) / (total + types)
        self.cache[key] = value
        return value

    def word_probability(self, word, history, reset):
        context = ["^"] if reset else list(history)
        empty_probability = self.probability(context, "#")
        logp = -math.log(max(1 - empty_probability, 1e-300))
        for char in word + "#":
            p = self.probability(context, char)
            logp += math.log(max(p, 1e-300))
            context.append(char)
        return math.exp(logp)


def chain_probabilities(model, pages, reset):
    results = []
    for page in pages:
        page_result = []
        for line in page["lines"]:
            history = ["^"]
            line_result = []
            for word in line:
                line_result.append(model.word_probability(word, history, reset))
                if not reset:
                    history.extend(word + "#")
            page_result.append(line_result)
        results.append(page_result)
    return results


def flatten(nested):
    return [value for page in nested for line in page for value in line]


def mixture_score(base, chain, lam):
    return sum(math.log(max((1 - lam) * p + lam * q, 1e-300))
               for p, q in zip(flatten(base), flatten(chain)))


def fit_mixture_lambda(base, chain):
    return max(GRID, key=lambda lam: mixture_score(base, chain, lam))


def main():
    assert edit_one("abc", "abx") and edit_one("abc", "abxc")
    assert not edit_one("abc", "axd")
    assert abs(sum(mi_contributions([
        ("a", "x"), ("a", "y"), ("b", "x"), ("b", "y")
    ]).values())) < 1e-12
    assert abs(sum(mi_contributions([("a", "x"), ("b", "y")]).values()) - 1) < 1e-12
    pages = load_pages()
    train, tune, test = split_pages(pages)
    print(f"Independent recheck 63–65; seed={SEED}; within-line shuffles={SHUFFLES}")
    print(f"Manuscript data: pages={len(pages)}, train/tune/test pages={len(train)}/{len(tune)}/{len(test)}")
    for name in ("data/pages.json", "data/verse/dante.txt"):
        path = ROOT / name
        if path.exists():
            print(f"SHA256 {name} {hashlib.sha256(path.read_bytes()).hexdigest()}")

    results = {}
    default_order = FEATURES
    for label, order in (
        ("order as §63", default_order),
        ("junction first", ("junction",) + tuple(x for x in FEATURES if x != "junction")),
        ("junction last", tuple(x for x in FEATURES if x != "junction") + ("junction",)),
    ):
        model, lambdas, gains = ladder_result(train, tune, test, order)
        total = sum(gains.values())
        share = 100 * gains["junction"] / total if total else 0
        results[label] = (gains, total, share)
        print(f"\nLadder {label}: tuned on even-page tuning subset; evaluated on odd pages")
        print("  lambdas:", ", ".join(f"{name}={lambdas[name]:.2f}" for name in order))
        print("  gains dB/word:", ", ".join(f"{name}={gains[name]:+.3f}" for name in order))
        print(f"  total={total:+.3f} dB/word; junction share={share:.1f}%")

    ms_lines = pair_lines(pages)
    strength, counts = junction(ms_lines)
    print("\nJunction concentration: positive per-pair MI contribution minus mean within-line shuffle")
    print(f"  manuscript: {strength:.4f} bits; positive-pair counts at 70/80/90%="
          f"{counts[70]}/{counts[80]}/{counts[90]} (findings: 15 at 80%)")
    dante_path = ROOT / "data/verse/dante.txt"
    if dante_path.exists():
        dante = []
        canto = []
        for line in dante_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("=="):
                if canto:
                    dante.extend(canto[1:])
                canto = []
                continue
            if not line.strip() or re.match(r"^[a-z]{2,3}:", line):
                continue
            words = ["".join(c for c in U.normalize("NFD", w.lower())
                             if U.category(c).startswith("L"))
                     for w in line.split()]
            words = [w for w in words if w]
            if words:
                canto.append(words)
        if canto:
            dante.extend(canto[1:])
        d_strength, d_counts = junction(dante)
        print(f"  Dante (available-text approximation): {d_strength:.4f} bits; "
              f"70/80/90% pairs={d_counts[70]}/{d_counts[80]}/{d_counts[90]} "
              "(findings: 29 at 80%)")
    else:
        print("  Dante unavailable")
    sandhi_files = list((ROOT / "data/sandhi").rglob("*.conllu")) if (ROOT / "data/sandhi").exists() else []
    if not sandhi_files:
        print("  Sanskrit with sandhi unavailable: no data/sandhi/**/*.conllu; findings value 52 not independently checked")

    # A character-chain comparison estimates what cross-word context adds over a
    # word-reset chain; it is deliberately not called the section-65 full model.
    ladder, lambdas, _ = ladder_result(train, tune, test, default_order)
    chain_word = WittenBell(train, 5, reset_words=True)
    chain_line = WittenBell(train, 8, reset_words=False)
    ladder_tune = ladder.word_probabilities(tune, default_order, lambdas)
    ladder_test = ladder.word_probabilities(test, default_order, lambdas)
    word_tune = chain_probabilities(chain_word, tune, True)
    line_tune = chain_probabilities(chain_line, tune, False)
    word_test = chain_probabilities(chain_word, test, True)
    line_test = chain_probabilities(chain_line, test, False)
    lambda_word = fit_mixture_lambda(ladder_tune, word_tune)
    lambda_line = fit_mixture_lambda(ladder_tune, line_tune)
    score_ladder = sum(math.log(max(p, 1e-300)) for p in flatten(ladder_test))
    score_word = mixture_score(ladder_test, word_test, lambda_word)
    score_line = mixture_score(ladder_test, line_test, lambda_line)
    nwords = sum(len(line) for page in test for line in page["lines"])
    gain_word = db_per_word(score_word - score_ladder, nwords)
    gain_line = db_per_word(score_line - score_ladder, nwords)
    residual = db_per_word(score_line - score_word, nwords)
    print("\nSection 65 proxy: Witten–Bell character chains, word-reset vs across words")
    print(f"  tuned mixture shares: word-only={lambda_word:.2f}, across-words={lambda_line:.2f}")
    print(f"  6W-ladder={gain_word:+.3f}, 6A-ladder={gain_line:+.3f}, "
          f"6A-6W={residual:+.3f} dB/word "
          "(findings: +0.114; language comparisons: +0.90…+1.23)")
    print("  Note: memory limits and model features differ from §65; see report caveats.")


if __name__ == "__main__":
    main()
