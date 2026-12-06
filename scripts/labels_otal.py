"""Section 71: is the label form o[tk]...al a property of nymph labels, not star labels?

Replicates Gemo Zero (academia.edu 180128705, v2, section 4.1) on two
transcriptions read from raw IVTFF: ZL3b and RF1b.

Unit: a label = one locus of type L*. A label "has the form" if any of its
words matches ^o[tk][a-z]*al$. Words: split on '.' and ',' (uncertain spaces
count as spaces); {..} braces dropped, @nnn; codes dropped, [a:b] -> a,
words with '?' or '*' dropped.

    python3 -I scripts/labels_otal.py --selftest   # known answer, no label text looked at
    python3 -I scripts/labels_otal.py              # the run
"""
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = {"ZL3b": "data/ZL3b-n.txt", "RF1b": "data/RF1b-e.txt"}
FORM = re.compile(r"^o[tk][a-z]*al$")
LOC = re.compile(r"^<(f[0-9]+[rv][0-9]*)\.[0-9]+[a-z]?,([@+=*&~])([A-Za-z][A-Za-z0-9])>\s*(.*)$")
PAGE = re.compile(r"^<(f[0-9]+[rv][0-9]*)>\s*<!(.*)>")
SEED = 7100


def clean_words(text):
    text = re.sub(r"<[^>]*>", "", text)          # inline comments, <$>, <->
    text = re.sub(r"@[0-9]+;", "", text)          # rare-glyph codes
    text = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", text)  # alternatives -> first
    text = text.replace("{", "").replace("}", "").replace("'", "")
    out = []
    for w in re.split(r"[.,]", text):
        w = w.strip()
        if w and re.fullmatch(r"[a-z]+", w):
            out.append(w)
    return out


def read(path):
    """-> list of (page, section, locus_type, words)."""
    rows, section = [], {}
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            m = PAGE.match(line)
            if m:
                s = re.search(r"\$I=(\w)", m.group(2))
                section[m.group(1)] = s.group(1) if s else "?"
                continue
            m = LOC.match(line)
            if m:
                page, _, loc, text = m.groups()
                rows.append((page, section.get(page, "?"), loc, clean_words(text)))
    return rows


def has_form(words):
    return any(FORM.match(w) for w in words)


def fisher_greater(a, n1, b, n2):
    """One-sided p that group 1 (a of n1) has a larger share than group 2 (b of n2)."""
    k, n = a + b, n1 + n2
    def logc(x, y):
        return math.lgamma(x + 1) - math.lgamma(y + 1) - math.lgamma(x - y + 1)
    den = logc(n, k)
    p = 0.0
    for x in range(a, min(k, n1) + 1):
        p += math.exp(logc(n1, x) + logc(n2, k - x) - den)
    return min(1.0, p)


def classes(rows):
    """Label classes and running-text words."""
    lab = defaultdict(list)
    text_words, zodiac_text = [], []
    for page, sec, loc, words in rows:
        if not words:
            continue
        if loc[0] == "L":
            key = {"Lz": "nymph", "Ln": "nymph", "Ls": "star"}.get(loc, "other")
            lab[key].append(words)
            lab[loc].append(words)
        elif loc[0] in "PCR":
            text_words.extend(words)
            if sec == "Z":
                zodiac_text.extend(words)
    return lab, text_words, zodiac_text


def share(labels):
    k = sum(has_form(w) for w in labels)
    return k, len(labels)


def verdict(nk, nn, sk, sn, p):
    ns, ss = nk / nn, sk / sn
    if ns >= 0.08 and ss <= 0.02 and p < 0.01:
        return "повторилось"
    if ns <= 2 * ss or p > 0.05:
        return "не повторилось"
    return "неопределённо"


def report(name, rows):
    lab, text, ztext = classes(rows)
    nk, nn = share(lab["nymph"])
    sk, sn = share(lab["star"])
    ok, on = share(lab["other"])
    p = fisher_greater(nk, nn, sk, sn)
    tk = sum(bool(FORM.match(w)) for w in text)
    zk = sum(bool(FORM.match(w)) for w in ztext)
    print(f"\n{name}")
    print(f"  nymph labels (Lz+Ln): {nk}/{nn} = {nk/nn:.1%}"
          f"   [Lz {share(lab['Lz'])[0]}/{share(lab['Lz'])[1]}, Ln {share(lab['Ln'])[0]}/{share(lab['Ln'])[1]}]")
    print(f"  star labels (Ls):     {sk}/{sn} = {sk/sn:.1%}")
    print(f"  other labels:         {ok}/{on} = {ok/on:.1%}")
    print(f"  running text, words:  {tk}/{len(text)} = {tk/len(text):.2%}")
    print(f"  zodiac pages, running/circular text words: {zk}/{len(ztext)} = "
          f"{(zk/len(ztext) if ztext else float('nan')):.2%}")
    print(f"  one-sided Fisher, nymph > star: p = {p:.2g}  -> {verdict(nk, nn, sk, sn, p)}")
    return lab


def selftest():
    rng = random.Random(SEED)
    rows = read(FILES["ZL3b"])
    # Known answer built only from running text: no label text is looked at.
    text = [w for _, _, loc, ws in rows if loc[0] == "P" for w in ws]
    def fake(n):
        return [[rng.choice(text) for _ in range(rng.randint(1, 2))] for _ in range(n)]
    for title, plant in (("no planted form", 0.0), ("planted in 12 % of nymph labels", 0.12)):
        nym, star = fake(362), fake(76)
        for w in nym:
            if rng.random() < plant:
                w[0] = "o" + rng.choice("tk") + rng.choice(["ch", "e", "o", "ar", "ched"]) + "al"
        nk, nn = share(nym)
        sk, sn = share(star)
        p = fisher_greater(nk, nn, sk, sn)
        print(f"selftest, {title}: nymph {nk}/{nn} ({nk/nn:.1%}), star {sk}/{sn}"
              f" ({sk/sn:.1%}), p = {p:.2g} -> {verdict(nk, nn, sk, sn, p)}")
    for w in ["otal", "okal", "otchal", "okeeal", "qotal", "otaly", "dal", "oral"]:
        print(f"  form({w}) = {bool(FORM.match(w))}")
    print("  clean: " + " | ".join(str(clean_words(s)) for s in
          ["y,saldal", "o[t:k]ol.d@221;al", "{ct}ho.okal<$>", "ot?l.okal"]))


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    for name, path in FILES.items():
        report(name, read(path))


if __name__ == "__main__":
    main()
