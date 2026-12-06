#!/usr/bin/env bash
# Section 66: Culpeper's Complete Herbal (1653) and Roget's Thesaurus (1911), Project Gutenberg (public domain).
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/philosophical
UA="voynich-stats-script/1.0 (research; low volume)"
curl -fsSL -A "$UA" -o data/philosophical/culpeper.txt https://www.gutenberg.org/cache/epub/49513/pg49513.txt
curl -fsSL -A "$UA" -o data/philosophical/roget.txt https://www.gutenberg.org/cache/epub/10681/pg10681.txt
