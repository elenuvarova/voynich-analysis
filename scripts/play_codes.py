"""Section 109: three ideas from outside (a short video about the manuscript, December 2026), tested.

A. Two simple ways of hiding a text, added to the battery of section 24 (simple.py) on Caesar, Dante, Boccaccio and
   Dalimil:
     p-language       after every vowel the letter p and the vowel again (a children's secret language: casa -> capasapa);
     inner, sorted    the inner letters of every word sorted, the first and the last stay (the anagram of section 24
                      with the edges kept);
     inner, per type  the inner letters shuffled once for every distinct word (a fixed scramble);
     inner, per token the inner letters shuffled anew at every occurrence ('the brain reads it anyway').
   Measures as section 24 (simple.py: share of distinct words, hapax share, h2, mean length, junction over in-line
   shuffles), plus bits per word (h2 x (length + 1), section 92).
   Rule, per transform: 'gives the manuscript' if on at least one of the four texts h2, length, vocabulary (share of
   distinct words +-10 % of it, hapax +-0.05) and junction (at least half the manuscript's) are all in tolerance
   (section 85: h2 +-0.15, length +-0.3); otherwise 'falls'.
B. Pairs of words that differ by one swap of two adjacent inner signs, the first and the last sign kept
   (checthy / chcthey, okeey / oekey). Signs are EVA glyphs (word_order.glyph: ch, sh, cth, ckh, ... one sign).
   T = such pairs per 1000 distinct words, in the paragraph text of ZL (34 857 words).
   Null: the letter chain of test 10 (synth.letters_fit, 3 signs of memory) trained on the same words, 34 857 words
   generated, 20 seeds; z of the manuscript against them. The four texts of A (letters as signs) are reported.
   Rule: 'swaps are a feature of the manuscript' if z > 3; 'the letter chain gives them' if |z| <= 2; otherwise
   'undecided'.
C. Are the rare members of such pairs reading variants? For pairs where one word is at least 5 times as frequent as
   the other, every occurrence of the rare word in ZL is looked up at the same place in the independent transcription
   IT2a (Takahashi; lines paired by page, locus and order, words inside a line aligned by difflib). Control: occurrences of the other
   words of the same frequency (the same count in ZL) that are in no pair. D = the share of places where IT2a reads
   another word.
   Rule: 'rare members look like reading variants' if D(rare) >= 2 x D(control) and the one-sided binomial p < 0.01;
   'they do not' if D(rare) <= 1.25 x D(control); otherwise 'undecided'.
Gates: G1 the transforms (p-language decodes back; inner transforms keep the edges and the letters); G2 the battery
reproduces section 24 (manuscript and 'Caesar: anagrams' rows; the junction to 0.002, it rests on shuffles); G3 a chain sample against the other chain samples
|z| <= 2; G4 a planted swap (2 % of the chain sample's distinct words with an inner swap get one occurrence rewritten
as the swapped form) z > 3; G5 alignment: at least 90 % of ZL paragraph words get a word at the same place in IT2a (lines
paired by page, locus and order; words inside a line by difflib).
usage: python3 -I scripts/play_codes.py [--selftest] [--gates] [--real]
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import difflib
import math
import os
import random
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import simple as sm
import synth as sy
import units as un
import voy
import word_order as wo

N = un.N
SEED = 109001
VOWELS = set('aeiouyàèéìíòóùúáýěů')
TOL = AR.TOL
CHAIN_SEEDS = 20
PLANT = 0.02
RATIO = 5


# ---------- A: transforms ----------

def p_lang(w):
    return ''.join(c + ('p' + c if c in VOWELS else '') for c in w)


def p_decode(w):
    out, i = [], 0
    while i < len(w):
        out.append(w[i])
        i += 3 if w[i] in VOWELS and w[i + 1:i + 3] == 'p' + w[i] else 1
    return ''.join(out)


def inner_sorted(w):
    return w if len(w) < 4 else w[0] + ''.join(sorted(w[1:-1])) + w[-1]


def inner_shuffle(w, rng):
    if len(w) < 4:
        return w
    m = list(w[1:-1])
    rng.shuffle(m)
    return w[0] + ''.join(m) + w[-1]


def per_word(pages, f):
    return [[[f(w) for w in l] for l in p] for p in pages]


def per_type(pages, rng):
    types = sorted({w for p in pages for l in p for w in l})
    code = {w: inner_shuffle(w, rng) for w in types}
    return per_word(pages, code.get)


def per_token(pages, rng):
    return per_word(pages, lambda w: inner_shuffle(w, rng))


def measure(pages):
    ls = [l for p in pages for l in p if l]
    ws = [w for l in ls for w in l]
    f = voy.fingerprint(ws)
    e, _ = un.excess([l for l in ls if len(l) >= 2], lambda a, b: (a[-1], b[0]), random.Random(SEED))
    return dict(n=f['n'], ttr=f['ttr'], hapax=f['hapax'], h2=f['h2'], mlen=f['mean'], within=e,
                bits=f['h2'] * (f['mean'] + 1))


def checks(m, M):
    return dict(h2=abs(m['h2'] - M['h2']) <= TOL['h2'], length=abs(m['mlen'] - M['mlen']) <= TOL['mlen'],
                vocab=abs(m['ttr'] / M['ttr'] - 1) <= TOL['types'] and abs(m['hapax'] - M['hapax']) <= TOL['hapax'],
                junction=m['within'] >= M['within'] / 2)


def load(argv):
    P = voy.load(argv[0])
    vp, last = [], None
    for l in voy.lines(P):
        if l['page'] != last:
            vp.append([])
            last = l['page']
        vp[-1].append(l['words'])
    caesar = open(argv[1]).read().split()
    texts = [('Цезарь', sm.paged(un.chop([caesar]))),
             ('Данте', sm.paged(un.chapters(argv[2], True))),
             ('Боккаччо', sm.paged(un.chop([l for l in un.chapters(argv[3]) if len(l) >= 5]))),
             ('Далимил', sm.paged(un.chapters(argv[4])))]
    return sm.take_pages(vp), [(name, sm.take_pages(p)) for name, p in texts]


TRANSFORMS = (('p-язык', lambda p, rng: per_word(p, p_lang)),
              ('середина по алфавиту', lambda p, rng: per_word(p, inner_sorted)),
              ('середина вперемешку, одна на слово', per_type),
              ('середина вперемешку, каждый раз заново', per_token))


def show(name, m, ok=None):
    flags = '' if ok is None else '  ' + ''.join('+' if ok[k] else '.' for k in ('h2', 'length', 'vocab', 'junction'))
    print(f'  {name:44s}{m["n"]:7d}{m["ttr"]:8.1%}{m["hapax"]:7.0%}{m["h2"]:6.2f}{m["mlen"]:7.2f}{m["within"]:8.3f}'
          f'{m["bits"]:7.2f}{flags}', flush=True)


HEAD = f'  {"текст":44s}{"слов":>7s}{"разных":>8s}{"гап.":>7s}{"h2":>6s}{"длина":>7s}{"стык":>8s}{"бит":>7s}  h·д·с·ст'


# ---------- B: inner swaps ----------

def swap_pairs(types, letters=False):
    S = set(types)
    out = set()
    for w in S:
        g = wo.glyph(w, letters)
        for i in range(1, len(g) - 2):
            if g[i] != g[i + 1]:
                v = ''.join(g[:i] + (g[i + 1], g[i]) + g[i + 2:])
                if v in S:
                    out.add(tuple(sorted((w, v))))
    return sorted(out)


def per1000(ws, letters=False):
    types = set(ws)
    return 1000 * len(swap_pairs(types, letters)) / len(types)


def chain_samples(ws, seeds, base=SEED + 500):
    m = sy.letters_fit(ws)
    return [sy.letters_gen(m, len(ws), random.Random(base + s)) for s in range(seeds)]


def plant_swaps(ws, share, rng):
    """In a share of the distinct words that have an inner swap whose result is not a word yet and that occur at least
    twice, one occurrence is rewritten as the swapped form."""
    c = Counter(ws)
    cand = []
    for w in sorted(c):
        if c[w] < 2:
            continue
        g = wo.glyph(w)
        opts = [''.join(g[:i] + (g[i + 1], g[i]) + g[i + 2:]) for i in range(1, len(g) - 2) if g[i] != g[i + 1]]
        opts = [v for v in opts if v not in c]
        if opts:
            cand.append((w, opts))
    pick = rng.sample(cand, round(share * len(c)))
    out = ws[:]
    pos = {}
    for i, w in enumerate(out):
        pos.setdefault(w, []).append(i)
    for w, opts in pick:
        out[rng.choice(pos[w])] = rng.choice(opts)
    return out


def zscore(x, vals):
    m, sd = statistics.mean(vals), statistics.pstdev(vals)
    return m, sd, (x - m) / sd if sd else float('nan')


# ---------- C: reading variants ----------

def aligned(zl_pages, it_pages):
    """-> (list of (zl word, it word) at the same place, number of ZL words). Lines are paired by page, locus and order
    inside the page and locus, where both transcriptions have the same number of lines there (the files carry no line
    numbers). Inside a line the words are aligned with difflib: equal runs and replaced runs of the same length map
    one to one; other places are left out. Unreadable words are kept as None so positions stay true."""
    def groups(pages):
        g = {}
        for l in voy.lines(pages, keep_bad=True):
            g.setdefault((l['page'], l['loc']), []).append(l['words'])
        return g
    zl, it = groups(zl_pages), groups(it_pages)
    out, total = [], 0
    for key, zls in zl.items():
        total += sum(len(a) for a in zls)
        its = it.get(key)
        if not its or len(its) != len(zls):
            continue
        for a, b in zip(zls, its):
            sa, sb = ['\x00' if w is None else w for w in a], ['\x00' if w is None else w for w in b]
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_opcodes():
                if op in ('equal', 'replace') and i2 - i1 == j2 - j1:
                    out.extend(zip(a[i1:i2], b[j1:j2]))
    return out, total


def binom_sf(k, n, p):
    """P(X >= k), X ~ Bin(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def variants_test(pairs, counts, al):
    rare, freq_of = {}, {}
    for a, b in pairs:
        lo, hi = sorted((a, b), key=lambda w: (counts[w], w))
        if counts[hi] >= RATIO * counts[lo]:
            rare[lo] = hi
    in_pair = {w for p in pairs for w in p}
    band = {counts[w] for w in rare}
    control = {w for w, c in counts.items() if c in band and w not in in_pair}
    stats = {'rare': [0, 0, 0], 'control': [0, 0, 0]}          # places, IT2a differs, IT2a reads the partner
    for a, b in al:
        if a is None:
            continue
        for key, group in (('rare', rare), ('control', control)):
            if a in group:
                s = stats[key]
                s[0] += 1
                s[1] += b != a
                s[2] += key == 'rare' and b == rare[a]
    return rare, control, stats


# ---------- gates and run ----------

def gates(ms, texts, al_info):
    ok = True
    print('== G1: преобразования')
    rng = random.Random(1)
    g1 = all(p_decode(p_lang(w)) == w for w in ('casa', 'aeneas', 'qui', 'ytaly', 'ěže'))
    for w in ('gallia', 'est', 'omnis', 'divisa'):
        for v in (inner_sorted(w), inner_shuffle(w, rng)):
            g1 &= v[0] == w[0] and v[-1] == w[-1] and sorted(v) == sorted(w)
    print('G1', 'passed' if g1 else 'FAILED')
    ok &= g1
    print('\n== G2: батарея повторяет раздел 24 (рукопись: 20,2 %, 68 %, 2,11, 4,99, 0,181; '
          'Цезарь, анаграммы: 23,3 %, 57 %, 2,48, 6,08, 0,013)')
    M = measure(ms)
    ca = measure(sm.anagram(texts[0][1]))
    print(HEAD)
    show('Войнич', M)
    show('Цезарь: анаграммы', ca)
    near = lambda m, t: all(abs(a - b) <= tol for a, b, tol in zip((m['ttr'], m['hapax'], m['h2'], m['mlen'], m['within']),
                                                                    t, (0.0006, 0.006, 0.006, 0.006, 0.002)))
    g2 = near(M, (0.202, 0.68, 2.11, 4.99, 0.181)) and near(ca, (0.233, 0.57, 2.48, 6.08, 0.013))
    print('G2', 'passed' if g2 else 'FAILED')
    ok &= g2
    print('\n== G3, G4: пары с переставленными внутренними знаками на буквенной цепочке')
    ws = [w for p in ms for l in p for w in l]
    ch = chain_samples(ws, CHAIN_SEEDS + 1)
    vals = [per1000(c) for c in ch]
    m, sd, z = zscore(vals[0], vals[1:])
    g3 = abs(z) <= 2
    print(f'  G3: образец 0 {vals[0]:.2f} на 1000 разных слов против образцов 1–{CHAIN_SEEDS}: {m:.2f} (SD {sd:.2f}), '
          f'z {z:.2f} -> {"passed" if g3 else "FAILED"}')
    pl = plant_swaps(ch[0], PLANT, random.Random(SEED + 4))
    v4 = per1000(pl)
    m, sd, z4 = zscore(v4, vals[1:])
    g4 = z4 > 3
    print(f'  G4: с заложенными перестановками ({PLANT:.0%} разных слов) {v4:.2f}, z {z4:.2f} -> '
          f'{"passed" if g4 else "FAILED"}')
    ok &= g3 and g4
    al, nzl = al_info
    g5 = len(al) >= 0.9 * nzl
    print(f'\n== G5: слов ZL, у которых в IT2a есть слово на том же месте: {len(al)} из {nzl} ({len(al) / nzl:.1%}) -> '
          f'{"passed" if g5 else "FAILED"}')
    ok &= g5
    print('GATES', 'passed' if ok else 'FAILED', flush=True)
    return ok, M, vals[1:]


def real(ms, texts, M, chain_vals, al):
    print('\n== A. Батарея: тексты и их преобразования')
    print(HEAD)
    show('Войнич', M)
    verdict = {}
    for k, (tname, f) in enumerate(TRANSFORMS):
        verdict[tname] = []
    for name, pages in texts:
        print()
        show(name, measure(pages), checks(measure(pages), M))
        for k, (tname, f) in enumerate(TRANSFORMS):
            m = measure(f(pages, random.Random(SEED + 10 * k)))
            ok = checks(m, M)
            show(f'{name}: {tname}', m, ok)
            if all(ok.values()):
                verdict[tname].append(name)
    print()
    for tname, _ in TRANSFORMS:
        print(f'VERDICT A {tname}:', f'даёт рукопись на {verdict[tname]}' if verdict[tname] else 'отпадает')

    print('\n== B. Пары с перестановкой двух соседних внутренних знаков')
    ws = [w for p in ms for l in p for w in l]
    counts = Counter(ws)
    pairs = swap_pairs(counts)
    t = per1000(ws)
    m, sd, z = zscore(t, chain_vals)
    print(f'  рукопись: {len(pairs)} пар на {len(counts)} разных слов = {t:.2f} на 1000; буквенная цепочка: '
          f'{m:.2f} (SD {sd:.2f}), отношение {t / m:.2f}, z {z:.2f}')
    for name, pages in texts:
        tw = [w for p in pages for l in p for w in l]
        print(f'  {name}: {per1000(tw, letters=True):.2f} на 1000 разных слов (знак — буква)')
    top = sorted(pairs, key=lambda p: -min(counts[p[0]], counts[p[1]]))[:15]
    print('  самые частые пары (у обоих членов):', ', '.join(f'{a} {counts[a]} / {b} {counts[b]}' for a, b in top))
    for a, b in (('checthy', 'chcthey'), ('okeey', 'oekey'), ('kchey', 'kechy'), ('kchedy', 'kechdy')):
        print(f'  из ролика: {a} {counts[a]} / {b} {counts[b]}; пара по нашей мере: {tuple(sorted((a, b))) in set(pairs)}')
    out = ('swaps are a feature of the manuscript' if z > 3 else 'the letter chain gives them' if abs(z) <= 2
           else 'undecided')
    print('VERDICT B:', out)

    print('\n== C. Редкий член пары в независимой транскрипции IT2a')
    rare, control, st = variants_test(pairs, counts, al)
    (nr, dr, pr), (nc, dc, _) = st['rare'], st['control']
    Dr, Dc = dr / nr if nr else float('nan'), dc / nc if nc else float('nan')
    p = binom_sf(dr, nr, Dc) if nr and nc else float('nan')
    print(f'  пар, где один член чаще другого в {RATIO}+ раз: {len(rare)}; контрольных слов той же частоты: {len(control)}')
    print(f'  редкие члены: мест {nr}, IT2a читает иначе {dr} ({Dr:.1%}), из них частый член пары {pr}')
    print(f'  контроль: мест {nc}, IT2a читает иначе {dc} ({Dc:.1%})')
    print(f'  отношение {Dr / Dc:.2f}, односторонний биномиальный p = {p:.2g}')
    out = ('rare members look like reading variants' if Dr >= 2 * Dc and p < 0.01 else
           'they do not' if Dr <= 1.25 * Dc else 'undecided')
    print('VERDICT C:', out)


def selftest():
    assert p_lang('casa') == 'capasapa' and p_decode('capasapa') == 'casa'
    assert inner_sorted('gallia') == 'gailla' and inner_sorted('est') == 'est'
    assert sorted(swap_pairs({'checthy', 'chcthey', 'okeey', 'oekey', 'chey'})) == [('chcthey', 'checthy'),
                                                                                  ('oekey', 'okeey')]
    assert swap_pairs({'abcd', 'acbd', 'bacd'}, letters=True) == [('abcd', 'acbd')]   # edges fixed: bacd is no pair
    assert abs(binom_sf(0, 5, 0.3) - 1) < 1e-12 and abs(binom_sf(5, 5, 0.5) - 1 / 32) < 1e-12
    ws = ['qokeedy', 'qokeedy', 'chedy', 'chedy', 'daiin', 'daiin'] * 50
    pl = plant_swaps(ws, 0.34, random.Random(1))
    assert len(pl) == len(ws) and len(swap_pairs(set(pl))) >= 1
    print('SELFTEST passed')


def main():
    args = [a for a in sys.argv[1:] if a.startswith('--')]
    selftest()
    if '--selftest' in args:
        return
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    ms, texts = load(['data/pages.json', 'data/ref/latin.words', 'data/verse/dante.txt', 'data/verse/decameron.txt',
                      'data/slav/dalimil.txt'])
    al_info = aligned(voy.load('data/pages.json'), voy.load('data/pages_it.json'))
    print(f'CONFIG N={N} seed={SEED} tol={TOL} chain_seeds={CHAIN_SEEDS} plant={PLANT} ratio={RATIO}')
    ok, M, chain_vals = gates(ms, texts, al_info)
    if not ok:
        sys.exit(1)
    if '--real' in args:
        real(ms, texts, M, chain_vals, al_info[0])


if __name__ == '__main__':
    main()
