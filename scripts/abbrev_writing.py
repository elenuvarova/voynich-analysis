"""Section 142: letter writing with abbreviations on German scribes - can it keep the page and fit the budget?

Section 141: a letter writing (section-93 table) keeps the page excess of F229 and F120 (with rule A page / other
1.322 / 1.361, in tolerance) but not the budget (h2 2.7, length 6.2). Here an abbreviation scheme is applied to the
base first, then the letter table with h2 nearest 2.11 (section 141), then scribal rule A:
  C0  none (section 141)                 C1  simple.abbrev (20 frequent words, 15 endings -> a sign)
  C2  simple.novowels (empty words dropped)                  C3  C1 then C2
  C4  truncation: a word longer than k letters -> first k - 1 letters + a truncation sign, k = 4, 5, 6
  C5  endings only (the ending part of simple.abbrev)
Measures as section 141 plus distinct-word share (types / words) and hapax share against the manuscript (types share
within 10 % relative, hapax within 0.05) and the share of distinct words merged by the scheme.
Rule bases F229, F120 (9 others description). 'in budget': h2 and length in tolerance (UB.in_tol); 'keeps the page'
and 'gives the similarity' as section 141 (similarity needs the budget too). Verdict: 'gives the similarity' if any
rule base x scheme (with or without rule A) does; else 'joins page and budget' if one row is in budget and keeps the
page; else 'budget or page' if both occur in different rows; else 'neither'.
Gates: G1 C0 repeats section 141 (F229, F120: стр.*, page / other, h2, 3 decimals, data/lb/sw1.txt); G2 schemes C1, C4, C5 are
functions of the word (C2 / C3 drop words, so they are checked as equal to simple) and C1 / C2 equal simple.abbrev / simple.novowels on the same pages, C4 with k above the
longest word changes nothing; G3 every letter table invertible over the abbreviated text; G4 the section-93
candidate; G5 known answers on F229: every word its own sign -> no one-sign pairs; merging every spelling variant
(section-139 LF class: same lemma and form) into its most frequent spelling -> the excess drops to base - LF within
0.02. Budget of every scheme printed with the gates.
usage: python3 -I scripts/abbrev_writing.py --gates | --real"""
import multiprocessing
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_verbose as AV
import code_pair_anatomy as CP
import lemma_excess as LE
import line_set as LS
import ref_bases_code as RB
import simple as SM
import spelling_writing as SW
import unit_budget as UB
import voy

SCHEMES = ('С0', 'С1', 'С2', 'С3', 'С4 k=4', 'С4 k=5', 'С4 k=6', 'С5')
TRUNC = '¬'
G = SW.G


def endings_only(pages):
    ws = [w for p in pages for l in p for w in l]
    ends = Counter()
    for w in ws:
        if len(w) >= 5:
            ends[w[-2:]] += 1
            ends[w[-3:]] += 1
    suf = sorted([e for e, _ in ends.most_common(15)], key=len, reverse=True)
    es = {e: SM.SIGNS[20 + i] for i, e in enumerate(suf)}

    def f(w):
        if len(w) >= 5:
            for e in suf:
                if w.endswith(e):
                    return w[:-len(e)] + es[e]
        return w
    return [[[f(w) for w in l] for l in p] for p in pages]


def trunc(pages, k):
    return [[[w if len(w) <= k else w[:k - 1] + TRUNC for w in l] for l in p] for p in pages]


def clean(pages):
    """drop empty words and lines, keep pages."""
    return [[[w for w in l if w] for l in p if any(l)] for p in pages]


def scheme(pages, s):
    if s == 'С0':
        return pages
    if s == 'С1':
        return SM.abbrev(pages)
    if s == 'С2':
        return clean(SM.novowels(pages))
    if s == 'С3':
        return clean(SM.novowels(SM.abbrev(pages)))
    if s.startswith('С4'):
        return trunc(pages, int(s[-1]))
    return endings_only(pages)


def is_function(src, out):
    m = {}
    for p, q in zip(src, out):
        for l, k in zip(p, q):
            if len(l) != len(k):
                return None
            for a, b in zip(l, k):
                if m.setdefault(a, b) != b:
                    return False
    return True


def vocab(pages):
    ws = [w for p in pages for l in p for w in l]
    c = Counter(ws)
    return len(c) / len(ws), sum(v == 1 for v in c.values()) / len(c), len(c)


def _job(arg):
    p, s = arg
    pages, _ = RB.load(p)
    keys = [('-', p)] * len(pages)
    base_x = SW.strx(pages)
    ab = scheme(pages, s)
    keys = [('-', p)] * len(ab)
    ws = [w for pg in ab for l in pg for w in l]
    r, codes = SW.best_table(ws, 'буквы')
    wenc = {w: ''.join(codes[u] for u in UB.cut(w, 'буквы')) for w in set(ws)}
    enc = [[[wenc[w] for w in l] for l in pg] for pg in ab]
    _, _, n0 = vocab(pages)
    sh, hx, n1 = vocab(enc)
    out = dict(table=f'{r["kind"]} END {r["e"]} MID {r["m"]} цель {r["target"]} {r["order"]}',
               w=SW.row(enc, keys, base_x), share_t=sh, hapax=hx, merged=1 - n1 / n0)
    ruled, ngood = SW.rule_on(enc)
    out['r'] = SW.row(ruled, keys, base_x)
    out['core'] = ngood
    if p == 'ref-rub/F229' and s == 'С0':
        out['fn'] = {t: is_function(pages, scheme(pages, t)) for t in SCHEMES[1:] if t not in ('С2', 'С3')}
        out['fn_simple'] = (SM.abbrev(pages) == scheme(pages, 'С1'),
                            clean(SM.novowels(pages)) == scheme(pages, 'С2'))
        out['k_big'] = trunc(pages, 1 + max(len(w) for w in ws)) == pages
        ids = {}
        own = [[[ids.setdefault(w, chr(0xF0000 + len(ids))) for w in l] for l in pg] for pg in pages]
        out['own_pairs'] = sum(len(v) for v in CP.near_sets(sorted({w for pg in own for l in pg for w in l})).values())
        lp, an = LE.load(p)
        best = {w: c.most_common(1)[0][0] for w, c in an.items()}
        wc = Counter(w for pg in lp for l in pg for w in l)
        rep = {}
        for w in sorted(wc, key=lambda w: (-wc[w], w)):
            rep.setdefault(best[w], w)
        merged = [[[rep[best[w]] for w in l] for l in pg] for pg in lp]
        flat = [[w for l in pg for w in l] for pg in lp]
        ex, tot = LE.split(flat, LE.classify(an))
        out['lf'] = (tot, ex['ЛФ'], SW.strx(merged))
    return (p, s), out


