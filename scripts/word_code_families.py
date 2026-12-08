"""Section 94: does the whole-word code of section 93 keep the manuscript's families of words one sign apart?

Section 93 left one candidate: Dante written by a whole-word code (positional table, end signs 6, middle signs 4,
heads [1, 0, 0, 0, 4, 11], end sign fastest, target length 4.99), then the scribal rule (A) n = 1, one trigger sign,
p = 1.0, of section 85. It matches junction, cut at the line, h2, length, hapaxes and distinct words. A word code
gives related words of the language unrelated codes, while the manuscript has many words one sign apart, side by
side (sections 7, 28-29, 66) and inside one line (section 29). This script measures that on the candidate.
  measures  (one sign apart = voy.near: both words >= 3 signs, one substitution, insertion or deletion)
    adj    pairs of adjacent words one sign apart, per 1000 words (voy.nears, the '+-1' of section 66)
    share  share of distinct words (>= 3 signs) with at least one word one sign apart in the vocabulary
    mean   mean number of such vocabulary neighbours per distinct word
    line   rate of one-sign pairs among words of one line / rate between a line and 5 random other lines
           (the same partner lines for every coding of Dante); compared as excess over 1
  arm 1  references: manuscript (paragraph text of sections 85-93) and Dante uncoded
  arm 2  three ways to hand out the same codes, each inside its code-length class (lengths, distinct words and
         hapaxes stay the same): frequency order (section 93), alphabetical (a one-part nomenclator: words in
         alphabetical order get codes in order), random (10 seeds); no rule
  arm 3  the candidate rule on top of each, with the section-85 measures (still a candidate of section 93?)
  arm 4  all 16 rule variants of section 85 on top of the frequency code: what the rule alone does to the measures
Tolerances: share +-10 pp; adj, mean and line excess x0.5-2 of the manuscript (as the edge measures of section 85);
the line measure is judged only if the manuscript's excess is at least LINE_MIN.
Gates: G1 section 93 again (16 variants, table without rule, candidate row); G2 section 66 manuscript '+-1' 25.5;
G3 vocabulary neighbours by hashing = brute force on 300 sampled words; G4 known answer: planted line families
(seed SEED + 9421) give line > 1.5, a global shuffle 0.85-1.15, an alphabetical dense code keeps line > 1.2, a random
dense code 0.8-1.25; G5 every assignment invertible, code length of every word as in the frequency code.
usage: python3 -I scripts/word_code_families.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import itertools
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import narrow_rule as NR
import sandhi as sd
import stream as ST
import unit_budget as UB
import voy

TABLE = dict(kind='позиц.', heads=[1, 0, 0, 0, 4, 11], e=6, m=4, order='конец быстрее')
CAND = dict(kind='A', n=1, p=1.0)
N_RAND = 10
SEED_RAND = NR.SEED + 9401
SEED_LINE = NR.SEED + 9411
SEED_PLANT = NR.SEED + 9421
PARTNERS = 5
NB_KEYS = ('adj', 'share', 'mean', 'line')
LINE_MIN = 0.1   # the line measure is judged only if the manuscript's own excess over 1 is at least this


# ---------- measures ----------

def vocab_neighbours(types):
    """{word: number of words one sign apart} over a set of words of >= 3 signs (hashing, no pair loop)."""
    S = set(types)
    sub = defaultdict(list)
    ins = defaultdict(set)
    for w in S:
        for i in range(len(w)):
            sub[w[:i] + '\0' + w[i + 1:]].append(w)
            ins[w[:i] + w[i + 1:]].add(w)
    out = {}
    for w in S:
        nb = set()
        for i in range(len(w)):
            nb.update(sub[w[:i] + '\0' + w[i + 1:]])
            d = w[:i] + w[i + 1:]
            if d in S:
                nb.add(d)
        nb.update(ins.get(w, ()))
        nb.discard(w)
        out[w] = len(nb)
    return out


def line_ratio(ls, seed=SEED_LINE):
    """-> (ratio, one-sign pairs inside lines, pairs inside lines)."""
    i_n = i_p = o_n = o_p = 0
    for l in ls:
        for a, b in itertools.combinations(l, 2):
            i_p += 1
            i_n += voy.near(a, b)
    rng = random.Random(seed)
    for idx, l in enumerate(ls):
        for _ in range(PARTNERS):
            j = rng.randrange(len(ls) - 1)
            j += j >= idx
            for a in l:
                for b in ls[j]:
                    o_p += 1
                    o_n += voy.near(a, b)
    return (i_n / i_p) / (o_n / o_p), i_n, i_p


def fam(chs):
    ls = [l for l in sd.flat(chs) if l]
    ws = [w for l in ls for w in l]
    nb = vocab_neighbours({w for w in ws if len(w) >= 3})
    r, i_n, _ = line_ratio(ls)
    return dict(adj=voy.nears(ws), share=sum(v > 0 for v in nb.values()) / len(nb),
                mean=sum(nb.values()) / len(nb), line=r, line_n=i_n)


def nb_misses(f, fm):
    out = []
    if abs(f['share'] - fm['share']) > .10: out.append('share')
    for k in ('adj', 'mean'):
        if not 0.5 <= f[k] / fm[k] <= 2: out.append(k)
    ex, exm = f['line'] - 1, fm['line'] - 1
    if exm >= LINE_MIN and not 0.5 <= ex / exm <= 2: out.append('line')
    return out


NB_HEAD = f'  {"текст":<30} {"±1 вплотную":>11} {"типов с соседом":>15} {"соседей на тип":>14} {"в строке / в чужой":>18}'


def nb_row(tag, f, fm=None):
    s = (f'  {tag:<30} {f["adj"]:11.1f} {100 * f["share"]:14.1f}% {f["mean"]:14.2f} '
         f'{f["line"]:10.2f} ({f["line_n"]:4d} пар)')
    if fm is not None:
        s += '  ' + (', '.join(nb_misses(f, fm)) or '—')
    return s


# ---------- codes ----------

def freq_code(ws):
    us, _ = UB.unit_counts(ws, 'слова')
    t = TABLE
    return UB.build(t['kind'], t['heads'], t['e'], t['m'], t['order'], us)


def reassign(codes, how, seed=None):
    """Same codes, handed out inside each code-length class: 'alph' (words sorted) or 'rand' (words shuffled)."""
    words, cl = list(codes), list(codes.values())
    out = {}
    rng = random.Random(seed)
    i = 0
    while i < len(cl):
        j = i
        while j < len(cl) and len(cl[j]) == len(cl[i]):
            j += 1
        seg = words[i:j]
        if how == 'alph':
            seg = sorted(seg)
        else:
            rng.shuffle(seg)
        out.update(zip(seg, cl[i:j]))
        i = j
    return out


def encode(chs, codes):
    return [[[codes[w] for w in l] for l in ch] for ch in chs]


def g5_check(base, codes, tag):
    if len(set(codes.values())) != len(codes) or set(codes) != set(base):
        raise SystemExit(f'G5 FAILED {tag}: not invertible')
    if any(len(codes[w]) != len(base[w]) for w in base):
        raise SystemExit(f'G5 FAILED {tag}: code lengths differ from the frequency code')


# ---------- gates ----------

def g3(ws_lists):
    rng = random.Random(NR.SEED + 9431)
    ok = True
    for ws in ws_lists:
        types = sorted({w for w in ws if len(w) >= 3})
        nb = vocab_neighbours(types)
        for w in rng.sample(types, 300):
            ok &= nb[w] == sum(voy.near(w, x) for x in types)
    print('G3 vocabulary neighbours by hashing = brute force (300 sampled words per text): '
          + ('passed' if ok else 'FAILED'))
    return ok


def planted():
    rng = random.Random(SEED_PLANT)
    letters = 'bcdfghjklm'
    stems = sorted({''.join(rng.choice(letters) for _ in range(3)) for _ in range(400)})[:300]
    ends = 'aeiou'
    ls = []
    for _ in range(2000):
        own = rng.sample(stems, 2)
        ls.append([(rng.choice(own) if rng.random() < .5 else rng.choice(stems)) + rng.choice(ends)
                   for _ in range(8)])
    return ls


def g4():
    ls = planted()
    r0 = line_ratio(ls)[0]
    flat = [w for l in ls for w in l]
    random.Random(SEED_PLANT + 1).shuffle(flat)
    r1 = line_ratio([flat[i:i + 8] for i in range(0, len(flat), 8)])[0]
    types = sorted({w for l in ls for w in l})
    space = [''.join(t) for t in itertools.product('abcdefg', repeat=4)]
    alph = dict(zip(types, space))
    sh = list(space)
    random.Random(SEED_PLANT + 2).shuffle(sh)
    rand = dict(zip(types, sh))
    r2 = line_ratio([[alph[w] for w in l] for l in ls])[0]
    r3 = line_ratio([[rand[w] for w in l] for l in ls])[0]
    ok = r0 > 1.5 and 0.85 <= r1 <= 1.15 and r2 > 1.2 and 0.8 <= r3 <= 1.25
    print(f'G4 known answer, {len(types)} planted words: line families {r0:.2f} (need > 1.5), global shuffle '
          f'{r1:.2f} (0.85-1.15), alphabetical dense code {r2:.2f} (> 1.2), random dense code {r3:.2f} (0.8-1.25): '
          + ('passed' if ok else 'FAILED'))
    return ok


def g2():
    M = ST.measures([l['words'] for l in voy.lines(voy.load('data/pages.json'))], glyph_len=True)
    ok = f'{M["near"]:.1f}' == '25.5'
    print(f'G2 section 66 manuscript +-1 per 1000 words: {M["near"]:.1f} (need 25.5): ' + ('passed' if ok else 'FAILED'))
    return ok


def g1(dante, ms):
    base = AR.measure(dante)
    ok, picked = AV.g1(ms, base, dante)
    codes = freq_code(AV.words(dante))
    enc = encode(dante, codes)
    m0 = AR.measure(enc)
    pc = lambda m: dict(m, ratio=100 * m['ratio'], hapax=100 * m['hapax'])  # noqa: E731  (as AR.row prints)
    want0 = dict(within=('%.3f', '0.006'), h2=('%.2f', '2.11'), hapax=('%.1f', '62.8'), mlen=('%.2f', '4.99'))
    bad = [k for k, (f, v) in want0.items() if f % pc(m0)[k] != v]
    cand = [v for v in picked if all(v[k] == x for k, x in CAND.items()) and str(v['tset']).strip() == '1']
    if len(cand) != 1:
        bad.append(f'{len(cand)} candidate variants')
    else:
        out, _ = NR.apply_rule(enc, cand[0]['kind'], cand[0]['n'], cand[0]['tset'], cand[0]['p'], cand[0]['seed'],
                               cross=False)
        mc = AR.measure(out)
        wantc = dict(within=('%.3f', '0.177'), ratio=('%.1f', '-0.2'), h2=('%.2f', '2.14'),
                     hapax=('%.1f', '63.4'), types=('%d', '7293'), mlen=('%.2f', '4.99'),
                     start=('%+.3f', '+0.142'), end=('%+.3f', '+0.335'))
        bad += ['candidate ' + k for k, (f, v) in wantc.items() if f % pc(mc)[k] != v]
    print('G1 section 93 again (table without rule, candidate row): ' + ('passed' if not bad else 'FAILED: '
                                                                          + ', '.join(bad)))
    return ok and not bad, picked, (cand[0] if len(cand) == 1 else None)


def gates(full=True):
    ok = g4()
    picked = cand = None
    if full:
        ok &= g2()
        dante = NR.load_dante()
        ms_chs = sd.manuscript()
        ms = AR.measure(ms_chs)
        ok1, picked, cand = g1(dante, ms)
        ok &= ok1
        base = freq_code(AV.words(dante))
        g5_check(base, reassign(base, 'alph'), 'alph')
        for i in range(N_RAND):
            g5_check(base, reassign(base, 'rand', SEED_RAND + i), f'rand {i}')
        print('G5 every assignment invertible, code lengths as in the frequency code: passed')
        enc = encode(dante, base)
        ok &= g3([AV.words(ms_chs), AV.words(enc)])
    print('GATES', 'passed' if ok else 'FAILED')
    return ok, picked, cand


# ---------- arms ----------

def apply(enc, v):
    return NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]


def holds93(m, ms):
    return AV.holds(m) and not set(AR.misses(m, ms)) & set(UB.CORE)


def summary(tag, fs, fm):
    out = []
    for k in NB_KEYS:
        xs = [f[k] for f in fs]
        sc = 100 if k == 'share' else 1
        out.append(f'{k} {statistics.mean(xs) * sc:.2f} ({min(xs) * sc:.2f}…{max(xs) * sc:.2f})')
    within = sum(not nb_misses(f, fm) for f in fs)
    print(f'  {tag:<30} ' + '; '.join(out) + f'; все четыре меры в допуске у {within} из {len(fs)}')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        ok, _, _ = gates(full=False)
        sys.exit(0 if ok else 1)
    ok, picked, cand = gates(full=True)
    if not ok:
        sys.exit(1)
    if '--gates' in args:
        return
    dante = NR.load_dante()
    ms_chs = sd.manuscript()
    ms = AR.measure(ms_chs)
    fm = fam(ms_chs)

    print('\n== Плечо 1. Опора: рукопись (текст абзацев разделов 85–93) и Данте без кода')
    print('  допуск: типов с соседом ±10 п. п.; ±1 вплотную, соседей на тип и избыток «в строке» сверх 1 — ×0,5–2')
    print(NB_HEAD)
    print(nb_row('рукопись ZL3b, EVA', fm))
    print(nb_row('Данте без кода', fam(dante), fm))

    base = freq_code(AV.words(dante))
    codings = [('частотная (раздел 93)', base), ('алфавитная', reassign(base, 'alph'))]
    rand = [reassign(base, 'rand', SEED_RAND + i) for i in range(N_RAND)]
    ex = ['amor', 'amore', 'amori', 'occhi', 'occhio', 'parlare', 'parlar', 'parla']
    print('\n  примеры кодов: ' + '; '.join(
        f'{w}: ' + ' / '.join(c[w] for _, c in codings) + f' / {rand[0][w]}' for w in ex if w in base)
          + '  (частотная / алфавитная / случайная, зерно 1)')
    print('  первая строка Данте: ' + ' '.join(dante[0][0]))
    for tag, c in codings + [('случайная, зерно 1', rand[0])]:
        print(f'    {tag:<24} ' + ' '.join(c[w] for w in dante[0][0]))

    print('\n== Плечо 2. Одни и те же коды, розданные по-разному внутри класса длины; без правила')
    print(NB_HEAD)
    encs = {}
    for tag, c in codings:
        encs[tag] = encode(dante, c)
        print(nb_row(tag, fam(encs[tag]), fm))
    enc_r = [encode(dante, c) for c in rand]
    fr = [fam(e) for e in enc_r]
    for i, f in enumerate(fr):
        print(nb_row(f'случайная, зерно {i + 1}', f, fm))
    summary('случайная, 10 зёрен', fr, fm)

    print(f'\n== Плечо 3. Правило-кандидат {cand["tag"]} поверх каждой раздачи')
    print(AR.HEAD)
    print(AR.row('рукопись ZL3b, EVA', ms))
    nb_rows = []
    for tag, c in codings:
        out = apply(encs[tag], cand)
        m = AR.measure(out)
        print(AR.row(tag, m, ms) + ('  ← кандидат раздела 93' if holds93(m, ms) else ''))
        nb_rows.append((tag, fam(out)))
    fr3, n93 = [], 0
    for i, e in enumerate(enc_r):
        out = apply(e, cand)
        m = AR.measure(out)
        n93 += holds93(m, ms)
        print(AR.row(f'случайная, зерно {i + 1}', m, ms) + ('  ← кандидат раздела 93' if holds93(m, ms) else ''))
        fr3.append(fam(out))
    print(f'  случайная раздача: кандидатов раздела 93 {n93} из {N_RAND}')
    print(NB_HEAD)
    print(nb_row('рукопись ZL3b, EVA', fm))
    for tag, f in nb_rows:
        print(nb_row(tag + ' + правило', f, fm))
    for i, f in enumerate(fr3):
        print(nb_row(f'случайная {i + 1} + правило', f, fm))
    summary('случайная + правило, 10 зёрен', fr3, fm)

    print('\n== Плечо 4. Все 16 вариантов правила поверх частотной раздачи')
    print(NB_HEAD)
    print(nb_row('рукопись ZL3b, EVA', fm))
    f4 = []
    for v in picked:
        out = apply(encs['частотная (раздел 93)'], v)
        f = fam(out)
        f4.append(f)
        print(nb_row(v['tag'], f, fm))
    summary('16 вариантов', f4, fm)


if __name__ == '__main__':
    main()
