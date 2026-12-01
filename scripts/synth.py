"""Test 21. Put everything found so far into one generator and see what is left.
Parts, all fitted on even pages:
  1. words: the letter chain with a 3-sign memory of test 10 (it reproduces the size of the vocabulary; the slot chain
     covers only the 82 % of words that fit the template), one per language (A, B);
  2. page vocabulary: with probability c a word is an exact copy of a random earlier word of the same page (no recency);
  3. junction: of K candidate words, one is chosen with weight P(first sign | last sign of previous word) / P(first sign)
     (inside lines; at line start the 'previous sign' is '^', estimated from line-first words with the line rule removed);
  4. line rules: on line-first words (not paragraph-first) starting ch/sh one sign is prepended with the observed rate;
     on line-last words -r/-l becomes -m with the observed rate.
c is tuned on even pages to the share of distinct words and adjacent repeats. Scored on odd pages on what was NOT tuned:
hapax share, the distance profile of test 9 (d = 1, 2, 10, 30), repeat at d=2 vs d=1, the word above, page spread (test 20),
the line-break pairs, and — as a sanity check of part 3 — the edge coupling.
usage: synth.py pages.json"""
import os, sys, random
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import voy
import slotgen as sg, selfcopy as scp, junction as jn, linerules as lr, neighbors as nb, burst as bu

K = 24
ORDER = 3


def letters_fit(words, k=ORDER):
    m = defaultdict(Counter)
    for w in words:
        s = '^' * k + w + '$'
        for i in range(k, len(s)): m[s[i - k:i]][s[i]] += 1
    return m


def letters_gen(m, n, rng, k=ORDER):
    out = []
    while len(out) < n:
        ctx, w = '^' * k, ''
        while True:
            ch = sg.draw(m[ctx], rng)
            if ch == '$' or len(w) > 20: break
            w += ch; ctx = (ctx + ch)[-k:]
        if w: out.append(w)
    return out


def fit(ls, signs):
    """Everything the generator needs, from line dicts (one language or all)."""
    S = lr.strip(ls, signs)
    chain = {}
    for lang in 'AB':
        chain[lang] = letters_fit([w for l in S if l['lang'] == lang for w in l['words']])
    # junction weights: inside lines, certain spaces; '^' = line start (not paragraph), on stripped words
    pr = [(a[-1], b[0]) for l in S for a, b, s in zip(l['words'], l['words'][1:], l['seps'][1:]) if s == '.']
    pr += [('^', l['words'][0][0]) for l in S if l['words'] and not l['par']]
    first = Counter(b for _, b in pr); n = len(pr); by = defaultdict(Counter)
    for a, b in pr: by[a][b] += 1
    W = {a: {b: (c[b] / sum(c.values())) / (first[b] / n) for b in c} for a, c in by.items() if sum(c.values()) >= 50}
    # line-start rule: share of line-first ch/sh words (after stripping) that carried an added sign, and which sign
    added = Counter(); cs = 0
    for l, s in zip(ls, S):
        if l['words'] and not l['par'] and s['words'][0][:2] in ('ch', 'sh'):
            cs += 1
            if l['words'][0] != s['words'][0]: added[l['words'][0][0]] += 1
    p_add = sum(added.values()) / max(cs, 1)
    # line-end rule: fraction of -r/-l line-last words that became -m (excess of -m over mid-line)
    last = [l['words'][-1] for l in ls if len(l['words']) >= 2]; mid = [w for l in ls for w in l['words'][1:-1]]
    m_last = sum(w.endswith('m') for w in last) / len(last); m_mid = sum(w.endswith('m') for w in mid) / len(mid)
    rl_last = sum(w[-1] in 'rl' for w in last) / len(last)
    p_m = max(0., m_last - m_mid) / (rl_last + max(0., m_last - m_mid))
    return dict(chain=chain, W=W, added=added, p_add=p_add, p_m=p_m)


def generate(shape, M, c, rng):
    """shape: list of (lang, [(par flag, words in line), ...]). Returns pages → lines → words."""
    out = []
    for lang, lines in shape:
        hist = []; page = []
        for par, n in lines:
            line = []
            for i in range(n):
                prev = '^' if i == 0 else line[-1][-1]
                if hist and rng.random() < c:
                    cands = [rng.choice(hist) for _ in range(K)]
                else:
                    cands = letters_gen(M['chain'][lang], K, rng)
                w = M['W'].get(prev if not (i == 0 and par) else None)
                wts = [w.get(x[0], .05) if w else 1 for x in cands]
                word = rng.choices(cands, wts)[0]
                hist.append(word); line.append(word)
            if line and not par and line[0][:2] in ('ch', 'sh') and rng.random() < M['p_add']:
                line[0] = rng.choices(list(M['added']), list(M['added'].values()))[0] + line[0]
            if len(line) >= 2 and line[-1][-1] in 'rl' and rng.random() < M['p_m']:
                line[-1] = line[-1][:-1] + 'm'
            page.append(line)
        out.append(page)
    return out


