import json, re, sys, math
from collections import Counter
pages=json.load(open(sys.argv[1]))
V=[w for p in pages for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if '?' not in w and '*' not in w]
N=len(V)
def words_from(path, pat):
    t=open(path,encoding='utf-8',errors='ignore').read().lower()
    t=re.sub(r'\[\[[^\]|]*\|','',t); t=re.sub(r'\{\{[^}]*\}\}|<[^>]+>|==+[^=]+==+','',t)
    return re.findall(pat,t)
corp={
 'Войнич (EVA)':V,
 'латынь (Цезарь)':open(sys.argv[2]).read().split(),
 'русский (Википедия)':words_from(sys.argv[3],r'[а-яё]+'),
 'древнечешский (Далимил)':words_from(sys.argv[4],r'[a-záčďéěíňóřšťúůýž]+'),
}
def h2(ws):
    seq=[]
    for w in ws: seq+=['#']+list(w)
    c2=Counter(zip(seq,seq[1:])); pr=Counter(a for a,_ in zip(seq,seq[1:])); n=len(seq)-1
    c1=Counter(seq)
    return len(c1)-1, -sum(v/len(seq)*math.log2(v/len(seq)) for v in c1.values()), -sum(v/n*math.log2(v/pr[a]) for (a,b),v in c2.items())
print(f"{'текст':26s} {'слов':>6s} {'букв':>5s} {'h1':>5s} {'h2':>5s} {'ср.длина':>8s} {'σ длины':>7s} {'повт/1000':>9s} {'1 буква-место':>14s}")
for name,ws in corp.items():
    n=min(N,len(ws)); ws=ws[:n]
    a,h1,hh=h2(ws); ls=[len(w) for w in ws]; m=sum(ls)/n; sd=(sum((x-m)**2 for x in ls)/n)**.5
    reps=sum(1 for x,y in zip(ws,ws[1:]) if x==y)/n*1000
    # how many letters are "locked" to one position (>=95% at start or end)
    pos={}
    for w in ws:
        for i,ch in enumerate(w): pos.setdefault(ch,Counter())['s' if i==0 else ('e' if i==len(w)-1 else 'm')]+=1
    locked=[ch for ch,c in pos.items() if sum(c.values())>200 and max(c.values())/sum(c.values())>=0.95]
    print(f"{name:26s} {n:6d} {a:5d} {h1:5.2f} {hh:5.2f} {m:8.2f} {sd:7.2f} {reps:9.1f}   {''.join(sorted(locked))}")
