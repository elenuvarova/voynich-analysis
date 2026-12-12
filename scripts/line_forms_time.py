"""Section 131. Line-edge forms in German manuscripts before 1350 and after 1450, by the rule of section 49.

Sections 48, 49, 53 found that no German scribe of 1350-1500 marks both edges of the line (0 of 34), and 58b found
the same, descriptively, in 84 CATMuS manuscripts of 1300-1500. Section 130: this is the one main property that was
compared only with scribes of the period. Does 'no scribe marks both edges' hold at other times?

Texts (German manuscripts with real scribal lines, diplomatic transcription, lemma + POS + morphology):
  early  ReM 2.0 (Referenzkorpus Mittelhochdeutsch, CC BY-SA 4.0; scripts/fetch_rem.sh): every manuscript whose
         primary line reference is the manuscript line (header <reference> starting 'Handschrift' / 'Hs.'), dated
         up to 1350 (<time> 11..13 in any half, '13,2-14,1', '14,1'; '14', '14,1-14,2', '14,2' and undated left out)
  late1  ReF 1.0.2: manuscripts (medium Handschrift) of time 15,2 (1450-1500) not used in sections 32-53
  late2  ReF 1.0.2: manuscripts of time 16,1 (1500-1550); prints are left out
ReM stores the morphology in <infl>, ReF in <morph>; otherwise the CorA-XML is the same, so the ReF loader is
repeated with that one difference (load_cora), and the records are made exactly as line_forms_de.records.
Rule of section 49 unchanged (line_forms_de.find_in_bases: base = lemma|POS|morph, bases with 2+ values and 20+
tokens, value v at the edge in 3+ bases, 30+ edge words, E >= 15 %, E >= 5 M).
A manuscript is judged if each edge has 30+ words of eligible bases (line_forms_de.find, ne).
Gates (--gates; no line-edge verdict of a new manuscript is printed):
  G0 the loader reads ReM: lines and tokens match the raw counts of <line> and <tok_dipl> in three texts (ReM leaves
     the continuation of a word broken at the line end outside every line; it is given to the next line, so the
     broken word is dropped as in ReF); morphology present for 90 %+ of nouns, articles, pronouns and finite verbs
     (as in ReF; uninflected parts of speech have none in either corpus)
  G1 the loader repeats period_ms.load on all 33 ReF files of sections 48, 49, 53 (records identical), and the
     section 49 / 53 counts come out again (verse: start 11 of 13; both edges 0 of 34)
  G2 known answer on four new manuscripts (two early, one of each late period): a planted edge form is found at both
     edges, shuffled positions give nothing
  G3 at least 10 judged manuscripts in each period, else that period is 'undecided' whatever it shows
Rule (findings.md, section 131, written before --real): per period, 'holds' if no judged manuscript marks both
edges and 10+ are judged; 'does not hold' if one or more marks both; otherwise 'undecided'.
usage: python3 -I scripts/line_forms_time.py --gates | --real"""
import glob
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line_forms_de as LFD
import line_lists_de as LLD
import period_ms as pm

REM = 'data/rem/ex/ReM-v2.0_coraxml/cora-xml'
EARLY_TIMES = {'11', '11,1', '11,2', '11,2-12,1', '12', '12,1', '12,1-12,2', '12,2', '12,2-13,1', '13', '13,1',
               '13,1-13,2', '13,2', '13,2-14,1', '14,1'}
USED = set(pm.POOL) | set(LFD.VERSE) | set(LLD.LISTS) | {p for p, _ in pm.MAIN}
PERIODS = [('early', '1050–1350 (ReM)'), ('late1', '1450–1500 (ReF 15,2)'), ('late2', '1500–1550 (ReF 16,1)')]
MIN_JUDGED = 10
INFLECTING = {'NA', 'DDART', 'PPER', 'VVFIN', 'VAFIN', 'VMFIN'}  # nouns, articles, pronouns, finite verbs


