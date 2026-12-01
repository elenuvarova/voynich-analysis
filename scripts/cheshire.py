"""Test 11. Gerard Cheshire's 'proto-Romance' reading (Romance Studies 37(1), 2019).
11a: can a Romance language written letter-by-sign have the manuscript's statistics? (mapping-independent)
11b: Cheshire's own sign table applied to the whole text: how many words land in a Latin/Romance lexicon,
     compared with random tables that shuffle the same letter values among the same signs.
usage: cheshire.py pages.json latin.words macer.raw apicius.raw romance_dir"""
import os, sys, re, random, unicodedata
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy

pages = voy.load(sys.argv[1]); latin, macer, apic, rdir = sys.argv[2:6]
V = voy.words(pages); N = len(V)
LANGS = [('it', 'итальянский'), ('ca', 'каталанский'), ('pt', 'португальский'), ('es', 'испанский'), ('oc', 'окситанский')]


def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


def words(path, accents=True):
    t = open(path, encoding='utf-8', errors='ignore').read().lower()
    t = re.sub(r'<[^>]+>|\{\{[^}]*\}\}|\[\[[^\]|]*\|', ' ', t)
    ws = re.findall(r"[^\W\d_]+", t)
    return ws if accents else [plain(w) for w in ws]


# ---------- Cheshire's table in EVA ----------
# Identified from his descriptions (figs 1-28) and checked against his own readings:
#   f53r 'kodam chocthody oty / dol dain s'  -> 'la nasa éo eme ona oma / nor nais t'
#   f77r labels 'otol dchdy' -> 'omor néna';  f82r 'sokoly' -> 'tolora', 'dolol' -> 'noror', 'olaiin' -> 'or aus'
TABLE = {'q': 'd', 'd': 'n', 'y': 'a', 'a': 'a', 'o': 'o', 'e': 'e', 'i': 'i',
         'k': 'l', 't': 'm', 'p': 'p', 'f': 'qu', 'l': 'r', 'r': 's', 's': 't',
         'n': 's', 'm': 'sa', 'g': 'ta', 'x': 'v', 'ch': 'e', 'sh': 'ae'}
UNITS = ['ckh', 'cth', 'cph', 'cfh', 'ch', 'sh', 'ii'] + sorted(set(TABLE) - {'ch', 'sh'})


def units(w):
    out, i = [], 0
    while i < len(w):
        for u in UNITS:
            if w.startswith(u, i): out.append(u); i += len(u); break
        else: out.append(w[i]); i += 1
    return out


def read(w, T):
    """EVA word -> letters under table T. Bench gallows are 'e' + gallows + 'e' (ele, eme, epe, eque);
    'ii' is his letter u (aiin -> aus, ain -> ais)."""
    s = ''
    for u in units(w):
        if len(u) == 3: s += 'e' + T[u[1]] + 'e'
        elif u == 'ii': s += 'u'
        else: s += T.get(u, '')
    return s


def random_table(rng, keep_vowels=False):
    """Shuffle Cheshire's letter values among the signs. keep_vowels: vowel values (a, e, i, o, ae)
    only trade places with each other, consonant values with each other — the shape of his table stays."""
    keys = list(TABLE)
    groups = [[k for k in keys if TABLE[k] in VOW], [k for k in keys if TABLE[k] not in VOW]] if keep_vowels else [keys]
    T = {}
    for g in groups:
        vals = [TABLE[k] for k in g]; rng.shuffle(vals); T.update(zip(g, vals))
    return T


VOW = {'a', 'e', 'i', 'o', 'ae'}


def freq_table(texts):
    """A blind table: EVA signs by frequency get Romance letters by frequency (no meaning used)."""
    eva = Counter(u for w in V for u in units(w) if u in TABLE)
    rom = Counter(c for ws in texts for w in ws for c in w)
    letters = [c for c, _ in rom.most_common() if c.isalpha()]
    return dict(zip([u for u, _ in eva.most_common()], letters))


# ---------- lexicon ----------
lex = Counter()
for p in [latin, macer, apic] + [os.path.join(rdir, f'{l}.txt') for l, _ in LANGS]:
    lex.update(words(p, accents=False))
LEX = {w for w, c in lex.items() if c >= 2}          # seen twice: drops most typos and names


def deletes(w):
    return {w[:i] + w[i + 1:] for i in range(len(w))} | {w}


DEL = {}
for w in LEX:
    if len(w) >= 4:
        for d in deletes(w): DEL.setdefault(d, set()).add(w)


def score(text):
    """share of tokens (len>=3) found exactly; share found 'nearly' (one letter added, dropped or changed);
    share of distinct words of 4+ letters found exactly."""
    c = Counter(t for t in text if len(t) >= 3); n = sum(c.values())
    ex = sum(v for t, v in c.items() if t in LEX)
    nr = sum(v for t, v in c.items() if t in LEX or (len(t) >= 4 and any(d in DEL for d in deletes(t))))
    ty = [t for t in c if len(t) >= 4]
    return ex / n, nr / n, sum(t in LEX for t in ty) / len(ty)


