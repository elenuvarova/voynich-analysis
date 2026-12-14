"""Recover inline paragraph flags and audit the mapping before dropping empty lines."""

import re
from collections import defaultdict


def raw(file):
    rows = defaultdict(list)
    for line in file.read_text(encoding="latin-1").splitlines():
        m = re.match(r"^<(f\w+)\.(\d+),(.)(P\w*)>\s*(.*)$", line)
        if m:
            page, i, t, kind, text = m.groups()
            rows[page].append((i, t, kind, "<%>" in re.sub(r"<![^>]*>", "", text)))
    return rows


def flags(F, name):
    src = F.ROOT / "data"
    lookup = raw(
        src / {"ZL": "ZL3b-n.txt", "RF": "RF1b-e.txt", "IT": "IT2a-n.txt"}[name]
    )
    use = raw(src / "ZL3b-n.txt") if name == "RF" else lookup
    pages = F.voy.load(src / (F.corpus.FILES[name] + ".json"))
    result = {}
    for p in pages:
        pid = p["page"]
        ls = [r for r in p["lines"] if r["loc"].startswith("P")]
        clean = F.voy.lines([p])
        n = 0
        starts = []
        for r, v, k, w in zip(ls, clean, lookup[pid], use[pid], strict=True):
            assert k[:3] == w[:3] and k[1:3] == (r["type"], r["loc"]), (pid, k, w)
            n += int(v["par"] or w[3])
            if v["words"]:
                starts.append(n)
        result[pid] = [j == 0 or a != starts[j - 1] for j, a in enumerate(starts)]
    return result
