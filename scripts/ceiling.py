"""Section 65. The ceiling: how much regularity is left beyond the ladder of section 63, and where?

The ladder of section 63 (bans.py: words, page vocabulary, edit of a recent word, junction, line-edge forms, bifolium)
gives every word of the odd pages a probability. Step 6 mixes it with a predictor that knows nothing of these findings:
sign chains over the signs + an end-of-word symbol, interpolated by Witten-Bell over all orders down to a uniform
alphabet; a word's probability is the product over its signs and the end symbol, conditioned on the word not being
empty, so the predictor is normalised over all words, as the ladder is, and so is their mixture
lam * predictor + (1 - lam) * ladder.  Line breaks are known, as in section 63.
Memory (what the predictor may look at):
  W — only the signs of the word so far (a chain with 5 signs of memory);
  L — also the earlier words of the line: per sign, a share of W + a share of a chain with 8 signs of memory that runs
      across the spaces of the line;
  P — also a third chain (8 signs) that runs across the line breaks of the page; every memory contains the previous one;
  A — as P, and the chains also learn from the text of the test page already read (reset at every page).
The memories 5 and 8 and the per-sign mixture were chosen on Caesar before the run on the manuscript (a single chain
across words was worse than W: its long contexts are sparse); the shares are tuned like lam (W at least 0.3).
Split as section 63: train on even pages, test on odd; lam tuned on the even pages (train on every 4th from 0, tune on
every 4th from 2), grid 0.01-0.99. Gain = dB per word over the ladder's last step (5 with bifolium for the manuscript and
bound texts, 4 otherwise); 95 % bootstrap over the odd pages (2000).
6W alone already gains much over the ladder (its word model, a 3-sign chain for new words, is crude): that is a better
model of the word, not a regularity between words. So the measure is 6A - 6W (paired per word, same bootstrap), split
into L - W (the line), P - L (earlier lines), A - P (the page read so far).
Rule (findings.md, section 65, written before the run on the manuscript, after the known-answer runs on Caesar):
regularity between words beyond the ladder exists if the lower end of 6A - 6W is above 0; it is large if 6A - 6W
exceeds the weakest named step (edit of a recent word, +0.063 dB per word).
The map of the gain over position, paragraph-first line, word frequency, section and hand is exploration after the run.
usage: python3 -I scripts/ceiling.py [--selftest] [--real]"""
import contextlib
import io
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bans
import voy

KW, KX = 5, 8
MODES = ('W', 'L', 'P', 'A')
LAMS = (0.01, 0.03, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99)
ALPHAS = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3)
DB = bans.DB
END, SP, NL, PG, WS = '$', ' ', '\n', '\f', '^'


# ---------- the predictor ----------

def view(s, cur, mode, k):
    """Context for the next symbol. s = page text so far (separators included), cur = signs of the current word."""
    if mode == 'W':
        v = WS + cur
    elif mode == 'L':
        v = s[s.rfind(NL):]
    else:
        v = s
    return v[-k:]


class Chain:
    """Witten-Bell interpolated chain over signs + END, contexts cut by the memory mode and to k signs."""
    def __init__(self, pages, alphabet, mode, k):
        self.mode, self.k = mode, k
        self.A = len(alphabet) + 1
        self.n = defaultdict(Counter)
        for pg in pages:
            for v, sym in self.stream(pg):
                for j in range(len(v) + 1):
                    self.n[v[len(v) - j:]][sym] += 1
        self.t = {c: sum(x.values()) for c, x in self.n.items()}
        self.u = {c: len(x) for c, x in self.n.items()}
        self.d = None

    def stream(self, pg):
        """(context, symbol) for every symbol of a page, in reading order."""
        s = PG
        for line in pg['lines']:
            s += NL
            for i, w in enumerate(line):
                if i: s += SP
                for j, ch in enumerate(w):
                    yield view(s, w[:j], self.mode, self.k), ch
                    s += ch
                yield view(s, w, self.mode, self.k), END

    def p(self, v, sym):
        p = 1 / self.A
        d = self.d
        for j in range(len(v) + 1):
            c = v[len(v) - j:]
            base = self.n.get(c)
            if d is not None and c in d:
                dc = d[c]
                cnt = (base[sym] if base else 0) + dc[sym]
                t = self.t.get(c, 0) + sum(dc.values())
                u = self.u.get(c, 0) + sum(1 for x in dc if not base or x not in base)
            elif base:
                cnt, t, u = base[sym], self.t[c], self.u[c]
            else:
                continue
            p = (cnt + u * p) / (t + u)
        return p

    def learn(self, v, sym):
        for j in range(len(v) + 1):
            self.d[v[len(v) - j:]][sym] += 1


