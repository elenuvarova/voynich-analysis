"""Line-edge forms in CATMuS Medieval (1300-1500, 300+ body lines) without lemmas, calibrated on the 34 German ReF
manuscripts (sections 48, 49, 53).

Dataset: CATMuS Medieval (Clerice et al., ICDAR 2024; CC BY 4.0), fetched via scripts/fetch_catmus.sh into
data/catmus/lines.jsonl (text + metadata only, no images).

Pre-registered setup:
- Selection: centuries 14 and 15 (1300-1500), body text lines (region in MainZone/Unknown, line_type in
  DefaultLine/default), manuscripts with 300+ such lines, grouped as Latin, Italian, French, Other.
- Base without lemmas (as in section 46): for line start, base = word without first grapheme; for line end, base = word
  without last grapheme (graphemes via period_ms.graphemes on NFC-normalized token; tokens with < 2 graphemes dropped).
  Start feature = first grapheme (case kept); end feature = last grapheme with its combining marks.
- Hyphenation: words ending in -, =, ¬, ‐, ⸗, –, — at line end are dropped (without promoting the preceding word to
  line-end). CATMuS does not preserve reading order of lines (rows are grouped by gen_split / lack folio/line order),
  so line-start continuations cannot be dropped.
- Rule (section 49, line_forms_de.find_in_bases): eligible bases have >= 2 feature values and >= 20 tokens; for each
  value v, E and M are computed inside eligible bases where v occurs at least once; v is a line-edge form if edge
  tokens >= 30, E >= 15 %, E >= 5 * M, and v occurs at the line edge in >= 3 bases.
- Calibration gate: run the same lemmateless base on the 34 ReF manuscripts (12 prose POOL + 13 verse VERSE + 9 lists
  LISTS; 33 unique files since F092 is in both prose and lists) and compare start/end verdicts against the lemma base
  of line_forms_de.py. Calibration passes only if <= 3 manuscripts diverge; otherwise no formal conclusions on CATMuS
  are drawn and CATMuS numbers are reported descriptively only.
- Known-answer: on 4 CATMuS manuscripts (largest in Latin, Italian, French, Other), (a) planted edge sign '⁂'
  (p=0.3 at edge, 0.01 mid-line) must be found at both start and end; (b) positions shuffled inside each base must yield
  0 hits.

usage: python3 -I scripts/line_forms_catmus.py [--real]
"""
import json
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import period_ms as pm
import line_forms_de as LFD
import line_lists_de as LLD

CATMUS_PATH = 'data/catmus/lines.jsonl'
CATMUS_STRIP = re.compile(r'[\s·.,:;!?/()\[\]=\-–—¬‐⸗‍"“”„\'’|¶⟦⟧‸^]+')
HYPHEN_END = re.compile(r'[-=¬‐⸗–—]$')
HAS_LETTER = re.compile(r'[^\W\d_]')

MAIN_REGIONS = {'MainZone', 'Unknown'}
MAIN_LINE_TYPES = {'DefaultLine', 'default'}
MIN_LINES = 300
CALIB_MAX_DIFF = 3

SEED_PLANT = 5801
SEED_SHUF = 5802

LANG_GROUP_ORDER = ('Латынь', 'Итальянский', 'Французский', 'Прочие')


def lang_group(lang):
    if lang == 'Latin':
        return 'Латынь'
    if lang in ('Italian', 'Venitian'):
        return 'Итальянский'
    if lang == 'French':
        return 'Французский'
    return 'Прочие'


