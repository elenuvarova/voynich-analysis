"""Section 126: does a whole-word code give the page similarity if the scribe hands out codes as words first appear?

Sections 94-95 handed the codes of the section-93 table out by frequency, alphabetically, by thesaurus topic and at
random; none gave the manuscript's page excess (1.32). Not tried: codes in order of first appearance (the scribe
opens codes while writing). In section 95 a quarter of the philosophical language's line pairs came from that.
  codes   the section-93 table on Dante (word_code_families.freq_code); inside each code-length class the codes keep
          their order (consecutive codes differ in the fastest sign, one sign apart).
  order K the K most frequent words keep their frequency code; the other words of the class get the class's
          remaining codes in order of their first appearance in Dante. K = 0, 36, 300, 1000; K = all is section 93.
  measure line_ladder: same page / other page (29-line pages) and line / page; h2, word length. Lengths, distinct
          words and hapaxes are those of the frequency code by construction. No scribal rule on top.
Gates: G1 K = all repeats section 95 (page 1.01 +-0.02, h2 2.11 +-0.01); G2 every order invertible with the code
lengths of the frequency code (word_code_families.g5_check); G3 the order works: among words of one class that got
consecutive codes, the share that first appeared within 100 words of each other is at least 0.5 for K = 0 and below
0.1 for K = all; G4 the K = 0 coded text shuffled over the whole text gives page 0.95-1.05.
Rule (findings.md, section 126, before the run): an order 'gives the page' if page excess is x0.5-2 of the
manuscript's; it is a candidate if also h2 and length are inside the section-85 tolerances (0.15, 0.30). The
nomenclator 'gives the similarity' if some K is a candidate; 'gives it at the cost of h2' if some K gives the page
but none is a candidate; 'does not give it' if no K gives the page.
usage: python3 -I scripts/nomenclator_order.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import line_ladder as LL
import narrow_rule as NR
import sandhi as sd
import voy
import word_code_families as W

KS = (0, 36, 300, 1000, None)
SEED_SHUF = NR.SEED + 12601
NEAR_WORDS = 100


def first_pos(chs):
    pos = {}
    for i, w in enumerate(w for ch in chs for l in ch for w in l):
        pos.setdefault(w, i)
    return pos


def order(base, pos, K):
    if K is None:
        return dict(base)
    words, cl = list(base), list(base.values())
    out, i = {}, 0
    while i < len(cl):
        j = i
        while j < len(cl) and len(cl[j]) == len(cl[i]):
            j += 1
        keep = [r for r in range(i, j) if r < K]
        out.update((words[r], cl[r]) for r in keep)
        rest_w = sorted((words[r] for r in range(i, j) if r >= K), key=lambda w: pos[w])
        rest_c = [cl[r] for r in range(i, j) if r >= K]
        out.update(zip(rest_w, rest_c))
        i = j
    return out


def near_share(codes, pos):
    by = sorted(codes, key=lambda w: codes[w])
    n = k = 0
    for a, b in zip(by, by[1:]):
        if len(codes[a]) == len(codes[b]):
            n += 1
            k += abs(pos[a] - pos[b]) <= NEAR_WORDS
    return k / n


def text(dante, codes):
    return LL.blocks(sd.flat(W.encode(dante, codes)))


def measure(L):
    s = LL.summary(LL.ladder(L))
    ws = [w for l in L for w in l['words']]
    return s, voy.h2(ws), sum(map(len, ws)) / len(ws)


def name(K):
    return 'все (раздел 93)' if K is None else str(K)


def setup():
    dante = NR.load_dante()
    base = W.freq_code(AV.words(dante))
    pos = first_pos(dante)
    return dante, base, pos, {K: order(base, pos, K) for K in KS}


def gates():
    dante, base, pos, cs = setup()
    s, h, _ = measure(text(dante, cs[None]))
    g1 = abs(s['po'] - 1.01) <= 0.02 and abs(h - 2.11) <= 0.01
    print(f'G1 K = все повторяет раздел 95: страница {s["po"]:.3f} (1,01 ± 0,02), h2 {h:.3f} (2,11 ± 0,01) '
          f'{"✓" if g1 else "✗"}')
    for K in KS:
        W.g5_check(base, cs[K], name(K))
    print('G2 все раздачи обратимы, длины кодов как у частотной ✓')
    sh = {K: near_share(cs[K], pos) for K in KS}
    g3 = sh[0] >= 0.5 and sh[None] < 0.1
    print('G3 доля соседних кодов у слов, впервые появившихся в пределах 100 слов: '
          + ', '.join(f'K = {name(K)} {sh[K]:.2f}' for K in KS) + f' {"✓" if g3 else "✗"}')
    L = text(dante, cs[0])
    ws = [w for l in L for w in l['words']]
    random.Random(SEED_SHUF).shuffle(ws)
    it = iter(ws)
    L2 = [dict(l, words=[next(it) for _ in l['words']]) for l in L]
    r4 = LL.summary(LL.ladder(L2))['po']
    g4 = 0.95 <= r4 <= 1.05
    print(f'G4 K = 0, перемешанный по всему тексту: страница {r4:.3f} (0,95–1,05) {"✓" if g4 else "✗"}')
    ok = g1 and g3 and g4
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, dante, cs


def real():
    ok, dante, cs = gates()
    if not ok:
        sys.exit(1)
    ms = AR.measure(sd.manuscript())
    sm = LL.summary(LL.ladder(LL.manuscript_lines()))
    print(f'\nрукопись: страница / другая {sm["po"]:.3f} [{sm["po_ci"][0]:.3f}–{sm["po_ci"][1]:.3f}], '
          f'строка / страница {sm["lp"]:.3f}, h2 {ms["h2"]:.3f}, длина {ms["mlen"]:.3f}')
    page = cand = False
    for K in KS:
        s, h, ln = measure(text(dante, cs[K]))
        gp = 0.5 <= (s['po'] - 1) / (sm['po'] - 1) <= 2
        tol = abs(h - ms['h2']) <= AR.TOL['h2'] and abs(ln - ms['mlen']) <= AR.TOL['mlen']
        page |= gp
        cand |= gp and tol
        print(f'K = {name(K):<16} страница / другая {s["po"]:.3f} [{s["po_ci"][0]:.3f}–{s["po_ci"][1]:.3f}], '
              f'строка / страница {s["lp"]:.3f}, h2 {h:.3f}, длина {ln:.3f}; страница {"да" if gp else "нет"}, '
              f'h2 и длина {"в допуске" if tol else "вне допуска"}')
    v = 'даёт' if cand else 'даёт ценой h2' if page else 'не даёт'
    print(f'\nИТОГ по правилу: номенклатор с кодами по порядку появления {v} сходство страницы')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
