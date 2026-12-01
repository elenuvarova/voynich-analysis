#!/usr/bin/env bash
# Downloads Finnish corpus from Leipzig Corpora Collection into data/agglut/.
# Third-party texts are not committed (data/ is in .gitignore).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/agglut

fetch_leipzig() {
  local k="$1" n="$2"
  mkdir -p "data/agglut/ex/$n"
  curl -fsSL -o "data/agglut/$n.tar.gz" "https://downloads.wortschatz-leipzig.de/corpora/$n.tar.gz"
  tar -xzf "data/agglut/$n.tar.gz" -C "data/agglut/ex/$n" --include='*sentences.txt'
  cut -f2 "$(find "data/agglut/ex/$n" -name '*sentences.txt' | head -1)" > "data/agglut/$k.txt"
}

fetch_leipzig fi fin_news_2020_10K
if [ "$(wc -w < data/agglut/fi.txt)" -lt 35000 ]; then
  fetch_leipzig fi fin_news_2020_30K
fi
