"""Ordered optional emission slots with exact forward/backward probabilities."""

from itertools import combinations

import numpy as np

K = 12
LETTERS = list("abcdefghijklmnopqrstuvwxyz'") + ["cth", "ckh", "cph", "cfh", "ch", "sh"]
INDEX = {x: i for i, x in enumerate(LETTERS)}
G = len(LETTERS)


def pack(words):
    n = len(words)
    length = np.array([len(w) for w in words], int)
    seq = np.full((n, int(length.max())), G + 1, dtype=int)
    for i, w in enumerate(words):
        seq[i, : len(w)] = [INDEX[x] for x in w]
    return seq, length


def fb(param, seq, length):
    n, l = seq.shape
    forward = np.zeros((len(param) + 1, n, l + 1))
    back = np.zeros_like(forward)
    forward[0, :, 0] = 1.0
    back[-1, np.arange(n), length] = 1.0
    for j, w in enumerate(param):
        forward[j + 1] = forward[j] * w[G]
        forward[j + 1, :, 1:] += forward[j, :, :-1] * w[seq]
    for j in range(len(param) - 1, -1, -1):
        w = param[j]
        back[j] = back[j + 1] * w[G]
        back[j, :, :-1] += back[j + 1, :, 1:] * w[seq]
    p = back[0, :, 0]
    assert np.all(p > 0) and np.allclose(
        p, forward[-1, np.arange(n), length], rtol=1.0e-10, atol=0.0
    )
    return forward, back, p


def fit(counts, iterations=40):
    ws = [w for w in counts if 1 <= len(w) <= K]
    seq, length = pack(ws)
    freq = np.array([counts[w] for w in ws], float)
    start = (np.arange(seq.shape[1]) + 0.5) * K / length[:, None] - 0.5
    initial = np.zeros((K, G + 2))
    for j in range(K):
        weight = freq[:, None] * np.exp(-0.5 * ((start - j) / 1.2) ** 2)
        initial[j] = np.bincount(seq.ravel(), weights=weight.ravel(), minlength=G + 2)
    init = initial[:, :G] + 0.1
    param = np.zeros_like(initial)
    param[:, :G] = 0.4 * init / init.sum(axis=1, keepdims=True)
    param[:, G] = 0.6
    trace = []
    for step in range(iterations + 1):
        f, b, p = fb(param, seq, length)
        obj = float(freq @ np.log(p) + 0.1 * np.log(param[:, : G + 1]).sum())
        assert not trace or obj >= trace[-1] - 1.0e-6
        trace.append(obj)
        if step == iterations:
            break
        wt = (freq / p)[:, None]
        new = np.zeros_like(param)
        for j, w in enumerate(param):
            a = wt * f[j, :, :-1] * w[seq] * b[j + 1, :, 1:]
            new[j] = np.bincount(seq.ravel(), weights=a.ravel(), minlength=G + 2)
            new[j, G] = np.sum(wt * f[j] * w[G] * b[j + 1])
        assert np.allclose(new.sum(axis=1), freq.sum(), rtol=1.0e-9)
        new[:, : G + 1] += 0.1
        param = new / new.sum(axis=1, keepdims=True)
    return param, trace


def masked(param, words):
    seq, length = pack(words)
    f, b, _ = fb(param, seq, length)
    # The hidden token is never used in either side of this product.
    links = f[:-1, :, :-1] * b[1:, :, 1:]
    return np.einsum("knl,kg->nlg", links, param[:, :G], optimize=True)


def check(param):
    words = [tuple("qokeey"), ("ch", "a", "i", "n"), ("sh", "o", "l", "o", "r")]
    logits = masked(param, words)
    tests = 0
    for i, w in enumerate(words):
        paths = list(combinations(range(len(param)), len(w)))
        which = np.full((len(paths), len(param)), G)
        for r, path in enumerate(paths):
            which[r, list(path)] = [INDEX[x] for x in w]
        for j in range(len(w)):
            for a in range(G):
                v = which.copy()
                v[np.arange(len(paths)), np.array(paths)[:, j]] = a
                total = np.prod(param[np.arange(len(param)), v], axis=1).sum()
                assert np.isclose(total, logits[i, j, a], rtol=1.0e-10, atol=0.0)
                tests += 1
    return tests