def load_cora(path):
    """period_ms.load for both corpora: header as 'key: value' text (ReF) or as elements (ReM); morphology from
    <morph> or, if absent, <infl>."""
    root = ET.parse(path).getroot()
    hdr_el = root.find('header')
    head = dict(re.findall(r'^([\w-]+): (.*)$', hdr_el.text or '', re.M))
    for ch in hdr_el:
        head.setdefault(ch.tag, (ch.text or '').strip())
    order, tok_of, utf, annos = [], {}, {}, []
    for ti, t in enumerate(root.findall('token')):
        for d in t.findall('tok_dipl'):
            order.append(d.get('id')); tok_of[d.get('id')] = ti; utf[d.get('id')] = d.get('utf') or ''
        al = []
        for a in t.findall('tok_anno'):
            g = lambda k: (a.find(k).get('tag') if a.find(k) is not None else None)
            al.append((a.get('ascii') or '', g('lemma'), g('pos'), g('morph') if a.find('morph') is not None
                       else g('infl')))
        annos.append(al)
    idx = {d: i for i, d in enumerate(order)}
    lay = root.find('layoutinfo')
    lines = {l.get('id'): l.get('range') for l in lay.findall('line')}
    cols = {c.get('id'): c.get('range') for c in lay.findall('column')}
    line_ids, col_ids = list(lines), list(cols)
    pos_l = {x: i for i, x in enumerate(line_ids)}
    pos_c = {x: i for i, x in enumerate(col_ids)}
    # In ReM the continuation of a word broken at the line end (its 2nd/3rd tok_dipl) lies in no line range; it is
    # given to the start of the next line, so that the broken word sits on two lines and is dropped, as in ReF.
    span = {}
    for l, rng in lines.items():
        a, _, b = rng.partition('..')
        span[l] = [idx[a], idx[b or a]]
    gap = 0
    prev = None
    for l in sorted(span, key=lambda l: span[l][0]):
        if prev is not None and span[l][0] > span[prev][1] + 1:
            gap += span[l][0] - span[prev][1] - 1
            span[l][0] = span[prev][1] + 1
        prev = l
    head['_moved_dipl'] = gap
    head['_covered_dipl'] = len({i for a_, b_ in span.values() for i in range(a_, b_ + 1)})

    def expand(rng, pos, ids):
        a, _, b = rng.partition('..')
        b = b or a
        return ids[pos[a]:pos[b] + 1] if ids else []
    pages = []
    for p in lay.findall('page'):
        name = f"f{p.get('no')}{p.get('side') or ''}"
        pls = []
        for c in expand(p.get('range'), pos_c, col_ids):
            for l in expand(cols[c], pos_l, line_ids):
                pls.append([(utf[order[i]], tok_of[order[i]]) for i in range(span[l][0], span[l][1] + 1)])
        pages.append(dict(name=name, lines=pls))
    return head, pages, annos


def records_from(pages, annos):
    """line_forms_de.records, unchanged, on already loaded pages."""
    nlines = Counter()
    for p in pages:
        for l in p['lines']:
            for ti in {ti for _, ti in l}:
                nlines[ti] += 1
    out = []
    for p in pages:
        for l in p['lines']:
            if not l:
                continue
            first_split, last_split = nlines[l[0][1]] > 1, nlines[l[-1][1]] > 1
            n = len(l)
            for k, (utf, ti) in enumerate(l):
                if nlines[ti] > 1 or len(annos[ti]) != 1:
                    continue
                _, lem, pos_, morph = annos[ti][0]
                form = LFD.STRIP.sub('', unicodedata.normalize('NFC', utf))
                g = pm.graphemes(form)
                if not lem or not g or not re.search(r'[^\W\d_]', form):
                    continue
                where = ('first' if k == 0 and not first_split and n > 1 else
                         'last' if k == n - 1 and not last_split and n > 1 else
                         'mid' if 0 < k < n - 1 else None)
                if where:
                    out.append(dict(base=f'{lem.lower()}|{pos_}|{morph}', start=g[0], end=g[-1], where=where))
    return out


def ref_header(path):
    with open(os.path.join(pm.REF, path + '.xml'), encoding='utf-8') as fh:
        s = fh.read(8000)
    m = re.search(r'<header>(.*?)</header>', s, re.S)
    return dict(re.findall(r'^([\w-]+): (.*)$', m.group(1), re.M)) if m else {}


