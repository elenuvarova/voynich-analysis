#!/usr/bin/env python3
"""Independent sections 49–56 audit. Standard library; never reads scripts/.
Run: python3 -I recheck/recheck_49_56.py. Seeds and definitions below.
"""
from pathlib import Path
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib, json, math, random, re, statistics, sys, unicodedata as U
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SEED = 4956
N = 200
VERSE = 'F021 F240 F216 F306 F219 F024 F201 F069 F159 F045 F264 F309 F243'.split()
PROSE = 'F022 F067 F091 F092 F112 F115 F116 F133 F241 F283 F308 F332'.split()

def glyph(w):
    return tuple(re.findall(r'ckh|cth|cph|cfh|ch|sh|.', w))

def clean(w):
    return bool(w) and re.fullmatch("[a-z']+", w) is not None

def pages(name):
    return [[[w for w in l['words'] if clean(w)] for l in p['lines'] if l['loc'].startswith('P')] for p in json.loads((ROOT/name).read_text())]

def lifts(name):
    # Preserve unreadable tokens as barriers: never invent adjacency.
    pairs = [(a,b) for p in json.loads((ROOT/name).read_text()) for l in p['lines'] if l['loc'].startswith('P') for a,b in zip(l['words'],l['words'][1:]) if clean(a) and clean(b)]
    out=[]
    for ends,pattern in [('y',r'q'),('o',r'[ktpf](?:ch|sh)'),('sr',r'a')]:
        c=Counter((a[-1] in ends, bool(re.match(pattern,b))) for a,b in pairs)
        rates=[c[t,True]/sum(c[t,v] for v in [True,False]) for t in [True,False]]
        out.append(rates[0]/rates[1])
    print(name, 'pairs',len(pairs),'lifts',*[round(x,4) for x in out])

def letters(w):
    return ''.join(c for c in U.normalize('NFD',w.lower().replace('ſ','s')) if U.category(c).startswith('L'))

def graphemes(w):
    gs=[]
    for c in U.normalize('NFD',w):
        if U.category(c).startswith('L'): gs.append(c)
        elif U.category(c).startswith('M') and gs: gs[-1]+=c
    return tuple(gs)

def german(code, single=False):
    path=next((ROOT/'data/ref_de/ex/ReF-v1.0.2').rglob(code+'.xml'))
    r=ET.parse(path).getroot()
    ds=r.findall('./token/tok_dipl'); ix={d.get('id'):i for i,d in enumerate(ds)}
    lines=r.findall('./layoutinfo/line'); li={l.get('id'):i for i,l in enumerate(lines)}
    dline={}
    for i,l in enumerate(lines):
        ends=l.get('range').split('..'); a,b=ix[ends[0]],ix[ends[-1]]
        for j in range(a,b+1): dline[ds[j].get('id')]=i
    col=r.findall('./layoutinfo/column'); ci={c.get('id'):i for i,c in enumerate(col)}
    lpage={}
    for pi,p in enumerate(r.findall('./layoutinfo/page')):
        ends=p.get('range').split('..')
        for c in col[ci[ends[0]]:ci[ends[-1]]+1]:
            es=c.get('range').split('..')
            for i in range(li[es[0]],li[es[-1]]+1): lpage[i]=pi
    result=[[] for _ in lines]
    for t in r.findall('token'):
        dipl=t.findall('tok_dipl'); anno=t.findall('tok_anno')

        if single and (len(dipl)!=1 or len(anno)!=1): continue
        locs={dline.get(d.get('id')) for d in dipl}
        if len(locs)!=1 or None in locs: continue
        gs=graphemes(''.join(d.get('utf','') for d in dipl))
        if not gs: continue
        base=tuple(tuple(a.find(k).get('tag','') if a.find(k) is not None else '' for k in ('lemma','pos','morph')) for a in anno)
        result[next(iter(locs))].append((gs,base))
    pg=defaultdict(list)
    for i,line in enumerate(result): pg[lpage.get(i,-1)].append(line)
    return list(pg.values())

