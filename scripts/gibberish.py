"""Test 26. Two ready-made 'meaningless' texts through the measures of tests 10, 11, 22 and 24:
  - handwritten gibberish of Gaskell & Bowern (2022): 38 volunteers wrote invented text by hand; one file = one page;
  - the output of the self-citation generator of Timm & Schinner (their own program and settings; 29 lines = a page).
Everything on 10 000 words (the gibberish has only ~10 000 in all); the manuscript is taken twice, from the start of the
book (mostly language A) and from its end (mostly B).
usage: gibberish.py pages.json gibberish_dir timm_generated.txt"""
import os, sys, re, glob, random, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import simple as si

N = 10000


def words(line):
    line = unicodedata.normalize('NFC', line.lower())
    return re.findall(r'[^\W\d_]+', line)


def gibberish(d):
    pages = []
    for f in sorted(glob.glob(os.path.join(d, '*.txt'))):
        ls = [words(l) for l in open(f, encoding='utf-8', errors='replace')]
        ls = [l for l in ls if l]
        if ls: pages.append(ls)
    return pages


def timm(path, per_page=29):
    ls = [l.split() for l in open(path, encoding='utf-8') if not l.startswith('#') and l.strip()]
    return [ls[i:i + per_page] for i in range(0, len(ls), per_page)]


if __name__ == '__main__':
    rng = random.Random(26)
    VL = voy.lines(voy.load(sys.argv[1])); vp = []; last = None
    for l in VL:
        if l['page'] != last: vp.append([]); last = l['page']
        vp[-1].append(l['words'])
    G = gibberish(sys.argv[2]); T = timm(sys.argv[3])
    print(f"  бессмыслица от руки: {len(G)} авторов, {sum(len(w) for p in G for w in p)} слов; генератор Тимма: {len(T)} стр.")
    si.N = N
    print(f"  {'текст':36s}{'слов':>7s}{'разных':>7s}{'гапакс':>7s}{'h2':>6s}{'длина':>6s}{'повт':>6s}{'±1':>6s}"
          f"{'цепь×':>7s}{'есть':>6s}{'стык':>7s}{'d=1':>6s}{'d=2':>6s}{'d=10':>6s}")
    si.row('Войнич, начало книги', si.take_pages(vp, N), rng)
    si.row('Войнич, конец книги', si.take_pages(vp[::-1], N), rng)
    si.row('бессмыслица от руки (Gaskell–Bowern)', si.take_pages(G, N), rng)
    si.row('самокопирование, генератор Тимма', si.take_pages(T, N), rng)
    print("\n(обозначения — как в тесте 24; «страница» бессмыслицы — текст одного автора)")
