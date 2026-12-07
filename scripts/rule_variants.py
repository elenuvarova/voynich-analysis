"""Section 78. Does K of section 74 count rules that create new edge variants? A13-type rules and Airapetian's generator.

A13 (section 77a) found K = 63 for a rule planted on 30 cells: a new variant e' of an end sign, written only before a
set of starts, always (p = 1.0). Written sandhi and mutations are built this way, so K of the languages that write
the junction (58-113) could be inflated by it. Here K (rule_size.rule_size, unchanged) is measured on rules of known
size R planted into texts, R being the number of special cells that describe the rule exactly in the model of
section 74 (cells elsewhere follow the null with one weight per start, which absorbs a start that never occurs):
  (A) end variant    the n most frequent end signs e get a variant e', written instead of e when the next word in
                     the line starts with one of the |T| most frequent starts: cells e->t (fewer) and e'->t (all of
                     e'), R = 2 n |T|;
  (B) start variant  the n most frequent start signs s get a variant s', written instead of s after a word ending
                     in one of the |E| most frequent ends: cells e->s' and e->s in those rows, R = 2 n |E|;
  (C) added sign     a new sign Q is put before a word starting with one of the |T| most frequent starts when the
                     word before ends in one of the n most frequent ends: cells e->Q and e->t in those rows,
                     R = n (1 + |T|).
The rule fires with probability p and only inside the line. Bases: the manuscript (ZL3b, EVA) and Caesar, shuffled
inside lines (no junction of their own); and the same two plus the Ramayana without sandhi unshuffled (a rule over
ordinary word order: K after minus K before is compared with R).
Airapetian's slot generator (Zenodo 10.5281/zenodo.24740413, bct_constructive_controls.generate_slot_table_sandhi,
MIT, re-implemented here from the source): the next word's initial class is, with probability p, one of three
classes allowed after the last sign of the previous word (7 ends x 3 = 21 cells), else any of 9; lines of 9 words.
Edges are taken in glyphs (pagecov.glyphs, so ch and sh are single signs, R = 21) and in EVA characters (sh merges
with s at the start: still 21 distinct cells, two of them diluted).
usage: python3 -I scripts/rule_variants.py [--check] [--real]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/ is on the path: scripts/struct.py shadows it)
import contextlib
import io
import os
import random
import statistics
import sys
from collections import Counter
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alphabet_pairs as AP
import pagecov as pc
import rule_size as RS
import sandhi as sd

SEED = 7800
PROCS = AP.PROCS
NS = (1, 2, 3, 5, 8)
TS = (1, 3, 5)
PS = (.3, .6, 1.0)


# ---------- A13-type rules on edge lines ----------

def order(el):
    E = Counter(b for l in el for _, b in l)
    S = Counter(a for l in el for a, _ in l)
    srt = lambda c: [s for s, _ in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0])))]
    return srt(E), srt(S)


def plant_variant(el, kind, n, t, p, seed):
    """-> (new edge lines, R). Conditions are read on the original line."""
    ends, starts = order(el)
    rng = random.Random(seed)
    fire = lambda: p >= 1.0 or rng.random() < p
    out = []
    if kind == 'A':
        N, T = set(ends[:n]), set(starts[:t])
        for l in el:
            r = list(l)
            for i in range(len(l) - 1):
                if l[i][1] in N and l[i + 1][0] in T and fire():
                    r[i] = (l[i][0], l[i][1] + '′')
            out.append(r)
        return out, 2 * len(N) * len(T)
    if kind == 'B':
        N, Es = set(starts[:n]), set(ends[:t])
        for l in el:
            r = list(l)
            for i in range(1, len(l)):
                if l[i - 1][1] in Es and l[i][0] in N and fire():
                    r[i] = (l[i][0] + '′', l[i][1])
            out.append(r)
        return out, 2 * len(N) * len(Es)
    N, T = set(ends[:n]), set(starts[:t])
    for l in el:
        r = list(l)
        for i in range(1, len(l)):
            if l[i - 1][1] in N and l[i][0] in T and fire():
                r[i] = ('⟨Q⟩', l[i][1])
        out.append(r)
    return out, len(N) * (1 + len(T))


def _one(args):
    el, kind, n, t, p, seed = args
    pl, R = plant_variant(el, kind, n, t, p, seed)
    return RS.rule_size(pl)[0], R


# ---------- Airapetian's slot generator (re-implemented from the MIT source) ----------

PREFS = {'y': ['q', 'ch', 'o'], 'n': ['o', 'd', 'sh'], 'l': ['ch', 'sh', 'o'], 'r': ['o', 'k', 'ch'],
         'm': ['t', 'l', 'o'], 'd': ['s', 'q', 'ch'], 's': ['k', 't', 'o']}
PREFIXES = {'q': ['qo', 'qok', 'qot', 'qop', 'qof', 'qod'], 'ch': ['ch', 'che', 'cho', 'chk', 'cht', 'cheo'],
            'sh': ['sh', 'she', 'sho', 'shk', 'sht', 'sheo'], 'o': ['ok', 'ot', 'op', 'of', 'ol', 'or', 'od'],
            'd': ['da', 'do', 'de', 'dk', 'dt'], 's': ['sa', 'so', 'se', 'sk', 'st'], 'k': ['ka', 'ko', 'ke', 'kch'],
            't': ['ta', 'to', 'te', 'tch'], 'l': ['la', 'lo', 'le', 'lk']}
SUFFIXES = {'y': ['ey', 'dy', 'ky', 'ty', 'edy', 'eedy', 'chy', 'shy'], 'n': ['ain', 'aiin', 'iin', 'in', 'oln', 'orn'],
            'l': ['ol', 'al', 'el', 'eol', 'eal', 'chol'], 'r': ['or', 'ar', 'er', 'eor', 'ear', 'chor'],
            'm': ['am', 'om', 'aim', 'aiim'], 'd': ['ed', 'od', 'ad', 'eed'], 's': ['os', 'as', 'es', 'eos']}


def slot_text(n_words, p, seed):
    rng = random.Random(seed)
    inits, lasts = list(PREFIXES), list(SUFFIXES)
    words, prev = [], None
    for _ in range(n_words):
        ig = rng.choice(PREFS[prev]) if prev in PREFS and rng.random() < p else rng.choice(inits)
        w = rng.choice(PREFIXES[ig]) + rng.choice(SUFFIXES[rng.choice(lasts)])
        words.append(w)
        prev = w[-1]
    return [words[j:j + 9] for j in range(0, len(words), 9) if len(words[j:j + 9]) >= 2]


def _slot(args):
    n_words, p, seed, glyph = args
    lines = slot_text(n_words, p, seed)
    el = AP.edges(lines, pc.glyphs) if glyph else AP.edges(lines)
    k, order_ = RS.rule_size(el)
    rule = {(e, s if glyph else s[0]) for e, ss in PREFS.items() for s in ss}
    hit = sum(1 for (c, _, _) in order_ if c in rule)
    return k, hit


# ---------- bases ----------

def bases():
    with contextlib.redirect_stdout(io.StringIO()):
        _, U, _, _ = sd.ramayana()
        C = AP.edges(sd.flat(sd.caesar()))
    M = AP.edges(AP.manuscript())
    R0 = AP.edges([l for l in sd.flat(U) if l])
    return M, C, R0


def check():
    """A13's diagnostic case and the noise floor, before the grid (section 78)."""
    M, C, _ = bases()
    Cs, Ms = AP.shuffled(C, SEED + 1), AP.shuffled(M, SEED + 2)
    print(f'  перемешанный Цезарь без правила: K = {RS.rule_size(Cs)[0]};  перемешанная рукопись: K = {RS.rule_size(Ms)[0]}')
    for (kind, n, t, p) in (('A', 5, 1, 1.0), ('A', 5, 1, .6), ('A', 5, 3, .6), ('A', 5, 3, 1.0)):
        k, R = _one((Cs, kind, n, t, p, SEED + 3))
        print(f'  Цезарь, ({kind}) n = {n}, |T| = {t}, p = {p}: R = {R:>3}, K = {k:>3}, K/R = {k / R:.2f}')


