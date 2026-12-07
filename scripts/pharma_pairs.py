"""Section 89: does the label of a small plant in the pharma section pick out the herbal page with the same plant?

Pairs (pharma fragment <-> herbal page) were made by others from the drawings alone:
  voynich.nu quire pages (R. Zandbergen; data/vnu/q15.html, q19.html):
    "Fragment N appears to be the same plant as on fX"  -> class S (the 9 pairs Stolfi's note 091 also lists)
    "Fragment N shows some similarity with the plant on fX" -> class W
    "Item N: Th.Petersen observes that this is similar to the illustation on fX" -> class W
Label of a fragment: in quire 19 the ZL locus carrying Petersen's number <!N> or <!Nb> (an 'a' suffix is the jar);
on f88-f89 scripts/pharma_labels_manual.tsv. RF1b is read at the same loci.
Candidates for a pair: herbal pages of the same Currier language and hand as its own page, >= 40 paragraph words.
Measures (own page against the other candidates; null: the own page is any candidate, exchangeable):
  M1  label found on the page exactly           (count; exact Poisson-binomial p)
  M1n label within one sign (exact or ed1)       (same)
  M3  rank of the own page by the smallest edit distance from a label word to a page word (mean normalised
      mid-rank; normal approximation with the exact null mean and variance)
  M2  label within one sign of a paragraph-first word of the page (descriptive)
Rule: link found if any of M1, M1n, M3 has p < 0.05/3.

    python3 -I scripts/pharma_pairs.py --pairs      # pair table, no herbal text looked at
    python3 -I scripts/pharma_pairs.py --selftest   # known answers on synthetic data
    python3 -I scripts/pharma_pairs.py --gates      # planted labels on false pairs (the true page excluded)
    python3 -I scripts/pharma_pairs.py --real       # the run (ZL, then RF)
"""
import html
import math
import os
import random
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 8901
ALPHA = 0.05 / 3
MIN_WORDS = 40
GLYPHS = 'acdehiklmnopqrsty'
READINGS = {'ZL': ('data/ZL3b-n.txt', 'data/pages.json'), 'RF': ('data/RF1b-e.txt', 'data/pages_rf.json')}
LOC = re.compile(r"^<(f[0-9]+[rv][0-9]*\.[0-9]+[a-z]?),([@+=*&~])([A-Za-z][A-Za-z0-9])>\s*(.*)$")


# ---------- pairs ----------

def vnu_pairs():
    """-> list of dict(frag, pharma, herbal, cls, wording) from the saved voynich.nu pages."""
    out = []
    for q in ('q15', 'q19'):
        t = open(os.path.join(ROOT, 'data/vnu', q + '.html'), encoding='latin-1').read()
        s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
        # page blocks: "numbered for (cross-)reference: fNN, row 1 ..." gives fragment -> pharma page
        frag_page = {}
        for m in re.finditer(r'(f\d+[rv]\d?), row \d+ ((?:\d+ \*? ?)+)', s):
            for n in re.findall(r'\d+', m.group(2)):
                frag_page[int(n)] = m.group(1)
        pats = [(r'Fragment (\d+) appears to be the same plant as on (f\d+[rv]\d?)', 'S', 'same plant'),
                (r'Fragment (\d+) shows some similarity with the plant on (f\d+[rv]\d?)'
                 r'(?: and with the plant on (f\d+[rv]\d?))?', 'W', 'some similarity'),
                (r'Item (\d+): Th\.\s?Petersen observes that this is similar to the (?:plant )?illustation on '
                 r'(f\d+[rv]\d?)', 'W', 'Petersen')]
        for pat, cls, wording in pats:
            for m in re.finditer(pat, s):
                n = int(m.group(1))
                for h in [g for g in m.groups()[1:] if g]:
                    out.append(dict(frag=n, pharma=frag_page.get(n), herbal=h, cls=cls, wording=wording))
    # one pair per (fragment, herbal page); the stronger class wins
    best = {}
    for p in out:
        k = (p['frag'], p['herbal'])
        if k not in best or (p['cls'] == 'S' and best[k]['cls'] != 'S'):
            best[k] = p
    return sorted(best.values(), key=lambda p: (p['frag'], p['herbal']))


