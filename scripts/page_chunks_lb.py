"""Section 153: is the manuscript's 'preferences' (section 152) found in languages with short words?

Section 152: without the words sharing a 3-sign piece with the target, a manuscript page keeps 54-64 % of its help in
predicting the word (sign-pair page layer, page_chunks); Dante and two German scribes keep 27-40 % or less: in a
language the help is carried by shared pieces (stems, affixes). All three comparison texts had long words. Here the
Wikipedia samples of section 117 (Lindemann & Bowern; near_lb.sample, template filter, first 34 857 words):
  budget  Hakka, Min Dong, Min Nan, Tibetan, Dzongkha, Lojban, Yoruba, Samoan (short words, fit the bit budget, 108)
  others  Latin, Italian, German, English, French, Czech, Finnish, Turkish, Welsh, Irish
cut as in section 117: lines of 9 words, pages of 29 lines (near_lb.cut). The manuscript in the same cut inside each
language (near_lb.ms_cut) and, from section 152, on its true pages. Measure and verdict per cell exactly as
page_chunks (E, C4, C3; Q3; 'предпочтения' / 'куски' / 'смешанное' / 'не судится'); controls the 5 nearest pages in
order (in the manuscript cut: of the same language).
Rule (findings.md, section 153, before the run), on T1 and T2 of the 18 samples:
  'признак рукописи' if the manuscript in the 9/29 cut is 'предпочтения' in all four cells and no sample cell is;
  else 'есть у языков с коротким словом' if a budget sample has a 'предпочтения' cell;
  else 'есть у обычных языков' if an ordinary sample has one; else (manuscript cut not all 'предпочтения')
  'рукопись в нарезке не держит'.
Gates. Those of section 152 (page_chunks.gates); and on Samoan (a budget sample with words long enough to have
targets): K1 planted preferences -> 'предпочтения' on T1, K3 planted chunks -> 'куски' on T2 (page_chunks.planted_chunks
with chunks found in 20-200 types of the sample; the planted words are existing types, so in a short-word sample they
are T2 targets, not T1 - judging K3 on T1 failed for lack of targets), K0 the sample shuffled -> 'не судится'.
usage: python3 -I scripts/page_chunks_lb.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import near_lb as NL
import page_chunks as PC
import page_signs as PS

SEED = 153000
GATE_LANG = 'Samoan'


def sample_pages(name):
    ls = NL.cut(NL.template_filter(NL.sample(name)))
    pages = {}
    for l in ls:
        pages.setdefault(l['page'], []).extend(l['words'])
    return [pages[k] for k in sorted(pages)]


def ms_cut_pages():
    pages, langs = {}, {}
    for l in NL.ms_cut():
        pages.setdefault(l['page'], []).extend(l['words'])
        langs[l['page']] = l['lang']
    keys = sorted(pages)
    return [pages[k] for k in keys], [langs[k] for k in keys]


def _gate_job(k):
    pages = sample_pages(GATE_LANG)
    one = ['-'] * len(pages)
    rng = random.Random(SEED + k)
    if k == 0:
        return 'K0', PC.score_text(PS.shuffled(pages, one, rng), one, one)
    if k == 1:
        return 'K1', PC.score_text(PS.planted_signs(pages, rng), one, one, ('T1',))
    return 'K3', PC.score_text(PC.planted_chunks(pages, rng), one, one, ('T2',))


def gates():
    ok152 = PC.gates()
    print(f'\n== Ворота на образце {GATE_LANG} (нарезка 9/29)')
    with multiprocessing.Pool(3) as pool:
        res = dict(pool.map(_gate_job, (0, 1, 3)))
    v0 = PC.report('K0 перемешанный', res['K0'], SEED)
    v1 = PC.report('K1 заложены знаки', res['K1'], SEED)
    v3 = PC.report('K3 заложены куски', res['K3'], SEED)
    g0 = all(v == 'не судится' for v in v0.values())
    g1 = v1[('-', 'T1')] == 'предпочтения'
    g3 = v3[('-', 'T2')] == 'куски'
    print(f'{GATE_LANG}: K0 «не судится» {"✓" if g0 else "✗"}; K1 «предпочтения» {"✓" if g1 else "✗"}; '
          f'K3 «куски» {"✓" if g3 else "✗"}')
    ok = ok152 and g0 and g1 and g3
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


def _real_job(name):
    if name == 'рукопись 9/29':
        pages, langs = ms_cut_pages()
        return name, PC.score_text(pages, langs, langs)
    pages = sample_pages(name)
    one = ['-'] * len(pages)
    return name, PC.score_text(pages, one, one)


def real():
    if not gates():
        sys.exit(1)
    names = ['рукопись 9/29'] + NL.BUDGET + NL.OTHERS
    with multiprocessing.Pool(8) as pool:
        res = dict(pool.map(_real_job, names))
    print('\n== Тексты (нарезка 9/29)')
    V = {}
    for nm in names:
        if nm == NL.BUDGET[0]:
            print('-- языки бюджета (короткое слово)')
        if nm == NL.OTHERS[0]:
            print('-- обычные языки')
        V[nm] = PC.report(nm, res[nm], SEED)
    ms_all = all(v == 'предпочтения' for v in V['рукопись 9/29'].values()) and len(V['рукопись 9/29']) == 4
    bud = [nm for nm in NL.BUDGET if 'предпочтения' in V[nm].values()]
    oth = [nm for nm in NL.OTHERS if 'предпочтения' in V[nm].values()]
    if not ms_all:
        out = 'рукопись в нарезке не держит'
    elif not bud and not oth:
        out = 'признак рукописи'
    elif bud:
        out = 'есть у языков с коротким словом'
    else:
        out = 'есть у обычных языков'
    print(f'\n«предпочтения» у языков бюджета: {", ".join(bud) or "нет"}; у обычных: {", ".join(oth) or "нет"}')
    print(f'Итог: {out}')


if __name__ == '__main__':
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
