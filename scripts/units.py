"""Test 19. Verse rule or cut-up words? The manuscript's unit measures against Latin and Italian verse and prose,
each cut three ways: words, syllables, stem + ending (a word of 2+ syllables = everything but the last syllable + the last).
Measures, all on the same number of units:
  edge   — excess MI of last sign of a unit and first sign of the next, over in-line shuffles (bits; share of H);
  hapax  — share of units seen once in the vocabulary; types — distinct units / units;
  space  — how much of the uncertainty about a space 2 signs left + 2 right remove (test 12), and F1.
usage: units.py pages.json latin.words macer.raw aeneid.txt dante.txt decameron.txt"""
import os, sys, re, random, unicodedata
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import neighbors as nb, spaces as sp

N = 34857   # units per text: the size of the manuscript's paragraph text


def norm(s):
    s = unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.findall(r'[a-z]+', s.replace('j', 'i'))


def chapters(path, glue_apostrophe=False):
    """'\n==title==\n' chapters → lines of words (verse keeps its lines).
    glue_apostrophe: "ch'i'" → "chi" instead of "ch", "i" (Italian elision)."""
    t = open(path, encoding='utf-8').read()
    if glue_apostrophe: t = t.replace('\u2019', '').replace("'", '')
    out = []
    for ch in re.split(r'\n==[^=\n]+==\n', t)[1:]:
        for l in ch.split('\n'):
            if l.lstrip().startswith('<'): continue
            # Wikisource interlanguage links ('fr:La Divine Comédie…', 443 lines in Dante, 1 in Dalimil): section 72
            if re.match(r'[a-z]{2,3}:', l): continue
            # Wikisource boilerplate: scan page markers '[p. 12 modifica]', source notes, navigation
            l = re.sub(r'\[p\.[^\]]*\]', ' ', l)
            if re.search(r'fonte del testo|Citazioni di questo|Decameron|Indice', l): continue
            ws = norm(l)
            if ws: out.append(ws)
    return out


def chop(lines, per=9):
    ws = [w for l in lines for w in l]; return [ws[i:i + per] for i in range(0, len(ws), per)]


def cut(lines, how):
    if how == 'слова': return lines
    out = []
    for l in lines:
        u = []
        for w in l:
            s = voy.syl(w)
            if how == 'слоги': u += s
            else: u += [''.join(s[:-1]), s[-1]] if len(s) > 1 else [w]
        out.append(u)
    return out


def take(lines, n=N):
    out, k = [], 0
    for l in lines:
        if k >= n: break
        l = l[:n - k]; out.append(l); k += len(l)
    return out


def excess(lines, key, rng, k=10):
    pr = lambda ls: [key(a, b) for l in ls for a, b in zip(l, l[1:])]
    p = pr(lines); m = voy.mi(p); nul = []
    for _ in range(k): nul.append(voy.mi(pr([voy.shuffled(l, rng) for l in lines])))
    return m - sum(nul) / k, voy.entropy([y for _, y in p])


def space(lines, rng):
    L = [sp.gaps_from_words(l) for l in lines if len(l) >= 2]; rng.shuffle(L); half = len(L) // 2
    m = sp.fit(L[:half]); ys, ps = [], []
    for s, lab in L[half:]:
        for i, y in enumerate(lab): ys.append(y); ps.append(sp.prob(m, s, i))
    import math
    pr = sum(ys) / len(ys); H = -(pr * math.log2(pr) + (1 - pr) * math.log2(1 - pr))
    CE = -sum(math.log2(p if y else 1 - p) for y, p in zip(ys, ps)) / len(ys)
    tp = sum(1 for y, p in zip(ys, ps) if y and p > .5); fp = sum(1 for y, p in zip(ys, ps) if not y and p > .5)
    fn = sum(1 for y, p in zip(ys, ps) if y and p <= .5)
    return 1 - CE / H, 2 * tp / (2 * tp + fp + fn)


def row(name, lines, rng):
    lines = [l for l in take(lines) if l]
    us = [u for l in lines for u in l]; c = Counter(us)
    e, h = excess(lines, lambda a, b: (a[-1], b[0]), rng)
    s, f1 = space(lines, rng)
    print(f"  {name:40s}{len(us):7d}{len(c) / len(us):8.1%}{sum(v == 1 for v in c.values()) / len(c):8.0%}"
          f"{sum(map(len, us)) / len(us):7.2f}{e:8.3f}{e / h:7.1%}{s:8.0%}{f1:6.2f}")


if __name__ == '__main__':
    rng = random.Random(19)
    P = voy.load(sys.argv[1])
    V = [l['words'] for l in voy.lines(P) if len(l['words']) >= 2]
    Vj = [l['words'] for l in voy.lines(P, commas='join') if len(l['words']) >= 2]
    texts = [('Цезарь, проза', chop([open(sys.argv[2]).read().split()])),
             ('Макер, стих XI в.', [l for p in nb.macer(sys.argv[3])[0] for l in p]),
             ('Вергилий, стих', chapters(sys.argv[4])),
             ('Данте, стих (апостроф склеивает)', chapters(sys.argv[5], True)),
             ('Данте, стих (апостроф режет)', chapters(sys.argv[5])),
             ('Боккаччо, проза', chop([l for l in chapters(sys.argv[6]) if len(l) >= 5]))]
    print(f"  {'текст':40s}{'единиц':>7s}{'разных':>8s}{'гапакс':>8s}{'длина':>7s}{'стык':>8s}{'доля':>7s}{'пробел':>8s}{'F1':>6s}")
    row('Войнич (запятая режет)', V, rng)
    row('Войнич (запятые склеены)', Vj, rng)
    row('Войнич A', [l['words'] for l in voy.lines(P, lang='A') if len(l['words']) >= 2], rng)
    row('Войнич B', [l['words'] for l in voy.lines(P, lang='B') if len(l['words']) >= 2], rng)
    for name, ls in texts:
        print()
        for how in ('слова', 'слоги', 'основа + окончание'):
            row(f'{name}: {how}', cut(ls, how), rng)
            if 'режет' in name: break
    # the same coupling on a common, smaller size (Macer has only ~14 000 words): small samples inflate MI
    n = sum(map(len, texts[1][1]))
    print(f"\n== связь на стыке слов на одинаковом объёме ({n} слов)")
    for name, ls in [('Войнич', V)] + texts:
        e, h = excess([l for l in take(ls, n) if l], lambda a, b: (a[-1], b[0]), rng)
        print(f"  {name:40s}{e:8.3f}{e / h:7.1%}")
    print("\n(«стык» — избыток связи последнего знака единицы с первым знаком следующей над перемешиванием внутри строки, бит;"
          " «пробел» — доля неопределённости о пробеле, которую снимают 2+2 соседних знака)")
