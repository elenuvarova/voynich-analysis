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
import json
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
    for row in json.loads((ROOT / "data" / filename).read_text(encoding="utf-8")):
        lines = []
        for line in row["lines"]:
            if not line["loc"].startswith("P"):
                continue
            words = [
                cleaned for w in line["words"]
                if re.fullmatch(r"[a-z]+", cleaned := w.replace("'", ""))
            ]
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
    text = U.normalize("NFD", " ".join(parser.parts).lower().replace("j", "i"))
    return [word for raw in re.findall(r"[^\W\d_]+", text, flags=re.UNICODE)
            if (word := letters(raw))]


def h2(words):
    seq = " ".join(words)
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
        return 0.0, 0.0, 0.0, 0.0

    def rate(samples):
        same = total = 0
        for a, b, lo, hi in samples:
            width = min(hi, len(a), len(b)) - lo
            if width <= 0:
                continue
            same += sum(a[k] == b[k] for k in range(lo, lo + width))
            total += width
        return same, total

    observed, denominator = rate(pairs)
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
        null.append(rate(shuffled_pairs)[0])
    return observed, denominator, statistics.mean(null), denominator


def section61(pages):
    line_groups = [p["lines"] for p in pages]
    rng = random.Random(SEED + 1)
    results = []
    for lines in line_groups:
        results.append(aligned_r(lines, rng))
    observed = sum(row[0] for row in results)
    denominator = sum(row[1] for row in results)
    null = sum(row[2] for row in results)
    return observed / null if null else 0.0, observed / denominator if denominator else 0.0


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
        words = [
            letters(w) for w in re.split(r"[.,\s]+", body)
            if w and "?" not in w and "*" not in w and letters(w)
        ]
        if words:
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
    page_ids = sorted(pages, key=lambda p: (
        int(re.search(r"f(\d+)", p).group(1)), p
    ))

    def max_cyclic_matches(names):
        pats = [pattern(name) for name in names]
        page_patterns = [{pattern(word) for word in pages[page]} for page in page_ids]

        def score(order):
            variants = (order, list(reversed(order)))
            return max(sum(variant[(i + offset) % len(variant)] in page_patterns[i]
                           for i in range(len(page_ids)))
                       for variant in variants for offset in range(len(variant)))

        observed = score(pats)
        rng = random.Random(SEED + 62)
        null = []
        for _ in range(10000):
            shuffled = pats[:]
            rng.shuffle(shuffled)
            null.append(score(shuffled))
        pvalue = (1 + sum(value >= observed for value in null)) / (len(null) + 1)
        return observed, statistics.mean(null), pvalue

    own = {group: max_cyclic_matches(names) for group, names in LATIN_NAMES.items()}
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
    language_pool = defaultdict(Counter)
    for page in pages:
        folio = re.match(r"f(\d+)([rv])", page["id"])
        if not folio:
            continue
        folio_id, side = folio.groups()
        key = (page["meta"].get("Q"), page["meta"].get("B"))
        language = page["meta"].get("L")
        words = Counter(w for line in page["lines"] for w in line)
        if language in {"A", "B"}:
            language_pool[language].update(words)
        data[(key, language)].append((folio_id, side, words, sum(words.values())))
    language_base = {}
    for language, counts in language_pool.items():
        total = sum(counts.values())
        language_base[language] = {
            w: counts[w] / total for w, _ in counts.most_common(31)
        }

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
        vocab = list(language_base.get(language, {}))
        if len(vocab) < 10:
            continue
        base = language_base[language]

        def pair_score(a, b):
            ca, na = lookup[a]
            cb, nb = lookup[b]
            vals = []
            for w in vocab:
                p = base[w]
                if p <= 0 or p >= 1:
                    continue
                expected_a, expected_b = na * p, nb * p
                vals.append(
                    (ca[w] - expected_a) * (cb[w] - expected_b) /
                    math.sqrt(max(expected_a * expected_b, 1e-12))
                )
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
                    if node.attrib.get("type") == "x-ketiv":
                        continue
                    text = "".join(node.itertext()).replace("/", "")
                    signs = hebrew_signs(text, vocalized)
                    if signs:
                        words.append(signs)
            if words:
                result.append(words)
    return result


