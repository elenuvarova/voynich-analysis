#!/usr/bin/env bash
# Section 64: texts of languages where the junction between words is written. Third-party texts are not committed.
#   Sanskrit — Ramayana from the Digital Corpus of Sanskrit (O. Hellwig), CoNLL-U: the edition's text with sandhi
#              ('# text =' lines, one per half-verse) and the unsandhied form of every word ('Unsandhied=').
#   Hebrew   — the Torah from the Westminster Leningrad Codex (Open Scriptures Hebrew Bible, OSIS XML), pointed.
#   Welsh    — cywyddau of Dafydd ap Gwilym and Iolo Goch (14th c.), O. M. Edwards's editions on cy.wikisource.
#   Welsh, Irish prose — Leipzig Corpora Collection, Wikipedia 2021, 10K sentences each.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/sandhi/dcs data/sandhi/wlc
UA="voynich-stats-script/1.0 (research; low volume)"

# Ramayana, the first 120 chapters in DCS order (Bala- and Ayodhyakanda); file names come from the GitHub API listing
python3 -I - <<'PY'
import json, os, time, urllib.parse, urllib.request
UA = {'User-Agent': 'voynich-stats-script/1.0 (research; low volume)'}
base = 'OliverHellwig/sanskrit/master/dcs/data/conllu/files/Rāmāyaṇa'
req = urllib.request.Request('https://api.github.com/repos/OliverHellwig/sanskrit/contents/dcs/data/conllu/files/'
                             + urllib.parse.quote('Rāmāyaṇa'), headers=UA)
names = sorted(x['name'] for x in json.load(urllib.request.urlopen(req, timeout=60)))[:120]
for i, n in enumerate(names):
    out = f'data/sandhi/dcs/{i:04d}.conllu'
    if os.path.exists(out): continue
    url = 'https://raw.githubusercontent.com/' + urllib.parse.quote(f'{base}/{n}')
    for k in range(5):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read(); break
        except Exception as e:
            print('retry', n, e); time.sleep(5 * (k + 1))
    else:
        raise SystemExit('giving up on ' + n)
    open(out, 'wb').write(data); time.sleep(.3)
print(len(names), 'Ramayana chapters')
PY

# The Torah, pointed (WLC 4.x, OSHB)
for b in Gen Exod Lev Num Deut; do
  curl -fsSL -A "$UA" -o data/sandhi/wlc/$b.xml "https://raw.githubusercontent.com/openscriptures/morphhb/master/wlc/$b.xml"
done

# Welsh verse, 14th century (rendered text of the transcluded scans)
python3 -I scripts/fetch_ws.py cy.wikisource.org "Gwaith Dafydd ap Gwilym/" data/sandhi/dafydd.txt
python3 -I scripts/fetch_ws.py cy.wikisource.org "Gwaith Iolo Goch/" data/sandhi/iolo.txt

# Welsh and Irish prose (Leipzig sentences come shuffled: only within-sentence pairs are used)
for c in cy:cym_wikipedia_2021_10K ga:gle_wikipedia_2021_10K; do
  k=${c%%:*}; n=${c#*:}; mkdir -p data/sandhi/ex/$n
  curl -sSL -o data/sandhi/$n.tar.gz "https://downloads.wortschatz-leipzig.de/corpora/$n.tar.gz"
  tar -xzf data/sandhi/$n.tar.gz -C data/sandhi/ex/$n --include='*sentences.txt'
  cut -f2 "$(find data/sandhi/ex/$n -name '*sentences.txt' | head -1)" > data/sandhi/$k.txt
done
