#!/usr/bin/env bash
# Section 83: corpora of report G10. Third-party texts are not committed.
#   Greek  — Iliad, Perseus canonical-greekLit (CC BY-SA 4.0).
#   Pali   — Dhammapada, Theragatha, Therigatha, SuttaCentral bilara-data, branch 'published' (CC0).
#   Arabic — Quran, Tanzil 'simple', 'simple-plain', 'simple-clean' (CC BY 3.0; verbatim copies only).
#   Celtic — UD_Irish-IDT, UD_Welsh-CCG, UD_Scottish_Gaelic-ARCOSG (CC BY-SA), train/dev/test.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/g10/ud data/g10/pli
UA="voynich-stats-script/1.0 (research; low volume)"
G=https://raw.githubusercontent.com

curl -fsSL -A "$UA" -o data/g10/iliad.xml \
  $G/PerseusDL/canonical-greekLit/master/data/tlg0012/tlg001/tlg0012.tlg001.perseus-grc2.xml

for t in simple simple-plain simple-clean; do
  curl -fsSL -A "$UA" -o "data/g10/quran-$t.txt" \
    "https://tanzil.net/pub/download/index.php?marks=true&sajdah=true&rub=false&tatweel=true&quranType=$t&outType=txt-2&agree=true"
done

for f in UD_Irish-IDT/ga_idt UD_Welsh-CCG/cy_ccg UD_Scottish_Gaelic-ARCOSG/gd_arcosg; do
  for p in train dev test; do
    curl -fsSL -A "$UA" -o "data/g10/ud/$(basename $f)-ud-$p.conllu" "$G/UniversalDependencies/${f%%/*}/master/$(basename $f)-ud-$p.conllu"
  done
done

# Pali: file list from the GitHub tree of the 'published' branch
python3 -I - <<'PY'
import json, os, time, urllib.request
UA = {'User-Agent': 'voynich-stats-script/1.0 (research; low volume)'}
tree = json.load(urllib.request.urlopen(urllib.request.Request(
    'https://api.github.com/repos/suttacentral/bilara-data/git/trees/published?recursive=1', headers=UA), timeout=120))
paths = [t['path'] for t in tree['tree'] if t['type'] == 'blob' and
         any(t['path'].startswith(f'root/pli/ms/sutta/kn/{b}/') for b in ('dhp', 'thag', 'thig'))]
for p in paths:
    out = 'data/g10/pli/' + os.path.basename(p)
    if os.path.exists(out): continue
    for k in range(5):
        try:
            data = urllib.request.urlopen(urllib.request.Request(
                'https://raw.githubusercontent.com/suttacentral/bilara-data/published/' + p, headers=UA), timeout=60).read()
            break
        except Exception as e:
            print('retry', p, e); time.sleep(5 * (k + 1))
    else:
        raise SystemExit('giving up on ' + p)
    open(out, 'wb').write(data)
print(len(paths), 'Pali files')
PY
