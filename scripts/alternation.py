"""Alternation audit; standard library; python3 -I scripts/alternation.py.

Null A conditions on the first glyph and is intrinsically blind to most Q/C
alternation. Null B is the explicit empirical-weight extension of jt.redraw
used by word_order.redraw_control, not a claim of exact table preservation.
"""
import hashlib
import math
import os
import random
import statistics
import sys
from collections import Counter, defaultdict
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import junction_table as jt
import word_order as wo

PERM = 200
SEED = 81001


@lru_cache(None)
def cls(w):
    return None if w is None else 'Q' if w.startswith('qo') else 'C' if w.startswith(('ch', 'sh')) else 'X'


def shuffle(rows, rng):
    # Same within-line shuffle as voy.shuffled_within, with unreadable slots fixed.
    vals = voy.shuffled_within([[w for w in r['words'] if w] for r in rows], rng)
    out = []
    for r, ws in zip(rows, vals):
        it = iter(ws)
        out.append(dict(r, words=[next(it) if w else None for w in r['words']]))
    return out


def measures(rows, clean=False, raw=False):
    runs = windows = 0
    triples = Counter()
    for r in rows:
        ws = r['words']; cs = [cls(w) for w in ws]
        length = 0
        for i, c in enumerate(cs):
            good = (i > 0 and c in ('Q', 'C') and cs[i-1] in ('Q', 'C')
                    and c != cs[i-1] and (not clean or not wo.similar(ws[i-1], ws[i])))
            if good:
                length += 1
            else:
                runs += length >= 4
                windows += max(0, length-3)
                length = int(c in ('Q', 'C'))
            if i >= 2 and all(w is not None for w in ws[i-2:i+1]):
                a,b,d = ws[i-2:i+1]
                if not clean or not (wo.similar(a,b) or wo.similar(b,d) or wo.similar(a,d)):
                    triples[tuple(cs[i-2:i+1])] += 1
        runs += length >= 4
        windows += max(0, length-3)
    if raw:
        return runs, windows, triples
    return finish(runs, windows, triples)


def finish(runs, windows, triples):
    ab, bc, b = Counter(), Counter(), Counter()
    for (a,y,c), v in triples.items():
        ab[a,y] += v; bc[y,c] += v; b[y] += v
    n = sum(triples.values())
    info = sum(v/n * math.log2(v*b[y]/(ab[a,y]*bc[y,c])) for (a,y,c),v in triples.items()) if n else float('nan')
    return runs, windows, info, n


