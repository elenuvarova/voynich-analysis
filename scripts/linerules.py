"""Step 0 of part three: remove the line rules of test 11 and check what still holds.
1. The line-start rule ('one sign y/d/p/t/k added before ch/sh words') is derived on even pages and checked on odd ones:
   after stripping, does the distribution of first signs of line-first words come close to mid-line words?
2. Main numbers with the line edges removed ('inner') and with the rule stripped ('strip').
3. The repulsion across the line break (section 9: ×0.71 near, ×0.21 identical) with the edges cleaned.
usage: linerules.py pages.json"""
import os, sys, random
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb, junction as jn


def first(w):
    return w[:2] if w[:2] in ('ch', 'sh') else w[0]


def tv(a, b):
    na, nb_ = sum(a.values()), sum(b.values())
    return .5 * sum(abs(a[k] / na - b[k] / nb_) for k in set(a) | set(b))


def derive(ls):
    """Signs x for which 'x + ch/sh…' is at least twice as common at line start (not paragraph) as mid-line."""
    st = Counter(); md = Counter()
    for l in ls:
        ws = l['words']
        if len(ws) < 3: continue
        if not l['par']: st[ws[0][0] + ('C' if ws[0][1:3] in ('ch', 'sh') else '')] += 1
        for w in ws[1:-1]: md[w[0] + ('C' if w[1:3] in ('ch', 'sh') else '')] += 1
    ns, nm = sum(st.values()), sum(md.values())
    return sorted(x for x in 'ydptkfoqs' if st[x + 'C'] >= 20 and st[x + 'C'] / ns > 2 * max(md[x + 'C'], 1) / nm)


def strip(ls, signs):
    out = []
    for l in ls:
        ws = l['words']
        if ws and not l['par'] and ws[0] is not None and len(ws[0]) > 3 and ws[0][0] in signs and ws[0][1:3] in ('ch', 'sh'):
            ws = [ws[0][1:]] + ws[1:]
        out.append(dict(l, words=ws))
    return out


def dists(ls):
    st = Counter(first(l['words'][0]) for l in ls if len(l['words']) >= 3 and not l['par'])
    md = Counter(first(w) for l in ls if len(l['words']) >= 3 for w in l['words'][1:-1])
    return st, md


def pages_of(ls):
    out, last = [], None
    for l in ls:
        if l['page'] != last: out.append([]); last = l['page']
        out[-1].append(l['words'])
    return out


