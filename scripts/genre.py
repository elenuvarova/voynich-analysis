import json, re, sys, math, random, html
from collections import Counter
sys.path.insert(0,'')
random.seed(7)
pages=json.load(open(sys.argv[1]))
def vsec(code):
    return [w for p in pages if p['meta'].get('I')==code for l in p['lines'] if l['loc'].startswith('P') for w in l['words'] if '?' not in w and '*' not in w]
def clean_wiki(t):
    t=re.sub(r'\{\{[^}]*\}\}|<[^>]+>|\[\[[^\]|]*\||==+[^=]+==+','',t); return re.findall(r'[a-z]+',t.lower())
def clean_html(t):
    t=html.unescape(re.sub(r'<[^>]+>',' ',t)); return re.findall(r'[a-z]+',t.lower())
macer=clean_wiki(open(sys.argv[2]).read()); api=clean_html(open(sys.argv[3],errors='ignore').read())
caes=open(sys.argv[4]).read().split()
S1=['','o','qo','y','d','s','ch','sh'];S2=['','k','t','ke','te','kee','ee','e','cth','ckh','p','l','a','cho','che','f'];S2b=['','o','e','a']
S3=['y','dy','ol','ar','aiin','ain','al','or','edy','ey','am','r','iin','s','l','in']
def code(k):
    d3=k%16;k//=16;d2=k%16;k//=16;db=k%4;k//=4;return S1[k%8]+S2[d2]+S2b[db]+S3[d3]
def syl(w):
    p=re.findall(r'[^aeiouy]*(?:ae|au|oe|[aeiouy])',w)
    if not p: return [w]
    p[-1]+=w[len(''.join(p)):]; return p
def enc(words,split,N):
    u=[x for w in words for x in split(w)]; r={x:i for i,(x,_) in enumerate(Counter(u).most_common())}
    return [code(r[x]) for x in u][:N]
def fp(ws):
    c=Counter(ws); n=len(ws)
    reps=sum(1 for a,b in zip(ws,ws[1:]) if a==b)/n*1000
    near=sum(1 for a,b in zip(ws,ws[1:]) if a!=b and len(a)>3 and (a in b or b in a))/n*1000
    ttr=len(c)/n
    return len(c),ttr,reps,near
def row(name,ws): t,ttr,r,nr=fp(ws); print(f"  {name:44s} {len(ws):6d} {t:6d} {ttr:6.1%} {r:7.1f} {nr:9.1f}")
hdr=f"  {'текст':44s} {'слов':>6s} {'разн':>6s} {'доля':>6s} {'повт':>7s} {'почти-повт':>9s}"
H=vsec('H'); S=vsec('S')
for title,V,plain in [("ТРАВНИК",H,macer),("РЕЦЕПТЫ",S[:len(api)],api)]:
    N=min(len(V),len(plain)); V=V[:N]
    print(f"\n== {title} (по {N} слов)"); print(hdr)
    row("Войнич, раздел",V)
    row("латынь как есть",plain[:N])
    row("кодовая книга (слово→код)",enc(plain,lambda w:[w],N))
    row("слоговый код (слог→код)",enc(plain,syl,N))
    row("контроль: Цезарь, кодовая книга",enc(caes,lambda w:[w],N))
print("\n'почти-повт' = соседнее слово содержит предыдущее (qokedy qokeedy не считается; chol choly считается)")
print("\nсамые частые повторы подряд в Макере:",Counter(a for a,b in zip(macer,macer[1:]) if a==b).most_common(8))
print("самые частые повторы подряд в Апиции:",Counter(a for a,b in zip(api,api[1:]) if a==b).most_common(8))
print("самые частые повторы подряд в травнике Войнича:",Counter(a for a,b in zip(H,H[1:]) if a==b).most_common(8))
print("самые частые повторы подряд в рецептах Войнича:",Counter(a for a,b in zip(S,S[1:]) if a==b).most_common(8))
