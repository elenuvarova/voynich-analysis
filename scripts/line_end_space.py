"""Section 51. Is line-final -m an abbreviation to fit the line (depends on space) or a mark of the line end?

Manuscript: paragraph text of the ZL transcription parsed again with two marks pages.json lacks: paragraph end
(<$>) and a line interrupted by a drawing (<->); other replacements as in parse.py. Line length = number of glyphs.
Places: end of an ordinary line (the paragraph goes on); end of a short last line of a paragraph (<$>, not longer
than 0.6 of the previous line of the same paragraph); before a drawing (last word before <->); mid-line (not first,
not last, not next to <->). Choice: -m vs -r / -l, base = word without its last glyph, bases with 2+ variants and
50+ tokens (section 46). Rule: F, S, B, M = share of -m at ordinary line ends, short last lines, before a drawing,
mid-line. "abbreviation for space" if S <= F/2 and B >= F/2; "line-end mark" if S >= 0.75 F and B <= 2 M; else mixed;
30+ words in each place.
Calibration: five German manuscripts where the line-end abbreviation leans to the edge (section 48): share of the
abbreviation (inside the eligible bases where it occurs, section 49) at the end of full lines (>= 0.85 of the page
median, in graphemes) and short lines (<= 0.6 of the previous line). Valid if in 3 of 5 full >= 2 x short with 30+
short ends. The manuscript runs only with --real.
usage: python3 -I scripts/line_end_space.py [--real]"""
import os
import re
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_forms_de as LFD
import pagecov as pc
import period_ms as pm
import voy

SHORT, FULL = .6, .85
CALIB = [('ref-rub/F112', 'ē'), ('ref-mlu/F332', 'n̄'), ('ref-mlu/F133', 'n̄'), ('ref-mlu/F067', 'n̄'),
         ('ref-mlu/F283', 'n̄')]
MIN_N = 30
PLACES = [('F', 'конец обычной строки'), ('S', 'конец короткой последней строки абзаца'),
          ('X', 'конец другой последней строки абзаца'), ('B', 'перед рисунком'), ('M', 'середина строки')]


# ---------- manuscript ----------

def zl_lines(path='data/ZL3b-n.txt'):
    out, page, meta = [], None, {}
    for raw in open(path, encoding='latin-1'):
        raw = raw.rstrip('\n')
        if raw.startswith('#') or not raw.strip():
            continue
        m = re.match(r'^<(f\w+)>\s*<!(.*)>', raw)
        if m:
            page, meta = m.group(1), dict(re.findall(r'\$(\w)=(\w+)', m.group(2)))
            continue
        m = re.match(r'^<(f\w+)\.(\d+),(.)(\w+)>\s*(.*)$', raw)
        if not m or page is None or not m.group(4).startswith('P'):
            continue
        t = re.sub(r'<![^>]*>', '', m.group(5))
        par_end = '<$>' in t
        t = t.replace('<->', '|')
        t = re.sub(r'<[^>]*>', '', t)
        t = re.sub(r'\[([^:\]]*):[^\]]*\]', r'\1', t)
        t = re.sub(r"\{([^}]*)\}", lambda x: x.group(1).replace("'", ''), t)
        t = re.sub(r'@\d+;', '?', t)
        segs = [[w for w in re.split(r'[.,\s]+', s) if w] for s in t.split('|')]
        out.append(dict(page=page, hand=meta.get('H'), segs=segs, par_end=par_end,
                        length=sum(len(pc.glyphs(w)) for s in segs for w in s)))
    return out


def places(lines):
    """-> list of (word, place, hand)."""
    out, prev = [], None
    for l in lines:
        same_par = prev is not None and prev['page'] == l['page'] and not prev['par_end']
        segs = [s for s in l['segs']]
        flat = [w for s in segs for w in s]
        if flat:
            if l['par_end']:
                short = same_par and prev['length'] and l['length'] <= SHORT * prev['length']
                out.append((flat[-1], 'S' if short else 'X', l['hand']))
            else:
                out.append((flat[-1], 'F', l['hand']))
            for s in segs[:-1]:
                if s:
                    out.append((s[-1], 'B', l['hand']))
            for si, s in enumerate(segs):
                for i, w in enumerate(s):
                    first_line = si == 0 and i == 0
                    last_line = si == len(segs) - 1 and i == len(s) - 1
                    if not first_line and not last_line and not (i == 0 or i == len(s) - 1):
                        out.append((w, 'M', l['hand']))
        prev = l
    return out


def choice(w):
    if voy.bad(w):
        return None
    g = pc.glyphs(w)
    return (''.join(g[:-1]), g[-1]) if len(g) >= 2 and g[-1] in ('m', 'r', 'l') else None


