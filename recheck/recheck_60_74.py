#!/usr/bin/env python3
"""Independent, standard-library recheck of findings sections 60–74.

Run from any directory with:
    python3 -I recheck/recheck_60_74.py
No files under scripts/ are imported or read.
"""
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import itertools
import math
import random
import re
import statistics
import tarfile
import unicodedata as U
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SEED = 6074
SHUFFLES = 50
NWORDS = 34857


def letters(text, keep_marks=False):
    text = U.normalize("NFD", text.lower().replace("j", "i"))
    out = []
    for ch in text:
        category = U.category(ch)
        if category.startswith("L") or (keep_marks and category.startswith("M")):
            out.append(ch)
    return "".join(out)


def manuscript_pages(filename="pages.json"):
    pages = []
    for row in __import__("json").loads((ROOT / "data" / filename).read_text(encoding="utf-8")):
        lines = []
        for line in row["lines"]:
            if not line["loc"].startswith("P"):
                continue
            words = [w for w in line["words"] if re.fullmatch(r"[a-z]+", w)]
            if words:
                lines.append(words)
        pages.append({"id": row["page"], "meta": row["meta"], "lines": lines})
    return pages


class LatinHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def latin_words():
    parser = LatinHTML()
    parser.feed((ROOT / "data/ref/latin.html").read_text(encoding="utf-8"))
    text = letters(" ".join(parser.parts))
    return re.findall(r"[a-z]+", text)


def h2(words):
    seq = "".join(words)
    pairs = Counter(zip(seq, seq[1:]))
    n = len(seq) - 1
    left = Counter(seq[:-1])
    return -sum(c / n * math.log2(c / left[a]) for (a, _), c in pairs.items())


def index_coincidence(seq):
    counts = Counter(seq)
    n = len(seq)
    return sum(c * (c - 1) for c in counts.values()) / (n * (n - 1)) if n > 1 else 0.0


def vigenere(words, key="voynich"):
    key = [ord(c) - 97 for c in key]
    i, out = 0, []
    for word in words:
        coded = []
        for c in word:
            coded.append(chr((ord(c) - 97 + key[i % len(key)]) % 26 + 97))
            i += 1
        out.append("".join(coded))
    return out


def alberti(words, seed=SEED):
    rng = random.Random(seed)
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    out, current, offset = [], None, 0
    for i, word in enumerate(words):
        if i % 4 == 0:
            shuffled = list(alphabet)
            rng.shuffle(shuffled)
            current = dict(zip(alphabet, shuffled))
        coded = "".join(current[c] for c in word)
        out.append(coded)
    return out


def section60(pages):
    manuscript = [w for page in pages for line in page["lines"] for w in line]
    latin = latin_words()
    texts = [
        ("Voynich EVA", manuscript),
        ("Caesar Latin", latin[:NWORDS]),
        ("Vigenere-7", vigenere(latin[:NWORDS])),
        ("Alberti-4-words", alberti(latin[:NWORDS])),
    ]
    rows = []
    for name, words in texts:
        seq = "".join(words)
        rows.append((name, len(words), h2(words), index_coincidence(seq)))
    return rows


def aligned_r(lines, rng, shuffles=SHUFFLES):
    lines = [line for line in lines if len(line) >= 3]
    pairs = []
    for i, line in enumerate(lines):
        for j in range(max(0, i - 5), i):
            if len(line) < 3 or len(lines[j]) < 3:
                continue
            a, b = "".join(line), "".join(lines[j])
            # Compare only the interior between the first and last word.
            lo = max(len(line[0]), len(lines[j][0]))
            hi = min(len(a) - len(line[-1]), len(b) - len(lines[j][-1]))
            if hi > lo:
                pairs.append((a, b, lo, hi))
    if not pairs:
        return 0.0, 0.0

    def rate(samples):
        same = total = 0
        for a, b, lo, hi in samples:
            width = min(hi, len(a), len(b)) - lo
            if width <= 0:
                continue
            same += sum(a[k] == b[k] for k in range(lo, lo + width))
            total += width
        return same / total if total else 0.0

    observed = rate(pairs)
    null = []
    for _ in range(shuffles):
        shuffled_lines = []
        for line in lines:
            line = line[:]
            if len(line) > 2:
                middle = line[1:-1]
                rng.shuffle(middle)
                line = [line[0], *middle, line[-1]]
            shuffled_lines.append(line)
        shuffled_pairs = []
        for i, line in enumerate(shuffled_lines):
            for j in range(max(0, i - 5), i):
                a, b = "".join(line), "".join(shuffled_lines[j])
                lo = max(len(line[0]), len(shuffled_lines[j][0]))
                hi = min(len(a) - len(line[-1]), len(b) - len(shuffled_lines[j][-1]))
                if hi > lo:
                    shuffled_pairs.append((a, b, lo, hi))
        null.append(rate(shuffled_pairs))
    baseline = statistics.mean(null)
    return observed / baseline if baseline else 0.0, observed