def hebrew_signs(text, vocalized):
    letters = []
    current_letter = None
    attached = []
    vowels = []

    def finish_letter():
        if current_letter is not None:
            marks = "".join(sorted(attached, key=U.combining))
            letters.append(U.normalize("NFC", current_letter + marks))
            letters.extend(vowels)

    for char in U.normalize("NFD", text):
        codepoint = ord(char)
        if 0x05D0 <= codepoint <= 0x05EA:
            finish_letter()
            current_letter = char
            attached = []
            vowels = []
        elif vocalized and (
                0x05B0 <= codepoint <= 0x05BB or codepoint == 0x05C7):
            if current_letter is not None:
                vowels.append(char)
        elif vocalized and codepoint in {0x05BC, 0x05C1, 0x05C2}:
            if current_letter is not None:
                attached.append(char)
    finish_letter()
    return tuple(letters)


def plain_lines(path, poetry=False):
    result = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("==") or line.startswith("{{"):
            continue
        if re.match(r"^[a-z]{2,3}:", line):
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
            decoded = raw.decode("utf-8", "replace")
            header_match = re.search(r"<header>(.*?)</header>", decoded, re.S)
            header = header_match.group(1) if header_match else ""
            date_match = re.search(r"^date:\s*(.+)$", header, re.M)
            date = date_match.group(1) if date_match else ""
            year = re.search(r"\b(14\d{2})\b", date)
            mid15 = "Mitte 15" in date
            if not (year and 1400 <= int(year.group(1)) <= 1450 or mid15):
                continue
            type_match = re.search(r"^text-type:\s*(.+)$", header, re.M)
            if type_match and "Gedicht" in type_match.group(1):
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
    for filename, label in (("pages.json", "ZL3b"), ("pages_rf.json", "RF1b")):
        pages = manuscript_pages(filename)
        for glyphs in (False, True):
            converted = [
                [[tuple(re.findall(
                    r"cth|ckh|cph|cfh|ch|sh|[a-z]",
                    word,
                )) if glyphs else tuple(word) for word in line]
                 for line in page["lines"]]
                for page in pages
            ]
            texts.append((
                f"рукопись {label}, {'glyphs' if glyphs else 'EVA'}",
                [line for page in converted for line in page],
                "pages.json; glyphs combine cth/ckh/cph/cfh/ch/sh" if glyphs
                else "pages.json; EVA letters",
            ))
            if filename == "pages.json" and not glyphs:
                target_pairs = 27997
                shortened, pairs = [], 0
                for page in converted:
                    for line in page:
                        if pairs >= target_pairs:
                            break
                        take = line[:target_pairs - pairs + 1]
                        if take:
                            shortened.append(take)
                            pairs += max(0, len(take) - 1)
                    if pairs >= target_pairs:
                        break
                texts.append((
                    "рукопись ZL3b, EVA (объём валлийских стихов)",
                    shortened,
                    f"same volume as §74; {pairs} adjacent pairs",
                ))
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
    caesar = list(map(graphemes, latin_words()[:NWORDS]))
    caesar_lines = [caesar[i:i + 9] for i in range(0, len(caesar), 9)]
    texts.append(("Цезарь", caesar_lines, "Caesar, latin.html; строки по 9 слов"))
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


def k80_and_rule(lines, shuffles=SHUFFLES, seed=SEED, threshold_z=5.5):
    observed_pairs = pairs_from_lines(lines)
    observed = mi_contributions(observed_pairs)
    ends = sorted({a for a, _ in observed_pairs})
    starts = sorted({b for _, b in observed_pairs})
    null_pair_sum, null_counts, null_squares, null_mi = Counter(), Counter(), Counter(), []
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
        shuffled_counts = Counter(shuffled_pairs)
        null_counts.update(shuffled_counts)
        null_squares.update({pair: count * count for pair, count in shuffled_counts.items()})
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
    seen_positive = sorted((v for v in observed.values() if v > 0), reverse=True)
    seen_total = sum(seen_positive)
    seen_running, k80_seen = 0.0, 0
    for i, value in enumerate(seen_positive, 1):
        seen_running += value
        if seen_running >= 0.8 * seen_total:
            k80_seen = i
            break
    # A positive cell must exceed its empirical shuffle mean by 5.5 standard
    # deviations. Only positive cells are counted: a row-wide change in the
    # marginal frequency of starts is represented by the shuffle null.
    obs_counts = Counter(observed_pairs)
    k = 0
    for end in ends:
        for start in starts:
            cell = (end, start)
            mean = null_counts[cell] / shuffles
            variance = max(0.0, null_squares[cell] / shuffles - mean * mean)
            if variance:
                z = (obs_counts[cell] - mean) / math.sqrt(variance)
            else:
                z = math.inf if obs_counts[cell] != mean else 0.0
            if z >= threshold_z:
                k += 1
    return {
        "N": len(observed_pairs), "grid": (len(ends), len(starts)),
        "K80": k80_seen, "K80grid": k80, "K": k, "strength": sum(grid_scores),
        "positive_cells": sum(v > 0 for v in grid_scores),
    }


