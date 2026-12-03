"""Paragraphs as a unit: vocabulary boundaries, line positions, and external texts.

Run from the repository root with ``python3 -I scripts/paragraphs.py``.
"""
import html
import math
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov
import units
import voy
import line_end_space

SEED = 5731
CALIBRATIONS = 100
JUNCTION_SHUFFLES = 100
KS = (1, 2, 3)


def cosine(left, right, omit_first=False):
    a, b = Counter(w for line in left for w in line), Counter()
    for i, line in enumerate(right):
        words = line[1:] if omit_first and i == 0 else line
        b.update(words)
    if not a or not b:
        return None
    dot = sum(v * b[w] for w, v in a.items())
    return dot / math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))


def boundary_scores(rows, labels, k):
    """Score boundaries against unique same-page controls nearest in edge distance."""
    by_page = defaultdict(list)
    for row in rows:
        by_page[row['page']].append(row)
    candidates = []
    for page, page_rows in by_page.items():
        n = len(page_rows)
        if n < 2:
            continue
        for boundary in range(1, n):
            candidates.append((page, boundary, bool(labels.get((page, boundary), False)), n))

    positive = [x for x in candidates if x[2]]
    controls = [x for x in candidates if not x[2]]
    possible = []
    for target in positive:
        page, boundary, _, n = target
        distance = min(boundary, n - boundary)
        for control in controls:
            if control[0] != page:
                continue
            cdist = min(control[1], n - control[1])
            if distance == cdist:
                possible.append((0, boundary, control[1], target, control))
    used_t, used_c, pairs = set(), set(), []
    for _, _, _, target, control in sorted(possible):
        tkey, ckey = (target[0], target[1]), (control[0], control[1])
        if tkey in used_t or ckey in used_c:
            continue
        used_t.add(tkey)
        used_c.add(ckey)
        pairs.append((target, control))

    scored, exact = [], 0
    for target, control in pairs:
        page = target[0]
        page_rows = by_page[page]
        tb, cb = target[1], control[1]
        if min(tb, len(page_rows) - tb) == min(cb, len(page_rows) - cb):
            exact += 1
        tleft = [r['words'] for r in page_rows[max(0, tb-k):tb]]
        tright = [r['words'] for r in page_rows[tb:min(len(page_rows), tb+k)]]
        cleft = [r['words'] for r in page_rows[max(0, cb-k):cb]]
        cright = [r['words'] for r in page_rows[cb:min(len(page_rows), cb+k)]]
        a = cosine(tleft, tright, omit_first=True)
        b = cosine(cleft, cright)
        if a is not None and b is not None:
            scored.append((a, b))
    return scored, exact


def labels_from_rows(rows):
    return {(r['page'], i): True
            for page, group in group_pages(rows).items()
            for i, r in enumerate(group) if i and r['par']}


def add_paragraph_ends(rows):
    marked = line_end_space.zl_lines()
    if len(marked) != len(rows) or any(a['page'] != b['page'] for a, b in zip(rows, marked)):
        raise ValueError('IVTFF line-end records do not align with pages.json')
    out = []
    for i, row in enumerate(rows):
        after_end = (i > 0 and rows[i - 1]['page'] == row['page'] and marked[i - 1]['par_end'])
        out.append(dict(row, par=row['par'] or after_end))
    return out, sum(r['par_end'] for r in marked)


def group_pages(rows):
    out = defaultdict(list)
    for row in rows:
        out[row['page']].append(row)
    return out


def summarize_pairs(pairs):
    if not pairs:
        return None, None, None
    para = statistics.mean(a for a, _ in pairs)
    inner = statistics.mean(b for _, b in pairs)
    return para, inner, para - inner


def stratified_rows(rows, field, value):
    return [r for r in rows if r[field] == value]


def randomized_labels(rows, rng):
    labels = {}
    for page, group in group_pages(rows).items():
        n = len(group)
        cuts = list(range(1, n))
        count = sum(1 for i in cuts if group[i]['par'])
        for i in rng.sample(cuts, count):
            labels[(page, i)] = True
    return labels