if __name__ == '__main__':
    rng = random.Random(30)
    P = voy.load(sys.argv[1])
    L = voy.lines(P)
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    even = {p for i, p in enumerate(pages) if i % 2 == 0}
    Le = [l for l in L if l['page'] in even]; Lo = [l for l in L if l['page'] not in even]

    print("== 1. правило начала строки: выводим на чётных страницах, проверяем на нечётных")
    signs = derive(Le); print(f"  знаки, которые прибавляются перед ch/sh в начале строки (по чётным страницам): {' '.join(signs)}")
    for name, part in [('чётные (обучение)', Le), ('нечётные (проверка)', Lo)]:
        s0, m = dists(part); s1, _ = dists(strip(part, signs))
        print(f"  {name}: расхождение начала строки с серединой (полная вариация) {tv(s0, m):.3f} → после снятия {tv(s1, m):.3f};"
              f" доля ch/sh в начале строки {(s0['ch'] + s0['sh']) / sum(s0.values()):.1%} → {(s1['ch'] + s1['sh']) / sum(s1.values()):.1%}"
              f" (в середине {(m['ch'] + m['sh']) / sum(m.values()):.1%})")
    S = strip(L, signs)

    print("\n== 2. главные цифры без правил строки")
    print(f"  {'вариант':42s}{'слов':>7s}{'повт.':>7s}{'±1':>7s}{'h2':>6s}{'стык':>7s}{'гапакс':>8s}")
    for name, ls in [('как раньше', L), ('правило начала строки снято', S),
                     ('без первых и последних слов строк', [dict(l, words=l['words'][1:-1], seps=l['seps'][1:-1]) for l in L if len(l['words']) >= 3]),
                     ('A, без краёв строк', [dict(l, words=l['words'][1:-1], seps=l['seps'][1:-1]) for l in L if len(l['words']) >= 3 and l['lang'] == 'A']),
                     ('B, без краёв строк', [dict(l, words=l['words'][1:-1], seps=l['seps'][1:-1]) for l in L if len(l['words']) >= 3 and l['lang'] == 'B'])]:
        ws = [w for l in ls for w in l['words']]; f = voy.fingerprint(ws)
        e, _ = jn.line_excess([l for l in ls if len(l['words']) >= 2], rng)
        print(f"  {name:42s}{f['n']:7d}{f['reps']:7.1f}{f['near']:7.1f}{f['h2']:6.2f}{e:7.3f}{f['hapax']:8.0%}")

    print("\n== 3. перенос строки: пары внутри строки и через перенос, отношение к словарю страницы (как в разделе 9)")
    LK = voy.lines(P, keep_bad=True)
    variants = [('как раньше', LK), ('правило начала строки снято', strip(LK, signs)),
                ('то же + у последних слов на -m удалено m (не восстановлено)', [dict(l, words=l['words'][:-1] + [l['words'][-1][:-1]]
                  if l['words'] and l['words'][-1] and l['words'][-1].endswith('m') and len(l['words'][-1]) > 2 else l['words'])
                  for l in strip(LK, signs)])]
    for name, ls in variants:
        r = nb.linebreak(pages_of(ls))
        (oi, ei), (oa, ea) = r['inside'], r['across']
        print(f"  {name:42s} внутри: ±1 ×{oi[1] / ei[1]:.2f}, одинак. ×{oi[0] / ei[0]:.2f};"
              f"  через перенос: ±1 ×{oa[1] / ea[1]:.2f}, одинак. ×{oa[0] / ea[0]:.2f}")
    # pairs across the break where neither word is touched by a line rule
    cl = 0; ce = [0, 0]; ex = [0., 0.]
    for pg, q in zip(pages_of(LK), nb.page_expect(pages_of(LK))):
        for l1, l2 in zip(pg, pg[1:]):
            if not l1 or not l2: continue
            a, b = l1[-1], l2[0]
            if a is None or b is None or a.endswith('m') or (b[0] in signs and b[1:3] in ('ch', 'sh')) or b[0] in 'pf': continue
            x, y = nb.eqn(a, b); ce[0] += x; ce[1] += y; ex[0] += q[0]; ex[1] += q[1]; cl += 1
    print(f"  только пары, которых правила не касаются ({cl}): ±1 ×{ce[1] / ex[1]:.2f}, одинак. ×{ce[0] / ex[0]:.2f}")
    # distance-matched null: last word of line i against the first word of line i+k (same page, lines in place).
    # k = 1 is the line break; k = 2, 3, … keep the positions but add distance. A line-break effect would make k=1
    # differ from k=2; a plain distance effect makes the rate fall smoothly with k.
    for name, ls in [('как раньше', LK), ('правило начала строки снято', strip(LK, signs))]:
        out = []
        for k in (1, 2, 3, 5, 8):
            o = [0, 0]; n = 0
            for pg in pages_of(ls):
                for i in range(len(pg) - k):
                    a, b = (pg[i][-1] if pg[i] else None), (pg[i + k][0] if pg[i + k] else None)
                    if a is None or b is None: continue
                    x, y = nb.eqn(a, b); o[0] += x; o[1] += y; n += 1
            out.append(f"k={k}: ±1 {o[1] / n * 1000:.1f}‰, одинак. {o[0]} из {n}")
        print(f"  {name}: последнее слово строки → первое слово строки через k: " + '; '.join(out))
