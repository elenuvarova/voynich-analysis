"""Section 32, step 2. Real German manuscripts of 1350-1450 (ReF, Referenzkorpus Fruehneuhochdeutsch, diplomatic
transcription, CC BY-SA 4.0) written three ways, measured like the Voynich manuscript.

Levels of one and the same manuscript:
  'как написано'      the scribe's units between spaces (tok_dipl): abbreviation marks, long s, dotted i, fused and
                      split words kept; lower case, punctuation and line-break hyphens dropped
  'как написано, ſ=s, í=i'   the same with the two pure letter-shape variants merged
  'раскрыто'          abbreviations expanded, modern word division, the scribe's spelling (tok_anno ascii)
  'норма'             lemma + part of speech + grammatical form (spelling removed); unknown words keep 'раскрыто'
Pages and lines are the manuscript's own (layoutinfo). Measures: the standard profile (distinct share, hapax share,
mean length, h2, junction, space predictability; not for 'норма', whose units are tags), frequent units
(150+, coverage of the top 31, flat units by shuffles, pagecov.flat_table), co-movement classes
(pagerates_comove.comove), merges of letter variants (pagerates_comove.merges with MERGES_DE) and leaf vs opening
(pagerates_leaf.analyse; ReF has no bifolium data).

usage: python3 -I scripts/period_ms.py [ReF dir] [--quick | --fair]
"""
import os
import random
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import units as un
import pagecov as pc
import pagerates_comove as cm
import pagerates_leaf as pl

REF = 'data/ref_de/ex/ReF-v1.0.2'
MAIN = [('ref-mlu/F116', 'Iatromathematisches Hausbuch, Швабия, 1443'),
        ('ref-mlu/F001', 'Buch der Natur, Бавария, ок. 1350–75')]
POOL = ['ref-rub/F112', 'ref-mlu/F091', 'ref-mlu/F332', 'ref-mlu/F115', 'ref-mlu/F092', 'ref-mlu/F022',
        'ref-mlu/F308', 'ref-mlu/F116', 'ref-mlu/F133', 'ref-mlu/F067', 'ref-mlu/F241', 'ref-mlu/F283']
PUNCT = re.compile(r'[/.·=\-\[\]"\'(),:;!?¶0-9①-⓿]')
LEVELS = ['как написано', 'как написано, ſ=s, í=i', 'раскрыто', 'норма']


def clean(s):
    s = unicodedata.normalize('NFC', s.replace('‍', '')).lower()
    return PUNCT.sub('', s)


def graphemes(w):
    """A base letter with the combining marks that follow it is one sign."""
    out = []
    for ch in w:
        if out and unicodedata.combining(ch):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def load(path):
    """-> (header dict, pages): page = dict(name 'f019r', lines = list of lists of (dipl utf, token index)),
    tokens = list of anno lists [(ascii, lemma, pos, morph)]."""
    root = ET.parse(path).getroot()
    hdr = root.find('header').text or ''
    head = dict(re.findall(r'^([\w-]+): (.*)$', hdr, re.M))
    order, tok_of, utf, annos = [], {}, {}, []
    for ti, t in enumerate(root.findall('token')):
        for d in t.findall('tok_dipl'):
            order.append(d.get('id')); tok_of[d.get('id')] = ti; utf[d.get('id')] = d.get('utf') or ''
        al = []
        for a in t.findall('tok_anno'):
            g = lambda k: (a.find(k).get('tag') if a.find(k) is not None else None)
            al.append((a.get('ascii') or '', g('lemma'), g('pos'), g('morph')))
        annos.append(al)
    idx = {d: i for i, d in enumerate(order)}
    lay = root.find('layoutinfo')
    lines = {l.get('id'): l.get('range') for l in lay.findall('line')}
    cols = {c.get('id'): c.get('range') for c in lay.findall('column')}

    def expand(rng, ids):
        a, _, b = rng.partition('..')
        b = b or a
        return [ids[i] for i in range(ids.index(a), ids.index(b) + 1)] if ids else []
    line_ids, col_ids = list(lines), list(cols)
    pages = []
    for p in lay.findall('page'):
        name = f"f{p.get('no')}{p.get('side') or ''}"
        pls = []
        for c in expand(p.get('range'), col_ids):
            for l in expand(cols[c], line_ids):
                a, _, b = lines[l].partition('..')
                b = b or a
                pls.append([(utf[order[i]], tok_of[order[i]]) for i in range(idx[a], idx[b] + 1)])
        pages.append(dict(name=name, lines=pls))
    return head, pages, annos


