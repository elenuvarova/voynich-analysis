"""Test 12. Are spaces word boundaries, or do they follow from the signs around them?
Remove all spaces from a line; for every gap between two signs predict 'space here' from 2 signs on the left
and 2 on the right (model fitted on half of the lines, scored on the other half).
For the manuscript, also: how the model rates certain ('.') vs uncertain (',') spaces.
usage: spaces.py pages.json latin.words redup_dir"""
import os, sys, re, math, random
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy


def gaps_from_raw(raw):
    """'abc.de,f' → letters 'abcdef', labels per gap: 0 none, 1 certain space, 2 uncertain space."""
    letters, labels = [], []
    for ch in raw:
        if ch in '.,':
            if labels: labels[-1] = 1 if ch == '.' else 2
        else:
            letters.append(ch); labels.append(0)
    return ''.join(letters), labels[:-1]


def gaps_from_words(ws):
    s = ''.join(ws); lab = []
    for w in ws:
        lab += [0] * (len(w) - 1) + [1]
    return s, lab[:-1]


def ctx(s, i, k):
    return ('^' * k + s)[i + 1:i + 1 + k], (s + '$' * k)[i + 1:i + 1 + k]


def fit(lines_, k=2):
    m = [defaultdict(Counter) for _ in range(k + 1)]
    for s, lab in lines_:
        for i, y in enumerate(lab):
            l, r = ctx(s, i, k); y = 1 if y else 0
            for j in range(k + 1):
                m[j][(l[k - j:] if j else '', r[:j])][y] += 1
    return m


def prob(m, s, i, k=2):
    l, r = ctx(s, i, k)
    for j in range(k, -1, -1):
        c = m[j].get((l[k - j:] if j else '', r[:j]))
        if c and sum(c.values()) >= 3:
            return (c[1] + .5) / (sum(c.values()) + 1)
    return .5


def score(name, lines_, rng):
    rng.shuffle(lines_); half = len(lines_) // 2
    m = fit(lines_[:half]); test = lines_[half:]
    ys, ps, labs = [], [], []
    for s, lab in test:
        for i, y in enumerate(lab):
            ys.append(1 if y else 0); ps.append(prob(m, s, i)); labs.append(y)
    n = len(ys); prior = sum(ys) / n
    H = -(prior * math.log2(prior) + (1 - prior) * math.log2(1 - prior))
    CE = -sum(math.log2(p if y else 1 - p) for y, p in zip(ys, ps)) / n
    tp = sum(1 for y, p in zip(ys, ps) if y and p > .5); fp = sum(1 for y, p in zip(ys, ps) if not y and p > .5)
    fn = sum(1 for y, p in zip(ys, ps) if y and p <= .5)
    f1 = 2 * tp / (2 * tp + fp + fn)
    print(f"  {name:40s}{n:8d}{prior:8.1%}{H:7.3f}{CE:7.3f}{1 - CE / H:10.0%}{f1:7.2f}")
    return ys, ps, labs


if __name__ == '__main__':
    rng = random.Random(12)
    P = voy.load(sys.argv[1])
    V = [gaps_from_raw(l['raw']) for p in P for l in p['lines'] if l['loc'].startswith('P') and not re.search(r"[?*'!]", l['raw'])]
    V = [x for x in V if x[1]]
    print("== насколько пробел выводится из 2 знаков слева и 2 справа (модель на половине строк, проверка на другой)")
    print(f"  {'текст':40s}{'стыков':>8s}{'пробелы':>8s}{'H':>7s}{'H|ctx':>7s}{'снято':>10s}{'F1':>7s}")
    ys, ps, labs = score('Войнич (запятая = пробел)', V[:], rng)
    for lang in 'AB':
        VL = [gaps_from_raw(l['raw']) for p in P if p['meta'].get('L') == lang for l in p['lines']
              if l['loc'].startswith('P') and not re.search(r"[?*'!]", l['raw'])]
        score(f'Войнич, {lang}', [x for x in VL if x[1]], rng)
    lat = open(sys.argv[2]).read().split()[:35000]
    score('латынь (Цезарь)', [gaps_from_words(lat[i:i + 9]) for i in range(0, len(lat), 9)], rng)
    for k, name in [('ms', 'малайский'), ('tl', 'тагальский'), ('tr', 'турецкий'), ('vi', 'вьетнамский (пробел = граница слога)')]:
        t = re.findall(r'[^\W\d_]+', open(os.path.join(sys.argv[3], k + '.txt'), encoding='utf-8').read().lower())[:35000]
        score(name, [gaps_from_words(t[i:i + 9]) for i in range(0, len(t), 9)], rng)

    print("\n== рукопись: что модель думает о стыках разного вида (средняя вероятность пробела)")
    for code, name in [(1, 'уверенный пробел (.)'), (2, 'сомнительный пробел (,)'), (0, 'нет пробела')]:
        v = [p for p, l in zip(ps, labs) if l == code]
        print(f"  {name:28s} {len(v):6d} стыков, P(пробел) = {sum(v) / len(v):.2f}, модель ставит пробел в {sum(1 for p in v if p > .5) / len(v):.0%}")
