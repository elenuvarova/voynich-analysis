import json, re, sys
from collections import Counter
pages=json.load(open(sys.argv[1])); lat=open(sys.argv[2]).read().split()
V=[w for p in pages for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if '?' not in w and '*' not in w]
G=re.compile(r'^(q|s|d)?(o|y)?(l|r)?(cth|ckh|cph|cfh|ch|sh|t|k|p|f)?(ch|sh)?(e{1,3})?(o|a)?(o)?(d|l|r|s|k|t)?(ch|sh)?(i{1,3})?(n|m|r|l|y|g|dy|s)?$')
def cov(toks):
    c=Counter(toks); hit=sum(v for w,v in c.items() if G.match(w))
    return hit/len(toks), sum(1 for w in c if G.match(w))/len(c), [w for w,_ in c.most_common() if not G.match(w)][:12]
for name,t in [('Войнич',V),('Цезарь (тот же шаблон)',lat[:len(V)])]:
    a,b,miss=cov(t); print(f"{name}: шаблон покрывает {a:.0%} слов текста, {b:.0%} словаря; частые промахи: {', '.join(miss)}")
