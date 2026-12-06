"""Section 68: the section 63 ladder (bans.py) with the steps in three orders; same shares, same split.
Run: python3 -I scripts/bans_order.py"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
import bans as B
pages=B.voynich()
alphabet=sorted({c for p in pages for l in p['lines'] for w in l for c in w})
even=pages[0::2]; odd=pages[1::2]
tm=B.Model(even[0::2],alphabet); lam=B.fit(tm.records(even[1::2]),tm.L0.p0,True)
m=B.Model(even,alphabet); recs=m.records(odd); p0=m.L0.p0
L2=lam['2']; L5=lam['5']
S=lambda L,t: sum(B.logp(r,L,t,p0) for r in recs)*B.DB/len(recs)
base=S({},'mix')
def show(name,steps):
    prev=base; out=[]
    for lab,L,t in steps:
        v=S(L,t); out.append((lab,v-prev)); prev=v
    tot=sum(x for _,x in out)
    print(name, ' '.join(f'{a}={x:+.3f}({100*x/tot:.0f}%)' for a,x in out), f'total={tot:+.3f}')
print('lambdas',L2,L5)
show('as 63        ',[('page',lam['1'],'mix'),('edit',L2,'mix'),('junction',L2,'J'),('edges',L2,'JE'),('bifolium',L5,'JE')])
show('junction 1st ',[('junction',{},'J'),('edges',{},'JE'),('page',lam['1'],'JE'),('edit',L2,'JE'),('bifolium',L5,'JE')])
show('junction last',[('page',lam['1'],'mix'),('edit',L2,'mix'),('bifolium',L5,'mix'),('junction',L5,'J'),('edges',L5,'JE')])