def shares(P, ok, hand=None):
    c = defaultdict(Counter)
    for w, pl, h in P:
        if hand is not None and h != hand:
            continue
        r = choice(w)
        if r and r[0] in ok:
            c[pl][r[1]] += 1
    return {pl: (c[pl]['m'] / sum(c[pl].values()) if c[pl] else None, sum(c[pl].values())) for pl, _ in PLACES}


def verdict(s):
    if any(s[k][1] < MIN_N for k in 'FSBM'):
        return 'мало слов'
    F, S, B, M = (s[k][0] for k in 'FSBM')
    if S <= F / 2 and B >= F / 2:
        return 'как сокращение ради места'
    if S >= .75 * F and B <= 2 * M:
        return 'как знак конца строки'
    return 'смешанно'


def manuscript():
    L = zl_lines()
    P = places(L)
    var = defaultdict(Counter)
    for w, _, _ in [(w, None, None) for l in L for s in l['segs'] for w in s]:
        r = choice(w)
        if r:
            var[r[0]][r[1]] += 1
    ok = {b for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= 50}
    print(f'строк абзацного текста {len(L)}, концов абзаца {sum(l["par_end"] for l in L)}, '
          f'строк с разрывом рисунком {sum(len(l["segs"]) > 1 for l in L)}; основ {len(ok)}')
    rows = [('рукопись Войнича', None)] + [(f'писец {h}', h) for h in sorted({l['hand'] for l in L if l['hand']})]
    for label, h in rows:
        s = shares(P, ok, h)
        print(f'   {label:20s} ' + '; '.join(
            f'{k} {100 * s[k][0]:4.1f} % ({s[k][1]})' if s[k][0] is not None else f'{k} — (0)' for k, _ in PLACES) +
              f'  -> {verdict(s)}')


# ---------- German calibration ----------

def german(path, v):
    head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    nlines = Counter()
    for p in pages:
        for l in p['lines']:
            for ti in {ti for _, ti in l}:
                nlines[ti] += 1
    R = []
    for p in pages:
        lens = [sum(len(pm.graphemes(LFD.STRIP.sub('', unicodedata.normalize('NFC', u)))) for u, _ in l)
                for l in p['lines']]
        med = statistics.median([x for x in lens if x]) if any(lens) else 0
        for li, l in enumerate(p['lines']):
            if not l:
                continue
            status = ('short' if li > 0 and lens[li - 1] and lens[li] <= SHORT * lens[li - 1] else
                      'full' if lens[li] >= FULL * med else None)
            n = len(l)
            for k, (utf, ti) in enumerate(l):
                if nlines[ti] > 1 or len(annos[ti]) != 1:
                    continue
                _, lem, pos_, morph = annos[ti][0]
                form = LFD.STRIP.sub('', unicodedata.normalize('NFC', utf))
                g = pm.graphemes(form)
                if not lem or not g or not re.search(r'[^\W\d_]', form):
                    continue
                where = 'last' if k == n - 1 and n > 1 else 'mid' if 0 < k < n - 1 else None
                if where:
                    R.append(dict(base=f'{lem.lower()}|{pos_}|{morph}', end=g[-1], where=where, status=status))
    var = defaultdict(Counter)
    for r in R:
        var[r['base']][r['end']] += 1
    ok = {b for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= LFD.MIN_BASE and c[v]}
    c = defaultdict(Counter)
    for r in R:
        if r['base'] in ok:
            key = r['status'] if r['where'] == 'last' else 'mid' if r['where'] == 'mid' else None
            if key:
                c[key][r['end'] == v] += 1
    sh = {k: (c[k][True] / sum(c[k].values()) if c[k] else 0, sum(c[k].values())) for k in ('full', 'short', 'mid')}
    good = sh['short'][1] >= MIN_N and sh['full'][0] >= 2 * sh['short'][0]
    print(f'   {path} {v}: основ {len(ok)}; конец полной строки {100 * sh["full"][0]:4.1f} % ({sh["full"][1]}), '
          f'конец короткой {100 * sh["short"][0]:4.1f} % ({sh["short"][1]}), середина {100 * sh["mid"][0]:4.1f} % '
          f'({sh["mid"][1]})  -> {"видит нехватку места" if good else "не видит"}')
    return good, sh


def main():
    args = sys.argv[1:]
    print('== калибровка на немецких писцах: доля сокращения в основах, где оно есть')
    n = sum(german(p, v)[0] for p, v in CALIB)
    print(f'   калибровка: видит нехватку места у {n} из {len(CALIB)} -> {"годится" if n >= 3 else "НЕ ГОДИТСЯ"}')
    if '--real' in args:
        print('\n== рукопись: доля -m среди -m/-r/-l (F обычная строка, S короткая последняя строка абзаца, '
              'X другая последняя строка абзаца, B перед рисунком, M середина)')
        manuscript()


if __name__ == '__main__':
    main()
