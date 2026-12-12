"""Section 117: do the languages that fit the bit budget (section 108) have the similarity of words written close
together (sections 95, 98)?

Of three explanations left (a whole-word code with a scribal rule; a language with short words and a small
vocabulary, written with its junction; meaningless text written by a habit with a small active vocabulary), only the
similarity of nearby words tells them apart now, and only the language was never measured on it.
Texts (data/lb, scripts/fetch_lb.sh; section 108): the Wikipedia samples of Lindemann & Bowern, first 34 857 words.
  budget  the nine samples that fit 14.22 bits per word in section 108: Hakka, Min Dong, Min Nan, Tibetan, Dzongkha,
          Lojban, Yoruba, Samoan, Sranan (Sranan is a bot template, 109 types: it must fall to the filter, G3b)
  others  ten ordinary samples, for description only: Latin, Italian, German, English, French, Czech, Finnish,
          Turkish, Welsh, Irish
The samples are one stream of words, so every text is cut the same way: lines of 9 words (corpora_lb.lines9),
pages of 29 lines. The manuscript is cut the same way inside each language (the words of language A in book order,
then of B; lines without a language left out), so that 'other page of the same language' means what it means in
section 95. Before cutting, every text is filtered: words inside any 6-word run that occurs 3 times or more are
dropped (bot templates); a text that keeps less than half its words is out as a template.
Measures, unchanged:
  po      same page / other page of the same language (line_ladder.ladder, levels 0 and 4), 95 % interval by pages;
  lp      line / same page (line_ladder), for description;
  recency R at Delta = 1 and 21+ lines, next page (recency_scale.count, internal words), for description;
  h2, length, types of the filtered text.
Gates (printed first): G1 the manuscript cut 9/29 inside each language keeps a page step within x0.5-2 of its
true-page excess (section 95: 1.32); G2 section 95 again by the same code (Dante in its lines 1.12, Timm 1.77-1.96),
and in the 9/29 cut Timm seed 19 keeps po > 1.3 while Dante shuffled across the whole text gives 0.9-1.1;
G3 a bot-article run planted in Dante (runs of 2000 words, every other run gets a 12-word template with five
one-sign pairs every 25 words) raises po by >= 0.1, and after the filter po is within 0.05 of filtered Dante; G3b
Sranan is out by the filter; G4 power: edits of fresh words among the last 120 (rate f) planted in Dante, f the
smallest of .02/.05/.1/.2 that raises Dante's po by the manuscript's 9/29 excess; with that f each budget sample must
rise by at least half the manuscript's excess, else that sample cannot say 'no'.
Rule (findings.md, section 117, written before any sample number): a sample has the property if its po excess is at
least 0.75 of the manuscript's (9/29 cut). The x0.5-2 of section 95 was dropped at the gates: Dante, an ordinary
text, already reaches 0.57 of the manuscript's excess in this cut. Judged on the eight budget samples other than Sranan:
'gives' if at least one has it; 'does not give' if none has it and every one passed G4; otherwise 'undecided'.
usage: python3 -I scripts/near_lb.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpora_lb as C
import gibberish as GB
import line_ladder as LL
import narrow_rule as NR
import recency_scale as RS
import sandhi as sd
import voy

N = sd.N
PER_PAGE = 29
BUDGET = ['Hakka', 'Min Dong', 'Min Nan', 'Tibetan', 'Dzongkha', 'Lojban', 'Yoruba', 'Samoan']
TEMPLATE = 'Sranan'
OTHERS = ['Latin', 'Italian', 'German', 'English', 'French', 'Czech', 'Finnish', 'Turkish', 'Welsh', 'Irish']
RATES = (.02, .05, .1, .2)
MIN_SHARE = 0.75   # set at the gates: Dante 9/29 reaches 0.57 of the manuscript's excess
SEED_SHUF = NR.SEED + 11701
SEED_TPL = NR.SEED + 11702
SEED_EDIT = NR.SEED + 11703
TPL = ['il', 'comune', 'comuni', 'nella', 'della', 'abitanti', 'abitante', 'situato', 'situata', 'regione',
       'regioni', 'provincia']
WORKERS = 12


# ---------- texts ----------

def sample(name):
    return C.read_words(os.path.join(C.D, 'wiki', name))[:N]


def template_filter(ws, k=6, t=3):
    c = Counter(tuple(ws[i:i + k]) for i in range(len(ws) - k + 1))
    drop = [False] * len(ws)
    for i in range(len(ws) - k + 1):
        if c[tuple(ws[i:i + k])] >= t:
            for j in range(i, i + k):
                drop[j] = True
    return [w for w, d in zip(ws, drop) if not d]


def cut(ws, lang='-'):
    ls = C.lines9(ws)
    return [dict(words=l, page=(lang, i // PER_PAGE), section='-', lang=lang) for i, l in enumerate(ls) if l]


def ms_cut():
    """The manuscript's paragraph words, each language as its own stream, cut 9/29."""
    L = LL.manuscript_lines()
    out = []
    for g in ('A', 'B'):
        out += cut(template_filter([w for l in L if l['lang'] == g for w in l['words']]), g)
    return out


