"""Section 30: is the page-level variation of the most frequent words (A5, scripts/pagerates.py) explained by scribe,
quire or the special vocabulary of line edges? Same estimator, other strata. usage: python3 -I scripts/pagerates_check.py (from repo root)"""
import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'scripts'))
import voy, pagerates as pr
from collections import defaultdict
P = voy.load('data/pages.json'); L = voy.lines(P)
def pages(keyf):
    pg = defaultdict(list); key = {}; order = []
    for l in L:
        if l['page'] not in pg: order.append(l['page'])
        pg[l['page']] += l['words']; key[l['page']] = keyf(l)
    return [(key[p], pg[p]) for p in order if len(pg[p]) >= pr.MIN_PAGE_WORDS]
pr.print_header()
for name, f in [('раздел+язык', lambda l: (l['section'], l['lang'])),
                ('раздел+язык+писец', lambda l: (l['section'], l['lang'], l['hand'])),
                ('писец', lambda l: (l['hand'],)),
                ('раздел+язык+писец+тетрадь', lambda l: (l['section'], l['lang'], l['hand'], l['quire']))]:
    r = pr.analyze_corpus(pages(f), n_boot=200)
    for b in ('50-149', '150+'):
        print(pr.fmt_row(f'{name} {b}', r, b))

print('--- без первого и последнего слова строки')
def pages_inner(keyf):
    pg = defaultdict(list); key = {}; order = []
    for l in L:
        if l['page'] not in pg: order.append(l['page'])
        ws = [w for w in l['words']]
        pg[l['page']] += ws[1:-1] if len(ws) >= 3 else []; key[l['page']] = keyf(l)
    return [(key[p], pg[p]) for p in order if len(pg[p]) >= pr.MIN_PAGE_WORDS]
r = pr.analyze_corpus(pages_inner(lambda l: (l['section'], l['lang'])), n_boot=200)
for b in ('50-149', '150+'): print(pr.fmt_row(f'внутр. слова {b}', r, b))
