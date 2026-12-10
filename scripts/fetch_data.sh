#!/usr/bin/env bash
# Downloads every corpus the analysis uses into data/. Third-party texts are not committed.
set -euo pipefail
# Timm's generator (section 38) needs a working Java; macOS ships a stub /usr/bin/java that only prints an error,
# and without this check the generator step was skipped silently and data/gibberish/timm_4200_s*.txt never appeared
java -version >/dev/null 2>&1 || { echo "No working Java: install one (brew install openjdk) and put its bin/ on PATH" >&2; exit 1; }
cd "$(dirname "$0")/.."; mkdir -p data/ref data/slav data/herbal data/redup
UA="voynich-stats-script/1.0"
# Voynich: Zandbergen-Landini transliteration (IVTFF, EVA), v3b 13.05.2025
curl -sSL -o data/ZL3b-n.txt https://www.voynich.nu/data/ZL3b-n.txt
python3 -I scripts/parse.py data/ZL3b-n.txt data/pages.json
# Second reading for robustness checks: RF1b-e (reference transliteration, ZL + GC), same IVTFF format
curl -sSL -o data/RF1b-e.txt https://www.voynich.nu/data/RF1b-e.txt
python3 -I scripts/parse.py data/RF1b-e.txt data/pages_rf.json
# Third, independent reading for section 104: Takahashi's transliteration IT2a-n (IVTFF 2.0, EVA)
curl -sSL -o data/IT2a-n.txt https://www.voynich.nu/data/IT2a-n.txt
python3 -I scripts/parse.py data/IT2a-n.txt data/pages_it.json
# Latin: Caesar, De bello Gallico (The Latin Library)
: > data/ref/latin.html; for i in 1 2 3 4 5 6 7; do curl -sSL "https://www.thelatinlibrary.com/caesar/gall$i.shtml" >> data/ref/latin.html; done
python3 -I -c "import re,html;t=open('data/ref/latin.html',errors='ignore').read();t=html.unescape(re.sub(r'<[^>]+>',' ',t));t=re.sub(r'\[\d+\]',' ',t);open('data/ref/latin.words','w').write(' '.join(re.findall(r'[a-z]+',t.lower())))"
# Latin herbal: Odo of Meung ("Macer Floridus"), De viribus herbarum (la.wikisource)
curl -sS -A "$UA" -G https://la.wikisource.org/w/index.php --data-urlencode "title=De viribus herbarum" --data-urlencode action=raw -o data/herbal/macer.raw
# Latin recipes: Apicius, books 1-5 (The Latin Library)
: > data/herbal/apicius.raw; for i in 1 2 3 4 5; do curl -sS -A "$UA" "https://www.thelatinlibrary.com/apicius/apicius$i.shtml" >> data/herbal/apicius.raw; done
# Russian (random Wikipedia lead sections) and Old Czech (Dalimil chronicle, cs.wikisource) for compare.py / translit.py
mkdir -p data/slav
python3 -I scripts/fetch_wiki.py ru data/slav/ru_wiki.txt 40000
python3 -I scripts/fetch_ws.py cs.wikisource.org "Rýmovaná kronika česká tak řečeného Dalimila" data/slav/dalimil.txt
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
# Part three (tests 19-20): Latin and Italian verse and prose
mkdir -p data/verse
: > data/verse/aeneid.html; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do curl -fsSL -A "$UA" "https://www.thelatinlibrary.com/vergil/aen$i.shtml" >> data/verse/aeneid.html; done
python3 -I - <<'PY'
import re, html
t = open('data/verse/aeneid.html', errors='ignore').read(); out = []
for i, book in enumerate(re.split(r'(?i)<title>', t)[1:], 1):
    b = re.sub(r'(?is)<head>.*?</head>|<title>.*?</title>', ' ', '<title>' + book)
    b = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)<br\s*/?>|</p>', '\n', b)))
    ls = [re.sub(r'\s+', ' ', l).strip() for l in b.split('\n')]
    out.append(f'\n==Aeneis {i}==\n' + '\n'.join(l for l in ls if len(re.findall(r'[a-zA-Z]+', l)) >= 3
                                               and 'Latin Library' not in l and 'Vergil' not in l and 'VERGILI' not in l) + '\n')