def pages_of(L):
    pages, keys, last = [], [], None
    for l in L:
        if l['page'] != last:
            pages.append([])
            keys.append((l['section'], l['lang']))
            last = l['page']
        pages[-1].append(l['words'])
    return pages, keys


# ---------- measuring ----------

def measure(L, recency=True):
    acc = LL.ladder(L)
    s = LL.summary(acc)
    ws = [w for l in L for w in l['words']]
    out = dict(po=s['po'], po_ci=s['po_ci'], lp=s['lp'], n=len(ws), h2=voy.h2(ws), mlen=sum(map(len, ws)) / len(ws),
               types=len(set(ws)), eligible=sum(len(w) >= 3 for w in ws) / len(ws))
    if recency:
        pages, keys = pages_of(L)
        r = RS.ratios(RS.count(pages, keys, cross_pages=True), cross=True)
        out.update(R1=r[('R', 0)], R21=r[('R', 5)], nextp=r[RS.PAGE_LV[0]])
    return out


def _job(a):
    tag, L, rec = a
    return tag, measure(L, rec)


def pmap(jobs):
    with multiprocessing.get_context('fork').Pool(WORKERS) as p:
        return dict(p.map(_job, jobs))


# ---------- plants ----------

def plant_template(ws, rng):
    out = []
    for r in range(0, len(ws), 2000):
        run = ws[r:r + 2000]
        if (r // 2000) % 2 == 0:
            out += run
            continue
        for i in range(0, len(run), 25):
            out += run[i:i + 25] + TPL
    return out[:len(ws)]


def plant_edits(ws, f, rng):
    """With probability f a word becomes one edit (substitution) of a fresh word among the last 120 (section 98, G2)."""
    alph = sorted({c for w in ws for c in w})
    out, fresh = [], []
    for w in ws:
        src = [k for k in fresh[-60:] if k >= len(out) - 120 and len(out[k]) >= 3]
        if src and rng.random() < f:
            v = out[src[rng.randrange(len(src))]]
            i = rng.randrange(len(v))
            c = rng.choice([x for x in alph if x != v[i]])
            out.append(v[:i] + c + v[i + 1:])
        else:
            fresh.append(len(out))
            out.append(w)
    return out


def dante_words():
    return [w for l in sd.flat(NR.load_dante()) for w in l][:N]


# ---------- gates ----------

def gates():
    ok = True
    dante = dante_words()
    shuf = dante[:]
    random.Random(SEED_SHUF).shuffle(shuf)
    timm = [w for pg in GB.timm(LL.TIMM[0], PER_PAGE) for l in pg for w in l][:N]
    tpl = plant_template(dante, random.Random(SEED_TPL))
    jobs = [('ms true pages', LL.manuscript_lines(), False), ('ms 9/29', ms_cut(), False),
            ('Dante lines', LL.blocks(sd.flat(NR.load_dante())), False),
            ('Timm lines', LL.blocks(LL.take([l for pg in GB.timm(LL.TIMM[0], PER_PAGE) for l in pg])), False),
            ('Dante 9/29', cut(template_filter(dante)), False), ('Dante raw 9/29', cut(dante), False),
            ('Timm 9/29', cut(template_filter(timm)), False), ('Dante shuffled 9/29', cut(template_filter(shuf)), False),
            ('template raw', cut(tpl), False), ('template filtered', cut(template_filter(tpl)), False)]
    for f in RATES:
        jobs.append((f'Dante edits {f}', cut(template_filter(plant_edits(dante, f, random.Random(SEED_EDIT)))), False))
    R = pmap(jobs)

    def show(t):
        m = R[t]
        return f'{m["po"]:.3f} [{m["po_ci"][0]:.2f}–{m["po_ci"][1]:.2f}]'
    ex_true, ex_cut = R['ms true pages']['po'] - 1, R['ms 9/29']['po'] - 1
    g1 = ex_true > 0 and 0.5 <= ex_cut / ex_true <= 2
    print(f'G1 рукопись: настоящие страницы {show("ms true pages")}, нарезка 9/29 внутри языка {show("ms 9/29")}; '
          f'избыток {ex_cut:.3f} против {ex_true:.3f} (нужно ×0,5–2) {"✓" if g1 else "✗"}')
    g2a = abs(R['Dante lines']['po'] - 1.12) <= 0.01 and 1.77 <= round(R['Timm lines']['po'], 2) <= 1.96
    g2b = R['Timm 9/29']['po'] > 1.3 and 0.9 <= R['Dante shuffled 9/29']['po'] <= 1.1
    print(f'G2 раздел 95 этим кодом: Данте {show("Dante lines")} (1,12), Тимм 19 {show("Timm lines")} (1,77–1,96) '
          f'{"✓" if g2a else "✗"}; нарезка 9/29: Тимм {show("Timm 9/29")} (> 1,3), Данте перемешанный '
          f'{show("Dante shuffled 9/29")} (0,9–1,1) {"✓" if g2b else "✗"}')
    rise = R['template raw']['po'] - R['Dante raw 9/29']['po']
    back = abs(R['template filtered']['po'] - R['Dante 9/29']['po'])
    g3 = rise >= 0.1 and back <= 0.05
    print(f'G3 шаблон ботов в Данте: без фильтра {show("template raw")} против {show("Dante raw 9/29")} '
          f'(подъём {rise:+.3f}, нужно ≥ 0,1); после фильтра {show("template filtered")} против {show("Dante 9/29")} '
          f'(разница {back:.3f}, нужно ≤ 0,05) {"✓" if g3 else "✗"}')
    sr = sample(TEMPLATE)
    kept = len(template_filter(sr)) / len(sr)
    g3b = kept < 0.5
    print(f'G3b сранан после фильтра: осталось {kept:.1%} слов (нужно < 50 %, тогда он вне правила) '
          f'{"✓" if g3b else "✗"}')
    f_star = None
    for f in RATES:
        up = R[f'Dante edits {f}']['po'] - R['Dante 9/29']['po']
        print(f'   Данте с правками f = {f}: {show(f"Dante edits {f}")}, подъём {up:+.3f} (нужно ≥ {ex_cut:.3f})')
        if f_star is None and up >= ex_cut:
            f_star = f
    print(f'G4 калибровка: f = {f_star} (сила правки, которая поднимает Данте на избыток рукописи)')
    ok = g1 and g2a and g2b and g3 and g3b and f_star is not None
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}; G4 по каждому образцу считается в --real до вердикта')
    return ok, R, f_star


