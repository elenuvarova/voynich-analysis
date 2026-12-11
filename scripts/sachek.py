"""Section 112. The SachekDenis/voynich-fingerprint generator on the measures of this work.

The generator (five parts, MIT) is said to reproduce 44 statistics of the manuscript with a mean error of 3.7 %. None
of the 44 is a measure of this work, so this script asks the question of sections 55 and 56: does it repeat what the
manuscript has in neighbouring words, at the line and on the bifolium, or only the vocabulary numbers?
Texts: data/sachek/gen_s{7,21,44}.txt (written by scripts/sachek_gen.py, the only script that runs the author's
code; this one imports none of it). A paragraph of the generator = a chapter (lines between '#p'); each text is
cut to 34,857 words (sandhi.cut). Pages = 29 lines, four pages = one bifolium, four bifolia = one quire
(pagerates_timm.bind, as for Timm in sections 38 and 42 and for Naibbe in section 55). gen_nopair_s* (p_pair = 0)
is printed for description only.
Measures are taken unchanged from the scripts that introduced them. Each one is also computed for the manuscript by
the same code, in the same run:
  section 55 (naibbe.py)        h2, hapax share among types, mean word length in glyphs, junction (last sign / first
                                sign over shuffling inside lines), the q- choice (previous word / page), the three
                                lifts of the junction table, line-edge forms y-/d- before ch/sh and -m;
  section 85 (a13_residual.py)  number of types, mean length in characters, the general line-edge measures (start,
                                end), and the junction across the line break as a share of the junction inside the
                                line (rule R of section 77a);
  sections 32g and 36           bifolium - quire at the same distance; family frequency and choice inside the family
                                (pagerates_leaf, pagerates_family; 300 bootstrap draws);
  section 95 (line_ladder.py)   line / page and page / other page of one-sign pairs.
Rule (findings.md, section 112, written before any generator number on these measures), per seed. A feature is
'not like the manuscript' if it fails in 2 or more seeds out of 3 (section 56).
Gates: G1 the manuscript repeats its published numbers by this code; G2 known answers: Naibbe (section 55) has no
junction, no edge forms and no bifolium link; Timm's sheet generator (section 42, seed 19) has a bifolium link;
Timm's generator (section 95) gives its ladder; the manuscript's lines re-broken inside each paragraph (a word
stream shifted by half a line) carry the junction across the break (R > 15 %).
usage: python3 -I scripts/sachek.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import contextlib
import hashlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import choice_context as CC
import line_ladder as LL
import naibbe as NB
import pagecov as pc
import pagerates_family as PF
import pagerates_leaf as L
import pagerates_timm as PT
import sandhi as sd

SEEDS = (7, 21, 44)
GEN = [f'data/sachek/gen_s{s}.txt' for s in SEEDS]
NOPAIR = [f'data/sachek/gen_nopair_s{s}.txt' for s in SEEDS]
NAIBBE = 'data/naibbe/nathist_lines.txt'
TIMM_SHEET = 'data/gibberish/timm_sheet_4200_s19.txt'
N_BOOT = 300
R_MAX = 0.15
SHEET = ('двойной лист', 'тетрадь, то же расстояние')


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def read_chapters(path):
    """'#p' starts a chapter; files without '#p' get chapters of 29 lines (a page, as sandhi.blocks)."""
    raw = [l.rstrip('\n') for l in open(path, encoding='utf-8')]
    if any(l == '#p' for l in raw):
        chs = []
        for l in raw:
            if l == '#p':
                chs.append([])
            elif l.strip() and not l.startswith('#'):
                chs[-1].append(l.split())
        return [c for c in chs if c]
    return sd.blocks(PT.read_lines(path))


def reflow(chs):
    """Known answer for R: inside each chapter the words are one stream shifted by half the first line, then cut
    into lines of the original lengths. The line breaks now fall between words that were neighbours inside lines."""
    out = []
    for ch in chs:
        ws = [w for l in ch for w in l]
        s = len(ch[0]) // 2
        ws = ws[s:] + ws[:s]
        new, k = [], 0
        for l in ch:
            new.append(ws[k:k + len(l)]); k += len(l)
        out.append(new)
    return out


# ---------- measures ----------

def m55(lines, toks):
    h2, hap, ln, n = NB.basics(lines)
    q = quiet(NB.q_choice, toks, 'выбор q-')
    return dict(h2=h2, hap=hap, len=ln, n=n, junction=NB.junction(lines), lifts=NB.lifts(lines),
                edges=NB.edges(lines), q=q)


def sheet(pages, label):
    _, out = quiet(L.analyse, pages, N_BOOT, label=label)
    res = quiet(PF.analyse, pages, PF.narrow, N_BOOT, label)
    a = res[('выбор внутри семьи', 'двойной лист', 'тетрадь')][0]
    b = res[('частота семьи', 'двойной лист', 'тетрадь')][0]
    return dict(link=out[SHEET], choice=a, freq=b, ratio=a / b if b else float('nan'))


def measure_text(chs):
    """All measures for a generated text (chapters already cut)."""
    lines = sd.flat(chs)
    out = m55(lines, PT.context_tokens(lines))
    out.update(a13=AR.measure(chs))
    out.update(sheet=sheet(PT.bind(PT.gen_pages(lines)), 'текст'))
    out.update(ladder=LL.summary(LL.ladder(LL.blocks(lines))))
    return out


def measure_manuscript():
    out = m55(NB.ms_lines(), CC.voynich_tokens())
    out.update(a13=AR.measure(sd.manuscript()))
    out.update(sheet=sheet(pc.voynich_pages(), 'рукопись'))
    out.update(ladder=LL.summary(LL.ladder(LL.manuscript_lines())))
    return out


# ---------- rule ----------

def verdicts(m, M):
    """-> {feature: True (like the manuscript) / False}. Thresholds as written in sections 55, 85, 95, 77a."""
    a, A = m['a13'], M['a13']
    e, E = m['edges'], M['edges']
    v = {}
    v['словарь'] = (abs(m['h2'] - M['h2']) <= .15 and abs(m['hap'] - M['hap']) <= .05 and
                    abs(m['len'] - M['len']) <= .3 and abs(a['types'] / A['types'] - 1) <= AR.TOL['types'])
    v['стык'] = m['junction'] >= M['junction'] / 2
    v['обрыв на строке'] = a['ratio'] <= R_MAX
    v['правило q-'] = m['q'][0] >= M['q'][0] / 2 and m['q'][0] >= 2 * max(m['q'][1], 0)
    v['таблица пар'] = all(x and x >= 2 for x in m['lifts'])
    ratio = lambda k: a[k] / A[k] if A[k] > 0 else float('nan')
    v['начало строки'] = e[0] >= 5 * e[1] and e[0] > 0 and 0.5 <= ratio('start') <= 2
    v['конец строки'] = e[2] >= 5 * e[3] and e[2] > 0 and 0.5 <= ratio('end') <= 2
    s = m['sheet']
    v['двойной лист'] = s['link'][1] > 0 and s['ratio'] <= 0.25
    v['лестница'] = not LL.misses(m['ladder'], M['ladder'])
    return v


MAIN = ('стык', 'обрыв на строке', 'начало строки', 'конец строки', 'двойной лист', 'лестница')


# ---------- printing ----------

def show(tag, m):
    a, s, ld = m['a13'], m['sheet'], m['ladder']
    lo, hi = s['link'][1], s['link'][2]
    print(f'\n== {tag}: слов {m["n"]}')
    print(f'   словарь: h2 {m["h2"]:.2f}; гапаксов {100 * m["hap"]:.1f} %; длина {m["len"]:.2f} знака (глифы), '
          f'{a["mlen"]:.2f} (буквы EVA); разных слов {a["types"]}')
    print(f'   стык {m["junction"]:.3f} бит (раздел 85: {a["within"]:.3f}); через перенос {a["across"]:+.4f} бит = '
          f'{100 * a["ratio"]:.1f} % стыка')
    print(f'   правило q-: предыдущее {1000 * m["q"][0]:+.1f} мбит, страница {1000 * m["q"][1]:+.1f}; подъёмы '
          + ' / '.join(f'×{x:.2f}' for x in m['lifts']))
    e = m['edges']
    print(f'   края: y-/d- перед ch/sh край {100 * e[0]:.1f} % / середина {100 * e[1]:.1f} %; '
          f'-m край {100 * e[2]:.1f} % / середина {100 * e[3]:.1f} %; общая мера: начало {a["start"]:+.3f}, '
          f'конец {a["end"]:+.3f} бит')
    print(f'   двойной лист − тетрадь {s["link"][0]:+.3f} [{lo:+.3f}…{hi:+.3f}]; частота семьи {s["freq"]:+.3f}, '
          f'выбор {s["choice"]:+.3f}, «выбор / частота» {s["ratio"]:.2f}')
    print(f'   лестница: строка / страница {ld["lp"]:.2f} [{ld["lp_ci"][0]:.2f}–{ld["lp_ci"][1]:.2f}], '
          f'страница / другая {ld["po"]:.2f} [{ld["po_ci"][0]:.2f}–{ld["po_ci"][1]:.2f}]')


# ---------- gates ----------

def close(x, ref, tol):
    return abs(x - ref) <= tol


def g1(M):
    a, s, ld = M['a13'], M['sheet'], M['ladder']
    checks = [('h2 2,11', close(M['h2'], 2.11, .006)), ('гапаксы 68,1 %', close(100 * M['hap'], 68.1, .06)),
              ('длина 4,46', close(M['len'], 4.46, .006)), ('стык 0,181', close(M['junction'], .181, .0006)),
              ('q- +73,6 / +22,5', close(1000 * M['q'][0], 73.6, .06) and close(1000 * M['q'][1], 22.5, .06)),
              ('подъёмы 3,81 / 4,12 / 7,85', all(close(x, r, .006) for x, r in zip(M['lifts'], (3.81, 4.12, 7.85)))),
              ('края 59 / 2,2 и 44 / 3,0 %', close(100 * M['edges'][0], 59, .6) and close(100 * M['edges'][1], 2.2, .06)
               and close(100 * M['edges'][2], 44, .6) and close(100 * M['edges'][3], 3.0, .06)),
              ('раздел 85: через перенос 5,5 %, разных 7041, длина 4,99, начало +0,81, конец +0,56',
               close(100 * a['ratio'], 5.5, .06) and a['types'] == 7041 and close(a['mlen'], 4.99, .006)
               and close(a['start'], .81, .006) and close(a['end'], .56, .006)),
              ('двойной лист +0,145 [+0,05…+0,20], «выбор / частота» 0,10',
               close(s['link'][0], .145, .0006) and close(s['link'][1], .05, .006) and close(s['link'][2], .20, .006)
               and close(s['ratio'], .10, .006)),
              ('лестница 1,19 [1,14–1,22] и 1,32 [1,27–1,37]', close(ld['lp'], 1.19, .006) and close(ld['po'], 1.32, .006))]
    print('\n-- G1: рукопись тем же кодом повторяет опубликованные числа (разделы 55, 85, 32г, 36, 95)')
    for name, ok in checks:
        print(f'   {"✓" if ok else "✗"} {name}')
    return all(ok for _, ok in checks)


def g2():
    print('\n-- G2: известные ответы тем же путём')
    ok = True
    chs = read_chapters(NAIBBE)
    lines = sd.flat(chs)
    nb = m55(lines, PT.context_tokens(NAIBBE))
    sh = sheet(PT.bind(PT.gen_pages(NAIBBE)), 'Naibbe')
    c = (close(nb['h2'], 2.08, .006) and close(nb['junction'], .002, .0006) and close(sh['link'][0], -.004, .0006)
         and all(x < 2 for x in nb['lifts']) and nb['edges'][0] < 5 * nb['edges'][1])
    ok &= c
    print(f'   {"✓" if c else "✗"} Naibbe (раздел 55: h2 2,08, стык 0,002, подъёмы < 2, края нет, двойной лист −0,004): '
          f'h2 {nb["h2"]:.2f}, стык {nb["junction"]:.3f}, подъёмы ' + ' / '.join(f'×{x:.2f}' for x in nb['lifts']) +
          f', y-/d- {100 * nb["edges"][0]:.1f} / {100 * nb["edges"][1]:.1f} %, двойной лист {sh["link"][0]:+.3f} '
          f'[{sh["link"][1]:+.3f}…{sh["link"][2]:+.3f}]')
    sh = sheet(PT.bind(PT.gen_pages(TIMM_SHEET)), 'Тимм, двойной лист')
    c = close(sh['link'][0], .52, .006) and sh['link'][1] > 0
    ok &= c
    print(f'   {"✓" if c else "✗"} Тимм с двойным листом, зерно 19 (раздел 42: +0,52 [+0,25…+0,71]): '
          f'{sh["link"][0]:+.3f} [{sh["link"][1]:+.3f}…{sh["link"][2]:+.3f}]')
    for p, lp, po in zip(LL.TIMM, (None,) * 3, (None,) * 3):
        pages = LL.GB.timm(p, LL.PER_PAGE)
        s = LL.summary(LL.ladder(LL.blocks(LL.take([l for pg in pages for l in pg]))))
        c = 1.03 - .006 <= s['lp'] <= 1.05 + .006 and 1.77 - .006 <= s['po'] <= 1.96 + .006
        ok &= c
        print(f'   {"✓" if c else "✗"} лестница Тимма {os.path.basename(p)} (раздел 95: 1,03–1,05 и 1,77–1,96): '
              f'{s["lp"]:.2f}, {s["po"]:.2f}')
    ms = sd.manuscript()
    a0, a1 = AR.measure(ms), AR.measure(reflow(ms))
    c = a0['ratio'] <= R_MAX and a1['ratio'] > R_MAX
    ok &= c
    print(f'   {"✓" if c else "✗"} обрыв на строке: рукопись {100 * a0["ratio"]:.1f} % (≤ 15 %), её строки, '
          f'переразбитые внутри абзаца, {100 * a1["ratio"]:.1f} % (> 15 %)')
    return ok


def gates():
    M = measure_manuscript()
    ok1 = g1(M)
    ok2 = g2()
    print(f'\nворота: G1 {"пройдены" if ok1 else "НЕ пройдены"}, G2 {"пройдены" if ok2 else "НЕ пройдены"}')
    return ok1 and ok2, M


def selftest():
    """Quick checks of the plumbing, no generator numbers."""
    ok = True
    chs = read_chapters(NAIBBE)
    ok &= sum(len(l) for l in sd.flat(chs)) == sum(len(l) for l in PT.read_lines(NAIBBE))
    r = reflow([[['a', 'b', 'c', 'd'], ['e', 'f'], ['g', 'h', 'i']]])
    ok &= r == [[['c', 'd', 'e', 'f'], ['g', 'h'], ['i', 'a', 'b']]]
    for p in GEN + NOPAIR:
        ok &= os.path.exists(p)
    print(f'selftest: {"ok" if ok else "FAIL"}')
    return ok


def real(M):
    print('\n######## генератор SachekDenis (тексты обрезаны до 34 857 слов)')
    for p in GEN + NOPAIR:
        print(f'   {p}: SHA256 {hashlib.sha256(open(p, "rb").read()).hexdigest()}')
    show('рукопись', M)
    res = {}
    for p in GEN + NOPAIR:
        m = measure_text(sd.cut(read_chapters(p)))
        show(os.path.basename(p), m)
        res[p] = verdicts(m, M)
    print('\n== по правилу раздела 112 (✓ — как у рукописи; признак остаётся, если ✗ у 2 и больше зёрен из 3)')
    feats = list(res[GEN[0]])
    print(f'   {"признак":<18} ' + ' '.join(f'{"з" + str(s):>4}' for s in SEEDS) + '   итог      | p_pair = 0: '
          + ' '.join(f'{"з" + str(s):>4}' for s in SEEDS))
    remain = []
    for f in feats:
        fails = sum(not res[p][f] for p in GEN)
        if fails >= 2:
            remain.append(f)
        print(f'   {f:<18} ' + ' '.join(f'{"✓" if res[p][f] else "✗":>4}' for p in GEN) +
              f'   {"остаётся" if fails >= 2 else "как у рук.":<9} | ' +
              ' '.join(f'{"✓" if res[p][f] else "✗":>4}' for p in NOPAIR))
    main_left = [f for f in MAIN if f in remain]
    print('\n   итог: ' + ('генератор ПОВТОРЯЕТ наши меры (стык, обрыв, оба края, двойной лист, лестница)' if not main_left
                         else 'остаётся: ' + ', '.join(remain)))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    ok, M = gates()
    if '--gates' in args or not ok:
        sys.exit(0 if ok else 1)
    real(M)


if __name__ == '__main__':
    main()