def ref_records_nolemma(path, same_toks=False):
    """Build start and end record lists for a ReF XML using the lemmateless base (g[1:] / g[:-1])."""
    head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    nlines = Counter()
    for p in pages:
        for l in p['lines']:
            for ti in {ti for _, ti in l}:
                nlines[ti] += 1
    out_s, out_e = [], []
    for p in pages:
        for l in p['lines']:
            if not l:
                continue
            first_split, last_split = nlines[l[0][1]] > 1, nlines[l[-1][1]] > 1
            n = len(l)
            for k, (utf, ti) in enumerate(l):
                if nlines[ti] > 1:
                    continue
                if same_toks and (len(annos[ti]) != 1 or not annos[ti][0][1]):
                    continue
                form = LFD.STRIP.sub('', unicodedata.normalize('NFC', utf))
                g = pm.graphemes(form)
                if len(g) < 2 or not HAS_LETTER.search(form):
                    continue
                where = ('first' if k == 0 and not first_split and n > 1 else
                         'last' if k == n - 1 and not last_split and n > 1 else
                         'mid' if 0 < k < n - 1 else None)
                if where:
                    out_s.append(dict(base=''.join(g[1:]), start=g[0], end=g[-1], where=where))
                    out_e.append(dict(base=''.join(g[:-1]), start=g[0], end=g[-1], where=where))
    return head, out_s, out_e


def calibrate_ref():
    """Compare lemmateless base verdicts against lemma-based verdicts on the 34 ReF manuscripts."""
    print('== 1. Калибровка основы без лемм на 34 немецких рукописях ReF (правило раздела 49)')
    groups = [('проза', pm.POOL), ('стихи', LFD.VERSE), ('списки', LLD.LISTS)]
    diffs_entries = 0
    uniq_status = {}
    uniq_start_diff = set()
    uniq_end_diff = set()
    summary_lem = defaultdict(Counter)
    summary_no = defaultdict(Counter)

    for gname, paths in groups:
        print(f'\n-- ReF: {gname} ({len(paths)} рукописей)')
        for path in paths:
            head, R_lem = LFD.records(path)
            _, R_s, R_e = ref_records_nolemma(path, same_toks=False)
            _, hs_l = LFD.find_in_bases(R_lem, 'start')
            _, he_l = LFD.find_in_bases(R_lem, 'end')
            _, hs_n = LFD.find_in_bases(R_s, 'start')
            _, he_n = LFD.find_in_bases(R_e, 'end')

            vs_l, ve_l = bool(hs_l), bool(he_l)
            vs_n, ve_n = bool(hs_n), bool(he_n)
            summary_lem[gname]['start'] += vs_l
            summary_lem[gname]['end'] += ve_l
            summary_lem[gname]['both'] += (vs_l and ve_l)
            summary_no[gname]['start'] += vs_n
            summary_no[gname]['end'] += ve_n
            summary_no[gname]['both'] += (vs_n and ve_n)

            diff = (vs_l != vs_n) or (ve_l != ve_n)
            if diff:
                diffs_entries += 1
            uniq_status[path] = diff
            if vs_l != vs_n:
                uniq_start_diff.add(path)
            if ve_l != ve_n:
                uniq_end_diff.add(path)

            ls_str = ','.join(r[0] for r in sort_hits(hs_l)[:4]) or '—'
            le_str = ','.join(r[0] for r in sort_hits(he_l)[:4]) or '—'
            ns_str = ','.join(r[0] for r in sort_hits(hs_n)[:4]) or '—'
            ne_str = ','.join(r[0] for r in sort_hits(he_n)[:4]) or '—'
            flag = '  <-- РАСХОЖДЕНИЕ' if diff else ''
            dt = ' '.join(head.get('date', '').split())[:12]
            print(f'   {path:14s} ({dt:12s}) | '
                  f'лемма: нач [{ls_str:14s}] кон [{le_str:8s}] | '
                  f'без лемм: нач [{ns_str:14s}] кон [{ne_str:8s}]{flag}')

    uniq_diffs = sum(uniq_status.values())
    print('\n-- Сводка калибровки по группам ReF:')
    for gname, paths in groups:
        sl, sn = summary_lem[gname], summary_no[gname]
        print(f'   {gname:8s} ({len(paths):2d}): лемма нач={sl["start"]:2d} кон={sl["end"]:2d} оба={sl["both"]} | '
              f'без лемм нач={sn["start"]:2d} кон={sn["end"]:2d} оба={sn["both"]}')

    # Sensitivity check on exact same token subset (only single-anno tokens with lemma)
    same_diffs_entries = 0
    same_uniq = set()
    same_s, same_e = set(), set()
    for _, paths in groups:
        for path in paths:
            _, R_lem = LFD.records(path)
            _, R_s, R_e = ref_records_nolemma(path, same_toks=True)
            _, hs_l = LFD.find_in_bases(R_lem, 'start')
            _, he_l = LFD.find_in_bases(R_lem, 'end')
            _, hs_n = LFD.find_in_bases(R_s, 'start')
            _, he_n = LFD.find_in_bases(R_e, 'end')
            if bool(hs_l) != bool(hs_n) or bool(he_l) != bool(he_n):
                same_diffs_entries += 1
                same_uniq.add(path)
            if bool(hs_l) != bool(hs_n):
                same_s.add(path)
            if bool(he_l) != bool(he_n):
                same_e.add(path)

    passed = (diffs_entries <= CALIB_MAX_DIFF) and (uniq_diffs <= CALIB_MAX_DIFF)
    print(f'\n   Расхождения вердиктов (основной счёт, все дипломатические токены): '
          f'{diffs_entries} из 34 записей ({uniq_diffs} из 33 уникальных рукописей; F092 входит и в прозу, и в списки): '
          f'по началу {len(uniq_start_diff)}, по концу {len(uniq_end_diff)}.')
    print(f'   Сверка на тех же токенах с леммой (same_toks=True): '
          f'{same_diffs_entries} из 34 записей ({len(same_uniq)} из 33 уникальных: начало {len(same_s)}, конец {len(same_e)}).')
    print(f'   Порог калибровки (<= {CALIB_MAX_DIFF} расхождений): '
          f'{"ГОДИТСЯ" if passed else "НЕ ГОДИТСЯ — формальных выводов по CATMuS не делается"}.')
    return passed, diffs_entries, uniq_diffs


