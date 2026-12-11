"""Section 108: the corpus of Lindemann & Bowern (2020) on our measures. Does any of 294 Wikipedia language samples and
22 historical texts give the manuscript's h2, word length, vocabulary and junction at once, and does any fit the
budget of 14.22 bits per word (section 92)?

Texts (scripts/fetch_lb.sh, github.com/chirila/Voynich-public at decc4caa; not committed, their code not run): the
'full' Wikipedia samples (first 2 MB) and the historical texts as they cleaned them - lower case, no punctuation, one
stream of words without lines; where a manuscript line ended, words are sometimes glued (albert of aixhistoria).
Signs are characters (Unicode code points, as their h2). Each text is cut to its first 34 857 words (the size of the
manuscript's paragraph text); texts shorter than that are reported but are not in the rule. Writing that does not
separate words with spaces (their script column: Chinese, Japanese, Thai, Lao, Khmer, Myanmar) is reported but is not
in the rule; writing that separates syllables (Vietnamese, Tibetan, romanised Hakka and Min) is in it.
Measures (the manuscript: ZL paragraph text, sandhi.manuscript, treated the same way):
  h2      voy.h2 (the word boundary as a sign);
  length  mean characters per word;
  types, hapax  distinct words and the hapax share among them, in the 34 857 words;
  junction  last character of a word -> first of the next, excess over shuffles inside the line (naibbe.junction);
          the texts have no lines, so every text, and the manuscript for its reference, is cut into lines of 9 words;
          and its share of H(first character);
  bits    h2 x (length + 1), section 92.
Tolerances (section 85): h2 +-0.15, length +-0.3, types +-10 %, hapax +-0.05; junction: at least half the manuscript's
in bits and as a share (section 64).
Gates (printed first): G1 our h2 on every whole historical and Voynich file within +-0.03 of their published char.h2;
G2 their 'Full Voynich Maximal Text' gives the manuscript's h2 (+-0.05) and junction (+-25 %); G3 a text shuffled
across lines has junction |x| <= 0.01, and a planted rule (after a word ending in 'a' the next word takes a prefix
'q') raises it by >= 0.02; G4 gluing every 12th word (historical) / 60th word (Wikipedia) to the next changes h2 by
<= 0.05, length by <= 0.15 and junction by <= 0.02 on Dante - a group failing G4 leaves the rule.
Rule (findings.md, section 108, before the run): 'a language gives all four' if at least one text in the rule is in
tolerance for h2, length, vocabulary (types and hapax) and junction at once; otherwise 'none'.
usage: python3 -I scripts/corpora_lb.py [--selftest] [--gates] [--real]
"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import csv
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import naibbe as NB
import sandhi as sd
import voy

N = sd.N
PER = 9
D = 'data/lb'
CAP = 2_000_000
SEED = 108001
NOSPACE = {'Chinese', 'Japanese', 'Thai', 'Lao', 'Khmer', 'Myanmar'}
TOL = AR.TOL
BUDGET = 14.22
WORKERS = 12


# ---------- texts ----------

def read_words(path):
    with open(path, 'rb') as f:
        raw = f.read()
    ws = raw.decode('utf-8', errors='replace').split()
    if len(raw) >= CAP:                      # cut by fetch_lb.sh: the last word may be cut too
        ws = ws[:-1]
    return ws


def published():
    out = {}
    for name in ('Wikipedia_texts_statistics.csv', 'Historical_texts_statistics.csv', 'Voynich_texts_statistics.csv'):
        group = name.split('_')[0]
        with open(os.path.join(D, name), encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                out[r['langs']] = dict(group=group, script=r['scripts'], family=r['fams'], h2=float(r['char.h2']),
                                       words=int(r['word.len']))
    return out


def texts(pub):
    out = []
    for name, p in sorted(pub.items()):
        if p['group'] == 'Voynich':
            continue
        sub = 'wiki' if p['group'] == 'Wikipedia' else 'hist'
        path = os.path.join(D, sub, name)
        if os.path.exists(path):
            out.append((name, sub, path))
    return out


# ---------- measures ----------

def lines9(ws, per=PER):
    return [ws[i:i + per] for i in range(0, len(ws), per)]


def measure(ws):
    ws = ws[:N]
    ls = lines9(ws)
    within = NB.junction(ls)
    h = voy.entropy([b[0] for l in ls for b in l[1:]])
    c = Counter(ws)
    h2 = voy.h2(ws)
    ml = sum(map(len, ws)) / len(ws)
    return dict(n=len(ws), h2=h2, mlen=ml, types=len(c), hapax=sum(v == 1 for v in c.values()) / len(c),
                within=within, share=within / h if h else 0.0, bits=h2 * (ml + 1))


def manuscript():
    return [w for l in sd.flat(sd.manuscript()) for w in l]


def checks(m, M):
    return dict(h2=abs(m['h2'] - M['h2']) <= TOL['h2'], length=abs(m['mlen'] - M['mlen']) <= TOL['mlen'],
                vocab=abs(m['types'] / M['types'] - 1) <= TOL['types'] and abs(m['hapax'] - M['hapax']) <= TOL['hapax'],
                junction=m['within'] >= M['within'] / 2 and m['share'] >= M['share'] / 2)


def _job(args):
    name, sub, path = args
    ws = read_words(path)
    return name, sub, len(ws), measure(ws) if ws else None


# ---------- gates ----------

def glue(ws, every):
    out, i = [], 0
    while i < len(ws):
        if (i + 1) % every == 0 and i + 1 < len(ws):
            out.append(ws[i] + ws[i + 1])
            i += 2
        else:
            out.append(ws[i])
            i += 1
    return out


def plant_q(ws):
    return [w if i == 0 or not ws[i - 1].endswith('a') else 'q' + w for i, w in enumerate(ws)]


def gates(pub, M):
    ok = True
    print('== G1: наш h2 на целых файлах против опубликованного char.h2 (нужно ±0,03)')
    worst = 0.0
    for name, p in sorted(pub.items()):
        if p['group'] == 'Wikipedia':
            continue
        path = os.path.join(D, 'voy' if p['group'] == 'Voynich' else 'hist', name)
        if not os.path.exists(path):
            continue
        ws = read_words(path)
        d = voy.h2(ws) - p['h2']
        worst = max(worst, abs(d))
        print(f'  {name:<38}{len(ws):>8} слов  наш {voy.h2(ws):.3f}  их {p["h2"]:.3f}  {d:+.3f}')
    g1 = worst <= 0.03
    print(f'G1 наибольшее расхождение {worst:.3f} ->', 'passed' if g1 else 'FAILED')
    ok &= g1

    print('\n== G2: их «Full Voynich Maximal Text» на наших мерах')
    v = measure(read_words(os.path.join(D, 'voy', 'Full Voynich Maximal Text')))
    g2 = abs(v['h2'] - M['h2']) <= 0.05 and abs(v['within'] / M['within'] - 1) <= 0.25
    print(f'  их текст: h2 {v["h2"]:.3f}, стык {v["within"]:.3f}, длина {v["mlen"]:.2f}, разных {v["types"]}; '
          f'ZL: h2 {M["h2"]:.3f}, стык {M["within"]:.3f}, длина {M["mlen"]:.2f}, разных {M["types"]}')
    print('G2', 'passed' if g2 else 'FAILED')
    ok &= g2

    print('\n== G3: стык на перемешанном тексте и заложенное правило (Latin_Aix)')
    lat = read_words(os.path.join(D, 'hist', 'Latin_Aix'))[:N]
    sh = lat[:]
    random.Random(SEED).shuffle(sh)
    base, shuf, pl = measure(lat)['within'], measure(sh)['within'], measure(plant_q(lat))['within']
    g3 = abs(shuf) <= 0.01 and pl - base >= 0.02
    print(f'  как есть {base:.4f}; перемешан {shuf:+.4f}; с правилом q- {pl:.4f} (прибавка {pl - base:+.4f})')
    print('G3', 'passed' if g3 else 'FAILED')
    ok &= g3

    print('\n== G4: склейка слов на переносах (Данте)')
    dante = [w for l in sd.flat(sd.dante()) for w in l]
    d0 = measure(dante)
    g4 = {}
    for group, every in (('hist', 12), ('wiki', 60)):
        d1 = measure(glue(dante, every)[:N] if len(dante) > N else glue(dante, every))
        dh, dl, dj = d1['h2'] - d0['h2'], d1['mlen'] - d0['mlen'], d1['within'] - d0['within']
        g4[group] = abs(dh) <= 0.05 and abs(dl) <= 0.15 and abs(dj) <= 0.02
        print(f'  каждое {every}-е: h2 {dh:+.3f}, длина {dl:+.3f}, стык {dj:+.4f}, разных {d1["types"] - d0["types"]:+d}, '
              f'гапаксы {d1["hapax"] - d0["hapax"]:+.3f} -> {"passed" if g4[group] else "FAILED"}')
    print(f'GATES G1 {g1} G2 {g2} G3 {g3} G4 hist {g4["hist"]} wiki {g4["wiki"]}', flush=True)
    return ok, g4


# ---------- the run ----------

def real(pub, M, g4):
    jobs = texts(pub)
    with multiprocessing.get_context('fork').Pool(WORKERS) as p:
        res = p.map(_job, jobs)
    rows = []
    for name, sub, nw, m in res:
        p = pub[name]
        inrule = m is not None and nw >= N and p['script'] not in NOSPACE and g4[sub]
        why = ('' if inrule else 'без пробелов' if p['script'] in NOSPACE else
               f'короче {N}' if nw < N else 'G4' if not g4[sub] else '')
        rows.append(dict(name=name, sub=sub, script=p['script'], nw=nw, m=m, inrule=inrule, why=why,
                         ok=checks(m, M) if m else None, pub_h2=p['h2']))
    rule = [r for r in rows if r['inrule']]
    print(f'\nтекстов {len(rows)}, в правиле {len(rule)} '
          f'(Википедия {sum(r["sub"] == "wiki" for r in rule)}, исторические {sum(r["sub"] == "hist" for r in rule)})')
    print('вне правила:', Counter(r['why'] for r in rows if not r['inrule']))
    print(f'рукопись (строки по 9 слов): h2 {M["h2"]:.3f}, длина {M["mlen"]:.2f}, разных {M["types"]}, '
          f'гапаксы {M["hapax"]:.3f}, стык {M["within"]:.3f} ({M["share"]:.1%}), бит на слово {M["bits"]:.2f}')
    keys = ('h2', 'length', 'vocab', 'junction')
    print('\nв допуске по отдельности:', {k: sum(r['ok'][k] for r in rule) for k in keys})
    print('по парам:')
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            print(f'  {a} + {b}: {sum(r["ok"][a] and r["ok"][b] for r in rule)}')
    for k in keys:
        rest = [x for x in keys if x != k]
        print(f'  все, кроме {k}: {sum(all(r["ok"][x] for x in rest) for r in rule)}')
    allfour = [r for r in rule if all(r['ok'].values())]
    print(f'все четыре: {len(allfour)}', [r['name'] for r in allfour])

    def show(r):
        m = r['m']
        flags = ''.join('+' if r['ok'][k] else '.' for k in keys)
        return (f'  {r["name"]:<26}{r["script"]:<11}{m["h2"]:6.2f}{m["mlen"]:6.2f}{m["types"]:7d}{m["hapax"]:6.2f}'
                f'{m["within"]:8.3f}{m["share"]:7.1%}{m["bits"]:7.2f}  {flags}  {r["why"]}')
    head = f'  {"текст":<26}{"письмо":<11}{"h2":>6}{"длина":>6}{"разных":>7}{"гап.":>6}{"стык":>8}{"доля":>7}{"бит":>7}  h·с·с·ст'

    def dist(r):
        m = r['m']
        return (abs(m['h2'] - M['h2']) / TOL['h2'] + abs(m['mlen'] - M['mlen']) / TOL['mlen']
                + abs(m['types'] / M['types'] - 1) / TOL['types'] + abs(m['hapax'] - M['hapax']) / TOL['hapax'])
    print('\n== 20 текстов, ближайших к рукописи по h2, длине и словарю (сумма отклонений в долях допуска)')
    print(head)
    for r in sorted([r for r in rows if r['m']], key=dist)[:20]:
        print(show(r) + f'  {dist(r):.1f}')
    print(f'\n== Бюджет: бит на слово <= {BUDGET}')
    print(head)
    for r in sorted([r for r in rows if r['m'] and r['m']['bits'] <= BUDGET], key=lambda r: r['m']['bits']):
        print(show(r))
    print(f'\n== Стык не слабее рукописи ({M["within"]:.3f} бита)')
    print(head)
    for r in sorted([r for r in rows if r['m'] and r['m']['within'] >= M['within']], key=lambda r: -r['m']['within']):
        print(show(r))
    print('\n== Все тексты')
    print(head)
    for r in sorted([r for r in rows if r['m']], key=lambda r: (r['sub'], r['name'])):
        print(show(r) + f'  (их h2 по всему тексту {r["pub_h2"]:.2f})')
    print('\nVERDICT:', 'язык даёт все четыре' if allfour else 'ни один текст не даёт всех четырёх')


def selftest():
    assert lines9(list('abcdefghijk')) == [list('abcdefghi'), list('jk')]
    assert glue(['a', 'b', 'c', 'd', 'e'], 2) == ['a', 'bc', 'de']
    assert plant_q(['ba', 'x', 'ca', 'y']) == ['ba', 'qx', 'ca', 'qy']
    m = measure(['qokedy', 'chedy', 'daiin'] * 30)
    assert m['n'] == 90 and m['types'] == 3 and m['hapax'] == 0 and abs(m['bits'] - m['h2'] * (m['mlen'] + 1)) < 1e-12
    M = dict(h2=2.1, mlen=5.0, types=7000, hapax=0.68, within=0.16, share=0.05)
    ok = checks(dict(h2=2.2, mlen=5.25, types=7600, hapax=0.64, within=0.08, share=0.025), M)
    assert ok == dict(h2=True, length=True, vocab=True, junction=True), ok
    assert not checks(dict(h2=2.3, mlen=5.0, types=7000, hapax=0.68, within=0.079, share=0.05), M)['junction']
    print('SELFTEST passed')


def main():
    args = sys.argv[1:]
    selftest()
    if '--selftest' in args:
        return
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    pub = published()
    M = measure(manuscript())
    print(f'CONFIG N={N} per={PER} seed={SEED} tol={TOL} budget={BUDGET} nospace={sorted(NOSPACE)}')
    ok, g4 = gates(pub, M)
    if not ok:
        sys.exit(1)
    if '--real' in args:
        real(pub, M, g4)


if __name__ == '__main__':
    main()
