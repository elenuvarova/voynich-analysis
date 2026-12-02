"""Herbal drawing features of Gheuens and Rapaport (2024) from the quire pages of voynich.nu (R. Zandbergen).
Reads saved pages data/vnu/qNN.html, writes data/drawings_gr.json: folio side -> sorted feature labels
(leading '! ' exception mark and '(tentative)' dropped; '(none)' = empty list). Only feature labels are kept.
usage: python3 -I scripts/fetch_drawings.py data/vnu data/drawings_gr.json"""
import glob
import html
import json
import re
import sys


def main(d, out_path):
    out = {}
    for f in sorted(glob.glob(d + '/q*.html')):
        t = open(f, encoding='latin-1').read()
        parts = re.split(r'jasondavies\.com/voynich/#(f\d+[rv]\d*)/', t)
        for i in range(1, len(parts), 2):
            m = re.search(r'Gheuens/Rapaport\):(.*?)</P>', parts[i + 1], re.S)
            if not m:
                continue
            fs = set()
            for line in m.group(1).split('<BR>'):
                s = html.unescape(re.sub(r'<[^>]+>', '', line)).strip()
                s = re.sub(r'\s*\(tentative\)', '', s.lstrip('! ').strip())
                if s and s != '(none)':
                    fs.add(s)
            out[parts[i]] = sorted(fs)
    json.dump(out, open(out_path, 'w'), ensure_ascii=False, indent=0)
    print(f'{len(out)} folio sides with a Gheuens/Rapaport line -> {out_path}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