def load_catmus():
    """Load CATMuS Medieval JSONL and select 1300-1500 (centuries 14-15) manuscripts with 300+ body lines."""
    by_ms_all = defaultdict(list)
    by_ms_body = defaultdict(list)
    total_rows = 0
    c14_15_rows = 0
    with open(CATMUS_PATH, encoding='utf-8') as f:
        for line in f:
            total_rows += 1
            r = json.loads(line)
            if r.get('century') in (14, 15):
                c14_15_rows += 1
                sh = r['shelfmark']
                by_ms_all[sh].append(r)
                if r.get('region') in MAIN_REGIONS and r.get('line_type') in MAIN_LINE_TYPES:
                    by_ms_body[sh].append(r)

    selected = []
    excluded_margin = []
    for sh in sorted(by_ms_all):
        all_rs = by_ms_all[sh]
        body_rs = by_ms_body[sh]
        if len(body_rs) >= MIN_LINES:
            lang = body_rs[0]['language']
            cent = body_rs[0]['century']
            genre = Counter(r['genre'] for r in body_rs).most_common(1)[0][0]
            verse = Counter(r['verse'] for r in body_rs).most_common(1)[0][0]
            script = Counter(r['script_type'] for r in body_rs).most_common(1)[0][0]
            selected.append(dict(
                shelfmark=sh,
                language=lang,
                group=lang_group(lang),
                century=cent,
                genre=genre,
                verse=verse,
                script=script,
                n_all=len(all_rs),
                n_body=len(body_rs),
                lines=body_rs,
            ))
        elif len(all_rs) >= MIN_LINES:
            excluded_margin.append((sh, all_rs[0]['language'], all_rs[0]['century'], len(all_rs), len(body_rs)))

    selected.sort(key=lambda m: (LANG_GROUP_ORDER.index(m['group']), m['language'], m['century'], -m['n_body'], m['shelfmark']))
    return dict(total_rows=total_rows, c14_15_rows=c14_15_rows, selected=selected, excluded_margin=excluded_margin)