def replace_paragraphs(rows):
    pages = group_pages(rows)
    meta = {r['page']: (r['section'], r['lang']) for r in rows}
    by_section = defaultdict(list)
    for page, values in pages.items():
        by_section[meta[page][0]].append(page)
    vectors = {page: Counter(w for row in values for w in row['words'])
               for page, values in pages.items()}

    def page_similarity(a, b):
        x, y = vectors[a], vectors[b]
        nx = math.sqrt(sum(v * v for v in x.values()))
        ny = math.sqrt(sum(v * v for v in y.values()))
        return sum(v * y[w] for w, v in x.items()) / (nx * ny) if nx and ny else 0.0

    out = []
    previous_donor = {}
    for page, values in pages.items():
        donors = [p for p in by_section[meta[page][0]] if p != page]
        if not donors:
            out.extend(values)
            continue
        paragraphs, current = [], []
        for i, line in enumerate(values):
            if line['par'] and current:
                paragraphs.append(current)
                current = []
            current.append(line)
        if current:
            paragraphs.append(current)
        for para in paragraphs:
            section = meta[page][0]
            prior = previous_donor.get(section)
            donor_page = min(donors, key=lambda p: (page_similarity(p, prior) if prior else 0.0, p))
            previous_donor[section] = donor_page
            donor = pages[donor_page]
            for j, row in enumerate(para):
                source = donor[(j + len(para)) % len(donor)]['words'] if donor else []
                out.append(dict(row, words=source[:]))
    return out


def boundary_analysis(rows, labels, category):
    selected = [r for r in rows if category(r)]
    selected_labels = {key: val for key, val in labels.items()
                       if any(r['page'] == key[0] and category(r) for r in selected)}
    for k in KS:
        pairs, exact = boundary_scores(selected, selected_labels, k)
        p, c, delta = summarize_pairs(pairs)
        print(f'BOUNDARY {k=} {len(pairs)=} exact_distance={exact} '
              f'paragraph={fmt(p)} control={fmt(c)} delta={fmt(delta)}')


def fmt(value):
    return 'NA' if value is None else f'{value:.4f}'


def calibration(rows, actual_labels):
    print('== известный ответ: калибровки границ')
    rng = random.Random(SEED)
    passed = []
    for k in KS:
        vals = []
        for _ in range(CALIBRATIONS):
            labels = randomized_labels(rows, rng)
            pairs, _ = boundary_scores(rows, labels, k)
            _, _, delta = summarize_pairs(pairs)
            if delta is not None:
                vals.append(delta)
        lo, hi = percentile(vals, .05), percentile(vals, .95)
        ok = bool(vals) and lo <= 0 <= hi
        passed.append(ok)
        print(f'RANDOM_BOUNDARY k={k} runs={len(vals)} mean_delta={fmt(statistics.mean(vals) if vals else None)} '
              f'p05={fmt(lo)} p95={fmt(hi)} PASS={ok}')

    replaced = replace_paragraphs(rows)
    for k in KS:
        pairs, _ = boundary_scores(replaced, actual_labels, k)
        _, _, delta = summarize_pairs(pairs)
        ok = delta is not None and delta < 0
        passed.append(ok)
        print(f'REPLACED_PARAGRAPHS k={k} matched={len(pairs)} delta={fmt(delta)} PASS={ok}')
    if not all(passed):
        raise SystemExit('Калибровка известного ответа не пройдена; основной анализ остановлен.')


def percentile(values, p):
    if not values:
        return None
    xs = sorted(values)
    return xs[round((len(xs) - 1) * p)]


def manuscript_boundary_table(rows, labels):
    print('\n== словарь по обе стороны границы: косинус частот слов')
    print('Сопоставление: та же страница и точное расстояние до края; контроль без повторного использования.')
    for key, predicate in [
        ('все', lambda r: True),
        *[(f'раздел {s}', lambda r, s=s: r['section'] == s) for s in sorted(voy.SECTIONS)],
        ('язык A', lambda r: r['lang'] == 'A'),
        ('язык B', lambda r: r['lang'] == 'B'),
    ]:
        subset = [r for r in rows if predicate(r)]
        selected_labels = {lab: v for lab, v in labels.items()
                           if lab[0] in {r['page'] for r in subset}}
        print(f'GROUP {key} lines={len(subset)} pages={len({r["page"] for r in subset})}')
        for k in KS:
            pairs, exact = boundary_scores(subset, selected_labels, k)
            p, c, delta = summarize_pairs(pairs)
            print(f'  k={k} n={len(pairs)} exact_distance={exact} '
                  f'абзац={fmt(p)} строка={fmt(c)} разность={fmt(delta)}')


