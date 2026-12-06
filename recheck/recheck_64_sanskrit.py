"""Independent recount of section 64, measure (b), for Sanskrit.

Published: Ramayana with sandhi needs 52 end->start pairs to carry 80 % of the
positive junction association (manuscript: 15). Copilot's P3 recheck could not
fetch the Sanskrit data (HTTP 403), so the 52 was never rechecked.

Written from the description in docs/findings.md, section 64 (texts, signs,
measures). Nothing is imported from scripts/. Standard library only.
Run: python3 -I recheck/recheck_64_sanskrit.py
"""
import glob
import hashlib
import json
import math
import os
import random
import sys
import unicodedata
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N_WORDS = 34857
SHUFFLES = 200
SEED = 64

# IAST: aspirates and diphthongs are one sign each (findings, section 64).
DIGRAPHS = ["kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh", "ph", "bh", "ai", "au"]
LETTERS = set("aāiīuūṛṝḷḹeokgṅcjñṭḍṇtdnpbmyrlvśṣshṃḥ'")


def signs(word):
    """Split an IAST word into signs; each sign becomes one symbol."""
    word = unicodedata.normalize("NFC", word.lower())
    out, i = [], 0
    while i < len(word):
        two = word[i:i + 2]
        if two in DIGRAPHS:
            out.append(two)
            i += 2
        elif word[i] in LETTERS:
            out.append(word[i])
            i += 1
        else:
            i += 1  # punctuation, digits, dandas
    return tuple(out)


def read_conllu(path):
    """Yield (text_line, surface_tokens, unsandhied_per_token) per sentence.

    A multiword token (range id) is one surface word; its unsandhied form is
    the concatenation of its parts, so both records keep the edition's word
    boundaries (findings, section 64)."""
    text, surface, plain, end = None, [], [], 0
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if line.startswith("# text = "):
                text = line[len("# text = "):]
            elif not line.strip():
                if text is not None:
                    yield text, surface, plain
                text, surface, plain, end = None, [], [], 0
            elif not line.startswith("#"):
                cols = line.split("\t")
                tid = cols[0]
                if "-" in tid:
                    surface.append(cols[1])
                    plain.append("")
                    end = int(tid.split("-")[1])
                    continue
                if "." in tid:
                    continue
                misc = dict(kv.split("=", 1) for kv in cols[9].split("|") if "=" in kv)
                form = misc.get("Unsandhied", cols[1])
                if int(tid) <= end:
                    plain[-1] += form
                else:
                    surface.append(cols[1])
                    plain.append(form)
    if text is not None:
        yield text, surface, plain


def sanskrit_lines():
    files = sorted(glob.glob(os.path.join(ROOT, "data/sandhi/dcs/*.conllu")))
    sandhi, plain, skipped, kept_words = [], [], 0, 0
    for path in files:
        for text, surface, unsandhied in read_conllu(path):
            toks = text.split()
            if [signs(t) for t in toks] != [signs(t) for t in surface]:
                skipped += 1
                continue
            line = [s for s in (signs(t) for t in toks) if s]
            pline = [s for s in (signs(w) for w in unsandhied) if s]
            if kept_words + len(line) > N_WORDS:
                line = line[:N_WORDS - kept_words]
                pline = pline[:len(line)]
            sandhi.append(line)
            plain.append(pline)
            kept_words += len(line)
            if kept_words >= N_WORDS:
                return files, sandhi, plain, skipped
    return files, sandhi, plain, skipped


def manuscript_lines():
    with open(os.path.join(ROOT, "data/pages.json"), encoding="utf-8") as fh:
        pages = json.load(fh)
    return [[tuple(w) for w in ln["words"] if w] for p in pages for ln in p["lines"]]


def contributions(pairs):
    n = len(pairs)
    joint = Counter(pairs)
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    return {pr: c / n * math.log2(c * n / (left[pr[0]] * right[pr[1]]))
            for pr, c in joint.items()}


def edge_pairs(lines):
    return [(a[-1], b[0]) for ln in lines for a, b in zip(ln, ln[1:])]


def cover(values, fracs):
    pos = sorted((v for v in values if v > 0), reverse=True)
    total, out = sum(pos), {}
    for f in fracs:
        run = 0.0
        for i, v in enumerate(pos, 1):
            run += v
            if run >= f * total - 1e-12:
                out[f] = i
                break
    return out, len(pos)