def clean_label(text):
    """Label words: comments dropped, [a:b] -> a (b if a is unreadable), braces dropped; words with ? or @ dropped."""
    text = re.sub(r'<[^>]*>', '', text)
    text = re.sub(r'\[([^:\]]*):([^\]]*)\]', lambda m: m.group(2) if '?' in m.group(1) or not m.group(1) else m.group(1), text)
    text = text.replace('{', '').replace('}', '').replace("'", '')
    return [w for w in re.split(r'[.,]+', text) if w and re.fullmatch(r'[a-z]+', w)]


def raw_loci(path):
    """-> {locus id: (type, raw text)} for one IVTFF file."""
    out = {}
    for line in open(os.path.join(ROOT, path), encoding='utf-8', errors='replace'):
        m = LOC.match(line.rstrip('\n'))
        if m:
            out[m.group(1)] = (m.group(3), m.group(4))
    return out


def label_loci():
    """fragment -> list of ZL loci of its plant label(s), or reason it has none."""
    zl = raw_loci(READINGS['ZL'][0])
    by_num = defaultdict(list)
    for loc, (typ, text) in zl.items():
        m = re.match(r'<!(\d+)(b?)>', text)
        if typ == 'Lf' and m:
            by_num[int(m.group(1))].append(loc)
    manual = {}
    for line in open(os.path.join(ROOT, 'scripts/pharma_labels_manual.tsv'), encoding='utf-8'):
        if line.startswith('#') or line.startswith('page\t'): continue
        f = line.rstrip('\n').split('\t')
        manual[int(f[1])] = ([f[2]] if f[2] else [], f[4])
    return by_num, manual


def build_pairs(reading='ZL'):
    """-> (usable pairs with label words, excluded pairs with reasons)."""
    loci = raw_loci(READINGS[reading][0])
    by_num, manual = label_loci()
    pages = {p['page']: p for p in voy.load(os.path.join(ROOT, READINGS[reading][1]))}
    use, skip = [], []
    for p in vnu_pairs():
        n = p['frag']
        if n in manual:
            locs, note = manual[n]
            if not locs: skip.append((p, 'подпись не сопоставлена: ' + note)); continue
        elif n <= 67:
            skip.append((p, 'нет в таблице f88-f89')); continue
        else:
            locs = by_num.get(n, [])
            if not locs: skip.append((p, 'у фрагмента нет подписи с номером в ZL')); continue
        words = [w for l in locs if l in loci for w in clean_label(loci[l][1]) if len(w) >= 3]
        if not words: skip.append((p, 'подпись нечитаема или короче 3 знаков')); continue
        h = pages.get(p['herbal'])
        if not h or h['meta'].get('I') != 'H': skip.append((p, 'страница не из травника')); continue
        use.append(dict(p, locs=locs, label=words, lang=h['meta'].get('L'), hand=h['meta'].get('H')))
    return use, skip


# ---------- herbal text ----------

def herbal_pages(reading='ZL'):
    """page -> dict(words, firsts, lang, hand) for herbal pages, paragraph text only."""
    P = voy.load(os.path.join(ROOT, READINGS[reading][1]))
    out = {}
    for l in voy.lines(P, kind='P', section='H'):
        d = out.setdefault(l['page'], dict(words=[], firsts=[], lang=l['lang'], hand=l['hand']))
        d['words'] += l['words']
        if l['par'] and l['words']: d['firsts'].append(l['words'][0])
    return out


def candidates(pair, H):
    return sorted(pg for pg, d in H.items()
                  if d['lang'] == pair['lang'] and d['hand'] == pair['hand'] and len(d['words']) >= MIN_WORDS)


# ---------- measures ----------

