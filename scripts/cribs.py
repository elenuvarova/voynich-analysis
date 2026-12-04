"""Section 62. Probable words (cribs), as at Bletchley, on the zodiac pages.

Pages and signs (voynich.nu, quires 10-12): f70v2 Pisces / March, f70v1 and f71r Aries / April (two halves of 15),
f71v and f72r1 Taurus / May (two halves), f72r2 Gemini / June, f72r3 Cancer / July, f72v3 Leo / August, f72v2 Virgo /
September, f72v1 Libra / October, f73r Scorpio / November, f73v Sagittarius / December. Each label stands by one of the
30 figures, one per degree of the sign.
(a) Labels as degree names or numbers. If a label names a degree, the same names come back on every sign. Measure:
    share of zodiac labels (locus Lz, whole label) that occur, equal, on at least 3 other zodiac pages (S3), and on
    at least one other page, equal or one glyph apart (S1). Rule: 'count' if S3 > 0.5; 'no' if S3 < 0.1.
    Known answer: labels replaced by Roman numerals of their degree (1-30; the halves of Aries and Taurus 1-15 and
    16-30), each glyph replaced by a fixed EVA glyph.
(b) Names by their pattern of repeats (isomorphs). Under 'one sign = one letter' a name and its ciphertext have the
    same length and the same pattern of repeated signs (Rejewski's and Turing's 'cribs' rest on this). Words of a page:
    labels and circular text. Names: signs and months in Latin, Italian, German, Old French (lists in NAMES). Own =
    number of (page, list) where the page has a word isomorphic to its own name; null: names permuted among pages,
    10 000 times. Consistency: pairs of own matches on different pages whose letter mappings do not conflict (one
    sign one letter both ways), against the same pairs under the permutation. Units: EVA glyphs (ch, sh, cth ... one).
    Rule: 'yes' if own matches and consistent pairs are both above 95 % of the permutations; else 'no'.
    Known answer: the zodiac pages' words replaced by words drawn from other sections, then the Latin sign name,
    enciphered by a fixed letter -> glyph table, added as one word to its page.
usage: python3 -I scripts/cribs.py [--selftest] [--real]"""
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import voy