def shape_of(ls):
    pg = {}; order = []
    for l in ls:
        if l['page'] not in pg: pg[l['page']] = (l['lang'], []); order.append(l['page'])
        pg[l['page']][1].append((l['par'], len(l['words'])))
    return [pg[p] for p in order if pg[p][0] in ('A', 'B')]


def score(name, pages, rng, keys):
    f, e, prof, vert = scp.summary(pages, rng)
    lb = nb.linebreak(pages); (oi, ei), (oa, ea) = lb['inside'], lb['across']
    sp = bu.spread([(k, [w for l in p for w in l if w is not None]) for k, p in zip(keys, pages)])
    mid = sorted(o / e_ for w, (c, o, e_) in sp.items() if 50 <= c <= 149 and e_ < .9 * len(pages))
    med = mid[len(mid) // 2] if mid else float('nan')
    print(f"  {name:34s}{f['ttr']:7.1%}{f['reps']:6.1f}{f['hapax']:7.0%}{e:7.3f}"
          + ''.join(f"{prof[d][0]:6.2f}{prof[d][1]:6.2f}" for d in (1, 2, 10, 30))
          + f"{vert:7.2f}{oa[1] / ea[1]:7.2f}{med:7.2f}")


if __name__ == '__main__':
    rng = random.Random(21)
    P = voy.load(sys.argv[1])
    L = [l for l in voy.lines(P) if l['words'] and l['lang'] in ('A', 'B')]
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    even = {p for i, p in enumerate(pages) if i % 2 == 0}
    Le = [l for l in L if l['page'] in even]; Lo = [l for l in L if l['page'] not in even]
    signs = lr.derive(Le); M = fit(Le, signs)
    print(f"параметры с чётных страниц: знаки начала строки {''.join(signs)}, доля прибавления {M['p_add']:.0%},"
          f" доля -r/-l → -m в конце строки {M['p_m']:.0%}")
    sh_e = shape_of(Le); sh_o = shape_of(Lo)
    flat = lambda pg: [w for p in pg for l in p for w in l]
    tf = voy.fingerprint([w for l in Le for w in l['words']]); best = None
    for c in (0., .05, .1, .15, .2, .3, .4):
        f = voy.fingerprint(flat(generate(sh_e, M, c, random.Random(1))))
        loss = ((f['ttr'] - tf['ttr']) / tf['ttr']) ** 2 + ((f['reps'] - tf['reps']) / tf['reps']) ** 2
        print(f"  c={c:.2f}: разных {f['ttr']:.1%} (цель {tf['ttr']:.1%}), повторы {f['reps']:.1f} (цель {tf['reps']:.1f})")
        if best is None or loss < best[0]: best = (loss, c)
    c = best[1]; print(f"выбрано c = {c}")

    print(f"\nпроверка на нечётных страницах ({len(sh_o)} стр.)")
    print(f"  {'текст':34s}{'разных':>7s}{'повт':>6s}{'гапакс':>7s}{'стык':>7s}"
          + ''.join(f"{'d=' + str(d) + ' =':>6s}{'±1':>6s}" for d in (1, 2, 10, 30)) + f"{'сверху':>7s}{'перен.':>7s}{'разбр.':>7s}")
    real = []; keys = []
    for p in pages:
        if p in even: continue
        ls = [l for l in Lo if l['page'] == p]
        if ls: real.append([l['words'] for l in ls]); keys.append((ls[0]['section'], ls[0]['lang']))
    score('Войнич, нечётные страницы', real, rng, keys)
    for seed in (2, 3):
        score(f'генератор (зерно {seed})', generate(sh_o, M, c, random.Random(seed)), rng, keys)
    # ablations: which part carries what
    M0 = dict(M, W={}); score('без правила стыка', generate(sh_o, M0, c, random.Random(2)), rng, keys)
    score('без словаря страницы (c = 0)', generate(sh_o, M, 0., random.Random(2)), rng, keys)
    shape_sc = [[n for _, n in lines] for _, lines in sh_o]
    score('самокопирование (раздел 17)', scp.generate(shape_sc, Counter(w for l in Le for w in l['words']), 1.5, .75, random.Random(2)), rng, keys)
    print("\n(«d=… =» и «±1» — одинаковые и «±1 знак» пары относительно словаря страницы, как в тесте 9; «сверху» — тест 9;"
          " «перен.» — ±1 через перенос строки против словаря страницы; «разбр.» — медиана разброса слов частоты 50–149, тест 20)")