def ed(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def within1(a, b):
    return a == b or voy.ed1(a, b)


def page_scores(label, d):
    """-> (exact hit, within-one hit, smallest edit distance, first-word within-one hit)."""
    ws = set(d['words'])
    eq = any(w in ws for w in label)
    n1 = eq or any(within1(w, x) for w in label for x in ws)
    dist = min(ed(w, x) for w in label for x in ws) if ws else 99
    fw = any(within1(w, x) for w in label for x in d['firsts'])
    return eq, n1, dist, fw


def table(pairs, H, own_of=None):
    """Per pair: candidate list, index of the own page, scores per candidate. own_of overrides the own page."""
    rows = []
    for i, p in enumerate(pairs):
        cs = candidates(p, H)
        own = own_of[i] if own_of else p['herbal']
        if own not in cs: continue
        rows.append(dict(pair=p, cands=cs, own=cs.index(own), sc=[page_scores(p['label'], H[c]) for c in cs]))
    return rows


def pb_tail(ps, k):
    """P(sum of independent Bernoulli(ps) >= k), exact."""
    dist = [1.0]
    for p in ps:
        nd = [0.0] * (len(dist) + 1)
        for j, v in enumerate(dist):
            nd[j] += v * (1 - p); nd[j + 1] += v * p
        dist = nd
    return sum(dist[k:])


def midrank(dists, i):
    """Normalised mid-rank of candidate i by distance (0 = closest of all, 1 = farthest)."""
    K = len(dists)
    if K < 2: return 0.5
    better = sum(1 for j, x in enumerate(dists) if j != i and x < dists[i])
    ties = sum(1 for j, x in enumerate(dists) if j != i and x == dists[i])
    return (better + 0.5 * ties) / (K - 1)


def analyse(rows):
    res = {}
    for key, idx in (('M1', 0), ('M1n', 1), ('M2', 3)):
        obs = sum(r['sc'][r['own']][idx] for r in rows)
        ps = [sum(s[idx] for s in r['sc']) / len(r['sc']) for r in rows]
        res[key] = dict(obs=obs, exp=sum(ps), p=pb_tail(ps, obs))
    us, m, v = [], 0.0, 0.0
    for r in rows:
        ds = [s[2] for s in r['sc']]
        allu = [midrank(ds, j) for j in range(len(ds))]
        us.append(allu[r['own']])
        mu = sum(allu) / len(allu)
        m += mu; v += sum((u - mu) ** 2 for u in allu) / len(allu)
    n = len(rows)
    z = (sum(us) - m) / math.sqrt(v) if v > 0 else 0.0
    res['M3'] = dict(obs=sum(us) / n if n else float('nan'), exp=m / n if n else float('nan'),
                     p=0.5 * math.erfc(-z / math.sqrt(2)), z=z)
    res['n'] = n
    res['found'] = any(res[k]['p'] < ALPHA for k in ('M1', 'M1n', 'M3'))
    return res


# ---------- planting (known answers) ----------

def mutate(w, rng):
    i = rng.randrange(len(w))
    return w[:i] + rng.choice([g for g in GLYPHS if g != w[i]]) + w[i + 1:]


def planted_H(H, rows, r, variant, rng):
    """Copy of H where, for a share r of the rows, a label word is written into the row's own page."""
    H2 = {k: dict(v, words=list(v['words']), firsts=list(v['firsts'])) for k, v in H.items()}
    k = round(r * len(rows))
    for row in rng.sample(rows, k):
        w = rng.choice(row['pair']['label'])
        if variant == 'near': w = mutate(w, rng)
        d = H2[row['cands'][row['own']]]
        if variant == 'first':
            d['words'][0] = w
            if d['firsts']: d['firsts'][0] = w
            else: d['firsts'] = [w]
        else:
            d['words'][rng.randrange(len(d['words']))] = w
    return H2


def rescore(rows, H2):
    """Scores of the planted own pages only (the rest is unchanged)."""
    out = []
    for r in rows:
        sc = list(r['sc'])
        sc[r['own']] = page_scores(r['pair']['label'], H2[r['cands'][r['own']]])
        out.append(dict(r, sc=sc))
    return out


# ---------- modes ----------

def show_pairs():
    print('== пары по рисункам (voynich.nu, Столфи), подписи по ZL и RF')
    use, skip = build_pairs('ZL')
    rf = {(p['frag'], p['herbal']): p['label'] for p in build_pairs('RF')[0]}
    H = herbal_pages('ZL')
    print(f"  {'фрагм.':>6s} {'фарма':7s} {'травник':7s} {'кл.':3s} {'яз/рука':7s} {'канд.':>5s}  подпись ZL / RF")
    for p in use:
        K = len(candidates(p, H))
        ok = '' if p['herbal'] in candidates(p, H) else '  (своя страница < 40 слов: выпадает)'
        print(f"  {p['frag']:6d} {p['pharma'] or '?':7s} {p['herbal']:7s} {p['cls']:3s} {p['lang']}{p['hand']:6s} {K:5d}  "
              f"{' '.join(p['label'])} / {' '.join(rf.get((p['frag'], p['herbal']), ['—']))}{ok}")
    print(f"\n  исключены ({len(skip)}):")
    for p, why in skip:
        print(f"  {p['frag']:6d} {p['pharma'] or '?':7s} {p['herbal']:7s} {p['cls']:3s}  {why}")
    rows = table(use, H)
    print(f"\n  пригодных пар: {len(rows)} (класс S: {sum(r['pair']['cls'] == 'S' for r in rows)})")


def selftest():
    ok = True
    # Poisson-binomial against brute force
    ps = [0.1, 0.3, 0.5, 0.05]
    for k in range(5):
        bf = 0.0
        for mask in range(16):
            bits = [(mask >> i) & 1 for i in range(4)]
            if sum(bits) >= k:
                pr = 1.0
                for b, p in zip(bits, ps): pr *= p if b else 1 - p
                bf += pr
        ok &= abs(bf - pb_tail(ps, k)) < 1e-12
    ok &= ed('otal', 'otol') == 1 and ed('chol', 'chor') == 1 and ed('daiin', 'aiin') == 1 and ed('ab', 'ba') == 2
    ok &= midrank([0, 1, 1, 2], 0) == 0 and midrank([0, 1, 1, 2], 3) == 1 and midrank([1, 1, 1], 0) == 0.5
    ok &= clean_label('<!212>kold[?:a]rod') == ['koldarod'] and clean_label('otair.cho@152;y') == ['otair']
    # synthetic book: 60 pages of random words, 25 pairs; plant labels on own pages and look
    rng = random.Random(SEED)
    vocab = [''.join(rng.choice(GLYPHS) for _ in range(rng.randint(3, 7))) for _ in range(3000)]
    H = {f'h{i}': dict(words=[rng.choice(vocab) for _ in range(80)], firsts=[], lang='A', hand='1') for i in range(60)}
    for d in H.values(): d['firsts'] = [d['words'][0]]
    pairs = [dict(frag=i, herbal=f'h{i}', label=[rng.choice(vocab)], lang='A', hand='1', cls='W') for i in range(25)]
    rows = table(pairs, H)
    base = analyse(rows)
    hi = analyse(rescore(rows, planted_H(H, rows, 0.4, 'exact', random.Random(1))))
    print(f"  синтетика: без подсадки M1 {base['M1']['obs']} (ожид. {base['M1']['exp']:.2f}), "
          f"с подсадкой 40 %: M1 {hi['M1']['obs']} p={hi['M1']['p']:.2g}, M3 {hi['M3']['obs']:.3f} p={hi['M3']['p']:.2g}")
    ok &= hi['found'] and hi['M1']['obs'] >= 10
    # normal approximation of M3 against Monte Carlo on the unplanted synthetic rows
    u_all = []
    for r in rows:
        ds = [s[2] for s in r['sc']]; u_all.append([midrank(ds, j) for j in range(len(ds))])
    obs = sum(u[r['own']] for u, r in zip(u_all, rows))
    mc_rng = random.Random(2); n_le = 0
    for _ in range(20000):
        n_le += sum(rng_choice(mc_rng, u) for u in u_all) <= obs
    print(f"  M3: p нормальное {base['M3']['p']:.3f}, p Монте-Карло {n_le / 20000:.3f}")
    ok &= abs(base['M3']['p'] - n_le / 20000) < 0.05
    print('  самопроверка:', 'прошла' if ok else 'НЕ ПРОШЛА')
    return ok


def rng_choice(rng, xs):
    return xs[rng.randrange(len(xs))]


def gates(nseed=200):
    print('== ворота: подсадка подписей на ложные пары (настоящая страница травника не используется)')
    use, _ = build_pairs('ZL')
    H = herbal_pages('ZL')
    plans = [(0.0, 'exact'), (0.1, 'exact'), (0.2, 'exact'), (0.3, 'exact'),
             (0.2, 'near'), (0.3, 'near'), (0.2, 'first')]
    # candidate scores do not depend on which candidate is 'own': score once, then move the own index
    base = table(use, H)
    rates = {}
    for r, var in plans:
        fired = defaultdict(int)
        for s in range(nseed):
            rng = random.Random(SEED + 100 + s)
            rows = []
            for b in base:
                others = [j for j in range(len(b['cands'])) if j != b['own']]
                if others: rows.append(dict(b, own=rng.choice(others)))
            res = analyse(rescore(rows, planted_H(H, rows, r, var, rng)) if r else rows)
            fired['правило'] += res['found']
            for k in ('M1', 'M1n', 'M3', 'M2'):
                fired[k] += res[k]['p'] < ALPHA
        rates[(r, var)] = fired['правило'] / nseed
        print(f"  доля {r:.1f}, {var:5s}: правило срабатывает {fired['правило'] / nseed:6.1%}   "
              + '  '.join(f"{k} {fired[k] / nseed:5.1%}" for k in ('M1', 'M1n', 'M3', 'M2')) + f"   (пар {len(rows)})")
    passed = rates[(0.2, 'exact')] >= 0.8 and rates[(0.0, 'exact')] <= 0.05
    print('  ворота (доля 0,2 точно: не меньше 80 %; без подсадки: не больше 5 %):', 'прошли' if passed else 'НЕ ПРОШЛИ')
    return passed, rates


def real():
    for reading in ('ZL', 'RF'):
        use, _ = build_pairs(reading)
        H = herbal_pages(reading)
        rows = table(use, H)
        print(f'\n== настоящий запуск, чтение {reading}')
        print(f"  {'фрагм.':>6s} {'травник':7s} {'кл.':3s} {'канд.':>5s} {'точно':>6s} {'±1':>4s} {'расст.':>6s} {'ранг':>5s} "
              f"{'доля стр. с ±1':>15s}  подпись")
        for r in rows:
            s = r['sc'][r['own']]; ds = [x[2] for x in r['sc']]
            share = sum(x[1] for x in r['sc']) / len(r['sc'])
            print(f"  {r['pair']['frag']:6d} {r['pair']['herbal']:7s} {r['pair']['cls']:3s} {len(r['cands']):5d} "
                  f"{'да' if s[0] else '-':>6s} {'да' if s[1] else '-':>4s} {s[2]:6d} {midrank(ds, r['own']):5.2f} "
                  f"{share:15.0%}  {' '.join(r['pair']['label'])}")
        for name, rr in (('все пары', rows), ('класс S', [r for r in rows if r['pair']['cls'] == 'S'])):
            res = analyse(rr)
            print(f"  {name} ({res['n']}): M1 точно {res['M1']['obs']} из ожид. {res['M1']['exp']:.2f} p={res['M1']['p']:.3f}; "
                  f"M1n ±1 {res['M1n']['obs']} из {res['M1n']['exp']:.2f} p={res['M1n']['p']:.3f}; "
                  f"M3 ранг {res['M3']['obs']:.3f} (ноль {res['M3']['exp']:.3f}) p={res['M3']['p']:.3f}; "
                  f"M2 первое слово {res['M2']['obs']} из {res['M2']['exp']:.2f}"
                  + (f"  → {'связь найдена' if res['found'] else 'связь не найдена'}" if name == 'все пары' else ''))


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else '--pairs'
    if arg == '--pairs': show_pairs()
    elif arg == '--selftest': sys.exit(0 if selftest() else 1)
    elif arg == '--gates': gates()
    elif arg == '--real': real()
    else: print(__doc__)
