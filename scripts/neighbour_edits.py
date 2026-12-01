"""Section 29 (exploratory, after test 28). Adjacent words inside a line that differ by one sign, language A vs B:
which kinds of edit, at which positions of the line, in which direction. Null: words shuffled inside each line
(keeps the line vocabulary and line length; 300 shuffles). Kinds as in test 22b (scales.kind).
usage: neighbour_edits.py pages.json [--inner]   (--inner: first and last word of each line removed)"""
import os, sys, random, statistics
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
from scales import kind

N_SHUF = 300


def count(lines):
    """kind -> n, (kind, position bucket) -> n, total adjacent pairs."""
    k = Counter(); pos = Counter(); n = 0
    for ws in lines:
        L = len(ws)
        for i, (a, b) in enumerate(zip(ws, ws[1:])):
            n += 1
            if voy.near(a, b):
                kk = kind(a, b); k[kk] += 1
                p = 'начало строки (1–2)' if i == 0 else 'конец строки' if i + 2 == L else 'середина'
                pos[p] += 1; pos[('all', p)] += 0
    return k, pos, n


def positions(lines):
    c = Counter()
    for ws in lines:
        L = len(ws)
        for i in range(L - 1): c['начало строки (1–2)' if i == 0 else 'конец строки' if i + 2 == L else 'середина'] += 1
    return c


if __name__ == '__main__':
    rng = random.Random(29)
    P = voy.load(sys.argv[1])
    inner = '--inner' in sys.argv
    for lang in ('A', 'B'):
        ls = voy.lines(P, lang=lang)
        lines = voy.unline(ls, 'inner') if inner else [l['words'] for l in ls]
        lines = [ws for ws in lines if len(ws) >= 2]
        ko, po, n = count(lines)
        ks = defaultdict(list); ps = defaultdict(list)
        for _ in range(N_SHUF):
            k, p, _ = count([voy.shuffled(ws, rng) for ws in lines])
            for x in set(ko) | set(k): ks[x].append(k[x])
            for x in ('начало строки (1–2)', 'середина', 'конец строки'): ps[x].append(p[x])
        tot_o = sum(ko.values()); tot_e = sum(statistics.mean(v) for v in ks.values())
        print(f"\n==== язык {lang}: {len(lines)} строк, {n} соседних пар внутри строки; пар «±1» {tot_o}, "
              f"ожидается при перемешивании внутри строк {tot_e:.0f} (×{tot_o / tot_e:.2f}); избыток {tot_o - tot_e:+.0f}")
        if inner: print("  (только внутренние слова строки: первое и последнее слово каждой строки убраны)")
        print(f"  {'вид правки':22s}{'пар':>6s}{'ожид.':>8s}{'×':>7s}{'z':>7s}{'избыток пар':>14s}")
        rows = []
        for x in ks:
            e = statistics.mean(ks[x]); s = statistics.pstdev(ks[x]) or 1; rows.append((ko[x] - e, x, ko[x], e, s))
        rows.sort(reverse=True)
        for ex, x, o, e, s in rows:
            if o >= 8 or e >= 8:
                print(f"  {x:22s}{o:6d}{e:8.1f}{o / e if e else float('nan'):7.2f}{(o - e) / s:7.1f}{ex:+14.1f}")
        print("  по месту в строке (пара: первое+второе слово / внутри / предпоследнее+последнее):")
        for x in ('начало строки (1–2)', 'середина', 'конец строки'):
            e = statistics.mean(ps[x]); s = statistics.pstdev(ps[x]) or 1
            print(f"    {x:22s}{po[x]:6d}{e:8.1f}{po[x] / e:7.2f}{(po[x] - e) / s:7.1f}")
        # direction for the two biggest kinds: is the marked form first or second?
        for x in ('±q нач.', 'e/ee'):
            first = second = 0
            for ws in lines:
                for a, b in zip(ws, ws[1:]):
                    if voy.near(a, b) and kind(a, b) == x:
                        marked_first = (a.startswith('q') and not b.startswith('q')) if x == '±q нач.' else ('ee' in a and len(a) > len(b))
                        first += marked_first; second += not marked_first
            print(f"  направление «{x}»: отмеченная форма ({'с q' if x.startswith('±q') else 'ee'}) первой {first}, второй {second}")