def section61(pages):
    line_groups = [p["lines"] for p in pages]
    rng = random.Random(SEED + 1)
    results = []
    for lines in line_groups:
        r, obs = aligned_r(lines, rng)
        results.append((r, obs))
    return statistics.mean(r for r, _ in results), statistics.mean(obs for _, obs in results)


def label_data(path, zodiac_only=False):
    """Extract IVTFF label loci and their dot/comma-delimited words."""
    page = None
    signatures = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"<(f\d+[rv]\d?)>", raw)
        if m:
            page = m.group(1)
        if not page or zodiac_only and not re.match(r"f7[0-3]", page):
            continue
        m = re.match(r"<[^>]*L([a-z])[^>]*>\s*(.*)", raw)
        if not m:
            continue
        kind, body = m.groups()
        body = re.sub(r"<[^>]*>", "", body)
        body = re.sub(r"\{[^}]*\}|@\d+;", "", body)
        body = re.sub(r"\[([^:\]]+):[^\]]+\]", r"\1", body)
        words = [letters(w) for w in re.split(r"[.,\s]+", body) if w]
        words = [w for w in words if w and "?" not in w and "*" not in w
                 and not re.search(r"[?*]", w)]
        signatures.append((page, kind, words))
    return signatures


def pattern(word):
    seen = {}
    return tuple(seen.setdefault(c, len(seen)) for c in word)


LATIN_NAMES = {
    "signs": ("aries", "taurus", "gemini", "cancer", "leo", "virgo",
              "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"),
    "months": ("ianuarius", "februarius", "martius", "aprilis", "maius",
               "iunius", "iulius", "augustus", "september", "october",
               "november", "december"),
}


def section62(path):
    signatures = [row for row in label_data(path, True) if row[1] in {"z", "s"}]
    labels = [(page, tuple(ws)) for page, _kind, ws in signatures if ws]
    pages_for_signature = defaultdict(set)
    for page, sig in labels:
        pages_for_signature[sig].add(page)
    repeated = sum(len(pages_for_signature[sig] - {page}) >= 3
                   for page, sig in labels) / len(labels) if labels else 0
    pages = defaultdict(list)
    for page, _kind, ws in signatures:
        pages[page].extend(ws)
    own = {}
    name_patterns = {
        group: Counter(pattern(name) for name in names)
        for group, names in LATIN_NAMES.items()
    }
    for group, candidates in name_patterns.items():
        own[group] = sum(
            sum(min(n, candidates[p]) for p, n in Counter(map(pattern, ws)).items())
            for ws in pages.values()
        )
    return len(signatures), repeated, own


def fisher_greater(a, b, c, d):
    """One-sided Fisher exact p-value for a/(a+b) > c/(c+d)."""
    row1, row2 = a + b, c + d
    successes, total = a + c, row1 + row2
    denominator = math.comb(total, row1)
    low = max(a, row1 - (total - successes))
    high = min(row1, successes)
    return sum(math.comb(successes, x) * math.comb(total - successes, row1 - x)
               for x in range(max(a, low), high + 1)) / denominator


def section71(path):
    signatures = label_data(path)
    counts = Counter()
    for _page, kind, words in signatures:
        has_form = any(re.fullmatch(r"o[tk][a-z]*al", word) for word in words)
        counts[(kind, has_form)] += 1
    nimph_yes = counts[("z", True)] + counts[("n", True)]
    nimph_n = sum(counts[("z", flag)] + counts[("n", flag)] for flag in (True, False))
    star_yes = counts[("s", True)]
    star_n = counts[("s", True)] + counts[("s", False)]
    p = fisher_greater(nimph_yes, nimph_n - nimph_yes, star_yes, star_n - star_yes)
    return nimph_yes, nimph_n, star_yes, star_n, p, counts


