"""Section 132. Line-level properties in manuscripts outside Europe, with real scribal lines.

Section 130: the line-edge result was compared only with Latin-script scribes; section 131: among German scribes it
belongs to 1350-1500, not to scribes in general. Here: manuscripts of other writing traditions.
Texts (scripts/fetch_world.sh -> data/world/):
  RASAM          Maghrebi Arabic manuscripts (BULAC, 1700-1899; Apache-2.0), PAGE XML; main-text regions only
                 ('text', 'MainZone'); one manuscript = one shelfmark of list-images.tsv; a page = one image
  Syriac 36      Jerusalem, St Mark's Monastery MS 36 (12th-14th c.; CC BY 4.0), ALTO; MainZone, DefaultLine
  Syriac 1       Vienna, ONB Cod. Syr. 1 (1545; CC BY 4.0), PAGE XML; MainZone, DefaultLine
  DSS            Dead Sea Scrolls, ETCBC/dss Text-Fabric 1.9 (Abegg; CC BY-NC 4.0, not redistributed); one manuscript
                 = one scroll; a 'page' = one fragment (column); a word is the scribe's word, the edition's words
                 joined up to the next space (feature 'after': the edition splits off w-, b-, l-, h-); its base is
                 the chain of lexeme|morphology of its parts; a word is intact if none of its signs is reconstructed
                 (rec); a line is used for the edges only if every word on it is intact
  control        the 12 German prose manuscripts of 1400-1450 (period_ms.POOL), real lines, diplomatic words; a word
                 broken by the line end is dropped
Measures, unchanged:
  1. line-edge forms, rule of section 49 (line_forms_de.find_in_bases). DSS has lexemes and morphology, so its base is
     lex|morpho, as the ReF lemma|POS|morph. Arabic and Syriac have no lemmas: the base without lemmas of section 58b
     (word without its first / last grapheme; line_forms_catmus.catmus_records), whose calibration against lemmas
     failed on ReF (8 of 33 verdicts differ). A manuscript is judged if each edge has 30+ words of eligible bases.
  2. the break of the junction at the line (section 77a rule R; a13_residual.measure): within = junction last sign ->
     first sign of the next word inside lines, over shuffling inside lines (naibbe.junction); across = the same from
     the last word of a line to the first word of the next line on the same page, over permuting within the page
     (sandhi.across). R = across / within. Signs are letters: combining marks (vowel points, seyame, shadda) are
     removed for this measure only. DSS: lines are cut at damaged words for 'within', and a line pair counts for
     'across' only if both boundary words are intact. Judged if within >= 0.03 bits and 300+ line pairs.
Gates (--gates): G0 loaders: pages, lines, words; 10 lines printed per source; G1 the manuscript repeats section 85
(R about 0.055) by this code, its lines re-broken inside each paragraph (sachek.reflow) give R > 0.15, and the copy of
sandhi.across used here gives the same number as sandhi.across; G2 shuffled positions give nothing in every source
with 30+ edge words at each edge; a planted form found at both edges is required of each manuscript (power, part of
'judged'; the first version made it a gate and two small Arabic manuscripts failed it at the end); G3 on DSS the base without lemmas gives the lemma verdicts in at least
90 % of judged scrolls (start and end separately), else measure 1 is description only for Arabic and Syriac.
Rule and expectations: findings.md, section 132, written before --real.
usage: python3 -I scripts/line_edges_world.py --gates | --real | --posthoc | --score"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import glob
import os
import math
import random
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import line_forms_catmus as LFC
import line_forms_de as LFD
import naibbe as NB
import period_ms as pm
import sachek as SK
import sandhi as sd
import voy

W = 'data/world'
MIN_W, MIN_PAIRS, R_MAX = 0.03, 300, 0.15
SEED_ACROSS = sd.SEED + 1
WORD = re.compile(r'[^\W\d_]', re.U)


def letters(w):
    return ''.join(c for c in unicodedata.normalize('NFD', w) if not unicodedata.combining(c) and WORD.match(c))


# ---------- loaders: -> {manuscript: [page = [line = [word, ...], ...], ...]} ----------

def _tag(e):
    return e.tag.rsplit('}', 1)[-1]


def _page_xml_lines(path, zones):
    root = ET.parse(path).getroot()
    out = []
    for reg in root.iter():
        if _tag(reg) != 'TextRegion':
            continue
        m = re.search(r'type:([\w:]+)', reg.get('custom') or '')
        if not m or m.group(1) not in zones:
            continue
        for tl in reg:
            if _tag(tl) != 'TextLine':
                continue
            lm = re.search(r'type:([\w:]+)', tl.get('custom') or '')
            if lm and lm.group(1) not in ('DefaultLine', 'default'):
                continue
            txt = None
            for ch in tl:
                if _tag(ch) == 'TextEquiv':
                    for u in ch:
                        if _tag(u) == 'Unicode':
                            txt = u.text or ''
            if txt is not None:
                out.append(unicodedata.normalize('NFC', txt).split())
    return out


def load_rasam():
    base = f'{W}/rasam/rasam-dataset-main'
    ms = defaultdict(list)
    for f in sorted(glob.glob(f'{base}/page/*/*.xml')):
        name = re.match(r'(.*)_\d+$', os.path.basename(f)[:-4]).group(1)
        ms[name.replace('BULAC_MS_ARA_', 'Ar ')].append(_page_xml_lines(f, {'text', 'MainZone'}))
    return dict(ms)


def load_syr1():
    pages = [_page_xml_lines(f, {'MainZone', 'MainZone-gold'}) for f in sorted(glob.glob(f'{W}/syr1/**/*.xml',
                                                                                           recursive=True))]
    return {'Syr Vienna 1': pages}


def load_syr36():
    pages = []
    for f in sorted(glob.glob(f'{W}/syr36/*.xml')):
        root = ET.parse(f).getroot()
        labels = {t.get('ID'): t.get('LABEL') for t in root.iter() if _tag(t) == 'OtherTag'}
        lines = []
        for blk in root.iter():
            if _tag(blk) != 'TextBlock' or labels.get(blk.get('TAGREFS'), '').split(':')[0] != 'MainZone':
                continue
            for tl in blk:
                if _tag(tl) != 'TextLine' or labels.get(tl.get('TAGREFS'), 'DefaultLine') != 'DefaultLine':
                    continue
                txt = ' '.join(s.get('CONTENT') or '' for s in tl if _tag(s) == 'String')
                lines.append(unicodedata.normalize('NFC', txt).split())
        pages.append(lines)
    return {'Syr Jerusalem 36': pages}


def _tf(name):
    """Text-Fabric feature file -> {node: value}; node lines: 'n<TAB>v', '<TAB>v' (next node), 'a-b<TAB>v'."""
    out, nxt, body = {}, 1, False
    with open(f'{W}/dss/{name}.tf', encoding='utf-8') as fh:
        for raw in fh:
            raw = raw.rstrip('\n')
            if not body:
                body = raw == ''
                continue
            k, _, v = raw.partition('\t')
            if not _:
                k, v = '', raw
            nodes = []
            if k:
                for part in k.split(','):
                    a, _, b = part.partition('-')
                    nodes += range(int(a), int(b or a) + 1)
            else:
                nodes = [nxt]
            for n in nodes:
                out[n] = v
            nxt = nodes[-1] + 1
    return out


def _slots(v):
    s = []
    for part in v.split(','):
        a, _, b = part.partition('-')
        s += range(int(a), int(b or a) + 1)
    return s


def load_dss(with_vac=False):
    """-> ({scroll: [fragment = [line = [(glyph, base, intact), ...]]]}, biblical scroll set); with_vac: also
    {scroll: [fragment = [line ends in unwritten space (vacat)]]} (for --posthoc only)."""
    otype = {}
    with open(f'{W}/dss/otype.tf', encoding='utf-8') as fh:
        body = False
        for raw in fh:
            raw = raw.rstrip('\n')
            if not body:
                body = raw == ''
                continue
            k, v = raw.split('\t')
            a, _, b = k.partition('-')
            otype[v] = (int(a), int(b or a))
    rec = _tf('rec')
    glyph, lex, morpho, scroll, bib = _tf('glyph'), _tf('lex'), _tf('morpho'), _tf('scroll'), _tf('biblical')
    oslots = {}
    with open(f'{W}/dss/oslots.tf', encoding='utf-8') as fh:
        body, nxt = False, otype['sign'][1] + 1
        for raw in fh:
            raw = raw.rstrip('\n')
            if not body:
                body = raw == ''
                continue
            k, tab, v = raw.partition('\t')
            if not tab:
                k, v = '', raw
            n = int(k) if k else nxt
            oslots[n] = v
            nxt = n + 1
    w0, w1 = otype['word']
    l0, l1 = otype['line']
    f0, f1 = otype['fragment']
    s0, s1 = otype['scroll']
    line_of_slot, frag_of_slot, scroll_of_slot = {}, {}, {}
    for a, b, store in ((l0, l1, line_of_slot), (f0, f1, frag_of_slot), (s0, s1, scroll_of_slot)):
        for n in range(a, b + 1):
            for s in _slots(oslots[n]):
                store[s] = n
    after = _tf('after')
    lines = defaultdict(list)
    cur = []   # parts of one scribal word: the edition splits off prefixes (w-, b-, l-, h-) without a space after them

    def flush():
        if not cur:
            return
        sl0 = cur[0][0]
        g = ''.join(x[1] for x in cur).replace('׳', '')
        if WORD.search(g):
            base = '+'.join(x[2] for x in cur)
            lines[(scroll_of_slot[sl0], frag_of_slot[sl0], line_of_slot[sl0])].append(
                (sl0, g, base, all(x[3] for x in cur) and '#' not in g))
        cur.clear()
    for n in sorted(range(w0, w1 + 1), key=lambda n: _slots(oslots[n])[0]):
        sl = _slots(oslots[n])
        if cur and line_of_slot[sl[0]] != line_of_slot[cur[0][0]]:
            flush()
        cur.append((sl[0], glyph.get(n, ''), f'{lex.get(n, "")}|{morpho.get(n, "")}',
                    not any(rec.get(s) == '1' for s in sl)))
        if after.get(n, '') != '':
            flush()
    flush()
    out = defaultdict(lambda: defaultdict(list))
    vend = defaultdict(lambda: defaultdict(list))
    vac = _tf('vac') if with_vac else {}
    for (sc, fr, ln), ws in sorted(lines.items(), key=lambda kv: min(x[0] for x in kv[1])):
        out[scroll[sc]][fr].append([(g, b, i) for _, g, b, i in sorted(ws)])
        if with_vac:
            last_word = max(x[0] for x in ws)
            vend[scroll[sc]][fr].append(any(vac.get(t) == '1' for t in _slots(oslots[ln]) if t > last_word))
    bibl = {scroll[n] for n in range(s0, s1 + 1) if bib.get(n) in ('1', '2')}
    res = {sc: list(frs.values()) for sc, frs in out.items()}
    if with_vac:
        return res, bibl, {sc: list(frs.values()) for sc, frs in vend.items()}
    return res, bibl


def load_control():
    out = {}
    for path in pm.POOL:
        _, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
        nl = Counter(ti for p in pages for l in p['lines'] for ti in {ti for _, ti in l})
        out[path] = [[[LFD.STRIP.sub('', unicodedata.normalize('NFC', u)) for u, ti in l if nl[ti] == 1]
                      for l in p['lines']] for p in pages]
    return out


# ---------- measure 1: line-edge forms ----------

def lines_as_catmus(pages):
    return [dict(text=' '.join(l)) for pg in pages for l in pg if l]


def edges_nolemma(pages):
    Rs, Re, _, _ = LFC.catmus_records(lines_as_catmus(pages))
    return Rs, Re


def edges_dss_lemma(frags):
    out = []
    for fr in frags:
        for l in fr:
            if len(l) < 2 or not all(i for _, _, i in l):
                continue
            n = len(l)
            for k, (g, base, _) in enumerate(l):
                gr = pm.graphemes(LFD.STRIP.sub('', g))
                if not gr:
                    continue
                where = 'first' if k == 0 else 'last' if k == n - 1 else 'mid'
                out.append(dict(base=base, start=gr[0], end=gr[-1], where=where))
    return out


def dss_pages(frags):
    """Intact lines only, as plain words (for the base without lemmas and for description)."""
    return [[[g for g, _, _ in l] for l in fr if len(l) >= 2 and all(i for _, _, i in l)] for fr in frags]


def judged(Rs, Re=None):
    """30+ edge words of eligible bases at each edge, and power: a form planted as in section 58b is found at both
    edges (a manuscript that cannot find a planted form cannot say 'no')."""
    Re = Rs if Re is None else Re
    if LFD.find(Rs, 'start')[0] < LFD.MIN_EDGE or LFD.find(Re, 'end')[0] < LFD.MIN_EDGE:
        return False
    return (any(r[0] == '⁂' for r in LFD.find_in_bases(LFC.planted_single(Rs, 'start'), 'start')[1]) and
            any(r[0] == '⁂' for r in LFD.find_in_bases(LFC.planted_single(Re, 'end'), 'end')[1]))


def verdict(Rs, Re=None):
    Re = Rs if Re is None else Re
    return {'start': LFD.find_in_bases(Rs, 'start')[1], 'end': LFD.find_in_bases(Re, 'end')[1]}


def show_edges(label, Rs, Re=None):
    Re = Rs if Re is None else Re
    res = {}
    for kind, R, name in (('start', Rs, 'начало'), ('end', Re, 'конец')):
        rows, hits = LFD.find_in_bases(R, kind)
        key = lambda r: (-r[6] if r[4] >= .05 and r[3] >= LFD.MIN_EDGE else 0, r[0])
        rows, hits = sorted(rows, key=key), sorted(hits, key=key)
        top = [r for r in rows if r[4] >= .05 and r[3] >= LFD.MIN_EDGE][:3]
        print(f'   {label:24s} {name:6s}: ' + '; '.join(
            f'{v} осн {nb}/{nbe} край {E:.0%} ({ne}) серед {M:.1%} ×{x:.1f}' for v, nb, nbe, ne, E, M, x in top) +
              (f'  -> ФОРМА КРАЯ: {", ".join(r[0] for r in hits)}' if hits else ''))
        res[kind] = hits
    return res


# ---------- measure 2: the junction across the line break ----------

def across(pairs_by_page, seed=SEED_ACROSS, n_perm=sd.NPERM):
    """sandhi.across on explicit pairs (last sign, first sign) grouped by page; pages with < 2 pairs dropped."""
    byc = [p for p in pairs_by_page if len(p) >= 2]
    obs = voy.mi([x for p in byc for x in p])
    rng = random.Random(seed)
    null = []
    for _ in range(n_perm):
        sh = []
        for p in byc:
            ys = [y for _, y in p]; rng.shuffle(ys); sh += [(x, y) for (x, _), y in zip(p, ys)]
        null.append(voy.mi(sh))
    return obs - sum(null) / n_perm, sum(map(len, byc))


def junction_text(pages, intact=None, skip_after=None, null_sd=False):
    """pages: [page = [line = [word]]]; intact: same shape of booleans (DSS) or None. -> dict(within, across, R, n).
    --posthoc only: skip_after [page = [line flag]] drops the pair after a flagged line; null_sd adds the spread of
    the 'across' null."""
    segs, pairs = [], []
    for pi, pg in enumerate(pages):
        pp = []
        L = [[letters(w) for w in l] for l in pg]
        I = intact[pi] if intact else [[True] * len(l) for l in pg]
        for l, ok in zip(L, I):
            cur = []
            for w, k in zip(l, ok):
                if w and k:
                    cur.append(w)
                else:
                    if len(cur) >= 2:
                        segs.append(cur)
                    cur = []
            if len(cur) >= 2:
                segs.append(cur)
        flags = skip_after[pi] if skip_after else [False] * len(pg)
        for (a, ia), (b, ib), f in zip(zip(L, I), list(zip(L, I))[1:], flags):
            if a and b and a[-1] and b[0] and ia[-1] and ib[0] and not f:
                pp.append((a[-1][-1], b[0][0]))
        pairs.append(pp)
    within = NB.junction(segs)
    acr, n = across(pairs)
    out = dict(within=within, across=acr, R=acr / within if within > 0 else float('nan'), n=n,
               words=sum(map(len, segs)))
    if null_sd:
        byc = [p for p in pairs if len(p) >= 2]
        rng = random.Random(SEED_ACROSS)
        null = []
        for _ in range(sd.NPERM):
            sh = []
            for p in byc:
                ys = [y for _, y in p]; rng.shuffle(ys); sh += [(x, y) for (x, _), y in zip(p, ys)]
            null.append(voy.mi(sh))
        mu = sum(null) / len(null)
        out['sd'] = (sum((x - mu) ** 2 for x in null) / len(null)) ** .5
    return out


def reflow_pages(pages, intact=None):
    """--posthoc: the words of each page as one stream, shifted by half a line and poured back into the same line
    lengths (sachek.reflow for pages)."""
    out, outi = [], []
    for pi, pg in enumerate(pages):
        I = intact[pi] if intact else [[True] * len(l) for l in pg]
        ws = [w for l in pg for w in l]
        iv = [k for l in I for k in l]
        lens = [len(l) for l in pg]
        sh = max(1, (lens[0] if lens else 2) // 2)
        ws, iv = ws[sh:] + ws[:sh], iv[sh:] + iv[:sh]
        nl, ni, k = [], [], 0
        for n_ in lens:
            nl.append(ws[k:k + n_]); ni.append(iv[k:k + n_]); k += n_
        out.append(nl); outi.append(ni)
    return out, outi


def join_score(inl, acr, reps=50, seed=7):
    """--score: mean junction weight log2(obs/exp) learned on half of the in-line pairs, scored on the other half
    and on the line joins, each minus its own shuffled pairing. -> (in line, across)."""
    rng = random.Random(seed)
    ri, ra = [], []
    for _ in range(reps):
        sh = inl[:]; rng.shuffle(sh); h = len(sh) // 2
        n = h; j = Counter(sh[:h]); x = Counter(a for a, _ in sh[:h]); y = Counter(b for _, b in sh[:h])
        w = lambda c: math.log2((j[c] + 1) / (x[c[0]] * y[c[1]] / n + 1))
        base = lambda P: sum(map(w, P)) / len(P)

        def null(P):
            ys = [b for _, b in P]; rng.shuffle(ys); return base(list(zip([a for a, _ in P], ys)))
        ri.append(base(sh[h:]) - null(sh[h:])); ra.append(base(acr) - null(acr))
    return sum(ri) / reps, sum(ra) / reps


def score_pairs(pages, intact=None, minlen=1):
    inl, acr = [], []
    for pi, pg in enumerate(pages):
        I = intact[pi] if intact else [[True] * len(l) for l in pg]
        L = [[(letters(w), k) for w, k in zip(l, i)] for l, i in zip(pg, I)]
        for a, b in zip(L, L[1:]):
            if a and b and a[-1][0] and b[0][0] and a[-1][1] and b[0][1] and min(len(a[-1][0]), len(b[0][0])) >= minlen:
                acr.append((a[-1][0][-1], b[0][0][0]))
        for l in L:
            for (w1, k1), (w2, k2) in zip(l, l[1:]):
                if w1 and w2 and k1 and k2:
                    inl.append((w1[-1], w2[0]))
    return inl, acr


def score():
    """After section 132 (findings.md, 133): the MI ratio R on a few hundred line joins over 27 x 27 letter cells is
    noisy; this measure only asks whether the joins carry the in-line junction, cell by cell."""
    dss, _ = load_dss()
    S = sources()
    C = load_control()
    print('Доля стыка, которая проходит через перенос (вес пары знаков из половины пар внутри строки)')
    rows = [('рукопись Войнича', sd.manuscript(), None, 1)]
    for sc in ('1Qisaa', '4Q418', '11Q19', '1QHa', 'CD', '11Q5'):
        rows.append((f'DSS {sc}', [[[g for g, _, _ in l] for l in fr] for fr in dss[sc]],
                     [[[i for _, _, i in l] for l in fr] for fr in dss[sc]], 1))
    for sc, a, b in (('1Qisaa', 0, 27), ('1Qisaa', 27, 54)):
        rows.append((f'DSS {sc} столбцы {a + 1}-{b}', [[[g for g, _, _ in l] for l in fr] for fr in dss[sc][a:b]],
                     [[[i for _, _, i in l] for l in fr] for fr in dss[sc][a:b]], 1))
    rows.append(('DSS 4Q418, края 3+ буквы', [[[g for g, _, _ in l] for l in fr] for fr in dss['4Q418']],
                 [[[i for _, _, i in l] for l in fr] for fr in dss['4Q418']], 3))
    for n_ in ('Ar 1977', 'Ar 609', 'Ar 417', 'Syr Jerusalem 36', 'Syr Vienna 1'):
        rows.append((n_, S[n_], None, 1))
    for k in sorted(C):
        rows.append((k, C[k], None, 1))
    for name, pages, intact, ml in rows:
        inl, acr = score_pairs(pages, intact, ml)
        mi, ma = join_score(inl, acr)
        print(f'   {name:28s} внутри строки {mi:.3f}, через перенос {ma:.3f} ({len(acr)} пар), доля {ma / mi:.2f}')
    for sc in ('1Qisaa', '4Q418', '11Q19'):
        n = one = 0
        for fr in dss[sc]:
            for l in fr:
                if l and l[-1][2] and letters(l[-1][0]):
                    n += 1; one += len(letters(l[-1][0])) == 1
        print(f'   DSS {sc}: последнее слово строки из одной буквы — {one} из {n} ({one / n:.1%})')

def posthoc():
    """After the rule (findings.md, section 132): is the break in 1QIsaa and 4Q418 more than noise, and is it the
    line or the paragraph (a line that ends in unwritten space ends a section)?"""
    dss, bibl, vend = load_dss(with_vac=True)
    S = sources()
    print('Проверка после правила: разброс нуля «через перенос», строки, переломленные на полстроки, и пары строк '
          'без строки, кончающейся пустым местом (vacat)')
    cases = [('рукопись Войнича', [[l for l in ch] for ch in sd.manuscript()], None, None)]
    for sc in ('1Qisaa', '4Q418', '11Q19', '1QHa', 'CD', '11Q5'):
        cases.append((f'DSS {sc}', [[[g for g, _, _ in l] for l in fr] for fr in dss[sc]],
                      [[[i for _, _, i in l] for l in fr] for fr in dss[sc]], vend[sc]))
    for n_ in ('Ar 1977', 'Ar 609', 'Syr Jerusalem 36', 'Syr Vienna 1'):
        cases.append((n_, S[n_], None, None))
    for name, pages, intact, ve in cases:
        m = junction_text(pages, intact, null_sd=True)
        rp, ri = reflow_pages(pages, intact)
        mr = junction_text(rp, ri if intact else None)
        line = (f'   {name:20s} внутри {m["within"]:.3f}; через перенос {m["across"]:+.3f} (сд нуля {m["sd"]:.3f}, '
                f'z {m["across"] / m["sd"]:+.1f}), R {m["R"]:.2f}; на полстроки: {mr["across"]:+.3f}, R {mr["R"]:.2f}')
        if ve:
            nv = sum(map(sum, ve))
            mv = junction_text(pages, intact, skip_after=ve, null_sd=True)
            line += (f'; без {nv} строк с vacat на конце: {mv["across"]:+.3f} (сд {mv["sd"]:.3f}, {mv["n"]} пар), '
                     f'R {mv["R"]:.2f}')
        print(line)


def junction_judged(m):
    return m['within'] >= MIN_W and m['n'] >= MIN_PAIRS


def show_junction(label, m):
    j = junction_judged(m)
    v = ('обрыв на строке' if j and m['R'] <= R_MAX else 'стык проходит через перенос' if j else 'не судится')
    print(f'   {label:24s} слов {m["words"]:6d}, стык в строке {m["within"]:.3f} бит, через перенос {m["across"]:.3f} '
          f'({m["n"]} пар строк), R {m["R"]:.2f} -> {v}')
    return v


# ---------- run ----------

def sources():
    S = {}
    S.update(load_rasam())
    S.update(load_syr36())
    S.update(load_syr1())
    return S


def gates():
    ok = True
    print('== G0: загрузка')
    S = sources()
    dss, bibl = load_dss()
    for name, pages in S.items():
        ws = sum(len(l) for pg in pages for l in pg)
        print(f'   {name:24s} страниц {len(pages):4d}, строк {sum(map(len, pages)):6d}, слов {ws:7d}')
    for name in ('Ar 1977', 'Syr Jerusalem 36', 'Syr Vienna 1'):
        pg = S[name][len(S[name]) // 2]
        print(f'   -- {name}, страница {len(S[name]) // 2}:')
        for l in pg[:10 // 3 + 1]:
            print('      ' + ' '.join(l))
    big = sorted(dss, key=lambda s: -sum(len(l) for fr in dss[s] for l in fr))[:8]
    for sc in big:
        nl = sum(len(fr) for fr in dss[sc]); ni = sum(1 for fr in dss[sc] for l in fr if all(i for _, _, i in l))
        print(f'   DSS {sc:12s} фрагментов {len(dss[sc]):4d}, строк {nl:5d}, целых {ni:5d}'
              f'{" (библейский)" if sc in bibl else ""}')
    sc = big[0]
    fr = max(dss[sc], key=len)
    for l in fr[:4]:
        print('      ' + ' '.join(g + ('' if i else '°') for g, _, i in l))

    print('\n== G1: обрыв стыка на рукописи этим кодом')
    ms = sd.manuscript()
    a = AR.measure(ms)
    pairs = [[(x[-1][-1], y[0][0]) for x, y in zip(ch, ch[1:])] for ch in ms]
    mine = across(pairs)[0]
    pages = [[l for l in ch] for ch in ms]
    m = junction_text(pages)
    rf = AR.measure(SK.reflow(ms))
    g1 = abs(mine - a['across']) < 1e-12 and a['ratio'] <= R_MAX and rf['ratio'] > R_MAX
    print(f'   раздел 85: стык {a["within"]:.4f}, через перенос {a["across"]:.4f}, R {a["ratio"]:.3f}; копия across '
          f'{mine:.4f}; этой функцией (буквы) R {m["R"]:.3f}; строки, переломленные внутри абзаца: R {rf["ratio"]:.2f} '
          f'{"✓" if g1 else "✗"}')
    ok &= g1

    print('\n== G2: известный ответ (заложенная форма края; перемешанные положения)')
    tests = [(n, *edges_nolemma(S[n])) for n in S] + [(f'DSS {sc}', edges_dss_lemma(dss[sc]), None) for sc in big[:3]]
    g2 = True
    for name, Rs, Re in tests:
        Re_ = Rs if Re is None else Re
        if LFD.find(Rs, 'start')[0] < LFD.MIN_EDGE or LFD.find(Re_, 'end')[0] < LFD.MIN_EDGE:
            continue
        hp_s = LFD.find_in_bases(LFC.planted_single(Rs, 'start'), 'start')[1]
        hp_e = LFD.find_in_bases(LFC.planted_single(Re_, 'end'), 'end')[1]
        hs = LFD.find_in_bases(LFC.shuffled_single(Rs), 'start')[1] + LFD.find_in_bases(LFC.shuffled_single(Re_), 'end')[1]
        good = not hs
        g2 &= good
        print(f'   {name:24s} заложено: начало {"да" if any(r[0] == "⁂" for r in hp_s) else "НЕТ"}, конец '
              f'{"да" if any(r[0] == "⁂" for r in hp_e) else "НЕТ"} (мощность); перемешано '
              f'{"ничего" if not hs else "НАЙДЕНО"} {"✓" if good else "✗"}')
    ok &= g2

    print('\n== G3: на свитках основа без лемм против основы с леммами (судимые свитки)')
    agree, n = Counter(), 0
    for sc in sorted(dss):
        R = edges_dss_lemma(dss[sc])
        if not judged(R):
            continue
        Rs, Re = edges_nolemma(dss_pages(dss[sc]))
        if not judged(Rs, Re):
            continue
        n += 1
        vl, vn = verdict(R), verdict(Rs, Re)
        for k in ('start', 'end'):
            agree[k] += bool(vl[k]) == bool(vn[k])
    g3 = n > 0 and all(agree[k] >= .9 * n for k in ('start', 'end'))
    print(f'   судимых свитков {n}: совпало начало {agree["start"]}, конец {agree["end"]} '
          f'{"✓" if g3 else "✗ -> формы края у арабских и сирийских рукописей — только описание"}')
    print('\nсудимых по формам края: ' + ', '.join(
        f'{name} {"да" if judged(Rs, Rs if Re is None else Re) else "нет"}' for name, Rs, Re in
        [(n, *edges_nolemma(S[n])) for n in S]))
    print('судимых свитков (с леммами): ' + ', '.join(sc for sc in sorted(dss) if judged(edges_dss_lemma(dss[sc]))))
    return ok, g3


def real(g3):
    S = sources()
    dss, bibl = load_dss()
    print('\n== мера 1: формы края строки (правило раздела 49)')
    n = Counter(); both = []
    print('-- свитки Мёртвого моря (основа = лексема|разбор)')
    for sc in sorted(dss):
        R = edges_dss_lemma(dss[sc])
        if not judged(R):
            continue
        res = show_edges(f'DSS {sc}{" (библ.)" if sc in bibl else ""}', R)
        n['dss'] += 1
        if res['start'] and res['end']:
            both.append(f'DSS {sc}')
    print(f'-- свитки, основа без лемм (только описание)')
    for sc in sorted(dss):
        Rs, Re = edges_nolemma(dss_pages(dss[sc]))
        if judged(Rs, Re):
            show_edges(f'DSS {sc}', Rs, Re)
    print(f'-- арабские и сирийские (основа без лемм{"" if g3 else "; только описание: G3 не прошли"})')
    for name in S:
        Rs, Re = edges_nolemma(S[name])
        if not judged(Rs, Re):
            continue
        res = show_edges(name, Rs, Re)
        n['other'] += 1
        if res['start'] and res['end'] and g3:
            both.append(name)
    nj = n['dss'] + (n['other'] if g3 else 0)
    v1 = 'вне Европы есть' if both else (f'нет среди {nj}' if nj else 'не решено')
    print(f'   в правиле судимых {nj}; с обоими краями: {", ".join(both) or "ни одной"} -> {v1}')

    print('\n== мера 2: стык и перенос строки')
    print('-- рукопись Войнича')
    show_junction('рукопись Войнича', junction_text([[l for l in ch] for ch in sd.manuscript()]))
    verdicts = []
    print('-- вне Европы')
    for name in S:
        verdicts.append((name, show_junction(name, junction_text(S[name]))))
    for sc in sorted(dss, key=lambda s: -sum(len(l) for fr in dss[s] for l in fr)):
        pages = [[[g for g, _, _ in l] for l in fr] for fr in dss[sc]]
        intact = [[[i for _, _, i in l] for l in fr] for fr in dss[sc]]
        m = junction_text(pages, intact)
        if m['n'] < MIN_PAIRS:
            continue
        verdicts.append((f'DSS {sc}', show_junction(f'DSS {sc}', m)))
    print('-- для сравнения: немецкая проза 1400–1450 с настоящими строками (ReF)')
    for name, pages in load_control().items():
        show_junction(name, junction_text(pages))
    brk = [n_ for n_, v in verdicts if v == 'обрыв на строке']
    nj2 = sum(1 for _, v in verdicts if v != 'не судится')
    v2 = 'вне Европы есть' if brk else (f'нет среди {nj2}' if nj2 else 'не решено')
    print(f'   судимых {nj2}; с обрывом: {", ".join(brk) or "ни одной"} -> {v2}')
    print(f'\nИтог по правилу: формы края — {v1}; обрыв стыка на строке — {v2}')


def main():
    args = sys.argv[1:]
    if '--posthoc' in args:
        return posthoc()
    if '--score' in args:
        return score()
    if '--gates' in args or '--real' in args:
        ok, g3 = gates()
        if '--real' in args:
            if not ok:
                print('\nворота G0–G2 не пройдены: основной прогон не делается')
                return
            real(g3)
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
