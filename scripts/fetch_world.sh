#!/usr/bin/env bash
# Section 132: manuscripts outside Europe with real scribal lines (into data/world/, not committed).
#   RASAM (Maghrebi Arabic manuscripts, BULAC, 1700-1899; Apache-2.0)   github.com/calfa-co/rasam-dataset
#   Jerusalem, St Mark's Monastery MS 36 (Syriac, 12th-14th c.; CC BY 4.0)   doi:10.5281/zenodo.18157525
#   Vienna, ONB Cod. Syr. 1 (Syriac, 1545; CC BY 4.0)   doi:10.5281/zenodo.14714089
#   Dead Sea Scrolls, ETCBC/dss Text-Fabric 1.9 (Abegg transcription; CC BY-NC 4.0, downloaded, not redistributed)
set -euo pipefail
W=data/world; mkdir -p "$W/rasam" "$W/syr36" "$W/syr1" "$W/dss"
UA="research-client"
get() { [ -s "$2" ] || curl -fsSL -A "$UA" -o "$2" "$1"; }
get https://github.com/calfa-co/rasam-dataset/archive/refs/heads/main.zip "$W/rasam/main.zip"
unzip -q -o "$W/rasam/main.zip" -d "$W/rasam"
get https://zenodo.org/api/records/18157525/files/alto.zip/content "$W/syr36/alto.zip"
unzip -q -o "$W/syr36/alto.zip" -d "$W/syr36"
get https://zenodo.org/api/records/14714089/files/page.zip/content "$W/syr1/page.zip"
unzip -q -o "$W/syr1/page.zip" -d "$W/syr1"
for f in otype oslots otext line fragment scroll biblical glyph lex morpho sp rec unc vac lang after; do
  get "https://raw.githubusercontent.com/ETCBC/dss/master/tf/1.9/$f.tf" "$W/dss/$f.tf"
done
ls "$W"/*
