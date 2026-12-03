#!/usr/bin/env bash
# Ensures Timm's self-citation generator jar and default conf.properties are in data/gibberish/timm_run/
# (same source as scripts/fetch_data.sh Section 38), then runs scripts/timm_full.py to generate and evaluate texts.
# Usage: bash scripts/fetch_timm_full.sh [args passed to scripts/timm_full.py]
set -euo pipefail
cd "$(dirname "$0")/.."

BASE="https://raw.githubusercontent.com/TorstenTimm/SelfCitationTextgenerator/master/executable"
mkdir -p data/gibberish/timm_run
for f in conf.properties text-generator.jar; do
  if [ ! -s "data/gibberish/timm_run/$f" ]; then
    curl -fsSL -o "data/gibberish/timm_run/$f" "$BASE/$f"
  fi
done

if command -v /opt/homebrew/opt/openjdk/bin/java >/dev/null 2>&1; then
  export PATH="/opt/homebrew/opt/openjdk/bin:$PATH"
fi

python3 -I scripts/timm_full.py "$@"