def edge_forms(pg,side,other_edge=False, diagnostic=False):
    bases=defaultdict(list)
    for page in pg:
        for line in page:
            for i,(g,b) in enumerate(line):
                if not b or any(not x[0] for x in b): continue
                edge=i==(0 if side==0 else len(line)-1)
                middle=0<i<len(line)-1
                bases[b].append((g[side],edge,middle or (other_edge and not edge)))
    bases={b:rows for b,rows in bases.items() if len(rows)>=20 and len({r[0] for r in rows})>=2}
    vals=sorted({v for rows in bases.values() for v,_,_ in rows})
    hits=[]
    for v in vals:
        selected=[rows for rows in bases.values() if any(x[0]==v for x in rows)]
        en=mn=ev=mv=nb=0
        for rows in selected:
            nb+=any(x==v and e for x,e,m in rows)
            for x,e,m in rows:
                en+=e; mn+=m; ev+=e and x==v; mv+=m and x==v
        if (diagnostic and v in ('ē','n̄','ō') and en and mn) or (en>=30 and mn and ev/en>=.15 and ev/en>=5*mv/mn and nb>=3):
            hits.append((U.normalize('NFC',v),round(100*ev/en,2),round(100*mv/mn,2),nb,en))
    return hits

def rhyme_raw(pg):
    cnt=[[0,0,0] for _ in range(3)]
    for page in pg:
        for k in (1,2,5,6,7,8,9,10):
            r=cnt[0 if k==1 else 1 if k==2 else 2]
            for a,b in zip(page,page[k:]):
                if len(a)<2 or len(b)<2: continue
                r[2]+=1
                for j in (0,1):
                    x,y=a[-1-j],b[-1-j]
                    r[j]+=len(x)>=2 and len(y)>=2 and x[-2:]==y[-2:]
    rates=[[(x/n if n else 0) for x in (a,b)] for a,b,n in cnt]
    return [100*(a-b-rates[2][0]+rates[2][1]) for a,b in rates[:2]],cnt

def rhyme(pg,label):
    obs,cnt=rhyme_raw(pg); rng=random.Random(SEED); null=[[],[]]
    for _ in range(N):
        sh=[rng.sample(p,len(p)) for p in pg]; val,_=rhyme_raw(sh)
        for j in (0,1): null[j].append(val[j])
    print('RHYME',label,'pairs',cnt[0][2], 'raw',*[round(v,3) for v in obs], 'excess',*[round(obs[j]-statistics.mean(null[j]),3) for j in (0,1)],'p',*[(1+sum(v>=obs[j] for v in null[j]))/(N+1) for j in (0,1)])

@lru_cache(maxsize=600000)
def similar(a,b):
    if min(len(a),len(b))<3 or abs(len(a)-len(b))>1: return False
    if len(a)==len(b): return sum(x!=y for x,y in zip(a,b))<=1
    if len(a)>len(b): a,b=b,a
    i=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),len(a))
    return a[i:]==b[i+1:]

def position_raw(pg,k=1,physical=False):
    same=other=ns=no=np=0
    for p in pg:
        for a,b in zip(p,p[k:]):
            if min(len(a),len(b))<5: continue
            np+=1
            for j in (1,2,-2,-3):
                same+=similar(a[j],b[j]); ns+=1
                # Compare selected positions 2 <-> 3 using the same edge anchor.
                # Alternative: all physical interior neighbors, including position 4.
                bj=j if j>=0 else len(b)+j
                qs=(bj-1,bj+1) if physical else ({1:2,2:1,-2:len(b)-3,-3:len(b)-2}[j],)
                for q in qs:
                    if 0<q<len(b)-1: other+=similar(a[j],b[q]); no+=1
    return 100*(same/ns-other/no),100*same/ns,100*other/no,np

def position(pg,label):
    obs=position_raw(pg); rng=random.Random(SEED); null=[]
    for _ in range(N):
        sh=[[l[:1]+rng.sample(l[1:-1],max(0,len(l)-2))+l[-1:] if len(l)>=2 else l[:] for l in p] for p in pg]
        null.append(position_raw(sh)[0])
    print('POSITION',label,'raw/same/other/pairs',obs,'excess',round(obs[0]-statistics.mean(null),4),'p',(1+sum(x>=obs[0] for x in null))/(N+1))

def mi(pairs):
    c=Counter(pairs); a=Counter(); b=Counter(); n=sum(c.values())
    for (x,y),v in c.items(): a[x]+=v; b[y]+=v
    return sum(v/n*math.log2(v*n/(a[x]*b[y])) for (x,y),v in c.items())

