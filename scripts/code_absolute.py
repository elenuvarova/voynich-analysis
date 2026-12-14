"""Section 150: the code candidates of sections 126-148 on absolute numbers - exact repeats, pairs one sign apart, junction.

Sections 126-148 judged word codes by ratios (page / other, the analytic ratio, composition shares). Codex's held-out
run (section 149) found that the section-145 scribe gets the ratio but not the absolute numbers. The manuscript's exact
repeats (a word written twice in a row inside a line) are 9.35 per 1000 in-line pairs, and equal to the number that
shuffling each line's words would give (283 against 282.1, ratio 1.00 in A and in B, RF 1.03, IT 1.07); the 133
German scribes of ReF have at most 5.7 per 1000 and a ratio of at most 0.65 (median 0.10): a language avoids writing
a word twice in a row, the manuscript does not.
Lemma (no run needed). A one-to-one word code maps equal words to equal words and different to different, so the
in-line pairs of equal words and their shuffle expectation sum f(f - 1) / n over lines are the base's, exactly. Every
one-to-one candidate of 126-143 therefore has the repeats of its base; the run checks this (G2) and prints them for the
eleven bases of section 138 and Dante. A code that merges words (the abbreviations of 142) is not covered.
Homophones (145-148) can only break equal pairs (disjoint homophone sets; a scribe who looks at the previous word keeps
them) and miscopying makes new ones only by chance. What the scribe must add is a copy of the previous word. So a second
scribe is put on top: with probability c he writes the previous word of the line again in place of the next one
(c 0 / 0.005 / 0.01 / 0.02). Such a copy picks a word with its token frequency, while shuffling a line repeats words
by f(f - 1) / n, mostly the most frequent ones; hence the ratio is also taken in three classes of frequency rank in
the text itself (1-10, 11-100, 101 and beyond).
Then the section-93 scribe rule A on top, fixed, not selected: the most frequent end sign becomes a new sign before
a word that starts with the most frequent start sign (narrow_rule.apply_rule('A', n 1, tset '1', p 1.0, cross no)).
Texts. Rule bases F229 and F120; the 46 writings of section 145 (no homophones = the section-143 quantile map, and the
45 scribe settings, with 145's own seeds, so the texts before the copying scribe are 145's), x 4 values of c, rule A
on top: 368 texts. All measures on the final text; the repeats are also printed before rule A.
Measures. R exact repeats per 1000 in-line pairs, and observed / expected under in-line shuffling, total and in the
three classes. P pairs one sign apart (voy.near: substitution, insertion or deletion, both words at least 3 signs) per
1000 pairs of words on the same page and on other pages (of the same base; in the manuscript, of the same language).
J junction (a13_residual.measure: within-line bits, across / within) as in section 93.
Targets (manuscript, paragraph lines of A and B, from this script; section 149): repeats 9.35 per 1000, ratio 1.00;
same page 20.7, other page 15.65 per 1000; junction 0.181 bits, across / within 5.5 % (section 85).
Rule (fixed before the run; rule bases, over all 368 texts):
  R1 repeats per 1000 within x0.5-2 of 9.35 (4.68-18.7); R2 ratio within 0.85-1.15 (A 1.05, B 0.98, RF 1.03, IT 1.07);
  R3 ratio in each of the three classes within 0.67-1.5 (manuscript A 1.04 / 1.07 / 1.01, B 0.94 / 0.94 / 1.35);
  P1 same page within x0.5-2 of 20.7; P2 other page within x0.5-2 of 15.65; J a13_verbose.holds (within 0.15-0.21,
  across / within <= 0.15).
  Repeats: 'повторы как у рукописи' - R1, R2 and R3 in one text; else 'повторы по числу, но не по составу' - R1 and R2
  in one text; else 'нет повторов'.
  Whole: 'код проходит по абсолютным числам' - all six in one text; else 'не проходит', with the largest set of
  conditions met together and the count of texts meeting each one.
Gates. G1 manuscript from this script's functions: 283 equal pairs in 30 274, expected 282.12, same page 20.715, other
15.651 per 1000 (section 149, recheck_codex.py). G2 one-to-one: the quantile map (no homophones, c 0, no rule) has
exactly the equal pairs and expectation of its base, F229 and F120. G3 known answer for the classes: F229 with every
line's words shuffled has the ratio within 0.85-1.15 and every class within 0.67-1.5, while F229 itself has a ratio
below 0.5. G4 the copying scribe: on F229 with c 0.01, equal pairs gained = copies made onto a different word, line
lengths unchanged. G5 junction measure: the section-85 manuscript gives 0.181 and 5.5 % at printed precision.
usage: python3 -I scripts/code_absolute.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import homophone_scribe as HS
import line_set as LS
import narrow_rule as NR
import oracle_handout as OH
import sandhi as sd
import voy

RULE_MS = HS.RULE_MS
DESC = HS.DESC_MS + [HS.DANTE]
CS = (0.0, 0.005, 0.01, 0.02)
SETTINGS = [HS.NONE] + HS.GRID
SEED = NR.SEED + 15000
CLASSES = ((0, 10), (10, 100), (100, None))
MS_T = dict(rep=9.35, same=20.7, other=15.65)
TOL_R2 = (0.85, 1.15)
TOL_R3 = (0.67, 1.5)
CONDS = ('R1', 'R2', 'R3', 'P1', 'P2', 'J')


# ---------- measures ----------

def repeats(pages):
    """pages -> lines -> words. -> pairs, observed, expected, and (observed, expected) per frequency class."""
    c = Counter(w for p in pages for l in p for w in l)
    rank = {w: i for i, (w, _) in enumerate(sorted(c.items(), key=lambda x: (-x[1], x[0])))}

    def cls(w):
        return next(k for k, (a, b) in enumerate(CLASSES) if rank[w] >= a and (b is None or rank[w] < b))
    obs, exp, pairs = [0] * 3, [0.0] * 3, 0
    for p in pages:
        for l in p:
            n = len(l)
            pairs += max(n - 1, 0)
            for a, b in zip(l, l[1:]):
                if a == b:
                    obs[cls(a)] += 1
            if n >= 2:
                for w, f in Counter(l).items():
                    exp[cls(w)] += f * (f - 1) / n
    return dict(pairs=pairs, obs=sum(obs), exp=sum(exp), cobs=obs, cexp=exp,
                per1000=1000 * sum(obs) / pairs, ratio=sum(obs) / sum(exp) if sum(exp) else float('nan'),
                cratio=[o / e if e else float('nan') for o, e in zip(obs, exp)])


def neighbours(types):
    """Unordered pairs one substitution, insertion or deletion apart, both at least 3 signs (voy.near)."""
    types = sorted(t for t in types if len(t) >= 3)
    bins = defaultdict(list)
    for t in types:
        for i in range(len(t)):
            bins[i, t[:i] + t[i + 1:]].append(t)
    tset, out = set(types), set()
    for g in bins.values():
        for i, a in enumerate(g):
            for b in g[i + 1:]:
                out.add((min(a, b), max(a, b)))
    for t in types:
        for i in range(len(t)):
            s = t[:i] + t[i + 1:]
            if s in tset:
                out.add((min(s, t), max(s, t)))
    return out


def near_rates(pages, groups):
    """Pairs one sign apart per 1000 pairs of words: same page, other pages of the same group."""
    adj = defaultdict(list)
    for a, b in neighbours({w for p in pages for l in p for w in l}):
        adj[a].append(b)

    def hits(bag):
        return sum(n * bag[b] for a, n in bag.items() for b in adj.get(a, ()) if b in bag)
    sh = st = 0
    gbag = defaultdict(Counter)
    for p, g in zip(pages, groups):
        bag = Counter(w for l in p for w in l)
        gbag[g].update(bag)
        st += math.comb(sum(bag.values()), 2)
        sh += hits(bag)
    ah = sum(hits(b) for b in gbag.values())
    at = sum(math.comb(sum(b.values()), 2) for b in gbag.values())
    return dict(same=1000 * sh / st, other=1000 * (ah - sh) / (at - st))


def junction(pages):
    m = AR.measure(pages)
    return dict(within=m['within'], jr=m['ratio'], holds=AV.holds(m))


# ---------- writing ----------

def copy_prev(pages, c, rng):
    """With probability c the scribe writes the previous word of the line again. -> pages, copies, copies onto a
    different word."""
    out, k, kd = [], 0, 0
    for p in pages:
        pg = []
        for l in p:
            nl = list(l)
            for j in range(1, len(nl)):
                if c > 0 and rng.random() < c:
                    k += 1
                    kd += nl[j] != nl[j - 1]
                    nl[j] = nl[j - 1]
            pg.append(nl)
        out.append(pg)
    return out, k, kd


def rule_a(pages):
    out, _ = NR.apply_rule(pages, 'A', 1, '1', 1.0, NR.SEED, cross=False)
    return out


def ms_pages():
    """Paragraph lines of languages A and B by page (voy.lines defaults). -> pages, languages."""
    by, lang = {}, {}
    for l in voy.lines(voy.load('data/pages.json')):
        if l['lang'] in ('A', 'B') and l['words']:
            by.setdefault(l['page'], []).append(l['words'])
            lang[l['page']] = l['lang']
    keys = list(by)
    return [by[k] for k in keys], [lang[k] for k in keys]


def judge(r, nr, j):
    return dict(R1=0.5 <= r['per1000'] / MS_T['rep'] <= 2, R2=TOL_R2[0] <= r['ratio'] <= TOL_R2[1],
                R3=all(TOL_R3[0] <= x <= TOL_R3[1] for x in r['cratio']),
                P1=0.5 <= nr['same'] / MS_T['same'] <= 2, P2=0.5 <= nr['other'] / MS_T['other'] <= 2, J=j['holds'])


def _job(arg):
    name, si = arg
    bi = HS.BASES.index(name)
    s = SETTINGS[si]
    pages, _ = OH.load_base(name)
    types, counts = OH.ranked(pages)
    book = HS.build_book(types, counts, s['h'])
    coded, _, _ = HS.write(pages, book, s, random.Random(HS.SEED + 100 * bi + si))
    rows = []
    for ci, c in enumerate(CS):
        cp, k, kd = copy_prev(coded, c, random.Random(SEED + 1000 * bi + 10 * si + ci))
        before = repeats(cp)
        fin = rule_a(cp)
        r, nr, j = repeats(fin), near_rates(fin, [0] * len(fin)), junction(fin)
        rows.append(dict(tag=HS.tag(s), c=c, before=before, r=r, nr=nr, j=j, copies=k / max(before['pairs'], 1),
                         ok=judge(r, nr, j)))
    return name, si, rows


def base_row(name):
    pages, _ = OH.load_base(name)
    return name, repeats(pages)


# ---------- output ----------

def fmt_r(r):
    return (f'{r["obs"]:5d} {r["exp"]:7.1f} {r["per1000"]:6.2f} {r["ratio"]:5.2f}  '
            + ' '.join(f'{x:5.2f}' for x in r['cratio']))


HEAD = (f'  {"запись":<30} {"c":>5} {"до A":>6} {"равн":>5} {"ожид":>7} {"на 1000":>6} {"отн":>5}  '
        f'{"1-10":>5} {"11-100":>5} {"101+":>5}  {"стр":>6} {"др":>6}  {"стык":>6} {"перен":>6}  условия')


def fmt_row(v):
    ok = ' '.join(k for k in CONDS if v['ok'][k]) or '—'
    return (f'  {v["tag"]:<30} {v["c"]:5.3f} {v["before"]["per1000"]:6.2f} {fmt_r(v["r"])}  '
            f'{v["nr"]["same"]:6.2f} {v["nr"]["other"]:6.2f}  {v["j"]["within"]:6.3f} {100 * v["j"]["jr"]:5.1f}%  {ok}')


# ---------- gates ----------

def gates():
    ok = True
    pages, langs = ms_pages()
    r, nr = repeats(pages), near_rates(pages, langs)
    g1 = (r['obs'] == 283 and r['pairs'] == 30274 and abs(r['exp'] - 282.12) < 0.005
          and abs(nr['same'] - 20.715) < 0.0005 and abs(nr['other'] - 15.651) < 0.0005)
    print(f'G1 рукопись (A и B, строки абзацев): {len(pages)} страниц, равных соседей {r["obs"]} из {r["pairs"]}, '
          f'ожидание {r["exp"]:.2f}, отношение {r["ratio"]:.3f}, по классам '
          + ' / '.join(f'{x:.2f}' for x in r['cratio'])
          + f'; своя страница {nr["same"]:.3f}, другая {nr["other"]:.3f} на тысячу {"✓" if g1 else "✗"}')
    for lg in ('A', 'B'):
        sub = [p for p, g in zip(pages, langs) if g == lg]
        rr, nn = repeats(sub), near_rates(sub, [lg] * len(sub))
        print(f'   язык {lg}: {rr["per1000"]:.2f} на тысячу, отношение {rr["ratio"]:.3f}, по классам '
              + ' / '.join(f'{x:.2f}' for x in rr['cratio'])
              + f'; своя страница {nn["same"]:.2f}, другая {nn["other"]:.2f}')
    ok &= g1

    g2 = True
    for name in RULE_MS:
        base, _ = OH.load_base(name)
        types, counts = OH.ranked(base)
        coded, _, _ = HS.write(base, HS.build_book(types, counts, 0.0), HS.NONE, random.Random(0))
        a, b = repeats(base), repeats(coded)
        same = a['obs'] == b['obs'] and abs(a['exp'] - b['exp']) < 1e-9 and a['pairs'] == b['pairs']
        print(f'G2 {name}: основа {a["obs"]} / {a["exp"]:.2f}, запись без омофонов {b["obs"]} / {b["exp"]:.2f} '
              f'{"✓" if same else "✗"}')
        g2 &= same
    ok &= g2

    base, _ = OH.load_base('ref-rub/F229')
    rng = random.Random(SEED + 3)
    shuf = [[rng.sample(l, len(l)) for l in p] for p in base]
    a, b = repeats(base), repeats(shuf)
    g3 = (TOL_R2[0] <= b['ratio'] <= TOL_R2[1] and all(TOL_R3[0] <= x <= TOL_R3[1] for x in b['cratio'])
          and a['ratio'] < 0.5)
    print(f'G3 F229: как есть отношение {a["ratio"]:.3f}; слова строк перемешаны: {b["ratio"]:.3f}, по классам '
          + ' / '.join(f'{x:.2f}' for x in b['cratio']) + f' {"✓" if g3 else "✗"}')
    ok &= g3

    cp, k, kd = copy_prev(base, 0.01, random.Random(SEED + 4))
    c = repeats(cp)
    g4 = (c['obs'] - a['obs'] >= 0 and all(len(x) == len(y) for p, q in zip(base, cp) for x, y in zip(p, q)))
    gained = c['obs'] - a['obs']
    # a copy onto a different word makes one equal pair and may break the next one (word j + 1 equal to the old j)
    broke = sum(1 for p, q in zip(base, cp) for x, y in zip(p, q)
                for j in range(len(x) - 1) if x[j] == x[j + 1] and y[j] != y[j + 1])
    made = sum(1 for p, q in zip(base, cp) for x, y in zip(p, q)
               for j in range(len(x) - 1) if x[j] != x[j + 1] and y[j] == y[j + 1])
    g4 &= gained == made - broke and made >= kd
    print(f'G4 F229, c 0,01: копий {k}, из них на другое слово {kd}; равных пар стало {c["obs"]} (было {a["obs"]}), '
          f'новых {made}, разрушено {broke}; длины строк те же {"✓" if g4 else "✗"}')
    ok &= g4

    m = AR.measure(sd.manuscript())
    g5 = f'{m["within"]:.3f}' == '0.181' and f'{100 * m["ratio"]:.1f}' == '5.5'
    print(f'G5 стык рукописи раздела 85: {m["within"]:.3f} бита, через перенос {100 * m["ratio"]:.1f} % '
          f'{"✓" if g5 else "✗"}')
    ok &= g5

    print('\nОписание: повторы основ (у взаимно однозначного кода те же)')
    print(f'  {"основа":<16} {"равн":>5} {"ожид":>7} {"на 1000":>6} {"отн":>5}  {"1-10":>5} {"11-100":>5} {"101+":>5}')
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        for name, rr in pool.map(base_row, RULE_MS + DESC):
            print(f'  {name:<16} {fmt_r(rr)}')
    print(f'\nворота: {"все пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


# ---------- run ----------

def verdict(rows):
    def any_(*ks):
        return any(all(v['ok'][k] for k in ks) for v in rows)
    rep = ('повторы как у рукописи' if any_('R1', 'R2', 'R3') else
           'повторы по числу, но не по составу' if any_('R1', 'R2') else 'нет повторов')
    best = max((tuple(k for k in CONDS if v['ok'][k]) for v in rows), key=lambda t: (len(t), t))
    whole = 'код проходит по абсолютным числам' if len(best) == len(CONDS) else 'не проходит'
    counts = {k: sum(v['ok'][k] for v in rows) for k in CONDS}
    return rep, whole, best, counts


def real():
    if not gates():
        sys.exit(1)
    jobs = [(b, si) for b in RULE_MS for si in range(len(SETTINGS))]
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        res = pool.map(_job, jobs)
    allrows = []
    for b in RULE_MS:
        print(f'\n========== {b} ==========')
        print(HEAD)
        for name, si, rows in res:
            if name == b:
                for v in rows:
                    print(fmt_row(v))
                    allrows.append(v)
    rep, whole, best, counts = verdict(allrows)
    print(f'\nтекстов {len(allrows)}; выполнено условий: ' + ', '.join(f'{k} {n}' for k, n in counts.items()))
    print(f'наибольший набор условий в одном тексте: {" ".join(best) or "—"}')
    print(f'ИТОГ по повторам: {rep}')
    print(f'ИТОГ в целом: {whole}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates() else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
