# Mechanism (enc arena, source hist:Secreta_Secretorum_LAT, medieval Latin): the text is written as a 15th-century
# scribe abbreviates it, then letters become EVA signs.
# 1) Proclitic words (et-like de/ad/ex/cum/per/con...) are glued to the next word as short prefixes (qok-, ok-, ot-, d-).
# 2) Frequent function words (et, in, est, quod) become short fixed forms in families of two one-edit variants
#    (qokedy/qokeedy, daiin/aiin ...); each page picks one family per word (page-local near-pairs, other pages differ).
# 3) Other words: ending (-orum -us -um -que -tur ...) -> one terminal sign of shape x+y (inflections are one-edit
#    neighbours); stem -> consonant skeleton whose length depends on source frequency (frequent words collapse to 1-2
#    consonants, rare words keep up to 6: heavy head, long tail of hapaxes); first consonant -> ch/sh/qok/o... unit
#    (word starts concentrate, low h2), later consonants -> single glyphs.
# 4) Scribe line rules, inside a line only: the final glyph is replaced by y/n chosen by the next word's initial
#    (sandhi -> junction information), a following word with the same first glyph sometimes copies the previous stem,
#    rare dittography; line-initial word sometimes takes a gallows prefix, line-final word sometimes ends in -m.
import random, re
END = [('orum','ly'),('arum','ly'),('ibus','ly'),('bus','ly'),('que','dy'),('tur','ry'),('mus','ly'),('tis','ry'),
 ('us','y'),('um','y'),('is','ry'),('am','y'),('em','ey'),('as','ny'),('os','ly'),('ae','y'),('at','dy'),('it','dy'),('ur','ry'),
 ('nt','dy'),('re','ry'),('i','y'),('e','oy'),('a','y'),('o','ly'),('s','ly'),('m','ey'),('t','dy')]
PRE = [('con','qok'),('com','qok'),('per','ch'),('pro','sh'),('pre','qot'),('sub','kt'),('ex','ke')]
SHORT = {'non':'daiin','sunt':'chedy','que':'dy','qui':'shedy','quia':'okeedy','vel':'aiin','hoc':'chey','si':'sain','ut':'okedy','ejus':'dar',
 'ergo':'shey','vero':'chol','sive':'chor','set':'shol','sicut':'cheol','sit':'dal','tunc':'chal','hec':'chy','nec':'dol','quam':'qokal','a':'ar','p':'or','te':'al','se':'ol','eo':'or','ea':'ar','sic':'dain','quo':'okal'}
VAR = {'et':[['qokedy','qokeedy'],['chol','choly'],['okar','okaar'],['shey','sheey'],['qotal','qotaal'],['ytor','ytoar'],['dolal','dolaal'],['sain','saiin'],['okol','okal']],
 'est':[['chedy','shedy'],['okchy','okshy'],['dolo','dalo'],['chor','chory'],['kaly','kaaly']],'in':[['daiin','aiin'],['sar','sor'],['ysal','ysol'],['dor','door'],['tchar','tchor']],
 'quod':[['qokain','qokaiin'],['yteor','yteer'],['opcho','opsho']]}
