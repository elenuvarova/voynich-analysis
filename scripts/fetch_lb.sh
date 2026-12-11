#!/usr/bin/env bash
# Section 108: the corpus of Lindemann & Bowern (2020, arXiv 2010.14697), github.com/chirila/Voynich-public,
# commit decc4caa (pinned). The repository has no licence: its texts are only downloaded here, not committed, and its
# R code is not run (the measures are ours, as with Parisel in section 90).
#   Corpora/Wikipedia_texts/full/*   294 language samples (only the first 2 000 000 bytes of each: the measures use
#                                    the first 34 857 words, and the whole set is 761 MB)
#   Corpora/Historical_texts/*       22 historical texts, whole
#   Corpora/Voynich_texts/Maximal/Full Voynich Maximal Text, .../Minimal/Full Voynich Minimal Text, whole
#   Corpora/*_statistics.csv         their published measures (h2 of every text: gate G1)
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/lb/wiki data/lb/hist data/lb/voy
python3 -I - <<'PY'
import json, os, time, urllib.parse, urllib.request
SHA = 'decc4caaa6515b86e42a219d1da8d81114736f2e'
UA = {'User-Agent': 'voynich-stats-script/1.0 (research; low volume)'}
RAW = f'https://raw.githubusercontent.com/chirila/Voynich-public/{SHA}/'
CAP = 2_000_000
req = urllib.request.Request(f'https://api.github.com/repos/chirila/Voynich-public/git/trees/{SHA}?recursive=1',
                             headers=UA)
tree = json.load(urllib.request.urlopen(req))
assert not tree.get('truncated')
want = []
for e in tree['tree']:
    p = e['path']
    if e['type'] != 'blob' or p.endswith('.DS_Store'):
        continue
    if p.startswith('Corpora/Wikipedia_texts/full/'):
        want.append((p, 'data/lb/wiki/' + p.rsplit('/', 1)[1], e['size'] > CAP))
    elif p.startswith('Corpora/Historical_texts/'):
        want.append((p, 'data/lb/hist/' + p.rsplit('/', 1)[1], False))
    elif p in ('Corpora/Voynich_texts/Maximal/Full Voynich Maximal Text',
               'Corpora/Voynich_texts/Minimal/Full Voynich Minimal Text'):
        want.append((p, 'data/lb/voy/' + p.rsplit('/', 1)[1], False))
    elif p.startswith('Corpora/') and p.endswith('_statistics.csv'):
        want.append((p, 'data/lb/' + p.rsplit('/', 1)[1], False))
for p, out, cut in want:
    if os.path.exists(out):
        continue
    h = dict(UA)
    if cut:
        h['Range'] = f'bytes=0-{CAP - 1}'
    data = urllib.request.urlopen(urllib.request.Request(RAW + urllib.parse.quote(p), headers=h)).read()
    with open(out + '.part', 'wb') as f:
        f.write(data)
    os.replace(out + '.part', out)
    time.sleep(0.2)
print('files', len(want))
PY
