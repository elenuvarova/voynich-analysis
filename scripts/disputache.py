"""Раздел 116: «машина прочтений» Disputache на наших текстах.

Код автора (data/disputache/repo/illusion_demo.py, коммит 2057005) не меняется: отсюда берутся его
climb / rate / Vocab / encipher / build_trigrams; словарь — его вариант kjv (слова английского НЗ KJV
+ латинская Вульгата), потому что системного словаря Debian на этой машине нет.

Тексты: по 6000 слов, страницы по 200 слов, ключ строится на нечётных страницах, судится на чётных —
ровно как у автора. Каждый текст перед поиском переводится в «неизвестные знаки» (encipher автора),
чтобы все начинали с одинаковой позиции.

  python3 -I scripts/disputache.py --gates     G1 (обёртка = автор), G2 (разброс по зёрнам)
  python3 -I scripts/disputache.py --real      главный прогон
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import re
import sys
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.append(os.path.join(ROOT, 'data', 'disputache', 'repo'))   # в конце: stdlib и наши модули первыми
import illusion_demo as I  # noqa: E402

MAXW = I.MAX_WORDS
SETTINGS = ('F0 strict', 'F1 anagram', 'F2 two langs', 'F3 both')
SEEDS = (7, 2026, 116)


def vocabs():
    la = I.load_latin_vocab()
    if os.environ.get('VOCAB') == 'big':   # раздел 116, дополнение: словарь Debian wamerican (как в фильме)
        en = I.load_english_vocab()
        return {'F0 strict': (I.Vocab([en]), False), 'F1 anagram': (I.Vocab([en]), True),
                'F2 two langs': (I.Vocab([en, la]), False), 'F3 both': (I.Vocab([en, la]), True)}
    with zipfile.ZipFile(I.DATA / 'meaningful.zip') as z:
        en = {w for w in re.sub(r'[^a-z\s]', ' ', z.read('texts/Historical - English - Literary - NT (KJV).txt')
              .decode('utf-8', errors='ignore').lower()).split() if len(w) >= 2 or w in ('a', 'i')}
    return {'F0 strict': (I.Vocab([en]), False), 'F1 anagram': (I.Vocab([en]), True),
            'F2 two langs': (I.Vocab([en, la]), False), 'F3 both': (I.Vocab([en, la]), True)}


_V = None


def _init():
    global _V
    I.build_trigrams()
    _V = vocabs()


def run_text(args):
    """Все четыре свободы на одном тексте. seeds: список (setting, float) — зерно поиска для каждой свободы."""
    name, words, seeds = args
    pages = [words[i:i + I.PAGE_WORDS] for i in range(0, len(words), I.PAGE_WORDS)]
    train = [w for p in pages[0::2] for w in p]
    test = [w for p in pages[1::2] for w in p]
    out = {'types': len(set(words)), 'top10': sum(c for _, c in Counter(words).most_common(10)) / len(words),
           'len': sum(map(len, words)) / len(words), 'signs': len({c for w in words for c in w})}
    for fname, s in seeds:
        voc, anag = _V[fname]
        key, tr = I.climb(train, voc, anag, random.Random(s), strict=(fname == 'F0 strict'))
        out[fname] = (tr, I.rate(test, key, voc, anag), len(set(key.values())))
    return name, out


def author_texts():
    return [('VOYNICH', I.load_voynich()[:MAXW]),
            ('GIBBERISH', I.encipher(I.load_gibberish()[:MAXW], random.Random(I.SEED + 1))),
            ('CONTROL+', I.encipher(I.load_english()[:MAXW], random.Random(I.SEED + 2)))]


def author_order_jobs(seed):
    """Зёрна в том же порядке, что в main() автора: одно rng на весь прогон, по тексту и свободе."""
    I.SEED = seed
    rng = random.Random(seed)
    jobs = []
    for name, w in author_texts():
        jobs.append((name, w, [(f, rng.random()) for f in SETTINGS]))
    return jobs


def pool():
    return ProcessPoolExecutor(12, initializer=_init)


def gates():
    import json
    print('G1: обёртка на трёх текстах автора, зерно 7, словарь kjv, против results_v4-seed7-kjv.json')
    ref = json.load(open('data/disputache/author_seed7_kjv.json'))['results']
    rmap = {'VOYNICH': 'VOYNICH', 'GIBBERISH': 'GIBBERISH', 'CONTROL+': 'CONTROL+ (enciphered English)'}
    with pool() as ex:
        res = dict(ex.map(run_text, author_order_jobs(7)))
    ok = True
    for n, r in res.items():
        for f in SETTINGS:
            a = ref[rmap[n]][f]
            same = (round(r[f][0], 3), round(r[f][1], 3), r[f][2]) == (a['train_hit_rate'], a['test_hit_rate'], a['letters_used_by_key'])
            ok &= same
            print(f'  {n:10s} {f:13s} наш {r[f][1]:6.1%} автор {a["test_hit_rate"]:6.1%}  {"=" if same else "≠"}')
    print(f'G1 {"прошли" if ok else "НЕ ПРОШЛИ"}')
    print('\nG2: разброс F3 и F0 по трём зёрнам (те же три текста автора, свои зёрна на текст)')
    jobs = [(f'{n}|{s}', w, [(f, s * 1000 + i) for i, f in enumerate(SETTINGS)])
            for s in SEEDS for n, w in author_texts()]
    with pool() as ex:
        res = dict(ex.map(run_text, jobs))
    spread = {}
    for n, _ in author_texts():
        for f in ('F0 strict', 'F3 both'):
            v = [res[f'{n}|{s}'][f][1] for s in SEEDS]
            spread[(n, f)] = max(v) - min(v)
            print(f'  {n:10s} {f:9s} ' + ' '.join(f'{x:6.1%}' for x in v) + f'   размах {max(v) - min(v):5.1%}')
    print(f'G2: наибольший размах F3 {max(v for (n, f), v in spread.items() if f == "F3 both"):.1%} '
          f'(порог ворот: ≤ 5 п. п.)')
    return res


MAIN = ('F0 strict', 'F3 both')
GAP = 0.10   # «как у рукописи»: F3 не ниже рукописи больше чем на 10 п. п.


def encipher_any(words, rng):
    """Как encipher автора, но без предела в 26 знаков: каждый знак — свой символ (ключу это всё равно)."""
    alph = sorted({c for w in words for c in w})
    sym = [chr(0x4E00 + k) for k in range(len(alph))]
    rng.shuffle(sym)
    m = dict(zip(alph, sym))
    return [''.join(m[c] for c in w) for w in words]


def our_texts():
    import pagerates_timm as PT
    import sachek as SK
    import sandhi as sd
    from bct import TIMM
    D = sd.D
    t = [('рукопись ZL3b', sd.flat(sd.manuscript()), 'ms'),
         ('рукопись, Currier B (Gaskell & Bowern)', I.load_voynich(), 'ref'),
         ('бессмыслица Gaskell & Bowern', I.load_gibberish(), 'ref')]
    t += [(f'Тимм, {os.path.basename(p)[10:-4]}', PT.read_lines(p), 'Тимм') for p in TIMM]
    t += [('Naibbe', PT.read_lines('data/naibbe/nathist_lines.txt'), 'Naibbe')]
    t += [(f'SachekDenis, {os.path.basename(p)[:-4]}', sd.flat(SK.read_chapters(p)), 'SachekDenis') for p in SK.GEN]
    t += [('немецкая проза 1400–1450', sd.flat(sd.german()), 'lang'), ('Данте', sd.flat(sd.dante()), 'lang'),
          ('валлийский', sd.flat(sd.leipzig(f'{D}/cy.txt', sd.cy_signs)), 'lang'),
          ('ирландский', sd.flat(sd.leipzig(f'{D}/ga.txt', sd.ga_signs)), 'lang'),
          ('Цезарь (латынь, есть в словаре F3)', sd.flat(sd.caesar()), 'lang')]
    out = []
    for i, (n, lines, g) in enumerate(t):
        w = [x for x in (lines if isinstance(lines[0], str) else [y for l in lines for y in l]) if x][:MAXW]
        out.append((n, encipher_any(w, random.Random(11600 + i)), g))
    return out


def real():
    T = our_texts()
    jobs = [(f'{n}|{s}', w, [(f, s * 1000 + j) for j, f in enumerate(MAIN)]) for s in SEEDS for n, w, _ in T]
    with pool() as ex:
        res = dict(ex.map(run_text, jobs))
    mean = {}
    print(f'{"текст":42s} знаков типов  топ10   F0 (3 зерна)        F3 (3 зерна)         F3 среднее')
    for n, w, g in T:
        r0 = res[f'{n}|{SEEDS[0]}']
        f0 = [res[f'{n}|{s}']['F0 strict'][1] for s in SEEDS]
        f3 = [res[f'{n}|{s}']['F3 both'][1] for s in SEEDS]
        mean[n] = sum(f3) / 3
        print(f'{n:42s} {r0["signs"]:5d} {r0["types"]:5d} {r0["top10"]:6.1%}  ' + ' '.join(f'{x:5.1%}' for x in f0)
              + '   ' + ' '.join(f'{x:5.1%}' for x in f3) + f'   {mean[n]:6.1%}')
    ms = mean['рукопись ZL3b']
    print(f'\nПравило: «как у рукописи», если F3 ≥ {ms:.1%} − {GAP:.0%} = {ms - GAP:.1%}')
    fam = {}
    for g in ('Тимм', 'Naibbe', 'SachekDenis'):
        v = [mean[n] >= ms - GAP for n, _, gg in T if gg == g]
        fam[g] = sum(v) * 2 >= len(v) + (len(v) > 1)   # 2 из 3 файлов; у Naibbe один файл
        print(f'  {g:12s} {sum(v)} из {len(v)}  → {"как у рукописи" if fam[g] else "ниже рукописи"}')
    k = sum(fam.values())
    print(f'ИТОГ: высокое «прочтение» рукописи {"объясняется" if k == 3 else "не объясняется" if k == 0 else "частично объясняется"} '
          f'бессмысленными генераторами ({k} из 3)')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        gates()
    elif '--real' in sys.argv:
        real()  # noqa: F821  (добавляется после записи правила)
