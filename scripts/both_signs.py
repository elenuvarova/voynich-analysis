"""Section 154: is there a text on disk with both of the manuscript's page properties at once?

The manuscript has (1) the page excess of one-sign pairs (section 117: same page / other page 1.284 in the 9/29 cut)
and (2) 'preferences' (sections 152-153: the page's help survives removing the words that share a 3-sign piece with
the target, Q3 >= 0.5, on new words T1 and on mid-frequency words T2). Languages with long words have (1), languages
with short words have (2) (section 153, 18 samples). Here every text of the Lindemann & Bowern corpus on disk is
screened for both: 294 Wikipedia samples (data/lb/wiki) and 24 historical texts (data/lb/hist).
Each text: first 34 857 words, the template filter of section 117, lines of 9 words, pages of 29 lines (near_lb).
Left out, with the reason printed: 'шаблон' the filter keeps less than half the words (section 117); 'мало слов' fewer
than 15 000 words after the filter; 'нет слов' mean word length above 12 signs (scripts written without spaces);
'мера не определена' a measure divides by zero (no one-sign pairs at all; added after the first run stopped on it).
Measures, unchanged: po same page / other page with its 95 % interval (near_lb.measure, no recency);
page_chunks.score_text with the 5 nearest pages as controls, verdict per cell as in section 152.
Properties:
  F1  po - 1 >= 0.75 of the manuscript's excess in the same cut (the rule of section 117) and the interval of po
      lies above 1;
  F2  'предпочтения' on T1 and on T2 (as the manuscript in every cell); F2w (weaker, printed) on T2 only.
Rule (findings.md, section 154, before the run): 'есть текст с обоими признаками' if a text has F1 and F2;
else 'нет', with the texts that have F1 and F2w, and the counts of F1, F2, F2w.
Gates: G1 the manuscript in the 9/29 cut has F1 (po 1.284) and 'предпочтения' in all four cells; G2 Samoan and French
repeat sections 117 and 153 (po 1.283 for French; Q3 0.74 / 0.59 for Samoan); G3 Dante cut 9/29 and shuffled across
the whole text has neither property.
usage: python3 -I scripts/both_signs.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpora_lb as C
import narrow_rule as NR
import near_lb as NL
import page_chunks as PC
import sandhi as sd

SEED = 154000
MIN_WORDS = 15000
MAX_MLEN = 12
WORKERS = 12


def words_of(group, name):
    return C.read_words(os.path.join(C.D, group, name))[:NL.N]


def pages_of(L):
    pages = {}
    for l in L:
        pages.setdefault(l['page'], []).extend(l['words'])
    return [pages[k] for k in sorted(pages)]


def both(L, langs=None):
    """L line dicts (near_lb.cut). -> po, po interval, {(lang, T): (verdict, G_E, Q3)}, n words, mean length."""
    m = NL.measure(L, recency=False)
    pages = pages_of(L)
    if langs is None:
        langs = ['-'] * len(pages)
    rows, _ = PC.score_text(pages, langs, langs)
    cells = {}
    for key in sorted(rows):
        n, s, Q = PC.summarise(rows[key], SEED)
        cells[key] = (PC.verdict(s, Q), s['E'][0], Q['C3'], n)
    return dict(po=m['po'], ci=m['po_ci'], cells=cells, n=m['n'], mlen=m['mlen'], types=m['types'])


def _job(a):
    group, name = a
    ws = words_of(group, name)
    if not ws:
        return a, 'мало слов', None
    fl = NL.template_filter(ws)
    if len(fl) < 0.5 * len(ws):
        return a, 'шаблон', None
    if len(fl) < MIN_WORDS:
        return a, 'мало слов', None
    if sum(map(len, fl)) / len(fl) > MAX_MLEN:
        return a, 'нет слов', None
    try:
        return a, None, both(NL.cut(fl))
    except ZeroDivisionError:
        return a, 'мера не определена', None


def _ms(_):
    L = NL.ms_cut()
    pages = {}
    langs = {}
    for l in L:
        pages.setdefault(l['page'], []).extend(l['words'])
        langs[l['page']] = l['lang']
    return both(L, [langs[k] for k in sorted(pages)])


def _dante_shuffled(_):
    ws = [w for l in sd.flat(NR.load_dante()) for w in l][:NL.N]
    random.Random(SEED).shuffle(ws)
    return both(NL.cut(ws))


def f1(r, ex_ms):
    return r['po'] - 1 >= NL.MIN_SHARE * ex_ms and r['ci'][0] > 1


def f2(r, weak=False):
    c = r['cells']
    keys = [k for k in c if k[1] == 'T2'] if weak else list(c)
    return bool(keys) and all(c[k][0] == 'предпочтения' for k in keys) and (weak or len(keys) >= 2)


def cell(r, T):
    k = [k for k in r['cells'] if k[1] == T]
    if not k:
        return f'{"нет целей":>24}'
    v, g, q, n = r['cells'][k[0]]
    return f'{g:+6.2f} {q:5.2f} {v:<12}'


def gates():
    with multiprocessing.get_context('fork').Pool(4) as p:
        ms = p.apply_async(_ms, (0,))
        sa = p.apply_async(_job, (('wiki', 'Samoan'),))
        fr = p.apply_async(_job, (('wiki', 'French'),))
        da = p.apply_async(_dante_shuffled, (0,))
        ms, sa, fr, da = ms.get(), sa.get()[2], fr.get()[2], da.get()
    ex = ms['po'] - 1
    print('== Ворота')
    print(f'G1 рукопись 9/29: страница / другая {ms["po"]:.3f} [{ms["ci"][0]:.2f}–{ms["ci"][1]:.2f}]; клетки: '
          + '; '.join(f'{k[0]} {k[1]} Q3 {v[2]:.2f} {v[0]}' for k, v in ms['cells'].items()))
    g1 = abs(ms['po'] - 1.284) < 0.001 and all(v[0] == 'предпочтения' for v in ms['cells'].values())
    sq = {k[1]: v[2] for k, v in sa['cells'].items()}
    print(f'G2 французский: страница / другая {fr["po"]:.3f} (117: 1,283); самоанский Q3 T1 {sq["T1"]:.2f}, '
          f'T2 {sq["T2"]:.2f} (153: 0,74 и 0,59)')
    g2 = abs(fr['po'] - 1.283) < 0.001 and abs(sq['T1'] - 0.74) < 0.005 and abs(sq['T2'] - 0.59) < 0.005
    print(f'G3 Данте, перемешанный по всему тексту: страница / другая {da["po"]:.3f}; F1 {f1(da, ex)}, '
          f'F2 {f2(da)}, F2 слабый {f2(da, True)}')
    g3 = not f1(da, ex) and not f2(da) and not f2(da, True)
    ok = g1 and g2 and g3
    print(f'G1 {"✓" if g1 else "✗"}  G2 {"✓" if g2 else "✗"}  G3 {"✓" if g3 else "✗"}  '
          f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, ex


def real():
    ok, ex = gates()
    if not ok:
        sys.exit(1)
    jobs = [('wiki', n) for n in sorted(os.listdir(os.path.join(C.D, 'wiki')))] + \
           [('hist', n) for n in sorted(os.listdir(os.path.join(C.D, 'hist')))]
    with multiprocessing.get_context('fork').Pool(WORKERS) as p:
        res = p.map(_job, jobs, chunksize=1)
    out = {}
    for a, why, r in res:
        out.setdefault(why, []).append((a, r))
    print(f'\n== Просев: {len(jobs)} текстов; порог F1: страница / другая ≥ {1 + NL.MIN_SHARE * ex:.3f}')
    for why in ('шаблон', 'мало слов', 'нет слов', 'мера не определена'):
        names = [a[1] for a, _ in out.get(why, [])]
        print(f'не судится — {why} ({len(names)}): {", ".join(names)}')
    judged = out.get(None, [])
    print(f'\nсудится {len(judged)}')
    print(f'{"текст":<28} {"слов":>6} {"длина":>5} {"разных":>6}  {"стр./др.":>8} {"интервал":>11}  F1 '
          f'{"T1: G_E   Q3 вердикт":<25} {"T2: G_E   Q3 вердикт":<25} F2 F2сл')
    n1 = n2 = n2w = 0
    bothl, nearl = [], []
    for a, r in sorted(judged, key=lambda x: (x[0][0] != 'wiki', x[0][1])):
        a1, a2, a2w = f1(r, ex), f2(r), f2(r, True)
        n1 += a1
        n2 += a2
        n2w += a2w
        if a1 and a2:
            bothl.append(a[1])
        elif a1 and a2w:
            nearl.append(a[1])
        tag = ('h:' if a[0] == 'hist' else '') + a[1]
        print(f'{tag:<28} {r["n"]:6d} {r["mlen"]:5.2f} {r["types"]:6d}  {r["po"]:8.3f} '
              f'[{r["ci"][0]:.2f}–{r["ci"][1]:.2f}]  {"✓" if a1 else "·"}  {cell(r, "T1")} {cell(r, "T2")} '
              f'{"✓" if a2 else "·"}  {"✓" if a2w else "·"}')
    print(f'\nF1 (избыток страницы): {n1} из {len(judged)}; F2 (предпочтения на T1 и T2): {n2}; '
          f'F2 слабый (на T2): {n2w}')
    print(f'F1 и F2 вместе: {", ".join(bothl) or "нет"}')
    print(f'F1 и слабый F2: {", ".join(nearl) or "нет"}')
    print(f'Итог: {"есть текст с обоими признаками" if bothl else "нет"}')


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