def measure(lines, fracs=(0.7, 0.8, 0.9)):
    """Junction excess and pair counts under two definitions of 'pair':

    seen  -- only end->start pairs that occur in the text;
    grid  -- every end x start combination of the text's own ends and starts.
             A pair that never occurs gets excess 0 - (mean shuffled term);
             a shuffled term can be negative, so an absent pair can carry
             positive excess (a combination the text avoids)."""
    pairs = edge_pairs(lines)
    obs = contributions(pairs)
    rng = random.Random(SEED)
    null_sum, null_mi = Counter(), []
    for _ in range(SHUFFLES):
        shuf = []
        for ln in lines:
            ln = list(ln)
            rng.shuffle(ln)
            shuf.append(ln)
        c = contributions(edge_pairs(shuf))
        null_mi.append(sum(c.values()))
        for pr, v in c.items():
            null_sum[pr] += v
    seen = [v - null_sum[pr] / SHUFFLES for pr, v in obs.items()]
    ends = {w[-1] for ln in lines for w in ln}
    starts = {w[0] for ln in lines for w in ln}
    grid = [obs.get((e, b), 0.0) - null_sum[(e, b)] / SHUFFLES
            for e in ends for b in starts]
    strength = sum(obs.values()) - sum(null_mi) / SHUFFLES
    assert abs(sum(grid) - strength) < 1e-9  # grid decomposes the excess exactly
    first = Counter(b for _, b in pairs)
    nf = sum(first.values())
    h_first = -sum(c / nf * math.log2(c / nf) for c in first.values())
    return strength, strength / h_first, cover(seen, fracs), cover(grid, fracs)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]


def selftest():
    # Sign split checks from section 64 plus a few more.
    cases = {
        "caikapriyadarśanaḥ": ["c", "ai", "k", "a", "p", "r", "i", "y", "a", "d",
                               "a", "r", "ś", "a", "n", "a", "ḥ"],
        "'nasūyakaḥ": ["'", "n", "a", "s", "ū", "y", "a", "k", "a", "ḥ"],
        "bhagavān": ["bh", "a", "g", "a", "v", "ā", "n"],
        "mahaujāḥ": ["m", "a", "h", "au", "j", "ā", "ḥ"],
    }
    for w, want in cases.items():
        got = list(signs(w))
        assert got == want, (w, got)
    # Planted table: five pairs on shuffled words must be found in <= 5 pairs.
    rng = random.Random(1)
    alpha = "abcdefghij"
    words = [tuple(rng.choice(alpha) for _ in range(rng.randint(2, 5)))
             for _ in range(20000)]
    table = {"a": "b", "c": "d", "e": "f", "g": "h", "i": "j"}
    lines, cur = [], []
    for w in words:
        if cur and cur[-1][-1] in table and rng.random() < 0.8:
            w = (table[cur[-1][-1]],) + w[1:]
        cur.append(w)
        if len(cur) == 9:
            lines.append(cur)
            cur = []
    s, _, (seen, _), (grid, _) = measure(lines, fracs=(0.8,))
    print(f"selftest: signs ok; planted 5-pair table -> {seen[0.8]} (seen) /"
          f" {grid[0.8]} (grid) pairs at 80 %, strength {s:.3f} bits")
    assert seen[0.8] <= 5


def main():
    selftest()
    files, sandhi, plain, skipped = sanskrit_lines()
    print(f"Sanskrit: {len(files)} CoNLL-U files, first file sha256 {sha(files[0])}")
    print(f"  half-verses used {len(sandhi)}, skipped (text != parse) {skipped},"
          f" words with sandhi {sum(map(len, sandhi))}, without {sum(map(len, plain))}")
    rows = [
        ("manuscript (EVA)", manuscript_lines(), "0.181 / 5.8 % / 15"),
        ("Ramayana, sandhi", sandhi, "0.786 / 18.0 % / 52"),
        ("Ramayana, no sandhi", plain, "0.088 / 2.0 % / 49"),
    ]
    print("\nbits = junction excess over within-line shuffle; share = of H(first sign);"
          " pairs to reach 70/80/90 % of the positive excess; pos = pairs with positive excess")
    print(f"{'text':22} {'bits':>6} {'share':>6} | {'seen pairs 70/80/90':>20} {'pos':>4}"
          f" | {'grid pairs 70/80/90':>20} {'pos':>4} | findings bits/share/80%")
    for name, lines, pub in rows:
        st, share, (c1, n1), (c2, n2) = measure(lines)
        a = f"{c1[0.7]}/{c1[0.8]}/{c1[0.9]}"
        b = f"{c2[0.7]}/{c2[0.8]}/{c2[0.9]}"
        print(f"{name:22} {st:6.3f} {share:6.1%} | {a:>20} {n1:4d} | {b:>20} {n2:4d} | {pub}")

if __name__ == "__main__":
    sys.exit(main())