def paragraph_records(rows):
    pages = group_pages(rows)
    out = []
    for page, values in pages.items():
        para = []
        for row in values:
            if row['par'] and para:
                out.append(make_para(para))
                para = []
            para.append(row)
        if para:
            out.append(make_para(para))
    return out


def make_para(rows):
    first = next((w for row in rows for w in row['words']), None)
    return dict(page=rows[0]['page'], section=rows[0]['section'], lang=rows[0]['lang'],
                lines=rows, words=sum(len(r['words']) for r in rows), first=first)


def paragraph_lengths(paragraphs):
    print('\n== длины абзацев')
    print('раздел абзацы среднее_строк медиана_строк среднее_слов медиана_слов')
    for section in sorted(voy.SECTIONS):
        ps = [p for p in paragraphs if p['section'] == section]
        if not ps:
            continue
        ns, nw = [len(p['lines']) for p in ps], [p['words'] for p in ps]
        print(f'{section} {len(ps)} {statistics.mean(ns):.2f} {statistics.median(ns):.1f} '
              f'{statistics.mean(nw):.2f} {statistics.median(nw):.1f}')

    by_page = defaultdict(list)
    for p in paragraphs:
        if p['first']:
            by_page[p['page']].append(p['first'])
    observed = expected = starts = 0.0
    for page, firsts in by_page.items():
        if len(firsts) < 2:
            continue
        counts = Counter(firsts)
        observed += sum(n * (n - 1) / 2 for n in counts.values())
        all_words = [w for p in paragraphs if p['page'] == page for row in p['lines'] for w in row['words']]
        freq = Counter(all_words)
        nwords = len(all_words)
        expected += (len(firsts) * (len(firsts) - 1) / 2 *
                     sum((n / nwords) ** 2 for n in freq.values())) if nwords else 0
        starts += len(firsts)
    ratio = observed / expected if expected else float('nan')
    print(f'FIRST_WORDS starts={int(starts)} repeated_pairs={observed:.1f} '
          f'page_vocabulary_expectation={expected:.1f} ratio={ratio:.3f}')


def junction(pairs):
    counts = Counter(pairs)
    n = sum(counts.values())
    if not n:
        return 0.0
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    return sum(v / n * math.log2(v * n / (left[a] * right[b]))
               for (a, b), v in counts.items())


def line_position_stats(paragraphs):
    print('\n== строка по номеру в абзаце')
    print('позиция строк пар_стыка стык_бит избыток_бит начало_y/d_перед_ch/sh конец_-m')
    rng = random.Random(SEED + 2)
    all_positions = list(range(1, max(len(p['lines']) for p in paragraphs) + 1)) + ['last']
    for pos in all_positions:
        rows = []
        for para in paragraphs:
            for i, row in enumerate(para['lines'], 1):
                if (pos == 'last' and i == len(para['lines'])) or (isinstance(pos, int) and i == pos):
                    rows.append(row)
        observed = []
        eligible_start = yd = eligible_end = end_m = 0
        edge_rows = []
        for row in rows:
            ws = [w for w in row['words'] if w]
            gs = [pagecov.glyphs(w) for w in ws]
            edge_rows.append(gs)
            observed.extend((a[-1], b[0]) for a, b in zip(gs, gs[1:]) if a and b)
            if ws:
                first = pagecov.glyphs(ws[0])
                if first and (first[0] in ('ch', 'sh') or
                              (len(first) > 1 and first[0] in ('y', 'd') and first[1] in ('ch', 'sh'))):
                    eligible_start += 1
                    yd += first[0] in ('y', 'd')
                last = pagecov.glyphs(ws[-1])
                if len(last) > 1 and last[-1] in ('m', 'r', 'l'):
                    eligible_end += 1
                    end_m += last[-1] == 'm'
        if not rows:
            continue
        nulls = []
        for _ in range(JUNCTION_SHUFFLES):
            shuffled_pairs = []
            for gs in edge_rows:
                vals = gs[:]
                rng.shuffle(vals)
                shuffled_pairs.extend((a[-1], b[0]) for a, b in zip(vals, vals[1:]) if a and b)
            nulls.append(junction(shuffled_pairs))
        edge = junction(observed)
        excess = edge - statistics.mean(nulls) if nulls else 0
        print(f'{pos} {len(rows)} {len(observed)} {edge:.5f} {excess:.5f} '
              f'{yd / eligible_start:.3f}' if eligible_start else
              f'{pos} {len(rows)} {len(observed)} {edge:.5f} {excess:.5f} NA', end='')
        print(f' {end_m / eligible_end:.3f}' if eligible_end else ' NA')


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def apicius_recipes(path):
    text = open(path, encoding='latin-1').read()
    heading = re.compile(r'<b>\s*[IVXLCDM]+\.\s*[^<]+</b>', re.I)
    matches = list(heading.finditer(text))
    recipes = []
    for i, match in enumerate(matches):
        title = re.sub(r'<[^>]+>', '', match.group()).strip()
        if title.lower().startswith('liber '):
            continue
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        parser = VisibleText()
        parser.feed(text[match.end():end])
        words = units.norm(html.unescape(' '.join(parser.parts)))
        if words:
            recipes.append(words)
    return recipes