def profile(lines,label):
    words=[glyph(w) for l in lines for w in l]; c=Counter(words)
    # h2 uses EVA characters and a boundary at both ends of each word.
    # Lengths and rhyme instead use the explicitly defined EVA glyphs.
    bi=Counter(); first=Counter()
    for l in lines:
        for w in l:
            seq=' '+w+' '
            for a,b in zip(seq,seq[1:]): bi[a,b]+=1; first[a]+=1
    total=sum(bi.values()); h=-sum(v/total*math.log2(v/first[a]) for (a,b),v in bi.items())
    ls=lines
    def junction(ls): return mi((a[-1],b[0]) for l in ls for a,b in zip(l,l[1:]))
    obs=junction(ls); rng=random.Random(SEED); null=[junction([rng.sample(l,len(l)) for l in ls]) for _ in range(N)]
    print('PROFILE',label,'lines',len(lines),'tokens',len(words),'h2',round(h,5),'hapax%',round(100*sum(v==1 for v in c.values())/len(c),4),'length',round(statistics.mean(map(len,words)),4),'junction',round(obs-statistics.mean(null),6))

def raw_space():
    rows=[]
    for s in (ROOT/'data/ZL3b-n.txt').read_text().splitlines():
        m=re.match(r'^<(f\w+)\.(\d+),([^>]+)>\s*(.*)',s)
        if not m or not m[3][1:].startswith('P'): continue
        text=m[4]; end='<$>' in text; start='<%>' in text
        text=re.sub(r'<![^>]*>','',text)
        text=re.sub(r'\[([^:\]]*):[^\]]*\]',r'\1',text)
        text=text.replace('<->',' BREAK ')
        text=re.sub(r'<[^>]*>','',text)
        text=re.sub(r'@\d+;','?',text).translate(str.maketrans('','',"{}'!"))
        parts=re.split(r'[.,\s]+',text.replace('~',' '))
        words=[w if clean(w) else None for w in parts if w and w!='BREAK']
        before=[parts[i-1] for i,x in enumerate(parts) if x=='BREAK' and i]
        if words: rows.append((m[1],m[2],words,end,start,before))
    fam=defaultdict(Counter)
    for _,_,ws,_,_,_ in rows:
        for w in ws:
            if w and w[-1] in 'mrl': fam[w[:-1]][w[-1]]+=1
    good={b for b,c in fam.items() if b and sum(c.values())>=50 and len(c)>=2}
    counts=defaultdict(Counter); prev=None
    for pg,num,ws,end,start,before in rows:
        short=end and not start and prev and prev[0]==pg and not prev[3] and sum(len(glyph(w)) for w in ws if w)<=.6*sum(len(glyph(w)) for w in prev[2] if w)
        cat='F' if not end else 'S' if short else 'other_end'
        for c,w in [(cat,ws[-1])]+[('B',w) for w in before]:
            if w and clean(w) and w[-1] in 'mrl' and w[:-1] in good: counts[c][w[-1]]+=1
        prev=(pg,num,ws,end)
    print('SPACE rows/end/break/families',len(rows),sum(r[3] for r in rows),sum(bool(r[5]) for r in rows),len(good))
    for cat,c in counts.items(): print(cat,dict(c),'m%',round(100*c['m']/sum(c.values()),4))
    print('Unreadable physical line ends (do not promote previous word):',[(r[0]+'.'+r[1],r[2][-2:]) for r in rows if r[2][-1] is None][:8])

