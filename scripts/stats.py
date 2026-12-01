import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import json, math, re, sys
from collections import Counter
pages=json.load(open(sys.argv[1])); lat=open(sys.argv[2]).read().split()
def voy_tokens(filt=lambda p,l:True, para_only=True):
    out=[]
    for p in pages:
        for l in p['lines']:
            if para_only and not l['loc'].startswith('P'): continue
            if filt(p,l): out+= [w for w in l['words'] if not voy.bad(w)]
    return out
V=voy_tokens()
GLY=['cth','ckh','cph','cfh','ch','sh']
def glyphs(w):
    out=[];i=0
    while i<len(w):
        for g in GLY:
            if w.startswith(g,i): out.append(g); i+=len(g); break
        else: out.append(w[i]); i+=1
    return out
def ent(seqs):
    c1=Counter(); c2=Counter()
    for s in seqs:
        s=['_']+s
        for i,ch in enumerate(s):
            c1[ch]+=1
            if i: c2[(s[i-1],ch)]+=1
    N1=sum(c1.values()); N2=sum(c2.values())
    h1=-sum(v/N1*math.log2(v/N1) for v in c1.values())
    prev=Counter();
    for (a,b),v in c2.items(): prev[a]+=v
    h2=-sum(v/N2*math.log2(v/prev[a]) for (a,b),v in c2.items())
    return len(c1),h1,h2
def report(name,toks,seqf):
    c=Counter(toks); n=len(toks)
    reps=sum(1 for a,b in zip(toks,toks[1:]) if a==b)
    # zipf slope over ranks 10..1000
    fr=sorted(c.values(),reverse=True)[9:1000]
    xs=[math.log(i+10) for i in range(len(fr))]; ys=[math.log(f) for f in fr]
    mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
    a,h1,h2=ent([seqf(w) for w in toks])
    L=Counter(len(seqf(w)) for w in toks)
    print(f"\n== {name}")
    print(f"слов {n}, разных {len(c)} ({len(c)/n:.1%}), гапаксов {sum(1 for v in c.values() if v==1)/len(c):.0%} от словаря")
    print(f"средняя длина {sum(len(seqf(w)) for w in toks)/n:.2f} знаков; повторов подряд на 1000 слов: {reps/n*1000:.1f}")
    print(f"Ципф: наклон {slope:.2f}; алфавит {a-1}; энтропия знака h1={h1:.2f}, условная h2={h2:.2f} бит")
    print("длины:", ' '.join(f"{k}:{L[k]/n:.0%}" for k in sorted(L) if L[k]/n>0.005))
    print("топ-15:", ', '.join(f"{w}({v})" for w,v in c.most_common(15)))
report("Войнич (EVA как есть)",V,list)
report("Войнич (ch/sh/cth… как один знак)",V,glyphs)
report("Цезарь, латынь",lat[:len(V)],list)
