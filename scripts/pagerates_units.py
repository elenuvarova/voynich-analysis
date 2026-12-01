"""Section 31: page-level variation (sigma, rho; estimator of scripts/pagerates.py) of the most frequent UNITS
when the units are not words: Latin and Italian cut into syllables / stem+ending / morphs, Turkish into
syllables / morphs. Question: does any cut lose the flat core of function words (sigma of the 150+ bin
~0.36-0.41 in prose words) and reach the manuscript's ~0.54?

Every text: the first 35 000 units of the cut, pages of PER units (block stream, like burst.chop), one stratum.
usage: python3 -I scripts/pagerates_units.py [pages.json] [latin.words] [decameron.txt] [seyfettin.txt] [per]
"""
import os
import random
import re
import statistics
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import units as un
import agglut as ag
import pagerates as pr

N_UNITS = 35000


def load_seyfettin(path):
    """Ömer Seyfettin stories (tr.wikisource), story order kept; Turkish lowercasing as agglut.load_tr."""
    t = unicodedata.normalize('NFC', open(path, encoding='utf-8').read())
    out = []
    for ch in re.split(r'\n==[^=\n]+==\n', t)[1:]:
        low = ch.replace('İ', 'i').replace('I', 'ı').lower()
        low = re.sub(r"(?<=[a-zçğıöşüâîû])['’](?=[a-zçğıöşüâîû])", '', low)
        out += re.findall(r'[a-zçğıöşüâîû]+', low)
    return out


def cuts(words, syl, seg):
    """Unit streams for one text. seg: Morfessor segmentation dict, sufs: its suffix set."""
    seg, sufs = seg
    out = {'слова': list(words), 'слоги': [s for w in words for s in syl(w)]}
    se = []
    for w in words:
        s = syl(w)
        se += [''.join(s[:-1]), s[-1]] if len(s) > 1 else [w]
    out['основа + окончание'] = se
    out['морфемы (Morfessor)'] = [m for w in words for m in seg[w]]
    st = []
    for w in words:
        a, b = ag.split_stem_suffixes(seg[w], sufs)
        st += [a, ''.join(b)] if b else [a]
    out['основа + суффиксы'] = st
    return out


def pages_of(stream, per):
    s = stream[:N_UNITS]
    return [('X', s[i:i + per]) for i in range(0, len(s), per) if len(s[i:i + per]) >= per // 2]


def top_sigma(res, k=31):
    """Median per-unit sigma over the k most frequent units (the manuscript has 31 words with 150+ tokens)."""
    b = res['bins'].get('150+')
    if not b: return float('nan'), ''
    pw = sorted(b['per_word'], key=lambda t: -t[1])[:k]
    flat = sorted(pw, key=lambda t: t[2])
    return statistics.median(t[2] for t in pw), ', '.join(f'{w} {s:.2f}' for w, c, s, *_ in flat[:6])


def main():
    a = sys.argv[1:]
    p_voy = a[0] if len(a) > 0 else 'data/pages.json'
    p_lat = a[1] if len(a) > 1 else 'data/ref/latin.words'
    p_boc = a[2] if len(a) > 2 else 'data/verse/decameron.txt'
    p_tr = a[3] if len(a) > 3 else 'data/turkish/seyfettin.txt'
    per = int(a[4]) if len(a) > 4 else 300

    V, _ = pr.load_voynich_pages(p_voy)
    lat = open(p_lat, encoding='utf-8').read().split()
    boc = [w for l in un.chapters(p_boc) if len(l) >= 5 for w in l]
    tr = load_seyfettin(p_tr)
    texts = [('Цезарь', lat, voy.syl), ('Боккаччо', boc, voy.syl),
             ('Сейфеттин (тур.)', tr, lambda w: ag.syl_lang(w, ag.TR_VOWELS))]

    print(f'== σ и ρ по страницам для разных единиц: первые {N_UNITS} единиц, страница = {per} единиц, '
          f'бутстреп B=200')
    print('   σ31 — медиана σ отдельных единиц по 31 самой частой (столько слов 150+ у рукописи)')
    pr.print_header()
    rv = pr.analyze_corpus(V, n_boot=200)
    for b in ('50-149', '150+'): print(pr.fmt_row(f'Войнич {b}', rv, b))
    s31, flat = top_sigma(rv)
    print(f'     σ31 = {s31:.2f}; самые ровные: {flat}')

    for name, words, syl in texts:
        print(f'\n-- {name}: {len(words)} слов; Morfessor обучен на всех словах текста')
        seg = ag.train_morfessor(words, seed=42, alpha=1.0)[0]
        sufs = ag.classify_suffixes(seg)[0]
        for cname, stream in cuts(words, syl, (seg, sufs)).items():
            if len(stream) < N_UNITS:
                print(f'  {name}, {cname}: только {len(stream)} единиц, пропущено'); continue
            r = pr.analyze_corpus(pages_of(stream, per), n_boot=200)
            for b in ('50-149', '150+'): print(pr.fmt_row(f'{cname} {b}', r, b))
            s31, flat = top_sigma(r)
            print(f'     σ31 = {s31:.2f}; самые ровные: {flat}', flush=True)


if __name__ == '__main__':
    main()
