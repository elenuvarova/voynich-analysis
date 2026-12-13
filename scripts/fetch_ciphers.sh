#!/usr/bin/env bash
# Fetch open early modern historical ciphertexts into data/ciphers/ (not tracked in git).
# Sources:
#   1. Copiale cipher (Knight, Megyesi, Schaefer 2011) — Stockholm University
#   2. Borg cipher (Vatican MSS Borg.lat.898; Aldarrab, Knight, Megyesi, Örneholm) — Stockholm University
#   3. Thomas Fossey veterinary notebook 1710-1716 (Beinecke GEN MSS VOL 855) — Harumi-Matsuba/fossey1710-public (CC BY 4.0)
#   4. Christoffer Sehested 1657 (Rigsarkivet Denmark, TKUA Kejseren 260651) — dbourdeau/cyphersolver (CC BY 4.0 / MIT)
#   5. Louis XIV / Louvois -> Catinat 1691 Grand Chiffre (Mémoires de Catinat 1819) — dbourdeau/cyphersolver (MIT)
#   6. Antoni Augustyn Deboli 1789 (AGAD Warszawa, Zbiór Popielów 17) — dbourdeau/cyphersolver (MIT)
#   7. Rufus King 1797-1803 (NARA RG 59, M30 rolls 4-8) — dbourdeau/cyphersolver (MIT)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="$ROOT/data/ciphers"

mkdir -p "$BASE/copiale" "$BASE/borg" "$BASE/fossey1710" \
         "$BASE/sehested1657" "$BASE/catinat1691" "$BASE/deboli1789" "$BASE/king1797"

fetch() {
  local url="$1"
  local dst="$2"
  if [ -s "$dst" ]; then
    echo "exists: $dst"
    return
  fi
  echo "fetch:  $dst"
  curl -fsSL "$url" -o "$dst"
}

# 1. Copiale cipher (Stockholm University)
fetch "https://www.su.se/download/18.4347052c19c47d1ff802df4/1771944422949/copiale-transcription%20(1).txt" \
      "$BASE/copiale/copiale-transcription.txt"
fetch "https://www.su.se/download/18.4347052c19c47d1ff802df0/1771943955387/copiale-deciphered.txt" \
      "$BASE/copiale/copiale-deciphered.txt"

# 2. Borg cipher (Stockholm University)
fetch "https://www.su.se/download/18.6856063019d24ef3ecb1117/1774944956220/transcription-0001r-0204v.txt" \
      "$BASE/borg/transcription-0001r-0204v.txt"
fetch "https://www.su.se/download/18.6856063019d24ef3ecb111e/1774945344171/corrected-Latin-translation.txt" \
      "$BASE/borg/corrected-Latin-translation.txt"

# 3. Thomas Fossey 1710-1716 (CC BY 4.0)
if [ ! -d "$BASE/fossey1710/data/transcription" ]; then
  fetch "https://github.com/Harumi-Matsuba/fossey1710-public/archive/refs/heads/main.tar.gz" \
        "$BASE/fossey1710/fossey1710-main.tar.gz"
  tar -xzf "$BASE/fossey1710/fossey1710-main.tar.gz" -C "$BASE/fossey1710" --strip-components=1
fi

# 4. Christoffer Sehested 1657 (CC BY 4.0 / MIT)
CS="https://raw.githubusercontent.com/dbourdeau/cyphersolver/main/targets"
fetch "$CS/sehested1657/transcription.txt" "$BASE/sehested1657/transcription.txt"
fetch "$CS/sehested1657/decryption.txt"    "$BASE/sehested1657/decryption.txt"
fetch "$CS/sehested1657/key.tsv"           "$BASE/sehested1657/key.tsv"

# 5. Louis XIV / Louvois -> Catinat 1691 (Grand Chiffre; MIT)
fetch "$CS/catinat1691/groups.json"        "$BASE/catinat1691/groups.json"

# 6. Antoni Augustyn Deboli 1789 (MIT)
for f in NOTES.md \
         align_c001_1789-01-06.txt align_c041_1789-05-01.txt align_c045_1789-05-12.txt \
         align_c101_1789-12-04.txt align_c102_1789-12-08.txt align_c103_1789-12-11.txt \
         align_c105_1789-12-15.txt align_c106_1789-12-18.txt align_c107_1789-12-22.txt \
         align_c108_1789-12-25.txt align_c109_1789-12-29.txt; do
  fetch "$CS/deboli1789/$f" "$BASE/deboli1789/$f"
done

# 7. Rufus King 1797-1803 (MIT)
fetch "$CS/king1797/corpus/interlined_spans.tsv" "$BASE/king1797/interlined_spans.tsv"
fetch "$CS/king1797/key.tsv"                     "$BASE/king1797/key.tsv"

echo "Done: all historical cipher files ready in $BASE"
