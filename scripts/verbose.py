import json, re, sys, math, random
from collections import Counter
pages=json.load(open(sys.argv[1])); lat=open(sys.argv[2]).read().split()
V=[w for p in pages for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if '?' not in w and '*' not in w]
L=lat[:len(V)]
def stats(words_units):
    seq=[]; 
    for u in words_units: seq+=['#']+u
    c1=Counter(seq); N=len(seq)
    h1=-sum(v/N*math.log2(v/N) for v in c1.values())
    c2=Counter(zip(seq,seq[1:])); pr=Counter(a for a,_ in zip(seq,seq[1:]))
    h2=-sum(v/(N-1)*math.log2(v/pr[a]) for (a,b),v in c2.items())
    lens=Counter(len(u) for u in words_units); n=len(words_units)
    units=Counter(x for u in words_units for x in u)
    top=sum(v for _,v in units.most_common(10))/sum(units.values())
    return dict(types=len(units),h1=h1,h2=h2,avg=sum(len(u) for u in words_units)/n,top10=top,lens=lens,n=n,units=units)
def show(name,s):
    d=' '.join(f"{k}:{s['lens'][k]/s['n']:.0%}" for k in sorted(s['lens']) if s['lens'][k]/s['n']>=0.01)
    print(f"{name:34s} единиц {s['types']:5d}  h1 {s['h1']:.2f}  h2 {s['h2']:.2f}  h2/h1 {s['h2']/s['h1']:.2f}  на слово {s['avg']:.2f}  топ-10 {s['top10']:.0%}   [{d}]")
# BPE on voynich words
def bpe(words, merges):
    wc=Counter(words); segs={w:list(w) for w in wc}; rules=[]
    for _ in range(merges):
        pc=Counter()
        for w,s in segs.items():
            for a,b in zip(s,s[1:]): pc[(a,b)]+=wc[w]
        if not pc: break
        (a,b),_=pc.most_common(1)[0]; rules.append(a+b)
        for w,s in segs.items():
            i=0; out=[]
            while i<len(s):
                if i+1<len(s) and s[i]==a and s[i+1]==b: out.append(a+b); i+=2
                else: out.append(s[i]); i+=1
            segs[w]=out
    return segs, rules
# latin syllables (crude: onset consonants + vowel nucleus; trailing consonants stay on last syllable)
def syl(w):
    parts=re.findall(r'[^aeiouy]*(?:ae|au|oe|[aeiouy])',w)
    if not parts: return [w]
    rest=w[len(''.join(parts)):]; parts[-1]+=rest; return parts
random.seed(1)
def chunk12(w):
    out=[];i=0
    while i<len(w):
        k=1 if random.random()<0.5 or i==len(w)-1 else 2; out.append(w[i:i+k]); i+=k
    return out
print("--- контроль: латынь")
show("латынь: буквы",stats([list(w) for w in L]))
show("латынь: кусочки по 1–2 буквы",stats([chunk12(w) for w in L]))
show("латынь: слоги",stats([syl(w) for w in L]))
print("--- Войнич")
show("Войнич: знаки EVA",stats([list(w) for w in V]))
for m in [10,20,30,45,60,90,150]:
    segs,rules=bpe(V,m)
    s=stats([segs[w] for w in V]); show(f"Войнич: BPE {m} слияний",s)
    if m in (30,60): print("     кусочки:",', '.join(f"{u}({c})" for u,c in s['units'].most_common(28)))
    if m==30: print("     пример:", ' '.join('-'.join(segs[w]) for w in V[:12]))
