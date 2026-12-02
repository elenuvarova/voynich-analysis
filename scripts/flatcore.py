"""Section 32a: correction of sections 30b and 31. How many of the most frequent units are flat?
Old count: sigma_w < 0.2 (per-word sigma of pagerates.py). It is noisy: in a text shuffled within strata most words
pass it. New count: g0 within 2 null SDs of zero (pagecov.flat_table, 200 shuffles within strata).
Texts as in sections 30b (manuscript, Caesar, Boccaccio, Dante, Macer) and 31 (Caesar, Boccaccio, Turkish in five
cuts, pages of 300 and 150 units).
usage: python3 -I scripts/flatcore.py [pages.json latin.words decameron.txt dante.txt macer.raw seyfettin.txt]"""
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates as pr
import pagerates_units as pu
import units as un
import neighbors as nb
import agglut as ag
import voy

K = 31


def row(name, pages, n_shuf=200):
    T = pc.Text(pages)
    res = pr.analyze_corpus([(p['key'], p['toks']) for p in T.pages], n_boot=0)
    b = res['bins']['150+']
    sw = {w: s for w, _, s, *_ in b['per_word']} if b else {}
    rows, nflat = pc.flat_table(pages, k=K, n_shuf=n_shuf)
    old = sum(1 for r in rows if sw.get(r['u'], 9) < 0.2)
    # how many pass the old threshold in a shuffled text (one shuffle per seed, 20 seeds)
    rng = random.Random(11)
    old_null = []
    for _ in range(20):
        r0 = pr.analyze_corpus([(p['key'], p['toks']) for p in pc.shuffled(T.pages, rng)], n_boot=0)['bins']['150+']
        s0 = {w: s for w, _, s, *_ in r0['per_word']} if r0 else {}
        old_null.append(sum(1 for r in rows if s0.get(r['u'], 0.0) < 0.2))
    flat = sorted((r for r in rows if r['flat']), key=lambda r: r['z'])
    r150 = [r for r in rows if r['n'] >= 150]
    f150 = sum(r['flat'] for r in r150)
    # smallest sigma a unit would need to count as not flat (g0 = mean + 2 SD): the power of the count
    sdet = statistics.median(pc.sigma_of(r['mu'] + 2 * r['sd']) for r in rows)
    print(f"  {name:44s} {nflat:3d}/{len(rows):2d}  {f150:3d}/{len(r150):2d}  {sdet:5.2f}  {old:3d}  "
          f"{statistics.mean(old_null):5.1f}   " + ', '.join(f"{r['u']} {r['z']:+.1f}" for r in flat[:8]), flush=True)
    return nflat, len(rows)


def main():
    a = sys.argv[1:]
    p_voy, p_lat, p_boc, p_dan, p_mac, p_tr = (a + [None] * 6)[:6]
    p_voy = p_voy or 'data/pages.json'; p_lat = p_lat or 'data/ref/latin.words'
    p_boc = p_boc or 'data/verse/decameron.txt'; p_dan = p_dan or 'data/verse/dante.txt'
    p_mac = p_mac or 'data/herbal/macer.raw'; p_tr = p_tr or 'data/turkish/seyfettin.txt'

    print('== ровные среди самых частых единиц (до 31; у прозы может быть меньше 31 единицы с 150+)')
    print('   z<2 — ровные по новому счёту среди 31 самой частой единицы; 150+ — то же только среди единиц с 150+;')
    print('   σ_пор — медиана σ, начиная с которой единица уже не считается ровной (чувствительность счёта);')
    print('   σ<0,2 — старый счёт и сколько единиц проходит его в перемешанном тексте (среднее по 20 зёрнам)')
    print(f"  {'текст':44s} {'z<2':>6s}  {'150+':>6s}  {'σ_пор':>5s}  {'σ<0,2':>5s} {'при нуле':>8s}  ровные (z)")
    row('Войнич, раздел + язык', pc.voynich_pages(p_voy))
    row('Войнич, раздел + язык + писец', pc.voynich_pages(p_voy, key='slh'))
    row('Войнич, без краёв строк', pc.voynich_pages(p_voy, inner=True))
    lat = open(p_lat, encoding='utf-8').read().split()
    row('Цезарь (стр. 300)', pc.prose_pages(lat[:35000]))
    boc = [w for l in un.chapters(p_boc) if len(l) >= 5 for w in l]
    row('Боккаччо (стр. 300)', pc.prose_pages(boc[:35000]))
    dan = [w for l in un.chapters(p_dan, True) for w in l]
    row('Данте (стр. 300)', pc.prose_pages(dan[:35000]))
    mac = [dict(key='M', toks=[w for l in p for w in l], name=f'm{i}', meta={})
           for i, p in enumerate(nb.macer(p_mac)[0])]
    row('Макер (стр. = глава)', mac)

    print('\n== раздел 31: нарезки (первые 35 000 единиц)')
    tr = pu.load_seyfettin(p_tr)
    texts = [('Цезарь', lat, voy.syl), ('Боккаччо', boc, voy.syl),
             ('Сейфеттин', tr, lambda w: ag.syl_lang(w, ag.TR_VOWELS))]
    for name, words, syl in texts:
        seg = ag.train_morfessor(words, seed=42, alpha=1.0)[0]
        sufs = ag.classify_suffixes(seg)[0]
        for cname, stream in pu.cuts(words, syl, (seg, sufs)).items():
            for per in (300, 150):
                row(f'{name}, {cname}, стр. {per}', pc.prose_pages(stream[:pu.N_UNITS], per=per))


if __name__ == '__main__':
    main()
