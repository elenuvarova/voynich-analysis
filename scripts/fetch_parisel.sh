#!/bin/sh
# Section 90: Parisel 2026 (arXiv 2604.19762), "currier-signatures" support material.
# The repository has no licence, so it is not redistributed and its code is not run:
# scripts/parisel_sig.py reads from it only data (the folio map A/B, the published targets,
# his copy of RF1b-e) to check our own reimplementation against his published numbers.
set -e
cd "$(dirname "$0")/.."
if [ ! -d data/parisel/repo ]; then
  mkdir -p data/parisel
  git clone -q https://github.com/labyrinthinesecurity/currier-signatures data/parisel/repo
fi
git -C data/parisel/repo checkout -q 5d50101b57957bc7feaa002cec01d1ce5b2b11d9
echo "data/parisel/repo at $(git -C data/parisel/repo rev-parse --short HEAD)"
