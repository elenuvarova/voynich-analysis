#!/usr/bin/env bash
# Downloads every corpus the analysis uses into data/. Third-party texts are not committed.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/ref data/slav data/herbal data/redup
UA="voynich-stats-script/1.0"
# Voynich: Zandbergen-Landini transliteration (IVTFF, EVA), v3b 13.05.2025
curl -sSL -o data/ZL3b-n.txt https://www.voynich.nu/data/ZL3b-n.txt
python3 -I scripts/parse.py data/ZL3b-n.txt data/pages.json
# Second reading for robustness checks: RF1b-e (reference transliteration, ZL + GC), same IVTFF format
curl -sSL -o data/RF1b-e.txt https://www.voynich.nu/data/RF1b-e.txt
python3 -I scripts/parse.py data/RF1b-e.txt data/pages_rf.json
# Latin: Caesar, De bello Gallico (The Latin Library)
: > data/ref/latin.html; for i in 1 2 3 4 5 6 7; do curl -sSL "https://www.thelatinlibrary.com/caesar/gall$i.shtml" >> data/ref/latin.html; done
python3 -I -c "import re,html;t=open('data/ref/latin.html',errors='ignore').read();t=html.unescape(re.sub(r'<[^>]+>',' ',t));t=re.sub(r'\[\d+\]',' ',t);open('data/ref/latin.words','w').write(' '.join(re.findall(r'[a-z]+',t.lower())))"
# Latin herbal: Odo of Meung ("Macer Floridus"), De viribus herbarum (la.wikisource)
curl -sS -A "$UA" -G https://la.wikisource.org/w/index.php --data-urlencode "title=De viribus herbarum" --data-urlencode action=raw -o data/herbal/macer.raw
# Latin recipes: Apicius, books 1-5 (The Latin Library)
: > data/herbal/apicius.raw; for i in 1 2 3 4 5; do curl -sS -A "$UA" "https://www.thelatinlibrary.com/apicius/apicius$i.shtml" >> data/herbal/apicius.raw; done
# Russian (Wikipedia) and Old Czech (Dalimil chronicle, cs.wikisource): see docs/methods.md, fetched ad hoc
# Reduplicating languages: Leipzig Corpora Collection (10K sentences each)
for c in id:ind_news_2020_10K ms:msa_newscrawl_2016_10K tl:tgl_news_2020_10K vi:vie_news_2020_10K tr:tur_news_2020_10K; do
  k=${c%%:*}; n=${c#*:}; mkdir -p data/redup/ex/$n
  curl -sSL -o data/redup/$n.tar.gz "https://downloads.wortschatz-leipzig.de/corpora/$n.tar.gz"
  tar -xzf data/redup/$n.tar.gz -C data/redup/ex/$n --include='*sentences.txt'
  cut -f2 "$(find data/redup/ex/$n -name '*sentences.txt' | head -1)" > data/redup/$k.txt
done
# Leipzig sentences come shuffled, so they say nothing about word order beyond one sentence.
# Continuous Malay: lead sections of random Malay Wikipedia articles (slow: ~1 request/s)
python3 -I scripts/fetch_wiki.py ms data/redup/ms_wiki.txt 45000
# Romance languages for test 13 (Cheshire): Leipzig, Wikipedia 2021, 10K sentences each
mkdir -p data/romance_lz
for c in it:ita_wikipedia_2021_10K ca:cat_wikipedia_2021_10K pt:por_wikipedia_2021_10K es:spa_wikipedia_2021_10K oc:oci_wikipedia_2021_10K; do
  k=${c%%:*}; n=${c#*:}; mkdir -p data/romance_lz/ex/$n
  curl -sSL -o data/romance_lz/$n.tar.gz "https://downloads.wortschatz-leipzig.de/corpora/$n.tar.gz"
  tar -xzf data/romance_lz/$n.tar.gz -C data/romance_lz/ex/$n --include='*sentences.txt'
  cut -f2 "$(find data/romance_lz/ex/$n -name '*sentences.txt' | head -1)" > data/romance_lz/$k.txt
done