if __name__ == '__main__':
    print('11а. Романские языки «знак = буква» против рукописи (одинаковый объём,', N, 'слов)\n')
    print(f"{'текст':30s}{'букв':>5s}{'h2':>6s}{'ср.дл':>7s}{'σ':>6s}{'повт/1000':>10s}  привязанные")
    rows = [('Войнич (EVA)', V), ('латынь (Цезарь)', open(latin).read().split()[:N])]
    rows += [(name + ' (Википедия)', words(os.path.join(rdir, f'{l}.txt'))[:N]) for l, name in LANGS]
    CH = [read(w, TABLE) for w in V]
    rows.append(('рукопись по таблице Чешира', CH))
    for name, ws in rows:
        f = voy.fingerprint(ws)
        print(f"{name:30s}{len(set(''.join(ws))):5d}{f['h2']:6.2f}{f['mean']:7.2f}{f['sd']:6.2f}{f['reps']:10.1f}  {f['locked']}")
    if min(len(ws) for _, ws in rows) < N: print('\n(у части корпусов слов меньше, чем в рукописи — см. столбец объёма)', [len(w) for _, w in rows])

    print('\n11б. Таблица Чешира против случайных таблиц тех же букв')
    print(f'словарь: {len(LEX)} словоформ (латынь + 5 романских, без диакритики, встречены ≥2 раз)')
    print('пример:', ' '.join(CH[:12]))
    print('f53r  :', ' '.join(read(w, TABLE) for w in 'kodam chocthody oty dol dain s'.split()))
    obs = score(CH)
    FT = freq_table([words(os.path.join(rdir, f'{l}.txt'), accents=False) for l, _ in LANGS])
    ft = score([read(w, FT) for w in V])
    print('таблица по частотам:', ' '.join(f'{k}→{v}' for k, v in FT.items()))
    print('f53r по ней        :', ' '.join(read(w, FT) for w in 'kodam chocthody oty dol dain s'.split()))
    for title, kv in [('все значения перемешаны', False), ('гласные меняются только с гласными', True)]:
        rng = random.Random(11); R = [score([read(w, T) for w in V]) for T in (random_table(rng, kv) for _ in range(300))]
        print(f'\nслучайные таблицы, {title} (300 штук):')
        for k, label in enumerate(['слов в словаре точно', 'слов в словаре ±1 буква', 'разных слов 4+ букв в словаре']):
            vals = sorted(r[k] for r in R); rank = sum(v >= obs[k] for v in vals)
            print(f"  {label:30s} Чешир {obs[k]*100:5.1f} %  | случайные: медиана {vals[150]*100:5.1f}, 95 % {vals[285]*100:5.1f}, "
                  f"макс {vals[-1]*100:5.1f}  | не хуже Чешира {rank}/300 | по частотам {ft[k]*100:5.1f}")
    # ---------- what a fitted table can do, and what real Romance text scores ----------
    def exact(T, vc):
        n = h = 0
        for w, v in vc.items():
            r = read(w, T)
            if len(r) >= 3: n += v; h += v * (r in LEX)
        return h / n
    byp = voy.group(voy.lines(pages))
    A = Counter(w for g in byp[0::2] for w in g); B = Counter(w for g in byp[1::2] for w in g)
    print('\nподгонка: таблица подбирается под словарь по чётным страницам, проверяется на нечётных')
    print(f"  Чешир:                          чётные {exact(TABLE, A)*100:5.1f} %, нечётные {exact(TABLE, B)*100:5.1f} %")
    rng = random.Random(5); keys = list(TABLE)
    for start in ['Чешир', 'случайная', 'случайная']:
        T = dict(TABLE) if start == 'Чешир' else random_table(rng); s = exact(T, A)
        for _ in range(1500):
            a, b = rng.sample(keys, 2); T2 = dict(T); T2[a], T2[b] = T[b], T[a]; s2 = exact(T2, A)
            if s2 >= s: T, s = T2, s2
        print(f"  подогнана от «{start}»: {'':6s}чётные {s*100:5.1f} %, нечётные {exact(T, B)*100:5.1f} %   "
              f"f53r: {' '.join(read(w, T) for w in 'kodam chocthody oty dol dain s'.split())}")
    print('\nпланка настоящего языка: текст проверяется по словарю без его собственного языка')
    for l, name in LANGS:
        own = Counter(words(os.path.join(rdir, f'{l}.txt'), accents=False))
        lex2 = Counter()
        for p in [latin, macer, apic] + [os.path.join(rdir, f'{x}.txt') for x, _ in LANGS if x != l]:
            lex2.update(words(p, accents=False))
        L2 = {w for w, c in lex2.items() if c >= 2}
        ws = [w for w in words(os.path.join(rdir, f'{l}.txt'), accents=False)[:N] if len(w) >= 3]
        ty = {w for w in ws if len(w) >= 4}
        print(f"  {name:14s} слов в словаре {sum(w in L2 for w in ws)/len(ws)*100:5.1f} %, разных слов 4+ букв {sum(w in L2 for w in ty)/len(ty)*100:5.1f} %")

    c = Counter(t for t in CH if len(t) >= 3)
    top = c.most_common(25)
    print('\nсамые частые «слова» по Чеширу (✓ — есть в словаре):')
    print(', '.join(f"{t}{'✓' if t in LEX else ''} {v}" for t, v in top))
