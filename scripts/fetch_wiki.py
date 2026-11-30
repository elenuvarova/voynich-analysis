"""Fetch plain text of random Wikipedia articles (lead sections, 20 per request)."""
import json, sys, time, urllib.request, urllib.parse, urllib.error
lang, out, target = sys.argv[1], sys.argv[2], int(sys.argv[3])
UA={'User-Agent':'voynich-stats-script/1.0 (research; low volume)'}
def get(params):
    url=f"https://{lang}.wikipedia.org/w/api.php?"+urllib.parse.urlencode(params)
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            print(lang,'HTTP',e.code,file=sys.stderr,flush=True); time.sleep(5*(i+1))
        except Exception as e:
            print(lang,'ERR',e,file=sys.stderr,flush=True); time.sleep(5*(i+1))
    raise SystemExit(f'{lang}: giving up')
n=0; seen=set(); req=0
with open(out,'w',encoding='utf-8') as f:
    while n<target and req<400:
        d=get({'action':'query','generator':'random','grnnamespace':0,'grnlimit':20,'prop':'extracts','exintro':1,'explaintext':1,'exlimit':20,'format':'json'}); req+=1
        for pid,p in d.get('query',{}).get('pages',{}).items():
            if pid in seen or 'extract' not in p: continue
            seen.add(pid); f.write(p['extract']+'\n'); n+=len(p['extract'].split())
        f.flush(); time.sleep(1)
print(lang,n,'words',len(seen),'articles',req,'requests',flush=True)
