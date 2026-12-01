"""Test 18. What is the coupling between the end of a word and the start of the next made of?
(a) certain ('.') vs uncertain (',') spaces, on equal-size samples;
(b) by section, scribe, language; which sign pairs carry it; A vs B with the q of qo- words removed;
(c) the same at distance 2 (last sign of word i, first sign of word i+2);
(d) the qo-/o- twins: how often the q form follows -y, other endings, line start, paragraph start — per word;
(e) -r/-s before a-: does moving that sign to the next word give two known words more often than by chance?
Known-answer checks: Macer (Latin verse; the coupling should be the vowel-vowel avoidance), in-line shuffle (0 bits).
usage: junction.py pages.json macer.raw"""
import os, sys, math, random
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb

REPS = 200


def pairs_of(ls, d=1, sep=None):
    """(last sign of word i, first sign of word i+d) inside lines; sep filters on the separator before word i+1 (d=1)."""
    out = []
    for l in ls:
        ws = l['words']; ss = l.get('seps')
        for i in range(len(ws) - d):
            if ss is not None and any(s == '?' for s in ss[i + 1:i + d + 1]): continue  # gap after an unreadable word
            if sep and ss[i + 1] != sep: continue
            out.append((ws[i][-1], ws[i + d][0]))
    return out


def perm_excess(pr, rng, k=20):
    """MI minus its mean after permuting the second element: removes the small-sample bias of plug-in MI."""
    m = voy.mi(pr); ys = [y for _, y in pr]; nulls = []
    for _ in range(k):
        rng.shuffle(ys); nulls.append(voy.mi(list(zip([x for x, _ in pr], ys))))
    return m - sum(nulls) / k


def line_excess(ls, rng, d=1, k=20):
    """MI minus MI after shuffling words inside each line (the measure of section 11)."""
    m = voy.mi(pairs_of(ls, d)); nulls = []
    for _ in range(k):
        sh = [dict(words=voy.shuffled(l['words'], rng)) for l in ls]
        nulls.append(voy.mi(pairs_of(sh, d)))
    return m - sum(nulls) / k, voy.entropy([y for _, y in pairs_of(ls, d)])


def equal_n(groups, rng, reps=REPS):
    """groups: name → pairs. Excess MI of each group on samples of the smallest group's size."""
    n = int(.8 * min(len(v) for v in groups.values())); out = {}   # 80 %, so the smallest group also varies
    for name, pr in groups.items():
        vals = sorted(perm_excess(rng.sample(pr, n), rng, k=5) for _ in range(reps))
        out[name] = (sum(vals) / len(vals), vals[int(.025 * reps)], vals[int(.975 * reps) - 1])
    return n, out


def cells(pr, rng, k=20, top=8):
    """Contribution of each (end, start) cell to MI, minus the same after permutation; the cells that carry the excess."""
    def contrib(p):
        c = Counter(p); n = len(p); a = Counter(x for x, _ in p); b = Counter(y for _, y in p)
        return {xy: v / n * math.log2(v * n / (a[xy[0]] * b[xy[1]])) for xy, v in c.items()}
    obs = contrib(pr); ys = [y for _, y in pr]; null = defaultdict(float)
    for _ in range(k):
        rng.shuffle(ys)
        for xy, v in contrib(list(zip([x for x, _ in pr], ys))).items(): null[xy] += v / k
    ex = {xy: obs.get(xy, 0) - null.get(xy, 0) for xy in set(obs) | set(null)}
    tot = sum(ex.values())
    c = Counter(pr); a = Counter(x for x, _ in pr); b = Counter(y for _, y in pr); n = len(pr)
    rows = sorted(ex.items(), key=lambda kv: -abs(kv[1]))[:top]
    return tot, [(xy, v, c[xy] / (a[xy[0]] * b[xy[1]] / n)) for xy, v in rows]


def deq(ls):
    """Remove q from qo- words (q then o)."""
    return [dict(l, words=[w[1:] if w.startswith('qo') else w for w in l['words']]) for l in ls]


def twins(ls, min_n=30):
    """For o-words whose q-twin exists: share of the q form by context."""
    allw = Counter(w for l in ls for w in l['words'])
    base = {w[1:] for w in allw if w.startswith('qo') and allw[w[1:]] > 0}
    base = [b for b in base if allw[b] + allw['q' + b] >= min_n]
    ctx = defaultdict(Counter)   # (base, context) → Counter(q / bare)
    for l in ls:
        ws, ss = l['words'], l['seps']
        for i, w in enumerate(ws):
            b = w[1:] if w.startswith('qo') else w
            if b not in base: continue
            if i == 0: c = 'начало абзаца' if l['par'] else 'начало строки'
            elif ss[i] == '?': continue
            else: c = 'после -y' if ws[i - 1][-1] == 'y' else 'после другого конца'
            ctx[(b, c)]['q' if w.startswith('q') else 'o'] += 1
    return sorted(base, key=lambda b: -(allw[b] + allw['q' + b])), ctx


