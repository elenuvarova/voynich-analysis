"""Shared helpers for the Voynich scripts: loading with filters, one set of metrics, null models, bootstrap.

Scripts run with `python3 -I`, so they import this module with
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
"""
import json, math, random, re
from collections import Counter

SECTIONS = {'H': 'травник', 'A': 'астрон.', 'Z': 'зодиак', 'B': 'купальни', 'C': 'космол.',
            'P': 'фарма', 'S': 'рецепты', 'T': 'текст'}


def bad(w):
    return '?' in w or '*' in w


def split_raw(raw, commas='split'):
    """commas: 'split' — an uncertain space (',') separates words, as the old scripts did;
    'join' — uncertain spaces are dropped, the pieces are glued; 'none' — no spaces at all, one token per line."""
    if commas == 'split':
        parts = re.split(r'[.,]+', raw)
    elif commas == 'join':
        parts = re.split(r'\.+', raw.replace(',', ''))
    elif commas == 'none':
        parts = [raw.replace('.', '').replace(',', '')]
    else:
        raise ValueError(commas)
    return [w for w in parts if w]


def split_seps(raw):
    """'a.b,c' → [('a', ''), ('b', '.'), ('c', ',')]: each word with the separator before it
    ('' for the first word of the line; ',' if any uncertain space is in the run, else '.')."""
    out, sep = [], ''
    for tok in re.split(r'([.,]+)', raw):
        if not tok: continue
        if tok[0] in '.,':
            sep = ',' if ',' in tok else '.'
        else:
            out.append((tok, sep if out else '')); sep = ''
    return out


def load(path):
    return json.load(open(path))


def lines(pages, kind='P', lang=None, hand=None, section=None, commas='split', keep_bad=False):
    """One dict per transcription line. kind: first letter of the locus type (P paragraph, L label, C circle,
    R radius) or None for all. keep_bad=True keeps unreadable words as None so positions stay true;
    the default drops them, which is what every result of the first session used."""
    out = []
    for p in pages:
        m = p['meta']
        if lang and m.get('L') != lang: continue
        if hand and m.get('H') != hand: continue
        if section and m.get('I') != section: continue
        for l in p['lines']:
            if kind and not l['loc'].startswith(kind): continue
            ws = split_raw(l['raw'], commas) if 'raw' in l else l['words']
            ws = [None if bad(w) else w for w in ws] if keep_bad else [w for w in ws if not bad(w)]
            d = dict(page=p['page'], lang=m.get('L'), hand=m.get('H'), section=m.get('I'),
                     quire=m.get('Q'), loc=l['loc'], words=ws, par=l.get('type', '') in ('@', '*'))
            if commas == 'split' and 'raw' in l:
                # separator before each kept word; after a dropped unreadable word the gap is marked '?'
                seps, prev_bad = [], False
                for w, s in split_seps(l['raw']):
                    if bad(w) and not keep_bad: prev_bad = True; continue
                    seps.append('?' if prev_bad and s else s); prev_bad = False
                d['seps'] = seps
            out.append(d)
    return out


def unline(ls, mode='inner'):
    """Remove the line rules of test 11 from line dicts (returns new word lists, one per line).
    'inner' — drop the first and last word of every line (lines with < 3 words vanish);
    'strip' — on the first word of a line (not of a paragraph), remove one added sign y/d/p/t/k before ch/sh."""
    out = []
    for l in ls:
        ws = [w for w in l['words'] if w is not None]
        if mode == 'inner':
            if len(ws) >= 3: out.append(ws[1:-1])
        elif mode == 'strip':
            if ws and not l.get('par') and len(ws[0]) > 3 and ws[0][0] in 'ydptk' and ws[0][1:3] in ('ch', 'sh'):
                ws = [ws[0][1:]] + ws[1:]
            out.append(ws)
        else:
            raise ValueError(mode)
    return out