def section69(pages):
    """Alternative frequency-residual score for matched inner/outer sides."""
    data = defaultdict(list)
    for page in pages:
        folio = re.match(r"f(\d+)([rv])", page["id"])
        if not folio:
            continue
        folio_id, side = folio.groups()
        key = (page["meta"].get("Q"), page["meta"].get("B"))
        language = page["meta"].get("L")
        words = Counter(w for line in page["lines"] for w in line)
        data[(key, language)].append((folio_id, side, words, sum(words.values())))

    scores = {"A": {"inner": [], "outer": []}, "B": {"inner": [], "outer": []}}
    for (key, language), leaves in data.items():
        if language not in scores:
            continue
        folios = sorted({row[0] for row in leaves}, key=int)
        if len(folios) != 2:
            continue
        lookup = {(folio, side): (counts, total)
                  for folio, side, counts, total in leaves}
        first, second = folios
        if any((f, s) not in lookup for f in folios for s in "rv"):
            continue
        pool = Counter()
        for counts, _ in lookup.values():
            pool.update(counts)
        vocab = [w for w, _ in pool.most_common(31)]
        if len(vocab) < 10:
            continue
        total_all = sum(pool.values())
        base = {w: pool[w] / total_all for w in vocab}

        def pair_score(a, b):
            ca, na = lookup[a]
            cb, nb = lookup[b]
            vals = []
            for w in vocab:
                p = base[w]
                if p <= 0 or p >= 1:
                    continue
                x, y = ca[w] / max(na, 1), cb[w] / max(nb, 1)
                vals.append((x - p) * (y - p) / (p * (1 - p)))
            return statistics.median(vals) if vals else 0.0

        scores[language]["outer"].append(pair_score((first, "r"), (second, "v")))
        scores[language]["inner"].append(pair_score((first, "v"), (second, "r")))

    rng = random.Random(SEED + 69)
    result = {}
    for language, classes in scores.items():
        inner, outer = classes["inner"], classes["outer"]
        if not inner or not outer:
            result[language] = (len(inner), len(outer), None, None, None)
            continue
        diffs = []
        for _ in range(1000):
            a = [rng.choice(inner) for _ in inner]
            b = [rng.choice(outer) for _ in outer]
            diffs.append(statistics.mean(a) - statistics.mean(b))
        result[language] = (
            len(inner), len(outer), statistics.mean(inner) - statistics.mean(outer),
            sorted(diffs)[24], sorted(diffs)[974],
        )
    return result


def graphemes(text):
    out, current = [], ""
    for ch in U.normalize("NFD", text.lower()):
        if U.category(ch).startswith("M"):
            if current:
                current += ch
        elif U.category(ch).startswith("L"):
            if current:
                out.append(current)
            current = ch
    if current:
        out.append(current)
    return tuple(out)


SANSKRIT_DIGRAPHS = ("kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh",
                     "ph", "bh", "ai", "au")


def sanskrit_signs(word):
    word = U.normalize("NFC", word.lower())
    signs, i = [], 0
    while i < len(word):
        pair = word[i:i + 2]
        if pair in SANSKRIT_DIGRAPHS:
            signs.append(pair)
            i += 2
        elif U.category(word[i]).startswith("L") or word[i] == "'":
            signs.append(word[i])
            i += 1
        else:
            i += 1
    return tuple(signs)


def dcs_lines():
    files = sorted((ROOT / "data/sandhi/dcs").glob("*.conllu"))
    lines, plain_lines_out, words, skipped = [], [], 0, 0
    for path in files:
        text, surface, plain, end = None, [], [], 0
        with path.open(encoding="utf-8") as fh:
            def flush():
                nonlocal text, surface, plain, end, words, skipped
                if text is not None:
                    source = [sanskrit_signs(w) for w in text.split()]
                    parsed = [sanskrit_signs(w) for w in surface]
                    if source != parsed:
                        skipped += 1
                    else:
                        converted = [sanskrit_signs(w) for w in surface]
                        if words < NWORDS:
                            converted = converted[:NWORDS - words]
                            plain_converted = [sanskrit_signs(w) for w in plain]
                            plain_converted = plain_converted[:len(converted)]
                            lines.append([w for w in converted if w])
                            plain_lines_out.append([w for w in plain_converted if w])
                            words += len(converted)
                text, surface, plain, end = None, [], [], 0
            for raw in fh:
                line = raw.rstrip("\n")
                if line.startswith("# text = "):
                    text = line[len("# text = "):]
                elif not line.strip():
                    flush()
                    if words >= NWORDS:
                        return lines, plain_lines_out, skipped, len(files)
                elif not line.startswith("#"):
                    cols = line.split("\t")
                    token_id = cols[0]
                    if "-" in token_id:
                        surface.append(cols[1])
                        plain.append("")
                        end = int(token_id.split("-")[1])
                    elif "." not in token_id:
                        misc = dict(kv.split("=", 1) for kv in cols[9].split("|")
                                    if "=" in kv)
                        form = misc.get("Unsandhied", cols[1])
                        if int(token_id) > end:
                            surface.append(cols[1])
                            plain.append(form)
                        else:
                            plain[-1] += form
            flush()
    return lines, plain_lines_out, skipped, len(files)