def main():
    sys.stdout.reconfigure(line_buffering=True)
    assert similar('abc','abc') and similar('abc','abxc') and not similar('abc','axd')
    assert abs(mi([('a','x'),('a','y'),('b','x'),('b','y')]))<1e-12
    assert abs(mi([('a','x'),('b','y')])-1)<1e-12
    print('Independent audit; seed',SEED,'permutations',N)
    for name in ('data/ZL3b-n.txt','data/pages.json','data/pages_rf.json','data/verse/dante.txt','data/naibbe/repo/encrypted/nathist_output_ciphertext.txt'):
        print('SHA256',name,hashlib.sha256((ROOT/name).read_bytes()).hexdigest())
    zl=pages('data/pages.json')
    print('ZL pages/lines/tokens',len(zl),sum(map(len,zl)),sum(len(l) for p in zl for l in p))
    for name in ('data/pages.json','data/pages_rf.json'): lifts(name)
    raw_space()
    totals=Counter()
    for code in VERSE+PROSE:
        pg=german(code); hits=[edge_forms(pg,s) for s in (0,-1)]
        alt=[edge_forms(pg,s,True) for s in (0,-1)]
        kind='verse' if code in VERSE else 'prose'
        for j in (0,1): totals[kind,j]+=bool(hits[j])
        print('FORMS',code, 'start/end',hits,'including opposite edge',alt)
        if code in ('F021','F216','F306','F024'):
            rhyme([[[tuple(letters(''.join(w))) for w,b in l] for l in p] for p in pg],code)
    print('FORMS TOTAL',dict(totals))
    for code in ('F112','F116','F133','F332'):
        print('FORMS DIAGNOSTIC',code,edge_forms(german(code),-1,diagnostic=True), 'single-dipl/single-anno sensitivity',edge_forms(german(code,single=True),-1))
    gp=[[[glyph(w) for w in l] for l in p] for p in zl]
    rhyme(gp,'ZL')
    dp=[]
    for line in (ROOT/'data/verse/dante.txt').read_text().splitlines():
        if line.startswith('=='): dp.append([])
        elif line.strip() and dp: dp[-1].append([tuple(letters(w)) for w in line.split() if letters(w)])
    rhyme(dp,'Dante unfiltered sensitivity')
    filtered=[]
    for line in (ROOT/'data/verse/dante.txt').read_text().splitlines():
        if line.startswith('=='): filtered.append([])
        elif line.strip() and filtered and not re.match(r'^[a-z]{2,3}:',line):
            filtered[-1].append([tuple(letters(w)) for w in line.split() if letters(w)])
    rhyme([p[1:] for p in filtered], 'Dante excluding introductory paragraph and interwiki links')
    position(zl,'ZL EVA characters'); print('POSITION glyph sensitivity raw',position_raw(gp)); print('POSITION physical-neighbor sensitivity raw',position_raw(zl,physical=True))
    rng=random.Random(SEED); copied=[[l[:] for l in p] for p in zl]
    vocab=sorted({w for p in zl for l in p for w in l}); neighbors={}
    injected=0
    for p in copied:
        for a,b in zip(p,p[1:]):
            if min(len(a),len(b))>=5 and rng.random()<.15:
                j=rng.choice((1,2,-2,-3)); w=a[j]
                if w not in neighbors: neighbors[w]=[v for v in vocab if v!=w and similar(w,v)]
                if neighbors[w]: b[j]=rng.choice(neighbors[w]); injected+=1
    print('Injected pairs',injected); position(copied,'15% one-word near-copy')
    profile([l for p in zl for l in p],'ZL')
    nb=[]
    for para in (ROOT/'data/naibbe/repo/encrypted/nathist_output_ciphertext.txt').read_text().splitlines():
        line=[]; size=0
        for w in para.split():
            if not clean(w): continue
            n=len(glyph(w))
            if line and size+n>39: nb.append(line); line=[]; size=0
            line.append(w); size+=n
        if line: nb.append(line)
    profile(nb,'Naibbe width39 glyphs without spaces')
    spaced=[]
    for para in (ROOT/'data/naibbe/repo/encrypted/nathist_output_ciphertext.txt').read_text().splitlines():
        line=[]; size=0
        for w in para.split():
            if not clean(w): continue
            n=len(glyph(w))
            if line and size+1+n>39: spaced.append(line); line=[]; size=0
            size+=n+bool(line); line.append(w)
        if line: spaced.append(line)
    profile(spaced,'Naibbe width39 including spaces sensitivity')
    for seed in (19,55,7):
        pos=ROOT/f'data/gibberish/timm_pos_4200_s{seed}.txt'
        if pos.exists():
            ls=[l.split() for l in pos.read_text().splitlines() if l.strip() and not l.startswith('#')]
            position([ls[i:i+29] for i in range(0,len(ls),29)],pos.name)
        else: print('MISSING',pos.name)
        path=ROOT/f'data/gibberish/timm_rules_s{seed}.txt'
        if path.exists(): profile([l.split() for l in path.read_text().splitlines() if l.strip()],path.name)
        else: print('MISSING',path.name)

if __name__=='__main__': main()
