"""Test 15. Could the words be numbers? Roman numerals as a 'language':
(a) the numerals 1..7000 as a vocabulary; (b) Latin text with each word written as its number in a code book
(book ordered by frequency, or alphabetically, so that forms of one word get neighbouring numbers).
usage: numerals.py pages.json latin.words"""
import os, sys, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy

SUB = [(1000, 'm'), (900, 'cm'), (500, 'd'), (400, 'cd'), (100, 'c'), (90, 'xc'), (50, 'l'), (40, 'xl'),
       (10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]
ADD = [(1000, 'm'), (500, 'd'), (100, 'c'), (50, 'l'), (10, 'x'), (5, 'v'), (1, 'i')]  # medieval additive: iiii


def roman(n, table):
    out = ''
    for v, s in table:
        while n >= v: out += s; n -= v
    return out


def row(name, ws, rng):
    f = voy.fingerprint(ws); sh = voy.nears(voy.shuffled(ws, rng))
    print(f"{name:46s}{f['types']:7d}{f['ttr']:8.1%}{f['hapax']:7.0%}{f['h2']:6.2f}{f['mean']:7.2f}{f['sd']:6.2f}"
          f"{f['zipf']:7.2f}{f['reps']:7.1f}{f['near']:7.1f}{sh:8.1f}  {f['locked'] or '—'}")


if __name__ == '__main__':
    rng = random.Random(15)
    V = voy.words(voy.load(sys.argv[1])); N = len(V)
    lat = open(sys.argv[2]).read().split()
    print(f"{'текст':46s}{'разных':>7s}{'доля':>8s}{'гапакс':>7s}{'h2':>6s}{'ср.дл':>7s}{'σ':>6s}{'Ципф':>7s}"
          f"{'повт':>7s}{'±1':>7s}{'±1 пер.':>8s}  привязанные")
    row('Войнич', V, rng)
    row('латынь как есть', lat[:N], rng)
    for tname, T in [('вычитательная запись (iv, ix)', SUB), ('сложительная запись (iiii, viiii)', ADD)]:
        print(f"-- {tname}")
        row('  числа 1…7000 по порядку (каждое один раз)', [roman(i, T) for i in range(1, 7001)], rng)
        freq = {w: i + 1 for i, (w, _) in enumerate(Counter(lat).most_common())}
        alph = {w: i + 1 for i, w in enumerate(sorted(set(lat)))}
        row('  латынь, номер слова в книге по частоте', [roman(freq[w], T) for w in lat[:N]], rng)
        row('  латынь, номер слова в книге по алфавиту', [roman(alph[w], T) for w in lat[:N]], rng)
    T = ADD; freq = {w: i + 1 for i, (w, _) in enumerate(Counter(lat).most_common())}
    print("\nпример (по частоте, сложительная):", ' '.join(roman(freq[w], T) for w in lat[:12]))
    print("пример Войнич:                      ", ' '.join(V[:12]))