def catmus_records(lines):
    """Parse CATMuS body lines into lemmateless start and end records, dropping hyphenated line-end words."""
    out_s, out_e = [], []
    n_hyph = 0
    n_lines_used = 0
    for r in lines:
        raw = unicodedata.normalize('NFC', (r.get('text') or '').strip())
        if not raw:
            continue
        raw_toks = raw.split()
        if not raw_toks:
            continue
        # Detect hyphenation at the end of the line (either attached to last token or standalone hyphen after space)
        line_hyph = bool(HYPHEN_END.search(raw))
        cleaned = []
        for idx, tok in enumerate(raw_toks):
            is_last_raw = (idx == len(raw_toks) - 1)
            tok_hyph = is_last_raw and bool(HYPHEN_END.search(tok))
            form = CATMUS_STRIP.sub('', tok)
            if not form or not HAS_LETTER.search(form):
                continue
            cleaned.append((form, tok_hyph))

        if not cleaned:
            continue
        # If line ended with a standalone hyphen after a space, mark the last cleaned word as hyphenated
        if line_hyph and not cleaned[-1][1]:
            cleaned[-1] = (cleaned[-1][0], True)

        last_split = cleaned[-1][1]
        if last_split:
            n_hyph += 1
        n_total = len(cleaned)
        if n_total < 2:
            continue
        n_lines_used += 1

        for k, (form, is_hyph) in enumerate(cleaned):
            if is_hyph:
                continue
            g = pm.graphemes(form)
            if len(g) < 2:
                continue
            where = ('first' if k == 0 else
                     'last' if k == n_total - 1 and not last_split else
                     'mid' if 0 < k < n_total - 1 else None)
            if where:
                out_s.append(dict(base=''.join(g[1:]), start=g[0], end=g[-1], where=where))
                out_e.append(dict(base=''.join(g[:-1]), start=g[0], end=g[-1], where=where))
    return out_s, out_e, n_lines_used, n_hyph


def edge_capacity(R, kind):
    """Number of edge tokens in eligible bases (>= 20 tokens, >= 2 values)."""
    var = defaultdict(Counter)
    for r in R:
        var[r['base']][r[kind]] += 1
    ok = {b for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= LFD.MIN_BASE}
    return sum(1 for r in R if r['base'] in ok and r['where'] == LFD.EDGE[kind])


def planted_single(R, kind, seed=SEED_PLANT):
    rng = random.Random(seed)
    out = []
    for r in R:
        r = dict(r)
        p = .3 if r['where'] == LFD.EDGE[kind] else .01 if r['where'] == 'mid' else 0
        if rng.random() < p:
            r[kind] = '⁂'
        out.append(r)
    return out


def shuffled_single(R, seed=SEED_SHUF):
    rng = random.Random(seed)
    by = defaultdict(list)
    for i, r in enumerate(R):
        by[r['base']].append(i)
    out = [dict(r) for r in R]
    for ix in by.values():
        ws = [R[i]['where'] for i in ix]
        rng.shuffle(ws)
        for i, w in zip(ix, ws):
            out[i]['where'] = w
    return out


def sort_hits(hits):
    return sorted(hits, key=lambda r: (-r[6], -r[4], -r[3], r[0]))


def fmt_hits(hits):
    if not hits:
        return '—'
    hits = sort_hits(hits)
    parts = []
    for v, nb, nbe, ne, E, M, x in hits[:6]:
        x_str = '∞' if x == float('inf') else f'×{x:.1f}'
        parts.append(f'{v}({E:.0%}/{M:.1%},{x_str},о{nbe},n{ne})')
    if len(hits) > 6:
        parts.append(f'+ещё {len(hits) - 6}')
    return '; '.join(parts)