def selection():
    """-> {period: [(id, path, label, genre)]}; the choice uses headers only."""
    sel = {k: [] for k, _ in PERIODS}
    for f in sorted(glob.glob(os.path.join(REM, '*.xml'))):
        with open(f, encoding='utf-8') as fh:
            s = fh.read(12000)
        h = s[:s.find('</header>')]
        g = lambda k: ((re.search(f'<{k}>(.*?)</{k}>', h, re.S) or [None, ''])[1]).strip()
        if (re.match(r'\[?(Handschrift|Hs\.)', g('reference')) and g('medium') == 'Handschrift'
                and g('time') in EARLY_TIMES):
            name = os.path.basename(f)[:-4]
            sel['early'].append((name, f, f"{g('time')} {g('genre')} {g('title')[:34]}", g('genre')))
    for sub in ('ref-mlu', 'ref-rub'):
        for f in sorted(glob.glob(os.path.join(pm.REF, sub, '*.xml'))):
            path = f'{sub}/{os.path.basename(f)[:-4]}'
            h = ref_header(path)
            if h.get('medium') != 'Handschrift' or path in USED:
                continue
            key = {'15,2': 'late1', '16,1': 'late2'}.get(h.get('time'))
            if key:
                sel[key].append((path, f, f"{h.get('date', '')[:14]} {h.get('genre', '')} {h.get('text', '')[:30]}",
                                 h.get('genre', '')))
    return sel


def judged(R):
    ne = {k: LFD.find(R, k)[0] for k in ('start', 'end')}
    return ne['start'] >= LFD.MIN_EDGE and ne['end'] >= LFD.MIN_EDGE, ne


def report_stable(R, label):
    """line_forms_de.report_in_bases with ties broken by the value itself: find_in_bases orders rows by a set, so
    rows with equal E/M (often x inf) would print in a different order from run to run; the counts do not change."""
    res = {}
    for kind, name in (('start', 'начало'), ('end', 'конец')):
        rows, hits = LFD.find_in_bases(R, kind)
        key = lambda r: (-r[6] if r[4] >= .05 and r[3] >= LFD.MIN_EDGE else 0, r[0])
        rows, hits = sorted(rows, key=key), sorted(hits, key=key)
        top = [r for r in rows if r[4] >= .05 and r[3] >= LFD.MIN_EDGE][:3]
        print(f'   {label:40s} {name:6s}: ' + '; '.join(
            f'{v} осн {nb}/{nbe} край {E:.0%} ({ne}) серед {M:.1%} ×{x:.1f}' for v, nb, nbe, ne, E, M, x in top) +
              (f'  -> ФОРМА КРАЯ: {", ".join(r[0] for r in hits)}' if hits else ''))
        res[kind] = hits
    return res


