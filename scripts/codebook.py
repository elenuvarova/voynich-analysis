import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import json, re, sys, math, random
from collections import Counter
random.seed(7)
pages=json.load(open(sys.argv[1]))
V=voy.words(pages)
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
    f=voy.fingerprint(ws)
    return f['types'],f['h2'],f['mean'],f['sd'],f['zipf'],f['reps'],f['locked']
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