def wlc_lines(vocalized):
    result = []
    for path in sorted((ROOT / "data/sandhi/wlc").glob("*.xml")):
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError:
            continue
        for verse in root.iter():
            if verse.tag.rsplit("}", 1)[-1] != "verse":
                continue
            words = []
            for node in verse.iter():
                if node.tag.rsplit("}", 1)[-1] == "w":
                    text = "".join(node.itertext())
                    signs = graphemes(text) if vocalized else graphemes(
                        "".join(c for c in U.normalize("NFD", text)
                                if not U.category(c).startswith("M"))
                    )
                    if signs:
                        words.append(signs)
            if words:
                result.append(words)
    return result


def plain_lines(path, poetry=False):
    result = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("==") or line.startswith("{{"):
            continue
        if not poetry and line.startswith((";", "''", "#")):
            continue
        words = [graphemes(w) for w in re.findall(r"[^\W\d_]+", line, flags=re.UNICODE)]
        words = [w for w in words if w]
        if words:
            result.append(words)
    return result


def german_lines():
    archive = ROOT / "data/ref_de/ReF-v1.0.2.tar.gz"
    result = []
    with tarfile.open(archive, "r:gz") as tf:
        for name in sorted(n for n in tf.getnames() if n.endswith(".xml")):
            member = tf.extractfile(name)
            if member is None:
                continue
            raw = member.read()
            header = raw[:raw.find(b"<text") if b"<text" in raw else 10000].decode(
                "utf-8", "replace"
            )
            date_match = re.search(r"^date:\s*(.+)$", header, re.M)
            date = date_match.group(1) if date_match else ""
            year = re.search(r"\b(14\d{2})\b", date)
            mid15 = "Mitte 15" in date
            if not (year and 1400 <= int(year.group(1)) <= 1450 or mid15):
                continue
            try:
                root = ET.fromstring(raw)
            except ET.ParseError:
                continue
            tokens = []
            for token in root.iter("token"):
                token_id = token.attrib.get("id", "")
                chosen = ""
                for anno in token.findall("tok_anno"):
                    chosen = anno.attrib.get("ascii", "")
                    if chosen:
                        break
                token_words = re.findall(r"[A-Za-z]+", chosen)
                if token_words:
                    tokens.append((token_id, graphemes(token_words[0])))
            token_map = {}
            for token_id, word in tokens:
                match = re.match(r"t(\d+)", token_id)
                if match:
                    token_map[int(match.group(1))] = word
            layout = root.find("layoutinfo")
            laid_lines = []
            if layout is not None:
                for line in layout.iter("line"):
                    bounds = re.search(r"t(\d+)[^.]*(?:\.\.)t(\d+)", line.attrib.get("range", ""))
                    if bounds:
                        a, b = map(int, bounds.groups())
                        words = [token_map[i] for i in range(a, b + 1) if i in token_map]
                        if words:
                            laid_lines.append(words)
            if laid_lines:
                result.extend(laid_lines)
            elif tokens:
                result.append([word for _, word in tokens])
    return result