class Predictor:
    """W: the W chain; L: per sign a W + b line chain; P and A: a W + b line chain + c page chain (A: all three also
    learn from the test page read so far). Every memory contains the previous one (its shares can be zero)."""
    def __init__(self, pages, alphabet, mode):
        self.mode = mode
        self.chains = [Chain(pages, alphabet, 'W', KW)]
        if mode != 'W': self.chains.append(Chain(pages, alphabet, 'L', KX))
        if mode in ('P', 'A'): self.chains.append(Chain(pages, alphabet, 'P', KX))

    def pairs(self, pages):
        """For every word: [probabilities of END at its first position under each chain, then of each sign and END]."""
        out = []
        chains = self.chains
        for pg in pages:
            if self.mode == 'A':
                for c in chains: c.d = defaultdict(Counter)
            s = PG
            for line in pg['lines']:
                s += NL
                for i, w in enumerate(line):
                    if i: s += SP
                    row = [tuple(c.p(view(s, '', c.mode, c.k), END) for c in chains)]
                    for j, ch in enumerate(w + END):
                        vs = [view(s, w[:j], c.mode, c.k) for c in chains]
                        row.append(tuple(c.p(v, ch) for c, v in zip(chains, vs)))
                        if self.mode == 'A':
                            for c, v in zip(chains, vs): c.learn(v, ch)
                        if ch != END: s += ch
                    out.append(row)
            for c in chains: c.d = None
        return out


def shares(mode):
    if mode == 'W': return [(1.0,)]
    if mode == 'L': return [(a, round(1 - a, 2)) for a in ALPHAS]
    return [(a / 10, b / 10, round(1 - a / 10 - b / 10, 2)) for a in range(3, 11) for b in range(0, 11 - a)]


def word_lp(rows, ws):
    """log-probability (nats) of every word for the per-sign shares ws of the chains."""
    mix = lambda ps: sum(w * p for w, p in zip(ws, ps))
    out = []
    for row in rows:
        lp = -math.log(1 - mix(row[0]))
        for ps in row[1:]:
            lp += math.log(mix(ps))
        out.append(lp)
    return out


# ---------- the ladder of section 63, word by word ----------

def ladder(even, test, alphabet, with_bif):
    """As bans.evaluate: -> (ladder log-probs on the tuning pages, on the test pages, its last step, step-0 bits per
    word on the test pages)."""
    train, tune = even[0::2], even[1::2]
    tune_m = bans.Model(train, alphabet)
    tr = tune_m.records(tune)
    lam = bans.fit(tr, tune_m.L0.p0, with_bif)
    top = '5' if with_bif else '4'
    lt = [bans.logp(r, lam[top], 'JE', tune_m.L0.p0) for r in tr]
    m = bans.Model(even, alphabet)
    recs = m.records(test)
    lx = [bans.logp(r, lam[top], 'JE', m.L0.p0) for r in recs]
    l0 = [bans.logp(r, {}, 'mix', m.L0.p0) for r in recs]
    return lt, lx, top, -sum(l0) / len(l0) / math.log(2)


def mixlp(a, b, lam):
    m = max(a, b)
    return m + math.log(lam * math.exp(a - m) + (1 - lam) * math.exp(b - m))


def positions(pages):
    """(page index, line index, word index, line length, word) for every word, in the order of bans.records."""
    return [(pi, li, i, len(l), w) for pi, pg in enumerate(pages) for li, l in enumerate(pg['lines'])
            for i, w in enumerate(l)]


def boot(pages_idx, xs, npg, n=2000, seed=6502):
    s = [0.] * npg; c = [0] * npg
    for p, x in zip(pages_idx, xs):
        s[p] += x; c[p] += 1
    tot = sum(s) / sum(c) * DB
    rng = random.Random(seed)
    bs = []
    for _ in range(n):
        idx = [rng.randrange(npg) for _ in range(npg)]
        bs.append(sum(s[i] for i in idx) / max(sum(c[i] for i in idx), 1) * DB)
    bs.sort()
    return tot, bs[int(.025 * n)], bs[int(.975 * n) - 1]


