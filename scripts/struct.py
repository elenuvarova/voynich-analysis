import json, sys, math
from collections import Counter, defaultdict
pages=json.load(open(sys.argv[1]))
ok=lambda w:'?' not in w and '*' not in w
P=[(p,l,w) for p in pages for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if ok(w)]
toks=[w for _,_,w in P]
# 1. glyph position
pos=defaultdict(Counter)
for w in toks:
    for i,ch in enumerate(w):
        pos[ch]['нач' if i==0 else ('кон' if i==len(w)-1 else 'сер')]+=1
print("== где стоит знак внутри слова (доля)")
for ch,c in sorted(pos.items(),key=lambda x:-sum(x[1].values()))[:20]:
    n=sum(c.values()); print(f"  {ch}: n={n:5d}  нач {c['нач']/n:4.0%}  сер {c['сер']/n:4.0%}  кон {c['кон']/n:4.0%}")
# 2. Currier A vs B
lang=defaultdict(Counter)
for p,l,w in P: lang[p['meta'].get('L','?')][w]+=1
print("\n== Карриер A против B")
for L in 'AB': print(f"  {L}: {sum(lang[L].values())} слов")
tA=sum(lang['A'].values()); tB=sum(lang['B'].values())
diff=[(w,lang['A'][w]/tA,lang['B'][w]/tB) for w in set(lang['A'])|set(lang['B']) if lang['A'][w]+lang['B'][w]>=60]
print("  чаще в A:",', '.join(f"{w} {a*1000:.1f}/{b*1000:.1f}" for w,a,b in sorted(diff,key=lambda x:-(x[1]+1e-4)/(x[2]+1e-4))[:10]))
print("  чаще в B:",', '.join(f"{w} {a*1000:.1f}/{b*1000:.1f}" for w,a,b in sorted(diff,key=lambda x:-(x[2]+1e-4)/(x[1]+1e-4))[:10]))
# 3. sections
names={'H':'травник','A':'астрон.','Z':'зодиак','B':'купальни','C':'космол.','P':'фарма','S':'рецепты','T':'текст'}
sec=defaultdict(Counter)
for p,l,w in P: sec[p['meta'].get('I','?')][w]+=1
tot=Counter(toks); N=len(toks)
print("\n== характерные слова разделов (частота в разделе / по книге, на 1000)")
for s,c in sec.items():
    n=sum(c.values())
    if n<800: continue
    sc=sorted([w for w in c if c[w]>=12],key=lambda w:-(c[w]/n)/(tot[w]/N))[:7]
    print(f"  {names.get(s,s)} ({n}): "+', '.join(f"{w} {c[w]/n*1000:.0f}/{tot[w]/N*1000:.0f}" for w in sc))
# 4. line position
first=Counter(); last=Counter(); mid=Counter()
for p in pages:
    for l in p['lines']:
        ws=[w for w in l['words'] if ok(w)]
        if not l['loc'].startswith('P') or len(ws)<3: continue
        first[ws[0][0]]+=1; last[ws[-1][-1]]+=1
        for w in ws[1:-1]: mid[w[0]]+=1; mid['$'+w[-1]]+=1
fm=sum(first.values()); mm=sum(v for k,v in mid.items() if not k.startswith('$'))
print("\n== первая буква первого слова строки vs слов в середине строки")
for ch in 'pftkdsqoyc': print(f"  {ch}: в начале строки {first[ch]/fm:4.0%}  в середине {mid[ch]/mm:4.0%}")
lm=sum(last.values()); me=sum(v for k,v in mid.items() if k.startswith('$'))
print("== последняя буква последнего слова строки vs середина")
for ch in 'mgyrnl': print(f"  {ch}: в конце строки {last[ch]/lm:4.0%}  в середине {mid['$'+ch]/me:4.0%}")