def level_lines(pages, annos, level):
    """-> list of pages, each a list of lines of tokens at the given level."""
    out = []
    seen = set()
    for p in pages:
        pl_ = []
        for l in p['lines']:
            ws = []
            if level.startswith('как написано'):
                for u, _ in l:
                    w = clean(u)
                    if level != 'как написано':
                        w = w.replace('ſ', 's').replace('í', 'i')
                    if re.search(r'[^\W\d_]', w):
                        ws.append(w)
            else:
                for _, ti in l:
                    if ti in seen:
                        continue
                    seen.add(ti)
                    for asc, lem, pos, morph in annos[ti]:
                        a = clean(asc)
                        if not re.search(r'[^\W\d_]', a):
                            continue
                        ws.append(a if level == 'раскрыто' or not lem else f'{lem.lower()}|{pos}|{morph}')
            if ws:
                pl_.append(ws)
        out.append(pl_)
    return out


def as_pages(pages, lv, key):
    return [dict(key=key, toks=[w for l in pg for w in l], name=p['name'], meta={})
            for p, pg in zip(pages, lv)]


def profile(lines_, rng):
    us = [u for l in lines_ for u in l]
    c = Counter(us)
    e, h = un.excess(lines_, lambda a, b: (a[-1], b[0]), rng)
    s, f1 = un.space(lines_, rng)
    return dict(n=len(us), distinct=len(c) / len(us), hapax=sum(v == 1 for v in c.values()) / len(c),
                mean=sum(map(len, us)) / len(us), h2=voy.h2(us), edge=e, space=s, f1=f1)