# ---------- main run ----------

def real():
    ok, G, f_star = gates()
    if not ok:
        sys.exit(1)
    M = G['ms 9/29']
    ex_ms = M['po'] - 1
    jobs = [('рукопись 9/29', ms_cut(), True)]
    kept = {}
    for n in BUDGET + OTHERS:
        ws = sample(n)
        fl = template_filter(ws)
        kept[n] = len(fl) / len(ws)
        jobs.append((n, cut(fl), True))
        if n in BUDGET:
            jobs.append((n + ' +правки', cut(template_filter(plant_edits(ws, f_star, random.Random(SEED_EDIT)))), False))
    R = pmap(jobs)
    print(f'\nРукопись (9/29 внутри языка): страница / другая {M["po"]:.3f}; избыток {ex_ms:.3f}; '
          f'«как у рукописи» — избыток ≥ {MIN_SHARE * ex_ms:.3f} (Данте 9/29: {G["Dante 9/29"]["po"] - 1:.3f}); мощность — подъём ≥ {0.5 * ex_ms:.3f}')
    print(f'\n{"текст":<14} {"осталось":>8} {"слов":>6} {"≥3 зн.":>6} {"h2":>5} {"длина":>5} {"разных":>6}  '
          f'{"страница / другая":>22}  {"строка/стр.":>11} {"R(1)":>5} {"R(21+)":>6} {"след. стр.":>10}  '
          f'{"мощность":>9}  вывод')
    has, powered = {}, {}
    for n in ['рукопись 9/29'] + BUDGET + OTHERS:
        m = R[n]
        line = (f'{n:<14} {kept.get(n, 1.0):8.1%} {m["n"]:6d} {m["eligible"]:6.0%} {m["h2"]:5.2f} {m["mlen"]:5.2f} '
                f'{m["types"]:6d}  {m["po"]:6.3f} [{m["po_ci"][0]:.2f}–{m["po_ci"][1]:.2f}]{"":>4}  {m["lp"]:11.2f} '
                f'{m["R1"]:5.2f} {m["R21"]:6.2f} {m["nextp"]:10.2f}')
        if n in BUDGET or n in OTHERS:
            ex = m['po'] - 1
            has[n] = ex >= MIN_SHARE * ex_ms
            if n in BUDGET:
                up = R[n + ' +правки']['po'] - m['po']
                powered[n] = up >= 0.5 * ex_ms
                line += f'  {up:+8.3f}{"✓" if powered[n] else "✗"}'
            else:
                line += f'  {"":>9}'
            line += '  ' + ('как у рукописи' if has[n] else f'ниже ×{MIN_SHARE}'.replace('.', ','))
        print(line)
    give = [n for n in BUDGET if has[n]]
    if give:
        verdict = f'даёт ({", ".join(give)})'
    elif all(powered.values()):
        verdict = 'не даёт'
    else:
        verdict = f'не решено (мощности нет у: {", ".join(n for n in BUDGET if not powered[n])})'
    print(f'\nИТОГ по правилу: язык бюджета {verdict}; обычные языки с избытком как у рукописи: '
          f'{sum(has[n] for n in OTHERS)} из {len(OTHERS)}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
