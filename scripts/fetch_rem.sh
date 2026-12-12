#!/usr/bin/env bash
# Section 131: Referenzkorpus Mittelhochdeutsch (ReM 2.0, 1050-1350; CC BY-SA 4.0), CorA-XML with pages, lines and
# lemma / POS / morphology, the same format as ReF. Roussel, Klein, Dipper, Wegera, Wich-Reif (2024), Zenodo 12825872.
set -euo pipefail
mkdir -p data/rem/ex
[ -f data/rem/ReM-v2.0_coraxml.zip ] || \
  curl -fsSL -A "research-client" -o data/rem/ReM-v2.0_coraxml.zip \
    "https://zenodo.org/api/records/12825872/files/ReM-v2.0_coraxml.zip/content"
echo "size check: $(wc -c < data/rem/ReM-v2.0_coraxml.zip) bytes (expected 110570602)"
unzip -q -o data/rem/ReM-v2.0_coraxml.zip -d data/rem/ex