def move_sign(ls, rng, ends='rs', start='a', k=20):
    """For pairs '…r a…' / '…s a…': move the last sign of the first word to the second word.
    Share where both results are words seen ≥5 times, against the same for random pairs with the same signs."""
    voc = Counter(w for l in ls for w in l['words'])
    real = [(a, b) for l in ls for a, b, s in zip(l['words'], l['words'][1:], l['seps'][1:])
            if s != '?' and a[-1] in ends and b[0] == start and len(a) > 1]
    ok = lambda a, b: voc[a[:-1]] >= 5 and voc[a[-1] + b] >= 5
    A = [w for l in ls for w in l['words'] if w[-1] in ends and len(w) > 1]; B = [w for l in ls for w in l['words'] if w[0] == start]
    obs = sum(ok(a, b) for a, b in real) / len(real)
    null = sum(sum(ok(rng.choice(A), rng.choice(B)) for _ in range(len(real))) / len(real) for _ in range(k)) / k
    top = Counter(a[-1] + b for a, b in real if ok(a, b)).most_common(6)
    return len(real), obs, null, top


if __name__ == '__main__':
    rng = random.Random(18)
    P = voy.load(sys.argv[1])
    L = [l for l in voy.lines(P) if len(l['words']) >= 2]

    print("== 0. сверка с разделом 11 и со статьёй")
    e, h = line_excess(L, rng); print(f"  избыток над перемешиванием внутри строки: {e:.3f} бита ({e / h:.1%} от H первого знака)"
                                      f"  [раздел 11: 0,181; без пар через нечитаемое слово]")
    sh = [dict(l, words=voy.shuffled(l['words'], rng)) for l in L]
    e0, _ = line_excess(sh, rng); print(f"  рукопись, перемешанная внутри строк (ждём 0): {e0:.3f}")

    print("\n== а. уверенные и сомнительные пробелы (равные объёмы, 200 подвыборок; избыток над перестановкой)")
    n, r = equal_n({'уверенный (.)': pairs_of(L, sep='.'), 'сомнительный (,)': pairs_of(L, sep=',')}, rng)
    for k, (m, lo, hi) in r.items(): print(f"  {k:20s} n={n}: {m:.3f} [{lo:.3f}–{hi:.3f}]")
    for name, sub in [('A', [l for l in L if l['lang'] == 'A']), ('B', [l for l in L if l['lang'] == 'B'])]:
        n, r = equal_n({'.': pairs_of(sub, sep='.'), ',': pairs_of(sub, sep=',')}, rng)
        print(f"  язык {name}, n={n}: уверенный {r['.'][0]:.3f} [{r['.'][1]:.3f}–{r['.'][2]:.3f}],"
              f" сомнительный {r[','][0]:.3f} [{r[','][1]:.3f}–{r[','][2]:.3f}]")

    print("\n== б. по разделам, писцам и языкам (равные объёмы)")
    for key, title in [('section', 'раздел'), ('hand', 'писец'), ('lang', 'язык')]:
        g = defaultdict(list)
        for l in L: g[l[key]].append(l)
        g = {k: pairs_of(v) for k, v in g.items() if k and len(pairs_of(v)) >= 1500}
        n, r = equal_n(g, rng, reps=50)
        print(f"  {title} (n={n}): " + ', '.join(f"{voy.SECTIONS.get(k, k) if key == 'section' else k} {m:.3f}"
                                             for k, (m, lo, hi) in sorted(r.items(), key=lambda kv: -kv[1][0])))
    print("\n  какие пары знаков несут избыток (вклад в MI сверх перестановки, бит; × — во сколько раз чаще независимого)")
    for name, sub in [('все', L), ('A', [l for l in L if l['lang'] == 'A']), ('B', [l for l in L if l['lang'] == 'B'])]:
        tot, rows = cells(pairs_of(sub), rng)
        print(f"  {name}: всего {tot:.3f}; " + ', '.join(f"-{x} {y}- {v:+.3f} (×{f:.2f})" for (x, y), v, f in rows))
    for name, sub in [('все', L), ('A', [l for l in L if l['lang'] == 'A']), ('B', [l for l in L if l['lang'] == 'B'])]:
        e1, h1 = line_excess(sub, rng); e2, h2 = line_excess(deq(sub), rng)
        print(f"  {name}: избыток {e1:.3f} → без q у слов на qo- {e2:.3f} бита (доля {e1 / h1:.1%} → {e2 / h2:.1%})")

    print("\n== в. через одно слово (последний знак слова i, первый знак слова i+2)")
    for name, sub in [('все', L), ('A', [l for l in L if l['lang'] == 'A']), ('B', [l for l in L if l['lang'] == 'B'])]:
        e1, _ = line_excess(sub, rng, d=1); e2, _ = line_excess([l for l in sub if len(l['words']) >= 3], rng, d=2)
        print(f"  {name}: d=1 {e1:.3f}, d=2 {e2:.3f}")

    print("\n== г. слова-двойники o…/qo…: доля формы с q по месту")
    base, ctx = twins(L)
    C = ['после -y', 'после другого конца', 'начало строки', 'начало абзаца']
    print(f"  {'слово':12s}" + ''.join(f"{c:>22s}" for c in C))
    tot = defaultdict(Counter)
    for b in base:
        row = ''
        for c in C:
            x = ctx[(b, c)]; tot[c].update(x); s = sum(x.values())
            row += f"{x['q'] / s:15.0%} ({s:4d})" if s >= 10 else f"{'—':>22s}"
        print(f"  q{b:11s}" + row)
    print(f"  {'всего':12s}" + ''.join(f"{tot[c]['q'] / sum(tot[c].values()):15.0%} ({sum(tot[c].values()):4d})" for c in C))
    # is the effect the same for every word? log odds ratio 'after -y' vs 'after other' per word, with its spread
    lors = []
    for b in base:
        a, o = ctx[(b, 'после -y')], ctx[(b, 'после другого конца')]
        if sum(a.values()) >= 20 and sum(o.values()) >= 20:
            lors.append((b, math.log((a['q'] + .5) / (a['o'] + .5)) - math.log((o['q'] + .5) / (o['o'] + .5)),
                         (1 / (a['q'] + .5) + 1 / (a['o'] + .5) + 1 / (o['q'] + .5) + 1 / (o['o'] + .5)) ** .5))
    if lors:
        w = [1 / s ** 2 for _, _, s in lors]; m = sum(x * wi for (_, x, _), wi in zip(lors, w)) / sum(w)
        Q = sum(wi * (x - m) ** 2 for (_, x, _), wi in zip(lors, w))
        print(f"\n  отношение шансов q «после -y / после другого», по {len(lors)} словам: среднее ×{math.exp(m):.2f};"
              f" разнородность Q={Q:.1f} при {len(lors) - 1} ст. св. (Q ≈ ст. св. — эффект одинаков у всех слов)")
        print('  ' + ', '.join(f"q{b} ×{math.exp(x):.1f}" for b, x, _ in sorted(lors, key=lambda t: -t[1])))

    print("\n== д. -r / -s перед a-: перенос знака в следующее слово")
    for ends in ('s', 'r'):
        n, obs, null, top = move_sign(L, rng, ends=ends)
        print(f"  -{ends} a- ({n} пар): оба куска — частые слова в {obs:.0%} пар, у случайных пар {null:.0%}; "
              + ', '.join(f"{w} ({c})" for w, c in top))
    n, obs, null, top = move_sign(L, rng, ends='y', start='q')
    print(f"  -y q- для сравнения ({n} пар): {obs:.0%} против {null:.0%}")

    print("\n== е. склейка через пробел: становятся ли два куска словом рукописи (встречено ≥3 раз)")
    voc = Counter(w for l in L for w in l['words'])
    for s, name in ((',', 'сомнительный'), ('.', 'уверенный')):
        pr = [(a, b) for l in L for a, b, t in zip(l['words'], l['words'][1:], l['seps'][1:]) if t == s]
        g = sum(voc[a + b] >= 3 for a, b in pr) / len(pr)
        A = [a for a, _ in pr]; B = [b for _, b in pr]
        nul = sum(sum(voc[rng.choice(A) + rng.choice(B)] >= 3 for _ in pr) / len(pr) for _ in range(10)) / 10
        short = sum(len(a) <= 2 or len(b) <= 2 for a, b in pr) / len(pr)
        tot, rows = cells(pairs_of(L, sep=s), rng)
        print(f"  {name:13s} ({len(pr)} пар): склейка — слово {g:.1%}, у случайных пар тех же кусков {nul:.1%};"
              f" кусок из 1–2 знаков {short:.0%}")
        print(f"     пары знаков: " + ', '.join(f"-{x} {y}- {v:+.3f}" for (x, y), v, f in rows[:6]))
        print(f"     частые: " + ', '.join(f"{k} ({v})" for k, v in Counter(a + '|' + b for a, b in pr).most_common(8)))

    if len(sys.argv) > 2:
        print("\n== проверка на известном ответе: Макер (стих; ждём, что избыток сидит в стыке «гласная + гласная»)")
        M, _ = nb.macer(sys.argv[2]); ML = [dict(words=l) for p in M for l in p if len(l) >= 2]
        e, h = line_excess(ML, rng); print(f"  Макер: избыток {e:.3f} бита ({e / h:.1%})")
        V = set('aeiouy')
        VC = [dict(words=[('V' if w[0] in V else 'C') + ('V' if w[-1] in V else 'C') for w in l['words']]) for l in ML]
        e2, _ = line_excess(VC, rng); print(f"  Макер, знаки сведены к «гласная / согласная»: {e2:.3f} бита ({e2 / e:.0%} избытка)")
        tot, rows = cells(pairs_of(ML), rng)
        print('  пары: ' + ', '.join(f"-{x} {y}- {v:+.3f} (×{f:.2f})" for (x, y), v, f in rows))