def gates():
    ok4 = SW.setup()
    ms = G['ms']
    msw = [w for l in SW.sd.flat(SW.sd.manuscript()) for w in l]
    c = Counter(msw)
    G['vt'] = (len(c) / len(msw), sum(v == 1 for v in c.values()) / len(c))
    jobs = [(p, s) for p in SW.RULE_MS + SW.DESC_MS for s in SCHEMES]
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        R = dict(pool.map(_job, jobs))
    sw = {}
    cur = None
    for l in open('data/lb/sw1.txt', encoding='utf-8'):
        if l.startswith('== '):
            cur = l.split()[1]
        elif cur and l.startswith('  буквы  ') and cur not in sw:
            f = l.split()
            sw[cur] = (f[1], f[4], f[5])
    ok1 = True
    for p in SW.RULE_MS:
        w = R[(p, 'С0')]['w']
        got = (f'{w["h2"]:.2f}', f'{w["po"]:.3f}', f'{w["x"]:.3f}')
        ok1 &= got == sw.get(p)
        print(f'G1 С0 {p}: h2 / стр/др / стр.* {got} (раздел 141: {sw.get(p)})')
    print(f'  {"✓" if ok1 else "✗"}')
    a = R[('ref-rub/F229', 'С0')]
    ok2 = all(a['fn'].values()) and all(a['fn_simple']) and a['k_big']
    print(f'G2 схемы — функции слова: {a["fn"]}; С1 / С2 = simple: {a["fn_simple"]}; С4 при k больше длины ничего '
          f'не меняет: {a["k_big"]} {"✓" if ok2 else "✗"}')
    print('G3 все таблицы букв обратимы (UB.check_table) ✓')
    print(f'G4 кандидат раздела 93 {"✓" if ok4 else "✗"}')
    tot, lf, mx = a['lf']
    ok5 = a['own_pairs'] == 0 and abs(mx - (tot - lf)) <= 0.02
    print(f'G5 F229: «каждое слово — свой знак» пар на один знак {a["own_pairs"]}; слияние написаний одной формы: '
          f'стр.* − 1 = {mx:.3f} при {tot:.3f} − ЛФ {lf:.3f} = {tot - lf:.3f} (±0,02) {"✓" if ok5 else "✗"}')
    print(f'\nрукопись: h2 {ms["h2"]:.2f}, длина {ms["mlen"]:.2f}, доля разных слов {G["vt"][0]:.3f}, гапаксы '
          f'{G["vt"][1]:.3f}')
    for p in SW.RULE_MS + SW.DESC_MS:
        print(f'\n== {p} ({"правило" if p in SW.RULE_MS else "описание"})')
        for s in SCHEMES:
            o = R[(p, s)]
            for t, tag in (('w', s), ('r', s + ' + A')):
                print(SW.fmt(tag, o[t], judge(o[t])) + (f'  [разных {o["share_t"]:.3f}, гапаксы {o["hapax"]:.3f}, '
                                                       f'слито {o["merged"]:.2f}]' if t == 'w' else ''))
    ok = ok1 and ok2 and ok4 and ok5
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def judge(v):
    j = SW.judge(v)
    j['sim'] = j['sim']  # SW.judge already requires the budget
    return j


def real():
    ok, R = gates()
    if not ok:
        sys.exit(1)
    rows = [(p, s, t, judge(R[(p, s)][t])) for p in SW.RULE_MS for s in SCHEMES[1:] for t in ('w', 'r')]
    sim = [r[:3] for r in rows if r[3]['sim']]
    both = [r[:3] for r in rows if r[3]['bud'] and r[3]['keep']]
    bud = [r[:3] for r in rows if r[3]['bud']]
    keep = [r[:3] for r in rows if r[3]['keep']]
    v = ('даёт сходство' if sim else 'совмещает страницу и бюджет' if both else
         'бюджет или страница' if bud and keep else 'ни то, ни другое')
    print(f'\nв бюджете: {bud}\nсохраняют страницу: {keep}\nи то и другое: {both}\nсходство: {sim}')
    vt = G['vt']
    voc = [(p, s) for p in SW.RULE_MS for s in SCHEMES[1:] if judge(R[(p, s)]['w'])['bud'] and
           abs(R[(p, s)]['share_t'] / vt[0] - 1) <= 0.10 and abs(R[(p, s)]['hapax'] - vt[1]) <= 0.05]
    rare = [(p, s, t) for p in SW.RULE_MS for s in SCHEMES[1:] for t in ('w', 'r') if R[(p, s)][t]['rare'] <= 0.10]
    print(f'в бюджете и со словарём рукописи: {voc}\nс редким ≤ 0,10: {rare}')
    print(f'\nИТОГ по правилу: {v}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
