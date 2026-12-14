"""Secondary checks on common pool sizes and paragraphs."""

import hashlib
from collections import Counter

import numpy as np


def checks(a, cache, wt, name, balanced, desc):
    rows = []
    pars = np.cumsum(a.p.get("inline", a.p["starts"]))
    cnt = Counter(a.words)
    for d in (0, 1):
        if (a, d) not in cache:
            continue
        own, base, indices = cache[a, d]
        sides = [
            j
            for j in sorted(a.source)
            if (j < len(a.words) // 2 - 4 if d == 0 else j >= len(a.words) // 2 + 4)
        ]
        assert len(sides) == own.shape[1]
        match = [page for page, di in cache if di == d and page is not a]
        if not match:
            continue
        size = min(arr.shape[1] for (_, di), (arr, _, _) in cache.items() if di == d)

        def seed(page, d=d, size=size):
            return int.from_bytes(
                hashlib.sha256(
                    f"{name}-{page.p['pid']}-{d}-{size}-14".encode()
                ).digest()[:8],
                "big",
            )

        selected = balanced(own, base, wt, size, seed(a))
        for page in match:
            meta = desc(a, page)
            x = cache[page, d][0]
            outside = balanced(x, base, wt, size, seed(page))
            for u, i in enumerate(indices):
                source = pars[a.rows[i]]
                keep = [k for k, j in enumerate(sides) if pars[a.rows[j]] != source]
                r = dict(
                    **meta,
                    i=i,
                    direction="forward" if d == 0 else "backward",
                    single=int(cnt[a.words[i]] == 1),
                    k_common=size,
                    common=selected[u] - outside[u],
                )
                if keep and meta["link"] == "sheet":
                    n = min(len(keep), x.shape[1])
                    v = balanced(own[u : u + 1, keep], base[u : u + 1], wt, n, seed(a))[
                        0
                    ]
                    q = balanced(x[u : u + 1], base[u : u + 1], wt, n, seed(page))[0]
                    r.update(
                        paragraph=v - q,
                        k_par=n,
                        removed=len(sides) - len(keep),
                        near_par=1000 * ((own[u, keep] > 0).mean() - (x[u] > 0).mean()),
                    )
                rows.append(r)
    return rows
