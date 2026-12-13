# 146д: проверка механизма раздела 145 на настоящих шифрах (Catinat 1691, Deboli 1789).
# Данные: bash scripts/fetch_ciphers.sh (A16). Запуск: python3 -I scripts/homophone_choice_real.py
# Does the scribe pick the homophone that is near (ed<=1) / equal to a code in view? Observed vs expected under p(code|value).
import multiprocessing, sys, re, json, glob, random
from collections import Counter, defaultdict
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import voy
D = os.path.join(ROOT, 'data', 'ciphers') + '/'
def ed1(a, b):
    if a == b: return False
    if abs(len(a)-len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b): a, b = b, a
    return any(b[:i]+b[i+1:] == a for i in range(len(b)))
def test(pages, name, W=10):
    # pages: list of list of (code, value)
    cv = defaultdict(Counter)
    for p in pages:
        for c, v in p: cv[v][c] += 1
    hom = {v: {c: n for c, n in cs.items() if n >= 2} for v, cs in cv.items()}
    hom = {v: cs for v, cs in hom.items() if len(cs) >= 2}
    res = []
    for p in pages:
        rows = []
        for i, (c, v) in enumerate(p):
            if v not in hom or c not in hom[v]: continue
            win = [x for x, _ in p[max(0, i-W):i]]
            if not win: continue
            cs = hom[v]; tot = sum(cs.values())
            for kind, f in (('eq', lambda a: a in win), ('near', lambda a: any(ed1(a, w) for w in win))):
                o = f(c); e = sum(n/tot * f(a) for a, n in cs.items())
                rows.append((kind, o, e))
        res.append(rows)
    def agg(rs):
        out = {}
        for k in ('eq', 'near'):
            O = sum(o for r in rs for kk, o, e in r if kk == k); E = sum(e for r in rs for kk, o, e in r if kk == k)
            out[k] = (O, E, O/E if E else float('nan'))
        return out
    a = agg(res); rnd = random.Random(1); bs = {'eq': [], 'near': []}
    for _ in range(1000):
        s = [res[rnd.randrange(len(res))] for _ in res]; b = agg(s)
        for k in bs: bs[k].append(b[k][2])
    n = sum(1 for r in res for kk, _, _ in r if kk == 'eq')
    print(f'{name}: значений с омофонами {len(hom)}, токенов {n}')
    for k in ('eq', 'near'):
        v = sorted(bs[k]); O, E, r = a[k]
        print(f'   {k:5s} набл {O} ожид {E:.1f} отн {r:.3f} [{v[25]:.3f}–{v[975]:.3f}]')
# Catinat: code = text, value = dec
d = json.load(open(D + 'catinat1691/groups.json'))
cp = defaultdict(list)
for x in d:
    if x['kind'] == 'num' and str(x['text']).isdigit() and x.get('dec'):
        cp[(x['letter'], x['scan'])].append((x['bbox'][1], x['bbox'][0], x['text'], str(x['dec'])))
cpages = []
for k, it in cp.items():
    it.sort(); ls = []; prev = None
    for y, xx, t, v in it:
        if prev is None or y - prev > 25: ls.append([])
        ls[-1].append((xx, t, v)); prev = y
    cpages.append([(t, v) for l in ls for _, t, v in sorted(l)])

# Deboli: code=value from align; value = key value if available; use aligned fragment
dp = defaultdict(list)
for f in sorted(glob.glob(D + 'deboli1789/align_*.txt')):
    for l in open(f, encoding='utf-8'):
        m = re.match(r'^(k\.\d+[rv])\.\d+:\s*(.*)', l.strip())
        if m:
            for it in m.group(2).split():
                if '=' in it:
                    c, v = it.split('=', 1)
                    if c and '?' not in c and v and '?' not in v: dp[(f, m.group(1))].append((c, v))


# Ворота: известный ответ на страницах Catinat — писец по частоте (b=0) и писец, который в половине случаев берёт омофон, равный или на один знак от кода в окне 10 (b=0,5)
print('== Ворота ==')
cp = cpages
cv = defaultdict(Counter)
for p in cp:
    for c, v in p: cv[v][c] += 1
hom = {v: {c: n for c, n in cs.items() if n >= 2} for v, cs in cv.items()}
hom = {v: cs for v, cs in hom.items() if len(cs) >= 2}
for b in (0.0, 0.5):
    rnd = random.Random(7); new = []
    for p in cp:
        q = []
        for i, (c, v) in enumerate(p):
            if v in hom:
                cs = hom[v]; win = [x for x, _ in q[-10:]]
                good = [a for a in cs if any(ed1(a, w) or a == w for w in win)]
                if good and rnd.random() < b: c = rnd.choice(good)
                else: c = rnd.choices(list(cs), weights=list(cs.values()))[0]
            q.append((c, v))
        new.append(q)
    test(new, f'синтетика b={b}')

print('== Настоящие шифры ==')
test(cpages, 'Catinat')
test(list(dp.values()), 'Deboli')