CLIT = {'de':'d','ad':'ok','ex':'ot','cum':'ok','ab':'ok','per':'ot','pro':'ot','sub':'ok','con':'qok','com':'qok'}
CON = {'t':'te','d':'de','k':'ke','c':'ke','g':'ke','p':'te','b':'te','f':'te','s':'she','r':'or','l':'ol','m':'on','n':'on','q':'qo','x':'ch','z':'ch','h':'','v':'o','j':'o','y':'o','w':'o'}
def parts(w,fr=9):
    w=re.sub('[^a-z]','',w.lower())
    if not w: return None
    if w in SHORT: return ('',SHORT[w],'')
    pre=''
    for p,c in PRE:
        if w.startswith(p) and len(w)>len(p)+2: pre=c;w=w[len(p):];break
    suf=''
    for s,c in END:
        if w.endswith(s) and len(w)>len(s)+1: suf=c;w=w[:-len(s)];break
    c=[x for x in w if x in CON]
    f=w[0] if w[0] in 'aeiou' else ''
    if True:
        c=[COARSE[x] if fr>=3 else x for x in c]
        k=1 if fr>=8 else 2 if fr>=3 else 3 if fr==2 else 6
        c=c if len(c)<=k else [c[0],c[1],c[-1]] if k==3 else [c[0],c[-1]] if k==2 else c[:1] if k==1 else c[:5]+[c[-1]]
        return (pre,''+''.join(FIRST[x]+('e' if (len(c)<=1 or FIRST[x]=='qok') and FIRST[x][-1] not in 'eo' else '') if i==0 else CON2.get(x,CON[x]) for i,x in enumerate(c)),suf)
    c=c if len(c)<=3 else [c[0],c[1],c[-1]]
    return (pre,('o' if f=='o' else 'a' if f else '')+''.join(CON[x] if i==0 else CON2.get(x,CON[x]) for i,x in enumerate(c)),suf)
FIRST={'t':'ch','d':'sh','k':'qok','c':'qok','g':'qok','p':'cht','b':'chp','f':'chk','s':'sh','r':'or','l':'ol','m':'on','n':'on','q':'qo','x':'shk','z':'shp','h':'sho','v':'o','j':'o','y':'o','w':'o'}
COARSE={'t':'t','d':'t','k':'k','c':'k','g':'k','p':'t','b':'t','f':'t','s':'s','x':'s','z':'s','r':'r','l':'l','m':'n','n':'n','q':'k','h':'s','v':'p','j':'k','y':'r','w':'p'}
CON2={'t':'t','d':'d','k':'k','c':'k','g':'k','p':'t','b':'t','f':'t','s':'s','r':'r','l':'l','m':'n','n':'n'}
GAL='ptkf'
SAND={'q':'y','c':'y','s':'n','k':'n','t':'n','o':'n','a':'n'}
def generate(shape,seed,read):
    rng=random.Random(seed)
    src=read('hist:Secreta_Secretorum_LAT')
    fq={}
    for w in src: fq[w.lower()]=fq.get(w.lower(),0)+1
    ws=[];cl=''
    for w in src:
        w=re.sub('[^a-z]','',w.lower())
        if w in VAR:
            ws.append(('',w,''));cl='';continue
        if w in CLIT:
            if len(cl)<1: cl=CLIT[w]
            continue
        q=parts(w,fq.get(w,0))
        if not q: continue
        ws.append((cl+q[0],q[1],q[2]));cl=''
    k=0;pages=[]
    for pg in shape:
        P=[]
        pv={a:b[rng.randrange(len(b))] for a,b in sorted(VAR.items())}
        for par in pg['pars']:
            L=[]
            for n in par:
                ps=[];prev_stem='z'
                for _ in range(n):
                    ps.append(ws[k%len(ws)]);k+=1
                line=[]
                for i,(pre,stem,suf) in enumerate(ps):
                    if i and stem and stem[0]==prev_stem[0] and rng.random()<.25: stem=prev_stem
                    if i and rng.random()<.006: stem=line[-1][1];suf=line[-1][2];pre=line[-1][0]
                    prev_stem=stem or 'z'
                    line.append([pre,stem,suf])
                out=[]
                for i,(pre,stem,suf) in enumerate(line):
                    w=pre+stem+suf or 'o'
                    if w in VAR: w=pv[w][rng.randrange(len(pv[w]))]
                    if i+1<n:
                        nx=(line[i+1][0]+line[i+1][1]+'o')
                        if w and rng.random()<.45: w=w[:-1]+SAND.get(nx[0],'y')
                    else:
                        if rng.random()<.05: w=w[:-1]+'m'
                    if i==0 and rng.random()<.08: w=GAL[hash_(stem)%4]+w
                    out.append(w)
                L.append(out)
            P.append(L)
        pages.append(P)
    return pages
def hash_(s):
    h=0
    for c in s: h=h*31+ord(c)
    return h