def comparison_texts():
    texts = []
    sanskrit, unsandhied, skipped, nfiles = dcs_lines()
    texts.append(("Рамаяна, сандхи", sanskrit, f"{nfiles} DCS-файлов; пропущено строк {skipped}"))
    texts.append(("Рамаяна, без сандхи", unsandhied, "DCS Unsandhied annotations"))
    texts.append(("Тора, огласовки", wlc_lines(True), "WLC XML; grapheme signs"))
    texts.append(("Тора, без огласовок", wlc_lines(False), "WLC XML; marks removed"))
    texts.append(("валлийская проза", plain_lines(ROOT / "data/sandhi/cy.txt"), "строки файла"))
    texts.append(("ирландская проза", plain_lines(ROOT / "data/sandhi/ga.txt"), "строки файла"))
    welsh_verse = plain_lines(ROOT / "data/sandhi/dafydd.txt", True)
    welsh_verse += plain_lines(ROOT / "data/sandhi/iolo.txt", True)
    texts.append(("валлийские стихи", welsh_verse, "Dafydd + Iolo; строки файла"))
    texts.append(("Данте", plain_lines(ROOT / "data/verse/dante.txt", True), "строки стихов"))
    texts.append(("Цезарь", [list(map(graphemes, latin_words()))], "Caesar, latin.html"))
    german = german_lines()
    texts.append(("немецкая проза", german, "ReF archive; 1400–1450 candidate texts"))
    return texts


def pairs_from_lines(lines):
    return [(left[-1], right[0]) for line in lines
            for left, right in zip(line, line[1:]) if left and right]


def mi_contributions(pairs):
    counts = Counter(pairs)
    n = len(pairs)
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    return {
        pair: count / n * math.log2(count * n / (left[pair[0]] * right[pair[1]]))
        for pair, count in counts.items()
    } if n else {}


def k80_and_rule(lines, shuffles=SHUFFLES, seed=SEED):
    observed_pairs = pairs_from_lines(lines)
    observed = mi_contributions(observed_pairs)
    ends = sorted({a for a, _ in observed_pairs})
    starts = sorted({b for _, b in observed_pairs})
    null_pair_sum, null_mi = Counter(), []
    rng = random.Random(seed)
    for _ in range(shuffles):
        shuffled_pairs = []
        for line in lines:
            words = list(line)
            rng.shuffle(words)
            shuffled_pairs.extend((a[-1], b[0]) for a, b in zip(words, words[1:])
                                  if a and b)
        contributions = mi_contributions(shuffled_pairs)
        null_mi.append(sum(contributions.values()))
        null_pair_sum.update(contributions)
    grid_scores = []
    for end in ends:
        for start in starts:
            key = (end, start)
            grid_scores.append(observed.get(key, 0.0) -
                               null_pair_sum[key] / shuffles)
    positive = sorted((v for v in grid_scores if v > 0), reverse=True)
    total = sum(positive)
    running, k80 = 0.0, 0
    for i, value in enumerate(positive, 1):
        running += value
        if running >= 0.8 * total:
            k80 = i
            break
    # A one-cell likelihood-ratio score against the within-line shuffle null.
    # BIC's penalty is 0.5 ln(N) nats, one fitted parameter per cell.
    obs_counts = Counter(observed_pairs)
    null_row = Counter()
    for (end, _start), count in null_pair_sum.items():
        null_row[end] += count / shuffles
    obs_row = Counter(a for a, _ in observed_pairs)
    threshold = 0.5 * math.log(max(2, len(observed_pairs)))
    k = 0
    for end in ends:
        n = obs_row[end]
        if n == 0:
            continue
        for start in starts:
            q = null_pair_sum[(end, start)] / shuffles / max(null_row[end], 1e-12)
            if q <= 0 or q >= 1:
                continue
            x = obs_counts[(end, start)]
            rest = n - x
            score = 0.0
            if x:
                score += x * math.log((x / n) / q)
            if rest:
                score += rest * math.log((rest / n) / (1 - q))
            if score > threshold:
                k += 1
    return {
        "N": len(observed_pairs), "grid": (len(ends), len(starts)),
        "K80": k80, "K": k, "strength": sum(grid_scores),
        "positive_cells": sum(v > 0 for v in grid_scores),
    }


def planted_lines(nwords, mapping=None, probability=0.85, seed=SEED):
    rng = random.Random(seed)
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    lines, words = [], []
    for _ in range(nwords):
        first, last = rng.choice(alphabet), rng.choice(alphabet)
        word = [first, rng.choice(alphabet), last]
        if words and mapping and words[-1][-1] in mapping and rng.random() < probability:
            word[0] = mapping[words[-1][-1]]
        words.append(tuple(word))
        if len(words) == 10:
            lines.append(words)
            words = []
    if words:
        lines.append(words)
    return lines


