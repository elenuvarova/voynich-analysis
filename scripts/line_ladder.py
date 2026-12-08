"""Section 95: where the 1.88 of section 94 lives - line, page, section, language - and which texts have it.

Section 94 compared one-sign pairs (voy.near) inside a line with pairs between the line and 5 random other lines of
the whole text: manuscript 1.88, Dante 0.78, every assignment of the word code 0.87-1.10. The partner lines came from
anywhere, so the 1.88 mixes the line, the page, the section and the language (section 22: section + language x1.50,
page x1.24, line over the page x1.11). This script splits it.
  rates   one-sign pairs per 1000 word pairs: inside a line; between the line and 5 random partner lines drawn from
          a pool (seeds SEED + 9501 + level). Pools: same page (other line); other page, same section and language;
          same language, other section; other language; other page, same language (the common baseline). Texts
          without sections or languages get pages of 29 lines and one section and language, so only 'same page'
          and 'other page' exist. Lines without a language are not used as sources for the language levels.
  ratios  line / page (inside the line over the same page) and page / other page (same page over other pages of
          the same language); 95 % intervals by resampling pages (500 draws, seed SEED + 9520).
  arm 1  the manuscript: the whole ladder, all lines, language A, language B
  arm 2  texts: Dante, Dante in the word code of section 93; Culpeper English, the philosophical language and its
         random code (section 66); a topical nomenclator on Culpeper (the positional section-93 table, any target
         length, h2 nearest the manuscript's; codes handed out inside each length class by frequency, by Roget section
         and head, at random); Timm's generator,
         seeds 19, 55, 7 (section 38 files). h2 and length printed for each.
Rule: a text has the manuscript's ladder if both excesses (line / page - 1, page / other page - 1) are within x0.5-2 of
the manuscript's (the line excess is judged only if the manuscript's is >= 0.1); a candidate if h2 and length are
also within the section-85 tolerances.
Gates: G1 section 94 again (manuscript 1.88, Dante 0.78, word code 0.97 with partners from anywhere), and the
line list with metadata equals the paragraph text of sections 85-94; G2 section 66 philosophical row (+-1 16.7, h2
2.57, length 3.32); G3 known answer (seed SEED + 9531): page families give line / page 0.85-1.15 and page / other > 1.5,
line families line / page > 1.5, a global shuffle both 0.85-1.15; G4 the topical assignment is invertible, code
lengths as in the frequency assignment, and >= 80 % of neighbouring codes of Roget words share the Roget section;
G5 the Culpeper table has h2 and length within the section-85 tolerances.
usage: python3 -I scripts/line_ladder.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import random
import sys
import os
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import gibberish as GB
import narrow_rule as NR
import philosophical as PH
import sandhi as sd
import stream as ST
import unit_budget as UB
import voy
import word_code_families as W

PARTNERS = 5
PER_PAGE = 29
N_BOOT = 500
SEED_LVL = NR.SEED + 9501
SEED_BOOT = NR.SEED + 9520
SEED_PLANT = NR.SEED + 9531
SEED_RAND = NR.SEED + 9541
LEVELS = ('та же страница', 'другая страница, тот же раздел и язык', 'тот же язык, другой раздел', 'другой язык',
          'другая страница, тот же язык')
TIMM = [f'data/gibberish/timm_4200_s{s}.txt' for s in (19, 55, 7)]


# ---------- texts as lines with metadata ----------

def manuscript_lines():
    """Paragraph lines of sd.manuscript() with page, section and language (same cut, same order)."""
    flat = [l for l in sd.flat(sd.manuscript()) if l]
    meta = [l for l in voy.lines(voy.load('data/pages.json')) if l['words']]
    out, j = [], 0
    for l in flat:
        while meta[j]['words'][:len(l)] != l:
            j += 1
        m = meta[j]
        out.append(dict(words=l, page=m['page'], section=m['section'] or '-', lang=m['lang']))
        j += 1
    return out


def blocks(ls):
    """Plain word lists -> lines with pages of PER_PAGE lines, one section, one language."""
    ls = [l for l in ls if l]
    return [dict(words=l, page=i // PER_PAGE, section='-', lang='-') for i, l in enumerate(ls)]


def take(ls, n=sd.N):
    out, k = [], 0
    for l in ls:
        if k >= n:
            break
        l = l[:n - k]
        out.append(l)
        k += len(l)
    return out


# ---------- ladder ----------

def pools(L):
    by_page, by_sl, by_lang = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, l in enumerate(L):
        by_page[l['page']].append(i)
        by_sl[(l['section'], l['lang'])].append(i)
        by_lang[l['lang']].append(i)
    return by_page, by_sl, by_lang


def draw(rng, cand, ok, tries=200):
    for _ in range(tries):
        j = cand[rng.randrange(len(cand))]
        if ok(j):
            return j
    return None


def ladder(L, sources=None):
    """-> {level: (near, pairs)} per page, plus 'line'. Every level has its own seed, the same for every text."""
    by_page, by_sl, by_lang = pools(L)
    other_lang = {g: [i for i, l in enumerate(L) if l['lang'] not in (g, None)] for g in by_lang}
    src = range(len(L)) if sources is None else sources
    acc = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for i in src:
        l = L[i]
        ws = l['words']
        c = acc[l['page']]['line']
        for a in range(len(ws)):
            for b in range(a + 1, len(ws)):
                c[1] += 1
                c[0] += voy.near(ws[a], ws[b])
    for k, lvl in enumerate(LEVELS):
        rng = random.Random(SEED_LVL + k)
        for i in src:
            l = L[i]
            if lvl != LEVELS[0] and l['lang'] is None:
                continue
            for _ in range(PARTNERS):
                if lvl == LEVELS[0]:
                    j = draw(rng, by_page[l['page']], lambda j: j != i)
                elif lvl == LEVELS[1]:
                    j = draw(rng, by_sl[(l['section'], l['lang'])], lambda j: L[j]['page'] != l['page'])
                elif lvl == LEVELS[2]:
                    j = draw(rng, by_lang[l['lang']], lambda j: L[j]['section'] != l['section'])
                elif lvl == LEVELS[3]:
                    cand = other_lang[l['lang']]
                    j = cand[rng.randrange(len(cand))] if cand else None
                else:
                    j = draw(rng, by_lang[l['lang']], lambda j: L[j]['page'] != l['page'])
                if j is None:
                    continue
                c = acc[l['page']][lvl]
                for a in l['words']:
                    for b in L[j]['words']:
                        c[1] += 1
                        c[0] += voy.near(a, b)
    return acc


def rate(acc, lvl, pages=None):
    pages = acc.keys() if pages is None else pages
    n = sum(acc[p][lvl][0] for p in pages if lvl in acc[p])
    d = sum(acc[p][lvl][1] for p in pages if lvl in acc[p])
    return n / d if d else float('nan')


def ratio(acc, a, b, pages=None):
    return rate(acc, a, pages) / rate(acc, b, pages)


def boot(acc, a, b):
    rng = random.Random(SEED_BOOT)
    ps = list(acc)
    xs = sorted(ratio(acc, a, b, [ps[rng.randrange(len(ps))] for _ in ps]) for _ in range(N_BOOT))
    return xs[int(.025 * N_BOOT)], xs[int(.975 * N_BOOT) - 1]


def summary(acc):
    lp = ratio(acc, 'line', LEVELS[0])
    po = ratio(acc, LEVELS[0], LEVELS[4])
    return dict(lp=lp, po=po, lp_ci=boot(acc, 'line', LEVELS[0]), po_ci=boot(acc, LEVELS[0], LEVELS[4]),
                n_line=sum(acc[p]['line'][0] for p in acc))


def misses(s, sm):
    out = []
    for k, name in (('lp', 'строка/страница'), ('po', 'страница/другая')):
        ex, exm = s[k] - 1, sm[k] - 1
        if k == 'lp' and exm < W.LINE_MIN:
            continue
        if exm <= 0 or not 0.5 <= ex / exm <= 2:
            out.append(name)
    return out


HEAD = (f'  {"текст":<34} {"h2":>5} {"длина":>5}  {"строка / страница":>24}  {"страница / другая страница":>26}'
        f'  {"пар в строке":>12}')


def row(tag, L, acc, sm=None):
    s = summary(acc)
    ws = [w for l in L for w in l['words']]
    out = (f'  {tag:<34} {voy.h2(ws):5.2f} {sum(map(len, ws)) / len(ws):5.2f}  {s["lp"]:6.2f} [{s["lp_ci"][0]:.2f}–'
           f'{s["lp_ci"][1]:.2f}]{"":>4}  {s["po"]:6.2f} [{s["po_ci"][0]:.2f}–{s["po_ci"][1]:.2f}]{"":>6}  '
           f'{s["n_line"]:12d}')
    if sm is not None:
        miss = misses(s, sm)
        tol = abs(voy.h2(ws) - MS_H2) <= AR.TOL['h2'] and abs(sum(map(len, ws)) / len(ws) - MS_LEN) <= AR.TOL['mlen']
        out += '  ' + (', '.join(miss) or 'лестница как у рукописи') + (
            '  ← кандидат (и h2, и длина)' if not miss and tol else '')
    return out, s


MS_H2 = MS_LEN = None


# ---------- topical nomenclator on Culpeper ----------

def culpeper_table(ws, ms):
    rows, us = UB.table_grid(ws, 'слова')
    best = None
    for r in rows:
        if r['kind'] != 'позиц.':
            continue
        codes = UB.build(r['kind'], r['heads'], r['e'], r['m'], r['order'], us)
        enc = UB.encode_words(ws, 'слова', codes)
        h2, ml = voy.h2(enc), sum(map(len, enc)) / len(enc)
        if UB.in_tol(h2, ml, ms):
            key = (abs(h2 - ms['h2']), abs(r['target'] - 4.99), r['e'], r['m'], r['order'])
            if best is None or key < best[0]:
                best = (key, r, codes, h2, ml)
    return best


def topical(codes, table):
    """Inside each length class: Roget words by (section, head, lemma, word), function words, then the rest."""
    def key(w):
        if w in PH.FUNC:
            return (1, 0, 0, '', w)
        lem, _ = PH.split_form(w, table)
        if lem in table:
            s, r = table[lem]
            return (0, s, r, lem, w)
        return (2, 0, 0, '', w)
    words, cl = list(codes), list(codes.values())
    out, i = {}, 0
    while i < len(cl):
        j = i
        while j < len(cl) and len(cl[j]) == len(cl[i]):
            j += 1
        out.update(zip(sorted(words[i:j], key=key), cl[i:j]))
        i = j
    return out


def g4(base, top, table):
    W.g5_check(base, top, 'topical')
    pos = {c: k for k, c in enumerate(base.values())}
    inv = sorted(top, key=lambda w: pos[top[w]])
    same = tot = 0
    for a, b in zip(inv, inv[1:]):
        la, lb = PH.split_form(a, table)[0], PH.split_form(b, table)[0]
        if len(top[a]) == len(top[b]) and la in table and lb in table and a not in PH.FUNC and b not in PH.FUNC:
            tot += 1
            same += table[la][0] == table[lb][0]
    ok = same / tot >= 0.8
    print(f'G4 topical assignment invertible, code lengths as the frequency one; neighbouring codes of Roget words in '
          f'the same Roget section {same}/{tot} = {same / tot:.1%} (need >= 80 %): ' + ('passed' if ok else 'FAILED'))
    return ok


# ---------- gates ----------

def g3():
    rng = random.Random(SEED_PLANT)
    letters = 'bcdfghjklm'
    stems = sorted({''.join(rng.choice(letters) for _ in range(3)) for _ in range(500)})[:400]
    ends = 'aeiou'
    page_f, line_f = [], []
    for p in range(70):
        own = rng.sample(stems, 6)
        for _ in range(PER_PAGE):
            page_f.append([(rng.choice(own) if rng.random() < .5 else rng.choice(stems)) + rng.choice(ends)
                           for _ in range(8)])
            lown = rng.sample(stems, 2)
            line_f.append([(rng.choice(lown) if rng.random() < .5 else rng.choice(stems)) + rng.choice(ends)
                           for _ in range(8)])
    flat = [w for l in page_f for w in l]
    random.Random(SEED_PLANT + 1).shuffle(flat)
    sh = [flat[i:i + 8] for i in range(0, len(flat), 8)]
    s1, s2, s3 = (summary(ladder(blocks(x))) for x in (page_f, line_f, sh))
    ok = (0.85 <= s1['lp'] <= 1.15 and s1['po'] > 1.5 and s2['lp'] > 1.5 and 0.85 <= s3['lp'] <= 1.15
          and 0.85 <= s3['po'] <= 1.15)
    print(f'G3 known answer: page families line/page {s1["lp"]:.2f} (0.85-1.15), page/other {s1["po"]:.2f} (> 1.5); '
          f'line families line/page {s2["lp"]:.2f} (> 1.5); global shuffle {s3["lp"]:.2f}, {s3["po"]:.2f} (0.85-1.15): '
          + ('passed' if ok else 'FAILED'))
    return ok


def g1():
    L = manuscript_lines()
    flat = [l for l in sd.flat(sd.manuscript()) if l]
    same = [l['words'] for l in L] == flat
    dante = NR.load_dante()
    code = W.encode(dante, W.freq_code(AV.words(dante)))
    got = [f'{W.line_ratio(ls)[0]:.2f}' for ls in (flat, [l for l in sd.flat(dante) if l],
                                                   [l for l in sd.flat(code) if l])]
    ok = same and got == ['1.88', '0.78', '0.97']
    print(f'G1 section 94 again: {", ".join(got)} (need 1.88, 0.78, 0.97); metadata lines = paragraph text: {same}; '
          f'lines without a language {sum(l["lang"] is None for l in L)} of {len(L)}: ' + ('passed' if ok else 'FAILED'))
    return ok


def g2():
    lines, heads = PH.culpeper()
    pl = PH.Coder(PH.roget(), heads).lines(lines)
    m = ST.measures(pl)
    got = (f'{m["near"]:.1f}', f'{m["h2"]:.2f}', f'{m["mean"]:.2f}')
    ok = got == ('16.7', '2.57', '3.32')
    print(f'G2 section 66 philosophical row: +-1 {got[0]}, h2 {got[1]}, length {got[2]} (need 16.7, 2.57, 3.32): '
          + ('passed' if ok else 'FAILED'))
    return ok


def gates(full=True):
    ok = g3()
    if full:
        ok &= g1()
        ok &= g2()
        ms = AR.measure(sd.manuscript())
        lines, _ = PH.culpeper()
        ws = [w for l in lines for w in l]
        best = culpeper_table(ws, ms)
        ok5 = best is not None
        if ok5:
            _, r, codes, h2, ml = best
            print(f'G5 Culpeper table: {r["kind"]} target {r["target"]}, END {r["e"]}, MID {r["m"]}, heads {r["heads"]}, {r["order"]}: h2 {h2:.2f}, '
                  f'length {ml:.2f}: passed')
            ok &= g4(codes, topical(codes, PH.roget()), PH.roget())
        else:
            print('G5 Culpeper table: no table of the grid within tolerance: FAILED')
        ok &= ok5
    print('GATES', 'passed' if ok else 'FAILED')
    return ok


# ---------- arms ----------

def main():
    global MS_H2, MS_LEN
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        sys.exit(0 if gates(full=False) else 1)
    if not gates(full=True):
        sys.exit(1)
    if '--gates' in args:
        return
    ms = AR.measure(sd.manuscript())
    MS_H2, MS_LEN = ms['h2'], ms['mlen']
    L = manuscript_lines()

    print('\n== Плечо 1. Рукопись: пар на один знак в стороне на 1000 пар слов')
    print(f'  {"источник строк":<16} {"в строке":>9} ' + ' '.join(f'{x[:22]:>22}' for x in LEVELS))
    accs = {}
    for tag, src in (('все строки', None), ('язык A', [i for i, l in enumerate(L) if l['lang'] == 'A']),
                     ('язык B', [i for i, l in enumerate(L) if l['lang'] == 'B'])):
        acc = ladder(L, src)
        accs[tag] = acc
        print(f'  {tag:<16} {1000 * rate(acc, "line"):9.2f} ' + ' '.join(f'{1000 * rate(acc, x):22.2f}' for x in LEVELS))
    print('\n  отношения (95 % интервал по страницам):')
    for tag, acc in accs.items():
        parts = [('строка / та же страница', 'line', LEVELS[0]),
                 ('та же страница / другая страница того же раздела и языка', LEVELS[0], LEVELS[1]),
                 ('тот же раздел и язык / тот же язык, другой раздел', LEVELS[1], LEVELS[2]),
                 ('тот же язык, другой раздел / другой язык', LEVELS[2], LEVELS[3]),
                 ('та же страница / другая страница того же языка', LEVELS[0], LEVELS[4])]
        print(f'  -- {tag}')
        for name, a, b in parts:
            lo, hi = boot(accs[tag], a, b)
            print(f'     {name:<58} {ratio(acc, a, b):5.2f} [{lo:.2f}–{hi:.2f}]')
    sm = summary(accs['все строки'])

    print('\n== Плечо 2. Тексты (страница = 29 строк; «другая страница» — любая другая)')
    print(HEAD)
    print(row('рукопись ZL3b, EVA', L, accs['все строки'])[0])
    texts = []
    dante = NR.load_dante()
    texts.append(('Данте без кода', blocks(sd.flat(dante))))
    texts.append(('Данте, код слов (раздел 93)', blocks(sd.flat(W.encode(dante, W.freq_code(AV.words(dante)))))))
    lines, heads = PH.culpeper()
    table = PH.roget()
    texts.append(('Калпепер, английский', blocks(lines)))
    texts.append(('Калпепер, философский язык', blocks(PH.Coder(table, heads).lines(lines))))
    texts.append(('Калпепер, случайный код (66)', blocks(PH.Coder(table, heads, 'random').lines(lines))))
    ws = [w for l in lines for w in l]
    _, r, codes, _, _ = culpeper_table(ws, ms)
    print(f'  (таблица для Калпепера: цель {r["target"]}, END {r["e"]}, MID {r["m"]}, начала {r["heads"]}, {r["order"]})')
    for tag, c in (('номенклатор, частотная раздача', codes), ('номенклатор, по темам Роже', topical(codes, table)),
                   ('номенклатор, случайная раздача', W.reassign(codes, 'rand', SEED_RAND))):
        texts.append((tag, blocks([[c[w] for w in l] for l in lines])))
    for p in TIMM:
        pages = GB.timm(p, PER_PAGE)
        texts.append((f'Тимм, {os.path.basename(p)[10:-4]}', blocks(take([l for pg in pages for l in pg]))))
    for tag, T in texts:
        print(row(tag, T, ladder(T), sm)[0])


if __name__ == '__main__':
    main()