def batch(rows, subsets):
    """One traversal; fixed-size sufficient statistics for the three classes."""
    totals = {(name,f):[0]*29 for name,_ in subsets for f in (False,True)}
    membership = [[] for _ in rows]
    for name,ix in subsets:
        for i in ix: membership[i].append(name)
    code = {'Q':0,'C':1,'X':2,None:3}
    for li,r in enumerate(rows):
        ws = r['words']; cs = [code[cls(w)] for w in ws]
        counts = [[0]*29,[0]*29]
        lengths = [0,0]
        previous_similar = False
        for i,c in enumerate(cs):
            similar = bool(i and ws[i] and ws[i-1] and wo.similar(ws[i-1],ws[i]))
            alternating = i>0 and c<2 and cs[i-1]<2 and c!=cs[i-1]
            for f in (0,1):
                lengths[f] = lengths[f]+1 if alternating and not (f and similar) else int(c<2)
                counts[f][27] += lengths[f]==4
                counts[f][28] += lengths[f]>=4
            if i>=2 and c<3 and cs[i-1]<3 and cs[i-2]<3:
                index = cs[i-2]*9+cs[i-1]*3+c
                counts[0][index] += 1
                if not similar and not previous_similar and not wo.similar(ws[i-2],ws[i]):
                    counts[1][index] += 1
            previous_similar = similar
        for name in membership[li]:
            for f in (0,1):
                target = totals[name,bool(f)]
                for i,v in enumerate(counts[f]): target[i] += v
    result = {}
    for key,counts in totals.items():
        triples = Counter({(i//9,(i//3)%3,i%3):v for i,v in enumerate(counts[:27]) if v})
        result[key] = finish(counts[27],counts[28],triples)
    return result


class Redraw:
    """Fixed training source; stratified variant pools and junction weights."""
    def __init__(self, rows):
        self.source = rows
        strata = defaultdict(list)
        for r in rows:
            strata[r.get('section'), r.get('lang')].append(r)
        self.models = {}
        for key, rs in strata.items():
            table, starts = Counter(), Counter()
            for r in rs:
                for a,b in zip(r['words'], r['words'][1:]):
                    if a and b:
                        e,s = jt.edge(a,'glyph')[1], jt.edge(b,'glyph')[0]
                        table[e,s] += 1; starts[s] += 1
            pool = jt.pools(rs,'start')
            choices = {}
            for base,c in pool.items():
                vs = sorted(c)
                for e in sorted({e for e,s in table}):
                    weights = [c[w]*table[e,jt.edge(w,'glyph')[0]]/starts[jt.edge(w,'glyph')[0]]
                               if starts[jt.edge(w,'glyph')[0]] else 0 for w in vs]
                    if sum(weights):
                        choices[base,e] = vs, weights
            self.models[key] = choices

    def draw(self, rng):
        out = shuffle(self.source, rng)
        for r in out:
            model = self.models[r.get('section'),r.get('lang')]
            ws = r['words']
            for i in range(1,len(ws)):
                if not ws[i] or not ws[i-1]:
                    continue
                key = jt.family(ws[i],'start'),jt.edge(ws[i-1],'glyph')[1]
                if key in model:
                    vs,weights = model[key]
                    old = ws[i]
                    ws[i] = rng.choices(vs,weights)[0]
                    assert jt.edge(old,'glyph')[1] == jt.edge(ws[i],'glyph')[1]
        return out


def junctions(rows):
    return Counter((jt.edge(a,'glyph')[1],jt.edge(b,'glyph')[0])
                   for r in rows for a,b in zip(r['words'],r['words'][1:]) if a and b)


def summarize(obs, vals):
    if not math.isfinite(obs) or not all(math.isfinite(v) for v in vals):
        return (float('nan'),)*6
    mean = statistics.mean(vals); sd = statistics.pstdev(vals)
    delta = obs-mean
    return mean, sd, delta, obs/mean if mean else float('nan'), delta/sd if sd else float('nan'), (1+sum(v>=obs-1e-14 for v in vals))/(len(vals)+1)


def analyse(label, rows, groups=False, model=None):
    corpus = wo.Corpus(rows); cells = corpus.groups(1)
    model = model or Redraw(rows)
    subsets = [('all', list(range(len(rows))))]
    if groups:
        for key in ('section','lang'):
            for value in sorted({r[key] for r in rows if r[key] is not None}):
                subsets.append((f'{key}={value}',[i for i,r in enumerate(rows) if r[key]==value]))
        for value in ('A','B'):
            subsets.append((f'H/{value}',[i for i,r in enumerate(rows) if r['section']=='H' and r['lang']==value]))
    obs = batch(rows,subsets)
    movable = sum(len({cls(corpus.words[i]) for i in cell})>1 for cell in cells)
    print(f'CLASSES {label} '+ ' '.join(f'{c}={sum(cls(w)==c for w in corpus.words)}' for c in ('Q','C','X')))
    print(f'DATA {label} lines={len(rows)} words={sum(w is not None for w in corpus.words)} cells={len(cells)} class_variable_cells={movable}',flush=True)
    result = {}
    original_junctions = junctions(rows)
    slices = []
    offset = 0
    for r in rows:
        slices.append((offset,offset+len(r['words'])))
        offset += len(r['words'])
    for ni, null in enumerate(('shuffle','edges','redraw')):
        rng = random.Random(SEED+ni)
        samples = defaultdict(list)
        junction_mi = []
        for _ in range(PERM):
            if null == 'shuffle':
                rs = shuffle(rows,rng)
            elif null == 'edges':
                words = corpus.permute(cells,rng)
                rs = [dict(r,words=words[a:b]) for r,(a,b) in zip(rows,slices)]
                assert all(wo.boundary(a,1)==wo.boundary(b,1) if a else b is None
                           for a,b in zip(corpus.words,[w for r in rs for w in r['words']]))
                assert junctions(rs) == original_junctions
            else:
                rs = model.draw(rng)
            junction_mi.append(wo.mi(junctions(rs)))
            for key, value in batch(rs,subsets).items():
                samples[key].append(value)
        print(f'JUNCTION {label} {null} MI_obs={wo.mi(junctions(rows)):.8f} MI_null={statistics.mean(junction_mi):.8f} SD={statistics.pstdev(junction_mi):.8f}')
        for name,_ in subsets:
            for f in (False,True):
                o = obs[name,f]
                for m,metric in enumerate(('runs','windows4','CMI')):
                    v = summarize(o[m],[x[m] for x in samples[name,f]])
                    result[name,f,null,metric] = v
                    print(f'RES {label} {name} {"clean" if f else "all"} {null} {metric} '
                          f'obs={o[m]:.8f} mean={v[0]:.8f} sd={v[1]:.8f} delta={v[2]:+.8f} '
                          f'ratio={v[3]:.5f} z={v[4]:.3f} p={v[5]:.5f} triples={o[3]}')
    return result


def plant(rows,rng):
    out = []; selected = 0
    for r in rows:
        ws = r['words'][:]
        if rng.random()<.3:
            selected += 1
            # Reorder Q/C over their existing slots; X and gaps remain in place.
            pools = {c:[w for w in ws if cls(w)==c] for c in ('Q','C')}
            c = max(('Q','C'),key=lambda c:len(pools[c]))
            for i,w in enumerate(ws):
                if cls(w) not in pools:
                    continue
                if not pools[c]: c = 'C' if c=='Q' else 'Q'
                ws[i] = pools[c].pop()
                c = 'C' if c=='Q' else 'Q'
        out.append(dict(r,words=ws))
    print(f'PLANT probability=0.3 selected_lines={selected}')
    return out


def selftest():
    def row(ws): return [dict(page='p',words=ws,seps=['']+['.']*(len(ws)-1))]
    assert measures(row(['qoa','cha']*3))[:2] == (1,3)
    assert measures(row(['qoa','cha']*2+['x']+['qoa','cha']*2))[:2] == (2,2)
    assert measures(row(['qoa','cha',None,'qoa','cha']))[:2] == (0,0)
    assert measures(row(['qoa','cha']*3),True)[:2] == (1,3)
    assert measures(row(['qoa','cha']*3),True)[3] == 0
    assert math.isclose(measures(row(['qoa','cha','qoa'])+row(['x','cha','x']))[2],1.0)
    rows = row(['qoa','cha']*8)
    c = wo.Corpus(rows)
    for seed in range(20):
        changed = c.permute(c.groups(1),random.Random(seed))
        assert list(map(cls,changed)) == list(map(cls,c.words))
    for f in (False,True):
        left = batch(rows,[('all',[0])])['all',f]
        right = measures(rows,f)
        assert all(math.isclose(x,y,abs_tol=1e-12) or (math.isnan(x) and math.isnan(y)) for x,y in zip(left,right))
    rng = random.Random(81000)
    fixtures = [row([rng.choice(['qoa','qozzz','cha','shx','abc','abd',None]) for _ in range(12)])[0] for _ in range(30)]
    for f in (False,True):
        left = batch(fixtures,[('all',list(range(len(fixtures))))])['all',f]
        right = measures(fixtures,f)
        assert all(math.isclose(x,y,abs_tol=1e-12) or (math.isnan(x) and math.isnan(y)) for x,y in zip(left,right))
    print('SELFTEST passed; exact Q/C synthetic sequence invariant under edges: power impossible')


def main():
    print(f'CONFIG permutations={PERM} seed={SEED} controls_seeds=81101,81102,81103')
    print('METHOD P-lines; gaps fixed; maximal runs>=4; X breaks runs; CMI bits; clean triples exclude all three similar pairs; SD=population; z=nan when SD=0')
    selftest()
    data = []
    for label,path in (('ZL3b','data/pages.json'),('RF1b','data/pages_rf.json')):
        with open(path,'rb') as f: print('SHA256',path,hashlib.sha256(f.read()).hexdigest())
        data.append((label,voy.lines(voy.load(path),keep_bad=True)))
    rows = data[0][1]
    base = shuffle(rows,random.Random(81101))
    neg = analyse('control_shuffle',base)
    pos = analyse('control_planted',plant(base,random.Random(81102)))
    model = Redraw(rows)
    pure = analyse('control_junction',model.draw(random.Random(81103)),model=model)
    def z(r,null): return r['all',False,null,'runs'][4]
    print(f'CALIBRATION shuffle_z={z(neg,"shuffle"):.3f} planted_shuffle_z={z(pos,"shuffle"):.3f} '
          f'planted_edges_z={z(pos,"edges"):.3f} planted_redraw_z={z(pos,"redraw"):.3f} '
          f'junction_redraw_z={z(pure,"redraw"):.3f}')
    assert abs(z(neg,'shuffle'))<=3
    assert z(pos,'shuffle')>3 and z(pos,'redraw')>3
    assert abs(z(pure,'redraw'))<=3
    for f in (False,True):
        for metric in ('runs','windows4','CMI'):
            zn = neg['all',f,'shuffle',metric][4]
            zp = pos['all',f,'redraw',metric][4]
            zj = pure['all',f,'redraw',metric][4]
            print(f'CHECK filter={int(f)} metric={metric} shuffled_abs_z_le3={abs(zn)<=3} planted_redraw_z_gt3={zp>3} junction_abs_z_le3={abs(zj)<=3}')
    print('GATE usable shuffle/redraw run controls passed; edges power FAILED by construction; main descriptive only',flush=True)
    if '--calibrate' in sys.argv: return
    for label,rs in data: analyse(label,rs,groups=True)
    print('DONE; causal identification unavailable under fixed-edge null')


if __name__ == '__main__':
    main()