def syl(w):
    """Crude Latin/Romance syllables: onset consonants + vowel nucleus; trailing consonants stay on the last one."""
    p = re.findall(r'[^aeiouy]*(?:ae|au|oe|[aeiouy])', w)
    if not p: return [w]
    p[-1] += w[len(''.join(p)):]; return p


def mi(pairs):
    c = Counter(pairs); n = len(pairs); a = Counter(x for x, _ in pairs); b = Counter(y for _, y in pairs)
    return sum(v / n * math.log2(v * n / (a[x] * b[y])) for (x, y), v in c.items())


def entropy(xs):
    c = Counter(xs); n = len(xs); return -sum(v / n * math.log2(v / n) for v in c.values())


def words(pages, **kw):
    return [w for l in lines(pages, **kw) for w in l['words']]


def group(ls, key='page'):
    """Lines → list of word lists, one per page (or per any other key), in book order."""
    out, last = [], object()
    for l in ls:
        if l[key] != last:
            out.append([]); last = l[key]
        out[-1] += l['words']
    return out


# ---------- metrics ----------

def ed1(a, b):
    """True if a and b differ by exactly one substitution, insertion or deletion."""
    if abs(len(a) - len(b)) > 1 or a == b: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b): a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def near(a, b):
    """The 'neighbour one sign apart' test of section 7: both words at least 3 signs long and ed1."""
    return a is not None and b is not None and len(a) >= 3 and len(b) >= 3 and ed1(a, b)


def h2(ws):
    """Conditional entropy of the next sign, with the word boundary '#' as a sign (the 2,11 of the findings)."""
    seq = []
    for w in ws: seq += ['#'] + list(w)
    c2 = Counter(zip(seq, seq[1:])); pr = Counter(a for a, _ in zip(seq, seq[1:])); n = len(seq) - 1
    return -sum(v / n * math.log2(v / pr[a]) for (a, b), v in c2.items())


def zipf(ws):
    fr = sorted(Counter(ws).values(), reverse=True)[9:1000]
    if len(fr) <= 20: return float('nan')
    xs = [math.log(i + 10) for i in range(len(fr))]; ys = [math.log(f) for f in fr]
    mx = sum(xs) / len(xs); my = sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def locked(ws, share=0.95, min_n=200):
    pos = {}
    for w in ws:
        for i, ch in enumerate(w): pos.setdefault(ch, Counter())['s' if i == 0 else ('e' if i == len(w) - 1 else 'm')] += 1
    return ''.join(sorted(ch for ch, c in pos.items() if sum(c.values()) > min_n and max(c.values()) / sum(c.values()) >= share))


def reps(ws):
    return sum(1 for a, b in zip(ws, ws[1:]) if a == b) / len(ws) * 1000


def nears(ws):
    return sum(1 for a, b in zip(ws, ws[1:]) if near(a, b)) / len(ws) * 1000


def fingerprint(ws):
    c = Counter(ws); n = len(ws)
    ls = [len(w) for w in ws]; m = sum(ls) / n; sd = (sum((x - m) ** 2 for x in ls) / n) ** .5
    return dict(n=n, types=len(c), ttr=len(c) / n, hapax=sum(1 for v in c.values() if v == 1) / len(c),
                h2=h2(ws), mean=m, sd=sd, zipf=zipf(ws), reps=reps(ws), near=nears(ws), locked=locked(ws))


# ---------- nulls and intervals ----------

def shuffled(ws, rng):
    s = ws[:]; rng.shuffle(s); return s


def shuffled_within(groups, rng):
    """Shuffle inside each group (page or line), keep the groups in place."""
    return [shuffled(g, rng) for g in groups]


def bootstrap(groups, stat, n=500, seed=0, ci=95):
    """Resample groups (pages) with replacement; returns (low, high) of stat over the concatenations."""
    rng = random.Random(seed); vals = []
    for _ in range(n):
        ws = [w for _ in groups for w in groups[rng.randrange(len(groups))]]
        vals.append(stat(ws))
    vals.sort(); a = (100 - ci) / 200
    return vals[int(a * n)], vals[min(n - 1, int((1 - a) * n))]
