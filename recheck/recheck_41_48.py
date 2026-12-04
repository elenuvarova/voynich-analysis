#!/usr/bin/env python3
"""Independent audit of findings 41, 44–48; Python stdlib only.
Run from anywhere: python3 -I recheck/recheck_41_48.py
No imports or reads from scripts/. Seed 4148; 200 conditional permutations.
"""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import json
import math
import random
import re
import statistics
import sys
import unicodedata as U
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SEED, N = 4148, 200
PROSE = 'F022 F067 F091 F092 F112 F115 F116 F133 F241 F283 F308 F332'.split()

def glyph(w):
    return tuple(re.findall(r'ckh|cth|cph|cfh|ch|sh|.', w))

def valid(w):
    return re.fullmatch('[a-z]+', w) is not None

def ivtff(name):
    pages = []
    for line in (ROOT / 'data' / name).read_text().splitlines():
        p = re.match(r'^<(f\w+)>', line)
        if p:
            pages.append(dict(page=p[1], meta=dict(re.findall(r'\$(\w)=(\S+)', line)), lines=[]))
        m = re.match(r'^<(f\w+)\.(\d+),([^>]+)>\s*(.*)', line)
        if not m or not m[3][1:].startswith('P'):
            continue
        s = re.sub(r'<![^>]*>', '', m[4])
        s = re.sub(r'\[([^:\]]*):[^\]]*\]', r'\1', s)
        s = s.replace('<->', '.')
        s = re.sub(r'<[^>]*>', '', s)
        s = re.sub(r'@\d+;', '?', s).translate(str.maketrans('', '', "{}'!"))
        words = [w for w in re.split(r'[.,\s~]+', s) if w]
        pages[-1]['lines'].append(dict(words=words, loc=m[3][1:], type=m[3][0], id=m[1]+'.'+m[2]))
    return pages

def records(pages, barrier=False, chars=False):
    out = []
    units = tuple if chars else glyph
    for p in pages:
        previous = None
        for line in p['lines']:
            if not line['loc'].startswith('P'): continue
            ws = [w if valid(w) else None for w in line['words']]
            if not barrier: ws = [w for w in ws if w]
            for i, w in enumerate(ws):
                if w is None: continue
                prev = ws[i-1] if i else None
                nex = ws[i+1] if i+1 < len(ws) else None
                out.append(dict(w=w, page=p['page'], layer=(p['meta'].get('I','?'),p['meta'].get('L','?')),
                    prev=prev or ('^' if i==0 else '?'), next=nex or ('$' if i==len(ws)-1 else '?'),
                    left=units(prev)[-1] if prev else ('^' if i==0 else '?'),
                    right=units(nex)[0] if nex else ('$' if i==len(ws)-1 else '?'),
                    first=i==0, last=i==len(ws)-1, cross=previous,
                    id=line.get('id',p['page'])))
            previous = ws[-1] if ws else None
    return out

def family(w, kind):
    if kind=='q': return w.removeprefix('q'), w
    if kind=='ch': return w.replace('sh','ch'), w
    if kind=='kt': return w.replace('t','k'), w
    if kind=='e': return re.sub('e+', 'e',w), w
    if kind in ('start','gallows'):
        signs='ydptk' if kind=='start' else 'ktpf'
        if w[0] in signs and w[1:].startswith(('ch','sh')): return w[1:],w[0]
        if w.startswith(('ch','sh')): return w,''
    if kind=='end' and w[-1] in 'mrl': return w[:-1],w[-1]
    if kind=='ao' and w[0] in 'ao': return w[1:],w[0]
    return None

def selected(rows, kind):
    counts=defaultdict(Counter)
    for r in rows:
        f=family(r['w'],kind)
        if f: counts[f[0]][f[1]]+=1
    good={b for b,c in counts.items() if b and sum(c.values())>=50 and len(c)>=2}
    return [dict(r,base=f[0],value=f[1]) for r in rows if (f:=family(r['w'],kind)) and f[0] in good]

def information(groups):
    total=sum(len(v) for v in groups)
    acc=0.
    for pairs in groups:
        n=len(pairs); joint=Counter(pairs); a=Counter(x for x,y in pairs); b=Counter(y for x,y in pairs)
        acc+=sum(c*math.log2(c*n/(a[x]*b[y])) for (x,y),c in joint.items())
    return acc/total if total else 0.

