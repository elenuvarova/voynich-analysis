"""Test 14. Is the text tied to the drawings?
1. Labels (locus type L): does a label occur in the text of its own page more often than in an equal amount of text
   from another page of the same section? Exact (hypergeometric) expectation; identical and one-sign-apart counted apart.
2. Herbal pages: is the first word of the page unique in the book more often than other paragraph-first words?
usage: labels.py pages.json"""
import os, sys, math, random
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy


def page_data(P):
    out = []
    for p in P:
        lab, txt = [], []
        for l in p['lines']:
            ws = [w for w in l['words'] if not voy.bad(w)]
            (lab if l['loc'].startswith('L') else txt).extend(ws)
        out.append(dict(page=p['page'], sec=p['meta'].get('I'), lab=lab, txt=txt, c=Counter(txt)))
    return out


def p_hit(k, N, n):
    """Chance that n words drawn without replacement from N, of which k are 'hits', contain at least one hit."""
    if k == 0: return 0.
    if n >= N: return 1.
    if N - k < n: return 1.
    return 1 - math.exp(math.lgamma(N - k + 1) - math.lgamma(N - k - n + 1) - math.lgamma(N + 1) + math.lgamma(N - n + 1))


def hits(word, c, kind):
    if kind == 'eq': return c.get(word, 0)
    return sum(v for w, v in c.items() if voy.near(word, w))


def labels_test(D, scope):
    print(f"\n== подписи: есть ли подпись в тексте своей страницы (сравнение: {scope})")
    print(f"  {'совпадение':12s}{'подписей':>9s}{'на своей':>10s}{'ожидалось':>11s}{'×':>6s}{'95%':>14s}")
    for kind, name in [('eq', 'точное'), ('near', '±1 знак')]:
        obs, exp, per = 0, 0., []
        for d in D:
            if len(d['txt']) < 50 or not d['lab']: continue
            n = len(d['txt'])
            others = [e for e in D if e is not d and len(e['txt']) >= n and (scope == 'книга' or e['sec'] == d['sec'])]
            if not others: continue
            o = e_ = 0
            for w in d['lab']:
                if len(w) < 3: continue
                o += hits(w, d['c'], kind) > 0
                e_ += sum(p_hit(hits(w, q['c'], kind), len(q['txt']), n) for q in others) / len(others)
            obs += o; exp += e_; per.append((o, e_))
        rng = random.Random(1); rs = []
        for _ in range(1000):
            s = [per[rng.randrange(len(per))] for _ in per]
            rs.append(sum(x for x, _ in s) / max(1e-9, sum(y for _, y in s)))
        rs.sort()
        n_lab = sum(1 for d in D if len(d['txt']) >= 50 for w in d['lab'] if len(w) >= 3)
        print(f"  {name:12s}{n_lab:9d}{obs:10d}{exp:11.1f}{obs / exp:6.2f}{rs[25]:7.2f}–{rs[975]:.2f}   (страниц: {len(per)})")


def first_words(P):
    tot = Counter(w for p in P for l in p['lines'] for w in l['words'] if not voy.bad(w))
    groups = defaultdict(list)
    for p in P:
        sec = p['meta'].get('I'); first_par = True
        for l in p['lines']:
            if not l['loc'].startswith('P') or l['type'] not in '@*': continue
            ws = [w for w in l['words'] if not voy.bad(w)]
            if not ws: continue
            key = ('первое слово страницы' if first_par else 'первое слово другого абзаца') + (', травник' if sec == 'H' else ', прочие разделы')
            groups[key].append(ws[0]); first_par = False
    mid = [w for p in P for l in p['lines'] if l['loc'].startswith('P') for w in l['words'][1:-1] if not voy.bad(w)]
    groups['слово из середины строки'] = mid
    print("\n== первое слово страницы: встречается ли оно ещё где-нибудь в книге")
    print(f"  {'какие слова':46s}{'слов':>6s}{'единственное в книге':>22s}{'ср. длина':>11s}")
    for k in sorted(groups):
        ws = groups[k]
        print(f"  {k:46s}{len(ws):6d}{sum(1 for w in ws if tot[w] == 1) / len(ws):22.0%}{sum(map(len, ws)) / len(ws):11.2f}")
    print("  примеры, травник:", ' '.join(groups['первое слово страницы, травник'][:16]))


if __name__ == '__main__':
    P = voy.load(sys.argv[1]); D = page_data(P)
    labels_test(D, 'другие страницы того же раздела')
    labels_test(D, 'книга')
    first_words(P)