def gates(sel, data):
    print('== G0: загрузчик читает ReM')
    ok0 = True
    for name in ('M010', 'M121Y', sel['early'][len(sel['early']) // 2][0]):
        f = os.path.join(REM, name + '.xml')
        raw = open(f, encoding='utf-8').read()
        head, pages, annos = load_cora(f)
        nl = sum(len(p['lines']) for p in pages)
        nt = head['_covered_dipl']
        infl = [a for al in annos for a in al if a[2] in INFLECTING]
        mo = sum(1 for a in infl if a[3] and a[3] not in ('--', '*')) / len(infl)
        R = records_from(pages, annos)
        good = nl == raw.count('<line ') and nt == raw.count('<tok_dipl ') and mo >= .9 and len(R) > 0
        ok0 &= good
        print(f'   {name}: строк {nl} (в файле {raw.count("<line ")}), единиц записи {nt} (в файле '
              f'{raw.count("<tok_dipl ")}; продолжений переноса отнесено к следующей строке {head["_moved_dipl"]}), '
              f'форма у {mo:.0%} слов изменяемых частей речи {"✓" if good else "✗"}')
    print(f'   G0 {"✓" if ok0 else "✗"}')

    print('\n== G1: на 33 рукописях ReF разделов 48, 49, 53 загрузчик повторяет period_ms.load')
    ref33 = sorted(set(pm.POOL) | set(LFD.VERSE) | set(LLD.LISTS))
    same, n = 0, Counter()
    for path in ref33:
        _, R0 = LFD.records(path)
        _, pages, annos = load_cora(os.path.join(pm.REF, path + '.xml'))
        R1 = records_from(pages, annos)
        same += R0 == R1
        rows = {k: LFD.find_in_bases(R1, k)[1] for k in ('start', 'end')}
        if path in LFD.VERSE:
            n['verse_start'] += bool(rows['start'])
        n['both'] += bool(rows['start'] and rows['end'])
    ok1 = same == len(ref33) and n['verse_start'] == 11 and n['both'] == 0
    print(f'   записи совпали у {same} из {len(ref33)}; стихи с формой начала {n["verse_start"]} из 13 (было 11); '
          f'с обоими краями {n["both"]} из {len(ref33)} (было 0) {"✓" if ok1 else "✗"}')

    print('\n== G2: известный ответ на четырёх новых рукописях')
    ok2 = True
    picks = [d for d in data['early'] if d[3]][:2] + [d for d in data['late1'] if d[3]][:1] + \
            [d for d in data['late2'] if d[3]][:1]
    for name, label, R, _, _, _ in picks:
        hp = {k: LFD.find_in_bases(LFD.planted(R), k)[1] for k in ('start', 'end')}
        hs = {k: LFD.find_in_bases(LFD.shuffled(R), k)[1] for k in ('start', 'end')}
        found = all(any(r[0] == '⁂' for r in hp[k]) for k in hp)
        none = not hs['start'] and not hs['end']
        ok2 &= found and none
        print(f'   {name:14s} заложено: начало {"найдено" if any(r[0] == "⁂" for r in hp["start"]) else "НЕТ"}, '
              f'конец {"найдено" if any(r[0] == "⁂" for r in hp["end"]) else "НЕТ"}; перемешано: '
              f'{"ничего" if none else "НАЙДЕНО"} {"✓" if found and none else "✗"}')
    print(f'   G2 {"✓" if ok2 else "✗"}')

    print('\n== G3: судимых рукописей по периодам (30+ слов подходящих основ на каждом краю)')
    for key, label in PERIODS:
        nj = sum(1 for d in data[key] if d[3])
        print(f'   {label:24s} отобрано {len(data[key]):3d}, судимых {nj:3d} {"✓" if nj >= MIN_JUDGED else "✗ (не решено)"}')
    return ok0 and ok1 and ok2


def real(data):
    print('\n== рукопись Войнича (как в разделах 48–49)')
    LFD.voynich()
    verdicts = {}
    for key, label in PERIODS:
        print(f'\n== {label}')
        n = Counter()
        both_list = []
        for name, lab, R, ok, ne, genre in data[key]:
            if not ok:
                continue
            res = report_stable(R, f'{name} {lab}'[:40])
            n['judged'] += 1
            n['start'] += bool(res['start']); n['end'] += bool(res['end'])
            verse = 'V' in genre
            n['verse'] += verse
            n['verse_start'] += verse and bool(res['start'])
            if res['start'] and res['end']:
                n['both'] += 1
                both_list.append(name)
        v = ('не держится' if n['both'] else 'держится' if n['judged'] >= MIN_JUDGED else 'не решено')
        verdicts[key] = v
        print(f'   судимых {n["judged"]}: с формой начала {n["start"]}, конца {n["end"]}, обоих {n["both"]}'
              f'{" (" + ", ".join(both_list) + ")" if both_list else ""}; стихов {n["verse"]}, из них с формой '
              f'начала {n["verse_start"]} -> {v}')
    print('\nИтог по правилу: ' + '; '.join(f'{label} — {verdicts[k]}' for k, label in PERIODS))


def main():
    args = sys.argv[1:]
    sel = selection()
    data = {}
    for key, _ in PERIODS:
        data[key] = []
        for name, f, label, genre in sel[key]:
            _, pages, annos = load_cora(f)
            R = records_from(pages, annos)
            ok, ne = judged(R)
            data[key].append((name, label, R, ok, ne, genre))
    if '--gates' in args or '--real' in args:
        good = gates(sel, data)
        if '--real' in args:
            if not good:
                print('\nворота не пройдены: основной прогон не делается')
                return
            real(data)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
