"""Do languages with grammatical reduplication repeat adjacent words as often as the Voynich text?
usage: redup.py pages.json latin.words redup_dir"""
import json, re, sys, os
from collections import Counter
pages=json.load(open(sys.argv[1]))
V=[w for p in pages for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if '?' not in w and '*' not in w]
N=len(V)
def ed1(a,b):
    if abs(len(a)-len(b))>1 or a==b: return False
    if len(a)==len(b): return sum(x!=y for x,y in zip(a,b))==1
    if len(a)>len(b): a,b=b,a
    return any(b[:i]+b[i+1:]==a for i in range(len(b)))
def fp(ws):
    n=len(ws); pairs=list(zip(ws,ws[1:]))
    reps=[a for a,b in pairs if a==b]
    trip=sum(1 for a,b,c in zip(ws,ws[1:],ws[2:]) if a==b==c)
    near=sum(1 for a,b in pairs if len(a)>=3 and len(b)>=3 and ed1(a,b))
    rc=Counter(reps); top=sum(v for _,v in rc.most_common(10))/max(1,len(reps))
    return dict(n=n,types=len(set(ws))/n,reps=len(reps)/n*1000,trip=trip/n*1000,near=near/n*1000,top=top,ex=rc.most_common(6))
rows=[('Войнич',V),('латынь (Цезарь)',open(sys.argv[2]).read().split()[:N])]
names={'id':'индонезийский','ms':'малайский','tl':'тагальский','vi':'вьетнамский','tr':'турецкий'}
for code,name in names.items():
    p=os.path.join(sys.argv[3],code+'.txt')
    if not os.path.exists(p) or os.path.getsize(p)==0: continue
    t=open(p,encoding='utf-8').read().lower()
    t=re.sub(r'==+[^=\n]+==+',' ',t)
    marked=re.findall(r'[^\W\d_]+(?:-[^\W\d_]+)*',t)
    split=re.findall(r'[^\W\d_]+',t)          # hyphen dropped: scribe does not mark reduplication
    rows.append((name+', дефис = пробел',split[:N]))
    rows.append((name+', как пишут (с дефисом)',marked[:N]))
print(f"{'текст':42s}{'слов':>7s}{'разных':>8s}{'повт/1000':>10s}{'тройн':>7s}{'±1 буква':>9s}{'топ-10 повт':>12s}")
for name,ws in rows:
    f=fp(ws); print(f"{name:42s}{f['n']:7d}{f['types']:8.1%}{f['reps']:10.1f}{f['trip']:7.2f}{f['near']:9.1f}{f['top']:12.0%}")
print()
for name,ws in rows:
    if 'как пишут' in name: continue
    print(f"{name}: самые частые повторы — "+', '.join(f"{w}×{c}" for w,c in fp(ws)['ex']))