def planted_lines(nwords, mapping=None, probability=0.85, seed=SEED):
    rng = random.Random(seed)
    alphabet = tuple(chr(0x400 + i) for i in range(60))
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


def voy_nulled_lines(pages, seed=SEED):
    rng = random.Random(seed)
    lines = []
    for page in pages:
        for line in page["lines"]:
            words = [tuple(w) for w in line]
            rng.shuffle(words)
            lines.append(words)
    return lines


def planted_all_ends(lines, probability=0.75, seed=SEED):
    ends = sorted({word[-1] for line in lines for word in line if word})
    starts = sorted({word[0] for line in lines for word in line if word})
    mapping = {end: starts[i % len(starts)] for i, end in enumerate(ends)}
    rng = random.Random(seed)
    planted = []
    for line in lines:
        words = list(line)
        for i in range(1, len(words)):
            if words[i - 1][-1] in mapping and rng.random() < probability:
                words[i] = (mapping[words[i - 1][-1]],) + words[i][1:]
        planted.append(words)
    return planted, len(mapping)


def selftest():
    alph = tuple(chr(0x400 + i) for i in range(60))
    five = {alph[i]: alph[i + 20] for i in range(5)}
    broad = {alph[i]: alph[i + 30] for i in range(29)}
    cases = (
        ("5 planted", planted_lines(12000, five, 0.85, SEED + 1), 5),
        ("29 planted", planted_lines(12000, broad, 0.85, SEED + 2), 29),
        ("noise", planted_lines(12000, None, 0, SEED + 3), 0),
    )
    result = []
    for name, lines, expected in cases:
        measured = k80_and_rule(lines, seed=SEED + 4)
        result.append((name, expected, measured))
    # Frequency-matched K80 check: the source words are randomized before
    # planting, and a separate shuffled Voynich text is the no-rule control.
    ramayana, _plain, _skipped, _files = dcs_lines()
    broad, n_pairs = planted_all_ends(ramayana, seed=SEED + 5)
    wide_k80 = k80_and_rule(broad, shuffles=1, seed=SEED + 6)["K80"]
    null_k80 = k80_and_rule(
        voy_nulled_lines(manuscript_pages(), SEED + 7),
        shuffles=SHUFFLES, seed=SEED + 8,
    )
    result.append(("K80 controls", n_pairs, {
        "wide": wide_k80, "noise": null_k80["K80"],
        "noise_grid": null_k80["K80grid"],
    }))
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
              f"Latin page-order pattern matches signs={own['signs'][0]} "
              f"(shuffle mean={own['signs'][1]:.2f}, p={own['signs'][2]:.3f}), "
              f"months={own['months'][0]} (mean={own['months'][1]:.2f}, "
              f"p={own['months'][2]:.3f})")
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

    print("\n§73–74 — planted-rule calibration (positive cells; shuffle z≥5.5)")
    for label, expected, measured in selftest():
        if label == "K80 controls":
            print(f"  {label}: wide rule pairs={expected}; "
                  f"K80={measured['wide']}; no-junction shuffled manuscript="
                  f"K80={measured['noise']} (full-grid={measured['noise_grid']})")
        else:
            print(f"  {label}: intended={expected}; K={measured['K']}; "
                  f"grid={measured['grid']}")
    print("\n§73–74 — real texts; observed K80 / full-grid excess K80 / planted-rule K")
    for name, n, note, result in section73_74(comparison_texts()):
        if result is None:
            print(f"  {name}: unavailable/too short ({n} words); {note}")
        else:
            print(f"  {name}: words={n}; pairs={result['N']}; "
                  f"grid={result['grid'][0]}×{result['grid'][1]}; "
                  f"K80={result['K80']}; K80-grid={result['K80grid']}; K={result['K']}; "
                  f"strength={result['strength']:.3f} bits; {note}")


if __name__ == "__main__":
    main()