def run(pages, with_bif, label, meta=None):
    """Prints the table for one text; returns {mode: (gain, lo, hi)} and the per-word gains of 6A for the map."""
    alphabet = sorted({c for p in pages for l in p['lines'] for w in l for c in w})
    even, odd = pages[0::2], pages[1::2]
    train, tune = even[0::2], even[1::2]
    with contextlib.redirect_stdout(io.StringIO()):
        lt, lx, top, b0 = ladder(even, odd, alphabet, with_bif)
    pos = positions(odd)
    assert len(pos) == len(lx)
    pidx = [p[0] for p in pos]
    lad_bits = -sum(lx) / len(lx) / math.log(2)
    print(f'\n== {label}: обучение {sum(len(l) for p in even for l in p["lines"])} слов, проверка {len(lx)} слов '
          f'на {len(odd)} страницах; лестница до ступени {top}: {lad_bits:.2f} бита на слово (ступень 0: {b0:.2f})',
          flush=True)
    res, gains = {}, {}
    for mode in MODES:
        rt = Predictor(train, alphabet, mode).pairs(tune)
        a = max(shares(mode), key=lambda x: sum(word_lp(rt, x)))
        pt = word_lp(rt, a)
        lam = max(LAMS, key=lambda x: sum(mixlp(u, v, x) for u, v in zip(pt, lt)))
        px = word_lp(Predictor(even, alphabet, mode).pairs(odd), a)
        g = [mixlp(a, b, lam) - b for a, b in zip(px, lx)]
        res[mode] = boot(pidx, g, len(odd))
        gains[mode] = g
        t, lo, hi = res[mode]
        print(f'   6{mode}: предсказатель один {-sum(px) / len(px) / math.log(2):6.2f} бита на слово (доли цепочек W, строки, страницы {a}); доля в смеси {lam}; '
              f'выигрыш над лестницей {t:+.3f} дБ на слово [{lo:+.3f}…{hi:+.3f}]'
              f' — {"считается" if lo > 0 else "не считается"}', flush=True)
    for a, b, name in (('L', 'W', 'строка'), ('P', 'L', 'прежние строки страницы'), ('A', 'P', 'прочитанное на странице'),
                       ('A', 'W', 'всё сверх слова')):
        res[a + b] = boot(pidx, [x - y for x, y in zip(gains[a], gains[b])], len(odd))
        t, lo, hi = res[a + b]
        print(f'   6{a} − 6{b} ({name}): {t:+.3f} дБ на слово [{lo:+.3f}…{hi:+.3f}]')
    t, lo, hi = res['AW']
    print(f'   по правилу: закономерность между словами сверх лестницы {"есть" if lo > 0 else "нет"}'
          + (f', {"большая" if t > .063 else "не больше самой слабой названной ступени (+0,063)"}' if lo > 0 else ''))
    return res, gains, pos


def show_map(label, gains, pos, train_words, meta=None):
    """Exploration after the run: mean gain of 6A (dB per word) by place."""
    C = Counter(train_words)
    groups = defaultdict(list)
    for g, (pi, li, i, n, w) in zip(gains, pos):
        x = g * DB
        groups[('место', 'первое' if i == 0 else 'последнее' if i == n - 1 else 'второе' if i == 1 else 'середина')].append(x)
        f = C[w]
        groups[('частота в обучении', '0' if f == 0 else '1–4' if f < 5 else '5+')].append(x)
        if meta:
            m = meta[pi][li]
            groups[('первая строка абзаца', 'да' if m['par'] else 'нет')].append(x)
            groups[('раздел', m['section'])].append(x)
            groups[('писец', str(m['hand']))].append(x)
            groups[('язык', str(m['lang']))].append(x)
    print(f'   разбор после запуска, {label}: средний выигрыш 6A, дБ на слово (слов)')
    for key in sorted({k for k, _ in groups}):
        print('     ' + key + ': ' + '; '.join(f'{v} {sum(xs) / len(xs):+.2f} ({len(xs)})'
                                                for (k, v), xs in sorted(groups.items()) if k == key and len(xs) >= 100))


# ---------- texts ----------

def voynich_meta():
    """bans.voynich() and, aligned with it, the line records (paragraph-first line, section, hand, language)."""
    pages = bans.voynich()
    by = defaultdict(list)
    for l in voy.lines(voy.load('data/pages.json')):
        if l['words']: by[l['page']].append(l)
    for p in pages:
        assert [l['words'] for l in by[p['name']]] == p['lines']
    return pages, [by[p['name']] for p in pages]


# ---------- known answers ----------