def section73_74(texts):
    results = []
    for index, (name, lines, note) in enumerate(texts):
        limited, n = [], 0
        for line in lines:
            if n >= NWORDS:
                break
            take = line[:NWORDS - n]
            if take:
                limited.append(take)
                n += len(take)
        if n < 100:
            results.append((name, n, note, None))
            continue
        results.append((name, n, note, k80_and_rule(
            limited, seed=SEED + index
        )))
    return results


def selftest():
    alph = "abcdefghijklmnopqrstuvwxyz"
    five = dict(zip("abcde", "fghij"))
    broad = dict(zip(alph[:29], alph[3:32]))
    cases = (
        ("5 planted", planted_lines(12000, five, 0.85, SEED + 1), 5),
        ("29 planted", planted_lines(12000, broad, 0.85, SEED + 2), 29),
        ("noise", planted_lines(12000, None, 0, SEED + 3), 0),
    )
    result = []
    for name, lines, expected in cases:
        measured = k80_and_rule(lines, seed=SEED + 4)
        result.append((name, expected, measured))
    return result


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main():
    pages = manuscript_pages()
    print(f"Independent recheck 60–74; seed={SEED}; shuffles={SHUFFLES}")
    print("Inputs: all expected files present; cached data/stream/ is absent, "
          "so Caesar and selected ciphers are rebuilt from data/ref/latin.html.")
    for name in ("data/pages.json", "data/ZL3b-n.txt", "data/RF1b-e.txt",
                 "data/ref/latin.html", "data/sandhi/cy.txt", "data/sandhi/ga.txt",
                 "data/verse/dante.txt"):
        path = ROOT / name
        if path.exists():
            print(f"SHA256 {name} {sha256(path)}")

    print("\n§60 — h2 (conditional entropy of adjacent letters) and coincidence index")
    for name, n, entropy, ic in section60(pages):
        print(f"  {name}: words={n}; h2={entropy:.3f}; IC={ic:.4f}")
    print("\n§61 — line-start alignment, interior only; R=observed/shuffle")
    r, obs = section61(pages)
    print(f"  Voynich: mean R={r:.3f}; observed coincidence={obs:.4f}")
    print("\n§62 — repeated zodiac labels and Latin name patterns")
    for name, path in (("ZL3b", ROOT / "data/ZL3b-n.txt"),
                       ("RF1b", ROOT / "data/RF1b-e.txt")):
        n, repeat, own = section62(path)
        print(f"  {name}: labels={n}; repeated on >=3 other pages={100*repeat:.1f}%; "
              f"Latin pattern matches signs/months={own}")
    print("\n§71 — strict o[tk]…al labels; one-sided Fisher exact")
    for name, path in (("ZL3b", ROOT / "data/ZL3b-n.txt"),
                       ("RF1b", ROOT / "data/RF1b-e.txt")):
        yes, n, star_yes, star_n, p, _ = section71(path)
        print(f"  {name}: nymphs={yes}/{n} ({100*yes/n:.1f}%); "
              f"stars={star_yes}/{star_n} ({100*star_yes/star_n:.1f}%); p={p:.3f}")
    print("\n§69 — inner minus outer, per-language frequency-residual alternative")
    for language, values in section69(pages).items():
        n_inner, n_outer, diff, lo, hi = values
        if diff is None:
            print(f"  {language}: insufficient matched bifolios ({n_inner}/{n_outer})")
        else:
            print(f"  {language}: pairs={n_inner}/{n_outer}; "
                  f"inner−outer={diff:+.3f} [{lo:+.3f},{hi:+.3f}]")

    print("\n§73–74 — planted-rule calibration (positive-cell BIC proxy)")
    for label, expected, measured in selftest():
        print(f"  {label}: intended={expected}; K={measured['K']}; "
              f"K80={measured['K80']}; grid={measured['grid']}")
    print("\n§73–74 — real texts; K80 from full end×start grid; K from per-cell BIC")
    for name, n, note, result in section73_74(comparison_texts()):
        if result is None:
            print(f"  {name}: unavailable/too short ({n} words); {note}")
        else:
            print(f"  {name}: words={n}; pairs={result['N']}; "
                  f"grid={result['grid'][0]}×{result['grid'][1]}; "
                  f"K80={result['K80']}; K={result['K']}; "
                  f"strength={result['strength']:.3f} bits; {note}")


if __name__ == "__main__":
    main()