open('data/verse/aeneid.txt', 'w').write(''.join(out))
PY
# Dante (Inferno + Purgatorio) and Boccaccio (Decameron, first ~30 chapters) from it.wikisource; slow on purpose (rate limits)
python3 -I scripts/fetch_ws.py it.wikisource.org "Divina Commedia/Inferno/Canto" data/verse/dante.txt
python3 -I scripts/fetch_ws.py it.wikisource.org "Divina Commedia/Purgatorio/Canto" data/verse/dante_purg.txt
cat data/verse/dante_purg.txt >> data/verse/dante.txt && rm data/verse/dante_purg.txt
python3 -I scripts/fetch_ws.py it.wikisource.org "Decameron/" data/verse/decameron.txt 30
# Section 31: continuous Turkish prose, the stories of Ömer Seyfettin (1910s) from tr.wikisource
mkdir -p data/turkish
python3 -I scripts/fetch_ws.py tr.wikisource.org "links:Kişi:Ömer Seyfettin" data/turkish/seyfettin.txt
# Section 32: Referenzkorpus Fruehneuhochdeutsch (ReF 1.0.2, CC BY-SA 4.0), diplomatic transcriptions with pages and lines
mkdir -p data/ref_de/ex
curl -fsSL -o data/ref_de/ReF-v1.0.2.tar.gz "https://zenodo.org/api/records/5793616/files/ReF-v1.0.2.tar.gz/content"
tar xzf data/ref_de/ReF-v1.0.2.tar.gz -C data/ref_de/ex
# Part four (test 26): handwritten gibberish of Gaskell & Bowern 2022 (modified MIT, cite the paper) and the output of
# the self-citation generator of Timm & Schinner (MIT)
mkdir -p data/gibberish/ex
curl -fsSL -o data/gibberish/gibberish_transcriptions.zip https://raw.githubusercontent.com/danielgaskell/voynich/main/data/gibberish_transcriptions.zip
unzip -q -o data/gibberish/gibberish_transcriptions.zip -d data/gibberish/ex
curl -fsSL -o data/gibberish/timm_generated.txt https://raw.githubusercontent.com/TorstenTimm/SelfCitationTextgenerator/master/executable/generate/generated_text.txt
# Herbal drawing features (Gheuens/Rapaport 2024) from the voynich.nu quire pages, section 35
mkdir -p data/vnu; for q in 01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 17 19 20; do curl -sSL -o data/vnu/q$q.html "https://voynich.nu/q$q/index.html"; done
python3 -I scripts/fetch_drawings.py data/vnu data/drawings_gr.json
# Section 38: Timm's generator (needs Java: brew install openjdk), author's defaults, 4200 lines, seeds 19 55 7
mkdir -p data/gibberish/timm_run; for f in conf.properties text-generator.jar; do curl -fsSL -o data/gibberish/timm_run/$f "https://raw.githubusercontent.com/TorstenTimm/SelfCitationTextgenerator/master/executable/$f"; done
for s in 19 55 7; do d=data/gibberish/timm_run/s$s; mkdir -p $d/generate; cp data/gibberish/timm_run/text-generator.jar $d/
  sed -e 's/^text.lines_to_create=.*/text.lines_to_create=4200/' -e "s/^method.random.pseudo.seed=.*/method.random.pseudo.seed=$s/" data/gibberish/timm_run/conf.properties > $d/conf.properties
  (cd $d && java -jar text-generator.jar >/dev/null) && cp $d/generate/generated_text.txt data/gibberish/timm_4200_s$s.txt; done
# Sections 42, 43, 54 (and 56, 63, 65 through them): the same generator with one or two settings changed.
#   timm_sheet           text.lines_per_page=116 (the generator's "page" is a bifolium)                (42)
#   timm_sheet_statistic lines_per_page=116, method.canFollow=statistic                                  (43)
#   timm_sheet_voynich   lines_per_page=116, method.canFollow=voynich                                    (43, 56)
#   timm_pos             method.sourceChooser=position                                                   (54)
timm_variant() {  # name, sed expressions for conf.properties
  local name=$1; shift
  for s in 19 55 7; do d=data/gibberish/timm_run/$name-s$s; mkdir -p $d/generate; cp data/gibberish/timm_run/text-generator.jar $d/
    sed -e 's/^text.lines_to_create=.*/text.lines_to_create=4200/' -e "s/^method.random.pseudo.seed=.*/method.random.pseudo.seed=$s/" "$@" \
      data/gibberish/timm_run/conf.properties > $d/conf.properties
    (cd $d && java -jar text-generator.jar >/dev/null)
    cp $d/generate/generated_text.txt data/gibberish/${name}_4200_s$s.txt
  done
}
timm_variant timm_sheet           -e 's/^text.lines_per_page=.*/text.lines_per_page=116/'
timm_variant timm_sheet_statistic -e 's/^text.lines_per_page=.*/text.lines_per_page=116/' -e 's/^method.canFollow=.*/method.canFollow=statistic/'
timm_variant timm_sheet_voynich   -e 's/^text.lines_per_page=.*/text.lines_per_page=116/' -e 's/^method.canFollow=.*/method.canFollow=voynich/'
timm_variant timm_pos             -e 's/^method.sourceChooser=.*/method.sourceChooser=position/'
# Section 55: the Naibbe cipher of Greshko 2025 (modified MIT, cite the paper); the author's own ciphertext of Pliny,
# Natural History book 16, is used as is (the author's code is not run)
git clone -q https://github.com/greshko/naibbe-cipher data/naibbe/repo && git -C data/naibbe/repo checkout -q 5145f526b52741a6dca14201147f687e62c7162e