def normalisation():
    """Toy text over two signs; for every memory (the chains mixed in equal shares), the probabilities of all words up to
    16 signs must sum to ~1."""
    rng = random.Random(6503)
    pages = [dict(name=str(i), lines=[[''.join(rng.choice('ab') for _ in range(rng.randint(1, 4)))
                                       for _ in range(5)] for _ in range(4)], q=None, b=None) for i in range(6)]
    ok = True
    for mode in MODES:
        chains = Predictor(pages, ['a', 'b'], mode).chains
        if mode == 'A':
            for c in chains:
                c.d = defaultdict(Counter)
                for v, sym in c.stream(pages[0]): c.learn(v, sym)
        s = PG + NL + 'ab' + SP + 'b' + SP

        def P(cur, sym):
            return sum(c.p(view(s + cur, cur, c.mode, c.k), sym) for c in chains) / len(chains)

        def total(cur, depth):
            x = P(cur, END) if cur else 0.
            if depth < 16:
                for c in 'ab':
                    x += P(cur, c) * total(cur + c, depth + 1)
            return x
        tot = total('', 0) / (1 - P('', END))
        ok &= abs(tot - 1) < 1e-3
        print(f'  нормировка, память {mode}: сумма по словам до 16 знаков {tot:.5f}')
    return ok


def plant_two(pages, seed=6504):
    """Caesar's words redrawn so that the first letter of a word is fixed by the last TWO letters of the previous word in
    the line (the ladder's junction sees one)."""
    rng = random.Random(seed)
    V = Counter(w for p in pages for l in p['lines'] for w in l)
    by = defaultdict(list)
    for w, c in V.items(): by[w[0]].append(w)
    starts = sorted(by)
    f = {}
    out = []
    for p in pages:
        nl = []
        for l in p['lines']:
            row = [l[0]]
            for w in l[1:]:
                key = row[-1][-2:]
                if key not in f: f[key] = rng.choice(starts)
                cand = by[f[key]]
                row.append(rng.choices(cand, [V[x] for x in cand])[0])
            nl.append(row)
        out.append(dict(p, lines=nl))
    return out


def selftest():
    ok = normalisation()
    c = bans.lines_file('data/stream/Цезарь_plain.txt')
    r0, _, _ = run(c, False, 'Цезарь')
    r1, _, _ = run(plant_two(c), False, 'Цезарь, заложено: первая буква слова задана двумя последними буквами предыдущего')
    good = r1['L'][1] > 0 and r1['L'][0] > r1['W'][0] + .1
    print(f'  ожидание: у заложенного 6L считается и больше 6W хотя бы на 0,1 дБ — {"сбылось" if good else "НЕ СБЫЛОСЬ"}')
    ok &= good
    r2, _, _ = run(bans.shuffle_lines(c), False, 'Цезарь, слова перемешаны внутри строк')
    lw0, lw2 = r0['L'][0] - r0['W'][0], r2['L'][0] - r2['W'][0]
    good = lw2 < lw0 / 4
    print(f'  ожидание: выигрыш L над W у перемешанного ({lw2:+.3f}) меньше четверти, чем у Цезаря ({lw0:+.3f}) — '
          f'{"сбылось" if good else "НЕ СБЫЛОСЬ"}')
    ok &= good
    print('самопроверка ' + ('пройдена' if ok else 'НЕ ПРОЙДЕНА'))
    return ok


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__); return
    pages, meta = voynich_meta()
    res, g, pos = run(pages, True, 'рукопись Войнича')
    odd_meta = meta[1::2]
    show_map('рукопись', g['A'], pos, [w for p in pages[0::2] for l in p['lines'] for w in l],
             [[dict(par=l['par'], section=l['section'], hand=l['hand'], lang=l['lang']) for l in m] for m in odd_meta])
    import period_ms as pm
    for label, pgs, wb in (('Цезарь', bans.lines_file('data/stream/Цезарь_plain.txt'), False),
                           ('Данте', bans.lines_file('data/stream/Данте_plain.txt'), False),
                           ('немецкая проза 1400–1450, 6 рукописей', bans.german(pm.POOL[:6]), False),
                           ('генератор Тимма, зерно 19', bans.lines_file('data/gibberish/timm_4200_s19.txt', True), True),
                           ('генератор Тимма с правилами (раздел 56), зерно 19',
                            bans.lines_file('data/gibberish/timm_rules_s19.txt', True), True),
                           ('шифр Naibbe', bans.lines_file('data/naibbe/nathist_lines.txt', True), True)):
        r, g, pos = run(pgs, wb, label)
        show_map(label, g['A'], pos, [w for p in pgs[0::2] for l in p['lines'] for w in l])


if __name__ == '__main__':
    main()