def find_example_lines(lines, start_vals, end_vals, limit=8):
    """Collect lines from a both-edge manuscript that exhibit detected start and/or end forms."""
    both_ex, start_ex, end_ex = [], [], []
    s_set, e_set = set(start_vals), set(end_vals)
    for r in lines:
        raw = unicodedata.normalize('NFC', (r.get('text') or '').strip())
        if not raw:
            continue
        line_hyph = bool(HYPHEN_END.search(raw))
        cleaned = [CATMUS_STRIP.sub('', tok) for tok in raw.split()]
        cleaned = [f for f in cleaned if f and HAS_LETTER.search(f)]
        if len(cleaned) < 2:
            continue
        g0 = pm.graphemes(cleaned[0])
        g1 = pm.graphemes(cleaned[-1]) if not line_hyph else []
        has_s = len(g0) >= 2 and g0[0] in s_set
        has_e = len(g1) >= 2 and g1[-1] in e_set
        if has_s and has_e:
            both_ex.append((g0[0], g1[-1], raw))
        elif has_s and len(start_ex) < 4:
            start_ex.append((g0[0], '', raw))
        elif has_e and len(end_ex) < 4:
            end_ex.append(('', g1[-1], raw))
    out = both_ex[:limit]
    if len(out) < limit:
        out += start_ex[:max(0, (limit - len(out)) // 2)]
        out += end_ex[:max(0, limit - len(out))]
    return len(both_ex), out


def main():
    args = sys.argv[1:]
    print('== 0. Проверки графем и регистра')
    print('   Vnd[0] =', repr(pm.graphemes('Vnd')[0]),
          '| NFC(e+̃)[-1] =', repr(pm.graphemes(unicodedata.normalize('NFC', 'e\u0303'))[-1]),
          '| NFC(n+̃)[-1] =', repr(pm.graphemes(unicodedata.normalize('NFC', 'n\u0303'))[-1]))

    calib_ok, diffs_entries, uniq_diffs = calibrate_ref()

    print('\n== 2. Отбор рукописей CATMuS Medieval (века 14–15, основные строки >= 300)')
    info = load_catmus()
    sel = info['selected']
    print(f'   Всего строк в CATMuS: {info["total_rows"]}; в XIV–XV вв.: {info["c14_15_rows"]}')
    print(f'   Отобрано рукописей (>= {MIN_LINES} основных строк MainZone/Unknown + DefaultLine/default): {len(sel)}')
    if info['excluded_margin']:
        print(f'   Отсеяно по фильтру основных строк (было >= 300 всех строк, но < 300 основных): {len(info["excluded_margin"])}')
        for sh, lg, ct, na, nb in info['excluded_margin']:
            print(f'      {lg:10s} C{ct} {na:4d} -> {nb:3d} осн. | {sh}')

    grp_cnt = Counter(m['group'] for m in sel)
    lang_cnt = Counter(m['language'] for m in sel)
    print('   По группам: ' + ', '.join(f'{g}: {grp_cnt[g]}' for g in LANG_GROUP_ORDER))
    print('   По языкам: ' + ', '.join(f'{k}: {v}' for k, v in lang_cnt.most_common()))

    # Parse records once for all selected manuscripts
    parsed = []
    for m in sel:
        R_s, R_e, n_used, n_hyph = catmus_records(m['lines'])
        cap_s, cap_e = edge_capacity(R_s, 'start'), edge_capacity(R_e, 'end')
        parsed.append((m, R_s, R_e, n_used, n_hyph, cap_s, cap_e))

    print('   Достаточно слов края в подходящих основах (>= 30) по группам:')
    for g in LANG_GROUP_ORDER:
        sub = [x for x in parsed if x[0]['group'] == g]
        print(f'      {g:12s}: начало {sum(x[5] >= LFD.MIN_EDGE for x in sub):2d}/{len(sub):2d}, '
              f'конец {sum(x[6] >= LFD.MIN_EDGE for x in sub):2d}/{len(sub):2d}')

    print('\n== 3. Проверка на известном ответе (4 рукописи CATMuS с наибольшим числом слов у обоих краёв по группам)')
    ka_sample = []
    for g in LANG_GROUP_ORDER:
        cands = [x for x in parsed if x[0]['group'] == g]
        if cands:
            ka_sample.append(max(cands, key=lambda x: min(x[5], x[6])))

    ka_ok = True
    for idx, (m, R_s, R_e, _, _, cap_s, cap_e) in enumerate(ka_sample):
        ps_rows, ps_hits = LFD.find_in_bases(planted_single(R_s, 'start', SEED_PLANT + idx), 'start')
        pe_rows, pe_hits = LFD.find_in_bases(planted_single(R_e, 'end', SEED_PLANT + 100 + idx), 'end')
        ss_rows, ss_hits = LFD.find_in_bases(shuffled_single(R_s, SEED_SHUF + idx), 'start')
        se_rows, se_hits = LFD.find_in_bases(shuffled_single(R_e, SEED_SHUF + 100 + idx), 'end')
        p_s_found = [r for r in ps_hits if r[0] == '⁂']
        p_e_found = [r for r in pe_hits if r[0] == '⁂']
        ok_this = bool(p_s_found) and bool(p_e_found) and not ss_hits and not se_hits
        ka_ok = ka_ok and ok_this
        print(f'   [{m["group"]}] {m["shelfmark"]} ({m["language"]}, C{m["century"]}, {m["n_body"]} стр., '
              f'слов края нач/кон {cap_s}/{cap_e}):')
        print(f'      заложена ⁂: нач {"НАЙДЕНА " + fmt_hits(p_s_found) if p_s_found else "НЕ НАЙДЕНА"} | '
              f'кон {"НАЙДЕНА " + fmt_hits(p_e_found) if p_e_found else "НЕ НАЙДЕНА"}')
        print(f'      перемешано: нач хитов {len(ss_hits)} ({fmt_hits(ss_hits)}) | '
              f'кон хитов {len(se_hits)} ({fmt_hits(se_hits)})')
    print(f'   Итог проверки на известном ответе: {"ПРОЙДЕНА (разделяет 4/4)" if ka_ok else "НЕ ПРОЙДЕНА"}')

    if '--real' not in args:
        print('\n(Запустите с --real для прогона на всех 84 рукописях CATMuS.)')
        return

    print('\n== 4. Прогон на 84 рукописях CATMuS Medieval (1300–1500, >= 300 основных строк)')
    if not calib_ok:
        print('   ВНИМАНИЕ: калибровка основы без лемм на ReF НЕ ПРОЙДЕНА '
              f'({diffs_entries}/34 записей, {uniq_diffs}/33 уникальных рукописей при пороге <= {CALIB_MAX_DIFF}).')
        print('   По заранее записанному правилу формальных выводов по CATMuS НЕ ДЕЛАЕТСЯ; '
              'данные ниже — только описание.')

    both_list = []
    by_grp = defaultdict(Counter)
    by_grp_verse = defaultdict(Counter)
    by_verse = defaultdict(Counter)
    start_vals_all = Counter()
    end_vals_all = Counter()

    for g in LANG_GROUP_ORDER:
        grp_items = [x for x in parsed if x[0]['group'] == g]
        print(f'\n--- {g} ({len(grp_items)} рукописей) ---')
        for m, R_s, R_e, n_used, n_hyph, cap_s, cap_e in grp_items:
            _, hs = LFD.find_in_bases(R_s, 'start')
            _, he = LFD.find_in_bases(R_e, 'end')
            has_s, has_e = bool(hs), bool(he)
            has_b = has_s and has_e
            by_grp[g]['n'] += 1
            by_grp[g]['start'] += has_s
            by_grp[g]['end'] += has_e
            by_grp[g]['both'] += has_b
            by_grp_verse[(g, m['verse'])]['n'] += 1
            by_grp_verse[(g, m['verse'])]['start'] += has_s
            by_grp_verse[(g, m['verse'])]['end'] += has_e
            by_grp_verse[(g, m['verse'])]['both'] += has_b
            by_verse[m['verse']]['n'] += 1
            by_verse[m['verse']]['start'] += has_s
            by_verse[m['verse']]['end'] += has_e
            by_verse[m['verse']]['both'] += has_b
            for r in hs:
                start_vals_all[r[0]] += 1
            for r in he:
                end_vals_all[r[0]] += 1
            tag = '  <=== ОБА КРАЯ' if has_b else ''
            print(f'   {m["language"]:12s} C{m["century"]} {m["n_body"]:4d}стр (перен {n_hyph:3d}, края {cap_s:4d}/{cap_e:4d}) '
                  f'{m["genre"][:14]:14s}/{m["verse"]:5s} | {m["shelfmark"]}')
            print(f'      нач: {fmt_hits(hs)} | кон: {fmt_hits(he)}{tag}')
            if has_b:
                both_list.append((m, hs, he))

    print('\n== 5. Сводка (описание без формального вердикта)')
    tot = Counter()
    for g in LANG_GROUP_ORDER:
        c = by_grp[g]
        for k in ('n', 'start', 'end', 'both'):
            tot[k] += c[k]
        print(f'   {g:12s}: всего {c["n"]:2d} | начало {c["start"]:2d} | конец {c["end"]:2d} | оба края {c["both"]:2d}')
    print(f'   {"ИТОГО":12s}: всего {tot["n"]:2d} | начало {tot["start"]:2d} | конец {tot["end"]:2d} | оба края {tot["both"]:2d}')

    print('\n-- Разбивка по стихам / прозе:')
    for v in ('prose', 'verse', 'mixed'):
        c = by_verse[v]
        if c['n']:
            print(f'   {v:8s}: всего {c["n"]:2d} | начало {c["start"]:2d} | конец {c["end"]:2d} | оба края {c["both"]:2d}')
    print('-- Разбивка по группам × стихи/проза:')
    for g in LANG_GROUP_ORDER:
        for v in ('prose', 'verse', 'mixed'):
            c = by_grp_verse[(g, v)]
            if c['n']:
                print(f'   {g:12s} / {v:5s}: всего {c["n"]:2d} | начало {c["start"]:2d} | конец {c["end"]:2d} | оба края {c["both"]:2d}')

    print('\n-- Частые значения форм края (число рукописей):')
    sv_top = sorted(start_vals_all.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    ev_top = sorted(end_vals_all.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    print('   начало:', ', '.join(f'{k}({v})' for k, v in sv_top) or '—')
    print('   конец: ', ', '.join(f'{k}({v})' for k, v in ev_top) or '—')

    print(f'\n== 6. Рукописи с отметкой обоих краёв: {len(both_list)}')
    for m, hs, he in both_list:
        s_vals = [r[0] for r in hs]
        e_vals = [r[0] for r in he]
        n_both_lines, exs = find_example_lines(m['lines'], s_vals, e_vals, limit=8)
        print(f'\n--- {m["shelfmark"]} ({m["language"]}, C{m["century"]}, {m["genre"]}/{m["verse"]}, {m["n_body"]} стр.) ---')
        print(f'   нач: {fmt_hits(hs)}')
        print(f'   кон: {fmt_hits(he)}')
        print(f'   строк, где одновременно стоят найденная форма начала и найденная форма конца: {n_both_lines}')
        for sv, ev, txt in exs:
            print(f'      [{sv or "-":2s} .. {ev or "-":2s}] {txt}')


if __name__ == '__main__':
    main()
