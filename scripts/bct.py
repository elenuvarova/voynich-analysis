"""Section 113. The Boundary Collapse Test (Airapetian 2026, gogogooghhahhah-lab/boundary-collapse-test, commit d82b3e1,
MIT) on the texts of this work.

Claim of the author: the manuscript's junction is 'purely orthographic'. The coupling between the last sign of a word
and the first sign of the next (net D1, mbit) is strong, but given those two signs the second half of a word says
almost nothing about the first half of the next (Delta I_cond, ratio Delta I / D1 0.08-0.16). Natural languages are
>= 1.32x, Naibbe 4-15x, a slot-table generator with boundary sandhi falls in the manuscript's zone.
The measure is the author's run_bct with the 'midpoint' split, imported unchanged from data/bc/repo (the only foreign
code; it reads and writes nothing). The question here: does the manuscript's low ratio separate it from languages
whose junction is WRITTEN (the Ramayana with sandhi, Welsh and Irish mutations, pointed Hebrew; section 64)? And do
the generators of this work (Timm, Naibbe, SachekDenis of section 112) fall in its zone?
Texts: the manuscript A and B by the author's own IVTFF parser ('T3' regluing) and our paragraph text (sandhi.
manuscript); section-64 texts (signs coded one character each, lines as there); generators as in sections 55, 95, 112.
Every text except the author's two manuscript parts is cut to 22,000 words (the author's --max-tokens).
Gates: G0 the author's published numbers (A +90.7 / +14.7, B +202.7 / +16.4); G1 the manuscript shuffled inside its
lines gives |D1| <= 5 and |z| <= 2; G2 a coupling planted beyond the boundary signs (the next word replaced, with
probability p, by a word with the same first glyph whose first half is fixed by the previous word's second half) is
seen at p = 0.3 with z > 3 and ratio >= 0.5; G3 the author's slot-table control gives D1 +121.0, Delta I -0.6.
usage: python3 -I scripts/bct.py --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagerates_timm as PT
import sachek as SK
import sandhi as sd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT, 'data', 'bc', 'repo'))   # at the end: the standard library and ours come first
import boundary_collapse_benchmark as B  # noqa: E402

N = 22000
SEED = 11301
TIMM = [f'data/gibberish/timm_4200_s{s}.txt' for s in (19, 55, 7)]


def cut_lines(lines, n=N):
    out, k = [], 0
    for l in lines:
        if k >= n:
            break
        l = l[:n - k]
        if len(l) >= 2:
            out.append(l)
        k += len(l)
    return out


def bct(lines, eva, label=''):
    r = B.run_bct(lines, B.split_midpoint, label, is_eva=eva)
    return r


def fmt(tag, r):
    if r.get('status') != 'OK':
        return f'  {tag:<44} пар мало ({r.get("n_pairs")})'
    return (f'  {tag:<44} слов {r["n_tokens"]:6d} пар {r["n_pairs"]:5d}  D1 {r["net_D1_mbit"]:+7.1f}  ΔI {r["delta_I_cond_mbit"]:+6.1f} '
            f'[{r["ci95_lo_mbit"]:+6.1f}…{r["ci95_hi_mbit"]:+6.1f}]  z {r["z_score"]:+5.1f}  ΔI/D1 {r["ratio_dI_D1"]:5.2f}')


def our_manuscript():
    return [l for l in sd.flat(sd.manuscript()) if len(l) >= 2]


def plant(lines, p, seed=SEED):
    """Replace, with probability p, the next word by a word with the same first glyph whose first half is fixed by the
    previous word's second half (a random map, fixed per (second half, first glyph))."""
    rng = random.Random(seed)
    rmap = random.Random(seed + 2)
    words = sorted({w for l in lines for w in l})
    by = defaultdict(lambda: defaultdict(list))
    for w in words:
        a, _ = B.split_midpoint(w)
        if a:
            by[B.eva_first(w)][a].append(w)
    choice = {}
    out = []
    for l in lines:
        nl = [l[0]]
        for w in l[1:]:
            _, s = B.split_midpoint(nl[-1])
            g = B.eva_first(w)
            if s and g in by and rng.random() < p:
                key = (s, g)
                if key not in choice:
                    heads = sorted(by[g])
                    choice[key] = heads[rmap.randrange(len(heads))]
                w = by[g][choice[key]][rng.randrange(len(by[g][choice[key]]))]
            nl.append(w)
        out.append(nl)
    return out


