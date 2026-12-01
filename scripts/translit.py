import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import json, re, sys, math
from collections import Counter
pages=json.load(open(sys.argv[1]))
V=voy.words(pages)
N=len(V)
def load(path,pat):
    t=open(path,encoding='utf-8',errors='ignore').read().lower()
    t=re.sub(r'\[\[[^\]|]*\|','',t); t=re.sub(r'\{\{[^}]*\}\}|<[^>]+>','',t)
    return re.findall(pat,t)
ru=load(sys.argv[2],r'[а-яё]+')[:N]; cz=load(sys.argv[3],r'[a-záčďéěíňóřšťúůýž]+')
# 1. modern scholarly-ish (BGN-like)
M1=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',
 ['a','b','v','g','d','e','e','zh','z','i','y','k','l','m','n','o','p','r','s','t','u','f','kh','ts','ch','sh','shch','','y','','e','yu','ya']))
# 2. old Polish/Czech-style (as a 15th c. scribe might): sz, cz, rz, ie
M2=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',
 ['a','b','w','g','d','ie','io','rz','z','i','y','k','l','m','n','o','p','r','s','t','u','f','ch','c','cz','sz','szcz','','y','','e','iu','ia']))
def tr(ws,m): return [''.join(m.get(c,c) for c in w) for w in ws]
# 3. old Czech digraphic orthography (pre-Hus)
def oldcz(w):
    for a,b in [('ch','ch'),('č','cz'),('ř','rz'),('š','ss'),('ž','z'),('ě','ie'),('ň','n'),('ť','t'),('ď','d'),('ů','o'),('á','a'),('é','e'),('í','i'),('ó','o'),('ú','u'),('ý','y')]: w=w.replace(a,b)
    return w
def metr(ws):
    f=voy.fingerprint(ws)
    return len(set(''.join(ws))),f['h2'],f['mean'],f['sd'],f['locked']
print(f"{'текст':38s}{'букв':>5s}{'h2':>6s}{'ср.дл':>7s}{'σ':>6s}  привязанные")
rows=[('Войнич (EVA)',V),('русский кириллицей',ru),('русский латиницей (shch, zh, kh)',tr(ru,M1)),
      ('русский латиницей по-польски (sz, cz, rz)',tr(ru,M2)),('древнечешский в старой орфографии',[oldcz(w) for w in cz])]
for name,ws in rows:
    a,h,m,sd,l=metr(ws); print(f"{name:38s}{a:5d}{h:6.2f}{m:7.2f}{sd:6.2f}  {l}")
print("\nпример:", ' '.join(tr(ru[200:212],M1)))
print("пример:", ' '.join(tr(ru[200:212],M2)))
print("пример:", ' '.join(oldcz(w) for w in cz[3000:3012]))
