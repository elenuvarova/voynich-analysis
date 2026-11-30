import json, re, sys, math, random
from collections import Counter
random.seed(7)
pages=json.load(open(sys.argv[1]))
V=[w for p in pages for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if '?' not in w and '*' not in w]
N=len(V); LAT=open(sys.argv[2]).read().split()
S1=['','o','qo','y','d','s','ch','sh']
S2=['','k','t','ke','te','kee','ee','e','cth','ckh','p','l','a','cho','che','f']
S2b=['','o','e','a']
S3=['y','dy','ol','ar','aiin','ain','al','or','edy','ey','am','r','iin','s','l','in']
def code(k,four=False):
    d3=k%len(S3); k//=len(S3); d2=k%len(S2); k//=len(S2)
    if four: db=k%len(S2b); k//=len(S2b)
    else: db=0
    d1=k%len(S1)
    return S1[d1]+S2[d2]+S2b[db]+S3[d3]
def syl(w):
    parts=re.findall(r'[^aeiouy]*(?:ae|au|oe|[aeiouy])',w)
    if not parts: return [w]
    parts[-1]+=w[len(''.join(parts)):]; return parts
def chunk12(w):
    out=[];i=0
    while i<len(w):
        k=1 if random.random()<0.5 or i==len(w)-1 else 2; out.append(w[i:i+k]); i+=k
    return out
def encode(splitter, four=False, homo=1):
    units=[]
    for w in LAT:
        units+=splitter(w)
        if len(units)>N*1.2: break
    rank={u:i for i,(u,_) in enumerate(Counter(units).most_common())}
    out=[code(rank[u]*homo+random.randrange(homo),four) for u in units][:N]
    return out
def fp(ws):
    seq=[]
    for w in ws: seq+=['#']+list(w)
    c2=Counter(zip(seq,seq[1:])); pr=Counter(a for a,_ in zip(seq,seq[1:])); n=len(seq)-1
    h2=-sum(v/n*math.log2(v/pr[a]) for (a,b),v in c2.items())
    ls=[len(w) for w in ws]; m=sum(ls)/len(ws); sd=(sum((x-m)**2 for x in ls)/len(ws))**.5
    c=Counter(ws); fr=sorted(c.values(),reverse=True)
    top=fr[9:min(1000,len(fr))]
    if len(top)>20:
        xs=[math.log(i+10) for i in range(len(top))]; ys=[math.log(f) for f in top]
        mx=sum(xs)/len(xs); my=sum(ys)/len(ys); z=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
    else: z=float('nan')
    reps=sum(1 for a,b in zip(ws,ws[1:]) if a==b)/len(ws)*1000
    pos={}
    for w in ws:
        for i,ch in enumerate(w): pos.setdefault(ch,Counter())['s' if i==0 else ('e' if i==len(w)-1 else 'm')]+=1
    lk=''.join(sorted(ch for ch,c in pos.items() if sum(c.values())>200 and max(c.values())/sum(c.values())>=0.95))
    return len(c),h2,m,sd,z,reps,lk
rows=[('ВОЙНИЧ (цель)',V),
 ('1. буква → слово',encode(list)),
 ('1h. буква → слово, 4 омофона',encode(list,homo=4)),
 ('2. 1–2 буквы → слово (Naibbe)',encode(chunk12)),
 ('2h. 1–2 буквы, 3 омофона',encode(chunk12,homo=3)),
 ('3. слог → слово',encode(syl)),
 ('4. слово → слово (кодовая книга)',encode(lambda w:[w],four=True)),
 ('латынь как есть',LAT[:N])]
print(f"{'модель':34s}{'разных слов':>12s}{'h2':>6s}{'ср.дл':>7s}{'σ':>6s}{'Ципф':>7s}{'повт':>6s}  привязанные")
for name,ws in rows:
    t,h,m,sd,z,r,lk=fp(ws); print(f"{name:34s}{t:12d}{h:6.2f}{m:7.2f}{sd:6.2f}{z:7.2f}{r:6.1f}  {lk}")
print("\nпример (2h):",' '.join(encode(chunk12,homo=3)[:14]))
print("пример Войнич:",' '.join(V[:14]))