def test(rows, predictor, condition=lambda r:None, seed=SEED):
    cells=defaultdict(list)
    for r in rows: cells[r['base'],r['layer'],condition(r)].append((r['value'],predictor(r)))
    groups=list(cells.values()); obs=information(groups); rng=random.Random(seed)
    # Constant margins contribute exactly zero, even after permutation.
    active=[g for g in groups if len({x for x,y in g})>1 and len({y for x,y in g})>1]
    weight=sum(map(len,active))/max(1,len(rows)); null=[]
    for _ in range(N):
        shuffled=[]
        for g in active:
            ys=[y for x,y in g]; rng.shuffle(ys)
            shuffled.append(list(zip((x for x,y in g),ys)))
        null.append(information(shuffled)*weight)
    return dict(n=len(rows),raw=round(obs*1000,3),excess=round((obs-statistics.mean(null))*1000,3),
                p=round((1+sum(x>=obs-1e-14 for x in null))/(N+1),4),mcse=round(statistics.stdev(null)*1000/math.sqrt(N),3))

def shuffled_condition(rows,key):
    groups=defaultdict(list); out=[dict(r) for r in rows]; rng=random.Random(SEED+1)
    for i,r in enumerate(out): groups[r['base'],r['layer']].append(i)
    for ids in groups.values():
        vals=[key(out[i]) for i in ids]; rng.shuffle(vals)
        for i,v in zip(ids,vals): out[i]['shuffled']=v
    return out

def rate(rows, pred):
    n=len(rows); k=sum(pred(r) for r in rows)
    return f'{k}/{n}={100*k/n:.3f}%' if n else '0/0'

def joint(rows):
    for kind in ('q','ch','kt','e'):
        rs=selected(rows,kind)
        env=(lambda r:r['right']) if kind=='ch' else ((lambda r:(r['left'],r['right'])) if kind=='e' else (lambda r:r['left']))
        print('41',kind,'families',len({r['base'] for r in rs}))
        for label,x,z in [('env|page',env,lambda r:r['page']),('page|env',lambda r:r['page'],env)]:
            print(label,test(rs,x,z),'shuffled-condition',test(shuffled_condition(rs,z),x,lambda r:r['shuffled']))

def qrule(rows,label,permutations=True):
    rs=selected(rows,'q'); inside=[r for r in rs if not r['first'] and r['prev']!='?']
    cross=[dict(r,left=glyph(r['cross'])[-1]) for r in rs if r['first'] and r['cross'] and valid(r['cross'])]
    print('44',label,'all/interior/cross',len(rs),len(inside),len(cross))
    for end in 'ynlrso':
        print('q after',end,'inside',rate([r for r in inside if r['left']==end],lambda r:r['w'].startswith('q')),
              'cross',rate([r for r in cross if r['left']==end],lambda r:r['w'].startswith('q')))
    if not permutations: return
    for name,x,z in [('last|prevq',lambda r:r['left'],lambda r:r['prev'].startswith('q')),
                     ('prevq|last',lambda r:r['prev'].startswith('q'),lambda r:r['left']),
                     ('two|last',lambda r:glyph(r['prev'])[-2:],lambda r:r['left']),
                     ('word|last',lambda r:r['prev'],lambda r:r['left'])]:
        print(name,test(inside,x,z),'benchmark',test(shuffled_condition(inside,z),x,lambda r:r['shuffled']))
    print('cross',test(cross,lambda r:r['left']))

def edge_voy(rows):
    for kind,edge,neighbor in [('start','first','left'),('end','last','right')]:
        rs=selected(rows,kind); mid=[r for r in rs if not r['first'] and not r['last']]
        es=[r for r in rs if r[edge]]
        print('46',kind,'families',len({r['base'] for r in rs}),'middle/edge',len(mid),len(es),test(mid,lambda r:r[neighbor]))
        signs=['','y','d','p','t','k'] if kind=='start' else ['m','r','l']
        print('edge',[(s,rate(es,lambda r:r['value']==s)) for s in signs])
        print('middle',[(s,rate(mid,lambda r:r['value']==s)) for s in signs])
        for nb,n in sorted(Counter(r[neighbor] for r in mid).items()):
            if n>=30:
                group=[r for r in mid if r[neighbor]==nb]
                print('neighbor',nb,[(s,rate(group,lambda r:r['value']==s)) for s in signs])
        # Separate binary forms: significant choice among m/r/l is not evidence about m alone.
        for s in (['y','d'] if kind=='start' else ['m']):
            binary=[dict(r,value=r['value']==s) for r in mid]
            print('binary-neighbor',s,test(binary,lambda r:r[neighbor]))