PAGES = ['f70v2', 'f70v1', 'f71r', 'f71v', 'f72r1', 'f72r2', 'f72r3', 'f72v3', 'f72v2', 'f72v1', 'f73r', 'f73v']
SIGN = [0, 1, 1, 2, 2, 3, 4, 5, 6, 7, 8, 9]          # index into the ten signs Pisces .. Sagittarius
HALF = {'f70v1': 0, 'f71r': 15, 'f71v': 0, 'f72r1': 15}   # degree offset of the halves (which half is first is unknown)
NAMES = {
    'латынь, знаки': 'pisces aries taurus gemini cancer leo virgo libra scorpio sagittarius',
    'латынь, месяцы': 'martius aprilis maius iunius iulius augustus september october november december',
    'итальянский, знаки': 'pesci ariete toro gemelli cancro leone vergine libra scorpione sagittario',
    'итальянский, месяцы': 'marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre',
    'немецкий, знаки': 'fische widder stier zwilling krebs lewe iunkfrau wage scorpion schutze',
    'немецкий, месяцы': 'merz april mai iunius iulius augst september october november december',
    'старофранцузский, знаки': 'poissons belier torel gemeaux cancer lion vierge balance scorpion sagittaire',
    'старофранцузский, месяцы': 'mars avril mai iuing iuillet aoust septembre octobre novembre decembre',
}
ROMAN = [(10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]
GLYPHS = ['o', 'a', 'e', 'y', 'd', 'l', 'r', 's', 'k', 't', 'ch', 'sh', 'q', 'i', 'n', 'm', 'p', 'f', 'cth', 'ckh',
          'g', 'x', 'v', 'b', 'c', 'h']


def roman(n):
    s = ''
    for v, r in ROMAN:
        while n >= v: s += r; n -= v
    return s


def zodiac(path='data/pages.json'):
    """page -> (labels as glyph tuples, in transcription order; all words of labels and circles)."""
    P = {p['page']: p for p in voy.load(path)}
    out = {}
    for name in PAGES:
        labels, words = [], []
        for l in P[name]['lines']:
            ws = [w for w in l['words'] if not voy.bad(w)]
            if l['loc'].startswith('L') and ws:
                labels.append(tuple(g for w in ws for g in pc.glyphs(w)))
            if l['loc'][0] in 'LC':
                words += [tuple(pc.glyphs(w)) for w in ws]
        out[name] = (labels, words)
    return out


# ---------- (a) ----------

def near(a, b):
    return len(a) >= 3 and len(b) >= 3 and voy.ed1(a, b)


def recurrence(Z):
    s3 = s1 = n = 0
    for p, (labels, _) in Z.items():
        for lab in labels:
            n += 1
            others = [q for q in Z if q != p]
            eq = sum(lab in set(Z[q][0]) for q in others)
            nr = sum(any(lab == m or near(lab, m) for m in Z[q][0]) for q in others)
            s3 += eq >= 3; s1 += nr >= 1
    return s3 / n, s1 / n, n


def numerals(Z):
    rng = random.Random(6201)
    table = dict(zip('ivx', rng.sample(GLYPHS, 3)))
    out = {}
    for p, (labels, words) in Z.items():
        off = HALF.get(p, 0)
        out[p] = ([tuple(table[c] for c in roman(off + i + 1)) for i in range(len(labels))], words)
    return out


def verdict_a(s3):
    return 'счёт' if s3 > .5 else 'нет' if s3 < .1 else 'неясно'


# ---------- (b) ----------

def pattern(seq):
    first = {}
    return tuple(first.setdefault(x, len(first)) for x in seq)


def own_matrix(Z, names):
    """M[i][j] = list of words of page i isomorphic to the name for page j's sign."""
    pats = defaultdict(list)
    for i, p in enumerate(PAGES):
        for w in set(Z[p][1]):
            pats[(i, pattern(w))].append(w)
    return [[pats.get((i, pattern(names[SIGN[j]])), []) for j in range(len(PAGES))] for i in range(len(PAGES))]


def consistent(a, b):
    """Two (word, name) pairs: one glyph <-> one letter, no conflict either way."""
    f, g = {}, {}
    for w, n in (a, b):
        for x, y in zip(w, n):
            if f.setdefault(x, y) != y or g.setdefault(y, x) != x: return False
    return True


def stats(Ms, assign):
    """assign[i] = page whose name is tried on page i. Own = number of (list, page) with a match; consistent pairs
    of matches on different pages (each pair counted once, any words)."""
    own, matches = 0, []
    for names, M in Ms:
        for i in range(len(PAGES)):
            ws = M[i][assign[i]]
            if ws:
                own += 1
                matches.append((i, [(w, names[SIGN[assign[i]]]) for w in ws]))
    cons = 0
    for a in range(len(matches)):
        for b in range(a + 1, len(matches)):
            if matches[a][0] != matches[b][0] and any(consistent(x, y) for x in matches[a][1] for y in matches[b][1]):
                cons += 1
    return own, cons


def test_b(Z, lists, n_perm=10000, seed=6202, label=''):
    Ms = [(names, own_matrix(Z, names)) for names in lists.values()]
    ident = list(range(len(PAGES)))
    obs = stats(Ms, ident)
    rng = random.Random(seed)
    # permute signs, not pages: the two halves of Aries and Taurus keep their shared name
    null = []
    for _ in range(n_perm):
        perm = list(range(10)); rng.shuffle(perm)
        assign = [SIGN.index(perm[SIGN[i]]) for i in range(len(PAGES))]
        null.append(stats(Ms, assign))
    p_own = sum(x[0] >= obs[0] for x in null) / n_perm
    p_con = sum(x[1] >= obs[1] for x in null) / n_perm
    m_own = sum(x[0] for x in null) / n_perm; m_con = sum(x[1] for x in null) / n_perm
    v = 'да' if p_own < .05 and p_con < .05 else 'нет'
    print(f'  {label:44s} своих совпадений {obs[0]:3d} (перестановки {m_own:5.1f}, p {p_own:.3f}); '
          f'согласных пар {obs[1]:4d} ({m_con:6.1f}, p {p_con:.3f}) — {v}')
    return obs, p_own, p_con


def stand_in(Z, seed=6204):
    """Zodiac pages with their words replaced by as many words drawn from the other sections (no zodiac word is
    used, so the known-answer runs say nothing about the zodiac pages themselves)."""
    rng = random.Random(seed)
    pool = [tuple(pc.glyphs(w)) for l in voy.lines(voy.load('data/pages.json'), kind=None) if l['section'] != 'Z'
            for w in l['words']]
    return {p: (labels, [rng.choice(pool) for _ in words]) for p, (labels, words) in Z.items()}


def plant_names(Z, seed=6203):
    rng = random.Random(seed)
    table = dict(zip('abcdefghiklmnopqrstuvxyz', rng.sample(GLYPHS, 24)))
    names = NAMES['латынь, знаки'].split()
    return {p: (labels, words + [tuple(table[c] for c in names[SIGN[i]])])
            for i, (p, (labels, words)) in enumerate(Z.items())}


def run(Z, n_perm):
    s3, s1, n = recurrence(Z)
    print(f'(а) подписей {n}: повторяется на 3+ других страницах {100 * s3:.1f} %; '
          f'на 1+ другой (равна или ±1 знак) {100 * s1:.1f} % — {verdict_a(s3)}')
    print('(б)')
    lists = {k: v.split() for k, v in NAMES.items()}
    for k, v in lists.items():
        test_b(Z, {k: v}, n_perm, label=k)
    test_b(Z, lists, n_perm, label='все восемь списков вместе')


def main():
    args = sys.argv[1:]
    Z = zodiac()
    if '--selftest' in args:
        print('== известный ответ: подписи — римские номера градусов, записанные глифами')
        s3, s1, n = recurrence(numerals(Z))
        print(f'(а) подписей {n}: на 3+ других страницах {100 * s3:.1f} %; на 1+ {100 * s1:.1f} % — {verdict_a(s3)}')
        print('== известный ответ: латинское название знака, записанное глифами, добавлено на свою страницу')
        S = stand_in(Z)
        print('   (слова страниц зодиака заменены словами других разделов)')
        test_b(S, {'латынь, знаки': NAMES['латынь, знаки'].split()}, 2000, label='латынь, знаки (не заложено)')
        test_b(S, {k: v.split() for k, v in NAMES.items()}, 2000, label='все списки (не заложено)')
        test_b(plant_names(S), {'латынь, знаки': NAMES['латынь, знаки'].split()}, 2000, label='латынь, знаки (заложено)')
        test_b(plant_names(S), {k: v.split() for k, v in NAMES.items()}, 2000, label='все списки (заложено одно)')
        return
    if '--real' not in args:
        print(__doc__); return
    print('== рукопись Войнича, страницы зодиака')
    run(Z, 10000)


if __name__ == '__main__':
    main()
