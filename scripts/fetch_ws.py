"""Fetch the rendered text of all Wikisource pages under a title prefix, one chapter per page.
Output: '\n==<title>==\n' followed by the page's text lines (verse lines stay lines), the format neighbors.macer reads.
usage: fetch_ws.py host 'Title prefix' out.txt [max_pages]"""
import html, json, re, sys, time, urllib.parse, urllib.request

host, prefix, out = sys.argv[1], sys.argv[2], sys.argv[3]
cap = int(sys.argv[4]) if len(sys.argv) > 4 else 500
UA = {'User-Agent': 'voynich-stats-script/1.0 (research; low volume)'}


def api(**p):
    p['format'] = 'json'
    url = f'https://{host}/w/api.php?' + urllib.parse.urlencode(p)
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print('retry', e, file=sys.stderr); time.sleep(5 * (i + 1))
    raise SystemExit('giving up')  # a failed chapter stops the run instead of being skipped silently


ROMAN = dict(I=1, V=5, X=10, L=50, C=100)
ORD = ['prima', 'seconda', 'terza', 'quarta', 'quinta', 'sesta', 'settima', 'ottava', 'nona', 'decima']


def key(t):
    """Sort chapters in reading order: Roman numerals and Italian ordinals become numbers."""
    out = []
    for part in t.split('/'):
        w = part.split()[-1] if part.split() else part
        if w and all(c in ROMAN for c in w):
            v = [ROMAN[c] for c in w]; out.append(sum(-a if a < b else a for a, b in zip(v, v[1:] + [0])))
        elif w.lower() in ORD: out.append(ORD.index(w.lower()) + 1)
        elif w in ('Proemio', 'Introduzione'): out.append(0)
        elif w == 'Conclusione': out.append(99)
        else: out.append(part)
    return [(0, x) if isinstance(x, int) else (1, x) for x in out]


titles, cont = [], {}
if prefix.startswith('links:'):  # 'links:Kişi:Ömer Seyfettin' = every main-namespace page linked from that author page
    while True:
        d = api(action='query', prop='links', titles=prefix[6:], plnamespace=0, pllimit=500, **cont)
        titles += [l['title'] for p in d['query']['pages'].values() for l in p.get('links', [])]
        if 'continue' not in d: break
        cont = {'plcontinue': d['continue']['plcontinue']}
while not prefix.startswith('links:'):
    d = api(action='query', list='prefixsearch', pssearch=prefix, pslimit=200, **cont)
    titles += [x['title'] for x in d['query']['prefixsearch']]
    if 'continue' not in d: break
    cont = {'psoffset': d['continue']['psoffset']}
titles = sorted(set(titles), key=key)[:cap]

# Wikitext in batches of 50 (one request); pages that only transclude scans (<pages index=...>) are rendered one by one.
raw = {}
for i in range(0, len(titles), 50):
    d = api(action='query', prop='revisions', rvprop='content', rvslots='main', titles='|'.join(titles[i:i + 50]))
    for p in d['query']['pages'].values():
        if 'revisions' in p: raw[p['title']] = p['revisions'][0]['slots']['main']['*']
    time.sleep(2)


def from_wikitext(w):
    w = re.sub(r'(?s)<ref[^>]*>.*?</ref>|<ref[^>]*/>', ' ', w)
    for _ in range(3): w = re.sub(r'\{\{[^{}]*\}\}', ' ', w)
    w = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', w)
    return html.unescape(re.sub(r"<[^>]+>|''+", ' ', w))


n = 0
with open(out, 'w', encoding='utf-8') as f:
    for t in titles:
        w = raw.get(t, '')
        if '<pages' not in w:
            txt = from_wikitext(w)
            ls = [re.sub(r'\s+', ' ', l).strip() for l in txt.split('\n')]
            ls = [l for l in ls if len(re.findall(r'[^\W\d_]+', l)) >= 2 and not l.startswith('=')]
            if len(ls) >= 3:
                f.write(f'\n=={t}==\n' + '\n'.join(ls) + '\n'); n += sum(len(l.split()) for l in ls)
            continue
        time.sleep(3)
        h = api(action='parse', page=t, prop='text', disablelimitreport=1)['parse']['text']['*']
        h = re.sub(r'(?s)<(style|script|table|sup)\b[^>]*>.*?</\1>', ' ', h)
        h = re.sub(r'(?s)<div class="[^"]*(?:noprint|ws-noexport)[^"]*"[^>]*>.*?</div>', ' ', h)
        h = re.sub(r'(?s)<span class="(?:numeroriga|pagenum|ws-pagenum)[^"]*"[^>]*>.*?</span>', ' ', h)
        h = re.sub(r'<br\s*/?>|</p>|</div>|</li>', '\n', h)
        txt = html.unescape(re.sub(r'<[^>]+>', '', h))
        ls = [re.sub(r'\s+', ' ', l).strip() for l in txt.split('\n')]
        ls = [l for l in ls if len(re.findall(r'[^\W\d_]+', l)) >= 2 and not l.startswith('=')]
        if len(ls) < 3: continue  # index pages
        f.write(f'\n=={t}==\n' + '\n'.join(ls) + '\n'); n += sum(len(l.split()) for l in ls)
        time.sleep(.5)
print(out, len(titles), 'pages', n, 'words')