def pair_table(rows,label):
    print('47',label,'family conditional rates and lift vs OTHER endings')
    for kind,form in [('q','q'),('gallows',''),('ao','a')]:
        # Section 47 excludes line-first before selecting frequent families.
        rs=selected([r for r in rows if not r['first'] and r['prev']!='?'],kind)
        positive=(lambda r:r['w'].startswith('q')) if kind=='q' else ((lambda r:bool(r['value'])) if kind=='gallows' else (lambda r:r['value']=='a'))
        total=sum(map(positive,rs))/len(rs)
        for end in 'ydolm nrs'.replace(' ',''):
            g=[r for r in rs if r['left']==end]; other=[r for r in rs if r['left']!=end]
            if not g: continue
            a=sum(map(positive,g))/len(g); b=sum(map(positive,other))/len(other)
            print(kind,end,rate(g,positive),'lift-other',round(a/b,4) if b else None,'lift-global',round(a/total,4))
    # A separate, unconditional adjacency statistic, explicitly a different denominator.
    for ends,pat in [('y',r'q'),('o',r'[ktpf](?:ch|sh)'),('r',r'a'),('s',r'a'),('d',r'a')]:
        rs=[r for r in rows if not r['first'] and r['prev']!='?']
        a=[r for r in rs if r['left'] in ends]; b=[r for r in rs if r['left'] not in ends]
        pred=lambda r:bool(re.match(pat,r['w']))
        print('all-pairs',ends,pat,rate(a,pred),'other',rate(b,pred),'lift',round((sum(map(pred,a))/len(a))/(sum(map(pred,b))/len(b)),4))

def dante():
    groups=defaultdict(Counter); examples=defaultdict(list); prev=None; intro=False
    for line in (ROOT/'data/verse/dante.txt').read_text().splitlines():
        s=line.strip().replace('’',"'").replace('‘',"'")
        if s.startswith('=='): prev=None; intro=True; continue
        if not s or re.match(r'^[a-z-]{2,12}:',s): continue
        if intro: intro=False; continue
        # Keep elided words intact, distinguish 'l from l'.
        tokens=list(re.finditer(r"'l\b|[A-Za-zÀ-ÿ]+(?:'[A-Za-zÀ-ÿ]*)?",s))
        if not tokens: continue
        for i,m in enumerate(tokens):
            form=m[0].lower()
            if form not in ('il','lo',"'l",'el'): continue
            if i==0:
                if not prev: continue
                last,punct=prev; cat='start '+('vowel' if last in 'aeiouàèéìòù' else 'consonant')+(' punct' if punct else ' bare')
            else:
                prior=tokens[i-1]; between=s[prior.end():m.start()]
                last=prior[0].rstrip("'")[-1].lower()
                cat='inside '+('punct' if re.search(r'[,;:.!?]',between) else ('vowel' if last in 'aeiouàèéìòù' else 'consonant'))
            groups[cat][form]+=1
            if len(examples[cat])<2: examples[cat].append(s)
        last=tokens[-1]; prev=(last[0].rstrip("'")[-1].lower(), bool(re.search(r'[,;:.!?]',s[last.end():])))
    for cat,c in sorted(groups.items()): print('45',cat,dict(c),'lo%',round(100*c['lo']/sum(c.values()),3),'examples',examples[cat])

def graphemes(s):
    gs=[]
    for c in U.normalize('NFD',s):
        if U.category(c).startswith('L'): gs.append(c)
        elif U.category(c).startswith('M') and gs: gs[-1]+=c
    return tuple(gs)

def german(code,mode='tuple',physical=False):
    path=next((ROOT/'data/ref_de/ex/ReF-v1.0.2').rglob(code+'.xml'))
    root=ET.parse(path).getroot(); ds=root.findall('./token/tok_dipl'); ix={d.get('id'):i for i,d in enumerate(ds)}
    lines=root.findall('./layoutinfo/line'); at={}
    for i,l in enumerate(lines):
        ends=l.get('range').split('..')
        for j in range(ix[ends[0]],ix[ends[-1]]+1): at[ds[j].get('id')]=i
    result=[[] for _ in lines]; excluded=0
    for t in root.findall('token'):
        dipl=t.findall('tok_dipl'); ann=t.findall('tok_anno'); locs={at.get(d.get('id')) for d in dipl}
        if None in locs or len(locs)!=1:
            excluded+=1
            if physical:
                for loc in sorted(x for x in locs if x is not None): result[loc].append(None)
            continue
        if mode=='single' and (len(dipl)!=1 or len(ann)!=1): continue
        g=graphemes(''.join(d.get('utf','') for d in dipl))
        if not g: continue
        base=tuple(tuple(a.find(k).get('tag','') if a.find(k) is not None else '' for k in ('lemma','pos','morph')) for a in ann)
        if mode=='first': base=base[:1]
        result[next(iter(locs))].append((g,base))
    return result,excluded