def main():
    args = sys.argv[1:]
    if '--check' in args:
        check()
        return
    if '--real' not in args:
        print(__doc__)
        return
    M, C, R0 = bases()
    shuffled = (('рукопись ZL3b, EVA, перемешана', AP.shuffled(M, SEED + 2)),
                ('Цезарь, перемешан', AP.shuffled(C, SEED + 1)))
    jobs = [(el, kind, n, t, p, SEED + 10 * i + j)
            for i, (_, el) in enumerate(shuffled)
            for j, (kind, n, t, p) in enumerate((k, n, t, p) for k in 'ABC' for n in NS for t in TS for p in PS)]
    with Pool(PROCS) as pool:
        res = pool.map(_one, jobs)
    grid = [(k, n, t, p) for k in 'ABC' for n in NS for t in TS for p in PS]
    print('== правила вида A13 на перемешанных основах: K / R')
    ratios = {}
    for i, (name, _) in enumerate(shuffled):
        print(f'-- {name}')
        for kind in 'ABC':
            for p in PS:
                row = []
                for n in NS:
                    for t in TS:
                        k, R = res[i * len(grid) + grid.index((kind, n, t, p))]
                        ratios.setdefault((kind, p), []).append(k / R)
                        row.append(f'{n},{t}:{k}/{R}')
                print(f'  ({kind}) p = {p:<3}  ' + '  '.join(row))
    print('== сводка K / R по видам и p (обе основы, 15 точек n × |T| на основу): медиана [мин…макс]')
    allr = {p: [] for p in PS}
    for kind in 'ABC':
        cells = []
        for p in PS:
            r = ratios[(kind, p)]
            allr[p] += r
            cells.append(f'p = {p}: {statistics.median(r):.2f} [{min(r):.2f}…{max(r):.2f}]')
        print(f'  ({kind})  ' + '   '.join(cells))
    for p in PS:
        r = allr[p]
        within = sum(1 for x in r if .6 <= x <= 1.5) / len(r)
        print(f'  все виды, p = {p}: медиана {statistics.median(r):.2f}, в пределах 0,6–1,5: {100 * within:.0f} %')
    print('== правило поверх обычного порядка слов: K после − K до против R')
    for name, el in (('Цезарь', C), ('рукопись ZL3b, EVA', M), ('«Рамаяна» без сандхи', R0)):
        k0 = RS.rule_size(el)[0]
        sub = [(kind, n, t, p) for kind in 'ABC' for n in (1, 3, 5) for t in (1, 3) for p in (.6, 1.0)]
        with Pool(PROCS) as pool:
            rr = pool.map(_one, [(el, *g, SEED + 500 + j) for j, g in enumerate(sub)])
        d = [(k - k0) / R for k, R in rr]
        print(f'  {name}: K до = {k0};  (K − K до) / R медиана {statistics.median(d):.2f} [{min(d):.2f}…{max(d):.2f}];  '
              + '  '.join(f'({g[0]}){g[1]},{g[2]},{g[3]}:{k - k0:+d}/{R}' for g, (k, R) in zip(sub, rr)))
    print('== генератор Airapetian (21 клетка): K и сколько из 21 клетки правила среди отобранных, 5 зёрен')
    for glyph in (True, False):
        for n_words in (22000, 34857):
            for p in (.34, .42, 1.0):
                with Pool(PROCS) as pool:
                    rs = pool.map(_slot, [(n_words, p, SEED + 900 + s, glyph) for s in range(5)])
                print(f'  {"глифы" if glyph else "EVA  "}  {n_words:>5} слов  p = {p:<4}  K = {[k for k, _ in rs]}  '
                      f'из 21 найдено {[h for _, h in rs]}')
    print('\n  (R — число особых клеток, которыми правило описывается точно; K — мера раздела 74 без изменений)')


if __name__ == '__main__':
    main()
