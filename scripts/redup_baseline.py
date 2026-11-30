"""Adjacent-pair rates vs a shuffled baseline: is the similarity of neighbours an ordering effect,
or just a dense vocabulary where any two words are often one letter apart?
usage: redup_baseline.py pages.json redup_dir"""
import json, re, sys, os, random

random.seed(3)
pages = json.load(open(sys.argv[1]))
V = [w for p in pages for l in p['lines'] if l['loc'].startswith('P')
     for w in l['words'] if '?' not in w and '*' not in w]
N = len(V)


def ed1(a, b):
    if abs(len(a) - len(b)) > 1 or a == b:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def rates(ws):
    p = list(zip(ws, ws[1:]))
    n = len(ws)
    rep = sum(a == b for a, b in p) / n * 1000
    near = sum(1 for a, b in p if len(a) >= 3 and len(b) >= 3 and ed1(a, b)) / n * 1000
    return rep, near


rows = [('Войнич', V)]
for k, name in [('ms', 'малайский'), ('id', 'индонезийский'), ('vi', 'вьетнамский')]:
    t = open(os.path.join(sys.argv[2], k + '.txt'), encoding='utf-8').read().lower()
    rows.append((name + ' (дефис = пробел)', re.findall(r'[^\W\d_]+', t)[:N]))

print(f"{'текст':30s}{'повт':>7s}{'повт, перемешано':>18s}{'×':>6s}{'±1':>8s}{'±1, перемешано':>16s}{'×':>6s}")
for name, ws in rows:
    r, e = rates(ws)
    s = ws[:]
    random.shuffle(s)
    rs, es = rates(s)
    print(f"{name:30s}{r:7.1f}{rs:18.1f}{r / max(rs, .01):6.1f}{e:8.1f}{es:16.1f}{e / max(es, .01):6.1f}")