def frequent(pages_):
    T = pc.Text(pages_)
    rows, nflat = pc.flat_table(pages_, n_shuf=200)
    n150 = sum(1 for c in T.tot.values() if c >= 150)
    cover = sum(r['n'] for r in rows) / sum(T.tot.values())
    sdet = sorted(pc.sigma_of(r['mu'] + 2 * r['sd']) for r in rows)[len(rows) // 2]
    msig = sorted(r['sig'] for r in rows)[len(rows) // 2]
    flat = ', '.join(r['u'] for r in sorted(rows, key=lambda r: r['z']) if r['flat'])
    return dict(n150=n150, cover=cover, nflat=nflat, ntop=len(rows), sdet=sdet, msig=msig, flat=flat)


def _s(pat, rep):
    r = re.compile(pat)
    return lambda w: r.sub(rep, w)


# letter variants a scribe of the time could write for one letter or sound (pre-registered for step 2)
MERGES_DE = [
    ('ſ = s', _s('ſ', 's')),
    ('í = i', _s('í', 'i')),
    ('j = i', _s('j', 'i')),
    ('y = i', _s('y', 'i')),
    ('v = u', _s('v', 'u')),
    ('ai = ei', _s('ai', 'ei')),
    ('двойные согласные = одинарные', _s(r'([bdfgklmnprtzſs])\1', r'\1')),
    ('-dt / -tt = -t в конце', _s('(dt|tt)$', 't')),
    ('cz / tz = z', _s('[ct]z', 'z')),
    ('th = t', _s('th', 't')),
    ('надстрочные знаки над u, o, a убрать', _s('(?<=[uoa])[̀-ͯ]+', '')),
    ('все буквенные варианты вместе', cm._chain(_s('ſ', 's'), _s('í', 'i'), _s('[jy]', 'i'), _s('v', 'u'),
                                                 _s('ai', 'ei'), _s(r'([bdfgklmnprtzs])\1', r'\1'),
                                                 _s('(dt|tt)$', 't'), _s('[ct]z', 'z'), _s('th', 't'),
                                                 _s('(?<=[uoa])[̀-ͯ]+', ''))),
]


def voynich_profile(n, rng):
    ls = [l['words'] for l in voy.lines(voy.load('data/pages.json')) if l['words']]
    out, k = [], 0
    for l in ls:
        if k >= n:
            break
        l = l[:n - k]; out.append(l); k += len(l)
    return profile(out, rng)


def blocks(pages_, size=20):
    """Same pages, strata cut into consecutive blocks of `size` pages (removes slow drift, like the manuscript's
    sections)."""
    out, cnt = [], Counter()
    for p in pages_:
        k = p['key']; i = cnt[k]; cnt[k] += 1
        out.append(dict(p, key=(k, i // size)))
    return out


def pseudo(pages_, per=300):
    """Real page breaks ignored: each stratum's tokens in reading order, cut into pages of `per` tokens."""
    by, order = {}, []
    for p in pages_:
        if p['key'] not in by:
            by[p['key']] = []; order.append(p['key'])
        by[p['key']] += p['toks']
    out = []
    for k in order:
        for q in pc.prose_pages(by[k], per=per, key=k):
            out.append(dict(q, name=f'{k}-{q["name"]}'))
    return out


def fairness(ref):
    """Flat units under the same conditions for the manuscript and the German manuscripts."""
    print('\n== ровное ядро при одинаковых условиях (31 самая частая единица; ровная = z < 2 по 200 перемешиваниям)')
    print(f"  {'текст и условия':60s} {'150+':>4s} {'σ31':>5s} {'ровных':>7s} {'σ_пор':>6s}  ровные")
    V = pc.voynich_pages()
    vl = [dict(p, key=p['key'][1]) for p in V]
    rows = [('Войнич: слой = раздел + язык (как в 30б)', V),
            ('Войнич: слой = язык A/B', vl),
            ('Войнич: один слой', [dict(p, key='X') for p in V]),
            ('Войнич: раздел + язык, блоки по 20 страниц', blocks(V)),
            ('Войнич: стр. по 300 слов подряд, слой = раздел + язык', pseudo(V))]
    for path, title in MAIN[:1]:
        head, pages, annos = load(os.path.join(ref, path + '.xml'))
        P = as_pages(pages, level_lines(pages, annos, 'как написано'), 'F116')
        N = as_pages(pages, level_lines(pages, annos, 'норма'), 'F116')
        rows += [('F116 как написано: один слой', P), ('F116 как написано: блоки по 20 страниц', blocks(P)),
                 ('F116 как написано: стр. по 300 слов, один слой', pseudo(P)),
                 ('F116 норма: блоки по 20 страниц', blocks(N)), ('F116 норма: стр. по 300 слов', pseudo(N))]
    pool_w, pool_n = [], []
    for path in POOL:
        head, pages, annos = load(os.path.join(ref, path + '.xml'))
        k = os.path.basename(path)
        pool_w += as_pages(pages, level_lines(pages, annos, 'как написано'), k)
        pool_n += as_pages(pages, level_lines(pages, annos, 'норма'), k)
    rows += [('1400–1450, как написано: блоки по 20 страниц', blocks(pool_w)),
             ('1400–1450, как написано: стр. по 300 слов, слой = рукопись', pseudo(pool_w)),
             ('1400–1450, норма: блоки по 20 страниц', blocks(pool_n)),
             ('1400–1450, норма: стр. по 300 слов, блоки по 20', blocks(pseudo(pool_n)))]
    for name, pg in rows:
        fr = frequent(pg)
        print(f"  {name:60s} {fr['n150']:4d} {fr['msig']:5.2f} {fr['nflat']:3d}/{fr['ntop']:<3d} {fr['sdet']:6.2f}  "
              f"{fr['flat'][:60]}", flush=True)
    # per manuscript of the pool, normalised level, own pages and 300-word pages
    print(f"\n  {'рукопись (норма)':44s} {'слов':>6s} {'стр.':>5s}   {'свои страницы':>22s}   {'стр. по 300 слов':>22s}")
    for path in POOL:
        head, pages, annos = load(os.path.join(ref, path + '.xml'))
        N = as_pages(pages, level_lines(pages, annos, 'норма'), 'X')
        a_, b_ = frequent(N), frequent(pseudo(N))
        print(f"  {os.path.basename(path) + ' ' + head.get('text', '')[:30] + ' ' + head.get('date', '')[:10]:44s} "
              f"{sum(len(p['toks']) for p in N):6d} {len(N):5d}   ровных {a_['nflat']:2d}/{a_['ntop']} σ_пор {a_['sdet']:.2f}"
              f"   ровных {b_['nflat']:2d}/{b_['ntop']} σ_пор {b_['sdet']:.2f}", flush=True)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    ref = a[0] if a else REF
    quick = '--quick' in sys.argv
    if '--fair' in sys.argv:
        fairness(ref)
        return
    hdr_p = (f"  {'уровень':28s} {'слов':>6s} {'разных':>7s} {'гапакс':>7s} {'длина':>6s} {'h2':>5s} {'стык':>6s} "
             f"{'пробел':>7s} {'F1':>5s}   {'150+':>4s} {'покр.':>6s} {'σ31':>5s} {'ровных':>7s} {'σ_пор':>6s}  ровные")
    for path, title in MAIN:
        head, pages, annos = load(os.path.join(ref, path + '.xml'))
        print(f"\n== {os.path.basename(path)} {title} ({head.get('library', '')} {head.get('library-shelfmark', '')}; "
              f"страниц {len(pages)})")
        print(hdr_p)
        lv = {L: level_lines(pages, annos, L) for L in LEVELS}
        for L in LEVELS:
            lines_ = [l for pg in lv[L] for l in pg]
            fr = frequent(as_pages(pages, lv[L], 'X'))
            if L != 'норма':
                pr = profile(lines_, random.Random(32))
                ptxt = (f"{pr['n']:6d} {pr['distinct']:7.1%} {pr['hapax']:7.0%} {pr['mean']:6.2f} {pr['h2']:5.2f} "
                        f"{pr['edge']:6.3f} {pr['space']:7.0%} {pr['f1']:5.2f}")
            else:
                n = sum(map(len, lines_)); c = Counter(u for l in lines_ for u in l)
                ptxt = f"{n:6d} {len(c) / n:7.1%} {sum(v == 1 for v in c.values()) / len(c):7.0%}" + ' ' * 37
            print(f"  {L:28s} {ptxt}   {fr['n150']:4d} {fr['cover']:6.1%} {fr['msig']:5.2f} "
                  f"{fr['nflat']:3d}/{fr['ntop']:<3d} {fr['sdet']:6.2f}  {fr['flat'][:70]}", flush=True)
        n = sum(len(l) for pg in lv['как написано'] for l in pg)
        pv = voynich_profile(n, random.Random(32))
        print(f"  {'Войнич, первые ' + str(n) + ' слов':28s} {pv['n']:6d} {pv['distinct']:7.1%} {pv['hapax']:7.0%} "
              f"{pv['mean']:6.2f} {pv['h2']:5.2f} {pv['edge']:6.3f} {pv['space']:7.0%} {pv['f1']:5.2f}")
        if quick:
            continue
        cm.comove(as_pages(pages, lv['как написано'], 'X'), graphemes, n_shuf=100, n_boot=200,
                  label=f'{os.path.basename(path)}, как написано')
        cm.comove(as_pages(pages, lv['раскрыто'], 'X'), list, extra=cm.LEMMA, n_shuf=100, n_boot=200,
                  label=f'{os.path.basename(path)}, раскрыто')
        cm.merges(as_pages(pages, lv['как написано'], 'X'), label=f'{os.path.basename(path)}, как написано',
                  merge_list=MERGES_DE)
        pl.analyse(as_pages(pages, lv['раскрыто'], 'X'), n_boot=300,
                   label=f'{os.path.basename(path)}, раскрыто: лист против разворота')

    if quick:
        return
    # 12 manuscripts of 1400-1450 together, stratum = manuscript: co-movement classes and letter-variant merges as
    # written. (Flat counts of the pooled set are not comparable: pooling raises the power, see --fair.)
    pool, names = [], []
    for path in POOL:
        head, pages, annos = load(os.path.join(ref, path + '.xml'))
        names.append(f"{os.path.basename(path)} {head.get('date', '')[:12]}")
        pool += as_pages(pages, level_lines(pages, annos, 'как написано'), os.path.basename(path))
    print('\n== рукописи 1400–1450 вместе (слой = рукопись): ' + '; '.join(names))
    cm.comove(pool, graphemes, n_shuf=100, n_boot=200, label='1400–1450 вместе, как написано')
    cm.merges(pool, label='1400–1450 вместе, как написано', merge_list=MERGES_DE)


if __name__ == '__main__':
    main()
