import re, sys, json
src, out = sys.argv[1], sys.argv[2]
pages=[]; cur=None
for line in open(src, encoding='latin-1'):
    line=line.rstrip('\n')
    if line.startswith('#') or not line.strip(): continue
    m=re.match(r'^<(f\w+)>\s*<!(.*)>',line)
    if m:
        meta=dict(re.findall(r'\$(\w)=(\w+)',m.group(2)))
        cur={'page':m.group(1),'meta':meta,'lines':[]}; pages.append(cur); continue
    m=re.match(r'^<(f\w+)\.(\d+),(.)(\w+)>\s*(.*)$',line)
    if not m or cur is None: continue
    loc=m.group(4); t=m.group(5)
    t=re.sub(r'<![^>]*>','',t)            # comments
    t=re.sub(r'<->',' . ',t)              # plant interruption
    t=re.sub(r'<[^>]*>','',t)             # other tags
    t=re.sub(r'\[([^:\]]*):[^\]]*\]',r'\1',t)  # alternatives: take first
    t=re.sub(r"\{([^}]*)\}",lambda x:x.group(1).replace("'",''),t)
    t=re.sub(r'@\d+;','?',t)
    words=[w for w in re.split(r'[.,\s]+',t) if w]
    # 'raw' keeps the separators: '.' = certain space, ',' = uncertain space (see scripts/voy.py)
    raw=re.sub(r'\s+','.',t.strip())
    cur['lines'].append({'loc':loc,'type':m.group(3),'words':words,'raw':raw})
json.dump(pages,open(out,'w'))
n=sum(len(l['words']) for p in pages for l in p['lines'])
print(len(pages),'pages',n,'tokens')