def german_forms(lines,side,restricted=False,opposite=False):
    by=defaultdict(list)
    for line in lines:
        for i,item in enumerate(line):
            if item is None: continue
            g,b=item
            if not b or any(not x[0] for x in b): continue
            e=i==(0 if side==0 else len(line)-1); m=(0<i<len(line)-1) or (opposite and not e)
            by[b].append((g[side],e,m))
    by={b:rs for b,rs in by.items() if len(rs)>=20 and len({r[0] for r in rs})>=2}
    vals=sorted({v for rs in by.values() for v,e,m in rs}); hits=[]; diagnostic=[]
    for v in vals:
        bs=[rs for rs in by.values() if not restricted or any(x==v for x,e,m in rs)]
        en=sum(e for rs in bs for x,e,m in rs); mn=sum(m for rs in bs for x,e,m in rs)
        ev=sum(e and x==v for rs in bs for x,e,m in rs); mv=sum(m and x==v for rs in bs for x,e,m in rs)
        if not en or not mn: continue
        E,M=ev/en,mv/mn; ratio=E/M if M else float('inf')
        rec=(U.normalize('NFC',v),len(bs),en,ev,round(100*E,3),round(100*M,3),round(ratio,3))
        if en>=30 and E>=.15 and E>=5*M: hits.append(rec)
        if v in ('n̄','ē','ō'): diagnostic.append(rec)
    return hits,diagnostic

def german_audit():
    totals=Counter()
    for code in PROSE:
        lines,excluded=german(code)
        path=next((ROOT/'data/ref_de/ex/ReF-v1.0.2').rglob(code+'.xml'))
        print('SHA256',code,hashlib.sha256(path.read_bytes()).hexdigest())
        print('48',code,'lines',len(lines),'cross-line exclusions',excluded)
        for side in (0,-1):
            for restricted in (False,True):
                hits,diag=german_forms(lines,side,restricted)
                totals[side,restricted]+=bool(hits)
                print('start' if side==0 else 'end','restricted' if restricted else 'original','hits',hits)
                if side==-1 and restricted: print('abbreviations',diag)
        for mode,physical,opposite in [('first',False,False),('single',False,False),('tuple',True,False),('tuple',False,True)]:
            alt,_=german(code,mode,physical)
            print('sensitivity',mode,'physical',physical,'opposite',opposite,
                  [german_forms(alt,side,True,opposite)[0] for side in (0,-1)])
    print('48 TOTAL',dict(totals))

def selftests():
    assert glyph('chcthsh')==('ch','cth','sh')
    assert graphemes('n̄,')==('n̄',)
    assert information([[('a',0),('a',1),('b',0),('b',1)]])==0
    assert information([[('a',0),('b',1)]])==1
    assert family('qokeedy','q')[0]=='okeedy'
    assert family('dchedy','start')==('chedy','d')
    assert family('chedy','start')==('chedy','')
    print('SELFTESTS passed')

def main():
    sys.stdout.reconfigure(line_buffering=True)
    print('Independent audit 41,44–48; seed',SEED,'permutations',N,'units: millibits; p add-one, one-sided')
    selftests()
    for name in ['data/ZL3b-n.txt','data/RF1b-e.txt','data/pages.json','data/verse/dante.txt']:
        print('SHA256',name,hashlib.sha256((ROOT/name).read_bytes()).hexdigest())
    pages=ivtff('ZL3b-n.txt'); rows=records(pages)
    cached=json.loads((ROOT/'data/pages.json').read_text()); cr=records(cached)
    print('ZL pages/lines/clean tokens',len(pages),sum(len(p['lines']) for p in pages),len(rows))
    a=Counter((r['page'],r['w']) for r in rows); b=Counter((r['page'],r['w']) for r in cr)
    print('raw vs pages.json token differences',sum((a-b).values()),sum((b-a).values()),'examples',list((a-b).items())[:8],list((b-a).items())[:8])
    joint(rows); qrule(rows,'ZL delete unreadable'); edge_voy(rows); pair_table(rows,'ZL')
    strict=records(pages,barrier=True)
    qrule(strict,'ZL barriers',False)
    print('41 character sensitivity')
    for kind in ('q','ch','kt','e'):
        rs=selected(records(pages,chars=True),kind)
        env=(lambda r:r['right']) if kind=='ch' else ((lambda r:(r['left'],r['right'])) if kind=='e' else (lambda r:r['left']))
        print(kind,test(rs,env,lambda r:r['page']),test(rs,lambda r:r['page'],env))
    rf=records(ivtff('RF1b-e.txt')); qrule(rf,'RF',False); pair_table(rf,'RF')
    dante(); german_audit()

if __name__=='__main__': main()