def blocks_to_rows(blocks):
    rows = []
    for bi, block in enumerate(blocks):
        for i, line in enumerate(units.chop([block], 9)):
            rows.append(dict(page='corpus', words=line, par=i == 0, block=bi))
    return rows


def external_similarity(name, blocks):
    rows = blocks_to_rows(blocks)
    labels = {i for i, r in enumerate(rows) if i and r['par']}
    print(f'EXTERNAL {name} blocks={len(blocks)} nine_word_lines={len(rows)}')
    for k in KS:
        boundary_values, inner_values = [], []
        for i in range(1, len(rows)):
            left = [r['words'] for r in rows[max(0, i-k):i]]
            right = [r['words'] for r in rows[i:min(len(rows), i+k)]]
            score = cosine(left, right, omit_first=i in labels)
            if score is not None:
                (boundary_values if i in labels else inner_values).append(score)
        print(f'  k={k} recipe_or_chapter={fmt(statistics.mean(boundary_values) if boundary_values else None)} '
              f'internal={fmt(statistics.mean(inner_values) if inner_values else None)} '
              f'delta={fmt(statistics.mean(boundary_values)-statistics.mean(inner_values) if boundary_values and inner_values else None)}')


def external_texts():
    print('\n== тексты сравнения; строки по 9 слов')
    apicius = apicius_recipes('data/herbal/apicius.raw')
    macer_lines = units.chapters('data/herbal/macer.raw')
    macer_blocks = []
    # Split chapters to retain units.chapters' word-bearing lines by plant.
    raw = open('data/herbal/macer.raw', encoding='utf-8').read()
    chapters = re.split(r'\n==[^=\n]+==\n', raw)[1:]
    cursor = 0
    for chapter in chapters:
        count = 0
        for line in chapter.split('\n'):
            if line.lstrip().startswith('<'):
                continue
            if re.search(r'fonte del testo|Citazioni di questo|Decameron|Indice', line):
                continue
            words = units.norm(re.sub(r'\[p\.[^\]]*\]', ' ', line))
            if words:
                count += 1
        if count:
            lines = macer_lines[cursor:cursor + count]
            cursor += count
            macer_blocks.append([word for line in lines for word in line])
    if cursor != len(macer_lines):
        raise ValueError('Macer chapter split does not match units.chapters')
    external_similarity('Апиций/рецепт', apicius)
    external_similarity('Макер/глава-трава', macer_blocks)
    print(f'EXTERNAL_CHECK Macer_units_chapters_words={sum(map(len, macer_lines))} '
          f'chapter_blocks={len(macer_blocks)} Apicius_recipes={len(apicius)}')


def main():
    pages = voy.load('data/pages.json')
    rows = voy.lines(pages)
    rows = [r for r in rows if r['loc'].startswith('P')]
    rows, paragraph_ends = add_paragraph_ends(rows)
    labels = labels_from_rows(rows)
    print(f'CONFIG seed={SEED} calibration_runs={CALIBRATIONS} junction_shuffles={JUNCTION_SHUFFLES}')
    print(f'MANUSCRIPT pages={len({r["page"] for r in rows})} lines={len(rows)} '
          f'paragraph_ends={paragraph_ends} internal_boundaries={len(labels)} '
          f'words={sum(len(r["words"]) for r in rows)}')
    calibration(rows, labels)
    manuscript_boundary_table(rows, labels)
    paragraphs = paragraph_records(rows)
    paragraph_lengths(paragraphs)
    line_position_stats(paragraphs)
    external_texts()


if __name__ == '__main__':
    main()