def gates():
    ok = True
    print('-- G0: числа автора его же разбором ZL3b')
    V = B.parse_ivtff_voynich('data/ZL3b-n.txt')
    pub = {'Voynich_A_T3': (90.7, 14.7), 'Voynich_B_T3': (202.7, 16.4)}
    for k, (d1, di) in pub.items():
        r = bct(V[k], True, k)
        c = abs(r['net_D1_mbit'] - d1) <= .05 and abs(r['delta_I_cond_mbit'] - di) <= .05
        ok &= c
        print(('✓' if c else '✗') + fmt(f'{k} (опубл. {d1} / {di})', r))
    M = cut_lines(our_manuscript())
    rng = random.Random(SEED + 1)
    sh = []
    for l in M:
        l = list(l); rng.shuffle(l); sh.append(l)
    r = bct(sh, True)
    c = abs(r['net_D1_mbit']) <= 5 and abs(r['z_score']) <= 2
    ok &= c
    print('-- G1: рукопись, перемешанная внутри строк\n' + ('✓' if c else '✗') + fmt('перемешано', r))
    print('-- G2: заложенная связь сверх пограничных знаков (рукопись, 22 000 слов)')
    r0 = bct(M, True)
    print(' ' + fmt('рукопись, наш разбор', r0))
    for p in (0.1, 0.3):
        r = bct(plant(M, p), True)
        if p == 0.3:
            c = r['z_score'] > 3 and r['ratio_dI_D1'] >= 0.5
            ok &= c
            print(('✓' if c else '✗') + fmt(f'заложено, p {p}', r))
        else:
            print(' ' + fmt(f'заложено, p {p}', r))
    import bct_constructive_controls as BC
    r = bct(BC.generate_slot_table_sandhi(sandhi_p=0.34), True)
    c = abs(r['net_D1_mbit'] - 121.0) <= .05 and abs(r['delta_I_cond_mbit'] + 0.6) <= .05
    ok &= c
    print('-- G3: контроль автора «слоты + сандхи» (опубл. +121,0 / −0,6)\n' + ('✓' if c else '✗') + fmt('слоты + сандхи', r))
    print(f'\nворота {"пройдены" if ok else "НЕ пройдены"}')
    return ok


def texts():
    out = []
    S, U, _, _ = sd.ramayana()
    T, _ = sd.torah()
    out += [('«Рамаяна», с сандхи', sd.flat(S), False), ('«Рамаяна», без сандхи', sd.flat(U), False),
            ('Тора, с огласовкой', sd.flat(T), False)]
    D = sd.D
    out += [('валлийский, проза', sd.flat(sd.leipzig(f'{D}/cy.txt', sd.cy_signs)), False),
            ('ирландский, проза', sd.flat(sd.leipzig(f'{D}/ga.txt', sd.ga_signs)), False)]
    out += [('Цезарь', sd.flat(sd.caesar()), False), ('Данте', sd.flat(sd.dante()), False),
            ('немецкая проза 1400–1450', sd.flat(sd.german()), False)]
    out += [(f'Тимм, {os.path.basename(p)[10:-4]}', PT.read_lines(p), True) for p in TIMM]
    out += [('Naibbe (Плиний, раздел 55)', PT.read_lines('data/naibbe/nathist_lines.txt'), True)]
    out += [(f'SachekDenis, {os.path.basename(p)[:-4]}', sd.flat(SK.read_chapters(p)), True) for p in SK.GEN + SK.NOPAIR]
    return out


LANG = ('«Рамаяна», с сандхи', 'Тора, с огласовкой', 'валлийский, проза', 'ирландский, проза')


def real():
    V = B.parse_ivtff_voynich('data/ZL3b-n.txt')
    print('\n== рукопись')
    rm = {k: bct(V[k], True, k) for k in ('Voynich_A_T3', 'Voynich_B_T3')}
    for k, r in rm.items():
        print(fmt(k + ' (разбор автора)', r))
    print(fmt('наш разбор, абзацы', bct(cut_lines(our_manuscript()), True)))
    top = max(r['ratio_dI_D1'] for r in rm.values())
    print(f'\n== тексты (по {N} слов)')
    res = {}
    for tag, lines, eva in texts():
        r = bct(cut_lines([l for l in lines if l]), eva, tag)
        res[tag] = r
        print(fmt(tag, r))
    print(f'\n== по правилу раздела 113 (порог: ΔI/D1 больше 2 × {top:.2f} = {2 * top:.2f} и нижняя граница ΔI выше нуля)')
    sep = []
    for t in LANG:
        r = res[t]
        c = r.get('status') == 'OK' and r['ratio_dI_D1'] > 2 * top and r['ci95_lo_mbit'] > 0
        sep.append(c)
        print(f'   {t:<28} {"отделён от рукописи" if c else "НЕ отделён"}')
    print('   итог: ' + ('мера отделяет рукопись от языков с записанным стыком' if all(sep)
                         else 'мера НЕ отделяет рукопись от всех языков с записанным стыком'))
    print('\n   генераторы в зоне рукописи (ΔI/D1 не больше её большего значения и D1 не меньше половины рукописи B):')
    d1b = rm['Voynich_B_T3']['net_D1_mbit']
    for t, r in res.items():
        if t in LANG or r.get('status') != 'OK' or not any(x in t for x in ('Тимм', 'Naibbe', 'Sachek')):
            continue
        z = r['ratio_dI_D1'] <= top and r['net_D1_mbit'] >= d1b / 2
        print(f'   {t:<44} {"в зоне" if z else "вне зоны"}')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    ok = gates()
    if '--gates' in args or not ok:
        sys.exit(0 if ok else 1)
    real()


if __name__ == '__main__':
    main()
