"""Section 92: the bit budget of a word, and a writing layer (letter -> group of signs) on top of the A13 scribal rule.

Section 85 named the next step: a layer that writes each letter as a group of signs, on top of a short scribal rule on
Dante (A13). Here h2 counts the word boundary as a sign (voy.h2), so a word costs h2 x (length + 1) bits. An invertible
letter -> group table cannot lower that number, and the scribal rule only adds variants. The ceiling allowed by the
section-85 tolerances is (h2 + 0.15) x (length + 0.3 + 1) of the manuscript. So the question is put as a budget:
  arm 1  budget map: bits per word, length, h2, share of distinct words and hapax share of each base on 34,857 words:
         Dante, Caesar, German prose, Decameron in four forms (whole words; abbreviated; no vowels; both: simple.abbrev,
         simple.novowels, the transform applied to the whole text first, then cut), Ramayana, Torah, Welsh verse, Iliad,
         Pali, Quran (whole words);
  arm 2  real tables on Dante (abbrevcombo.build_positional and build_neutral, the neutral one a control without
         information about the place in the word) at mean lengths 5.0, 6.0, 7.0, 8.5;
  arm 3  order of layers on the 16 rule variants selected in section 85 (Dante, length 5.0, both tables):
         table -> rule and rule -> table. The table is built once with a fixed set of 8 extra signs (the variant signs
         of the rule, PUA 0xE100..0xE107) and is the same in both orders; in rule -> table the variant signs get codes
         from that construction, in table -> rule the rule acts on the written signs and its variants stay single signs.
         The rule uses the seed of section 85 (SEED + 1000 + grid index) in both orders.
Gates: G1 without a table the script repeats the manuscript and Dante rows and the same 16 variants of section 85;
G2 every table is invertible, distinct words and hapaxes unchanged; G3 the line-edge measures (a13_residual selftest);
G4 realised mean length within 0.05 of the target; G5 the bound on a known answer (synthetic text, seeds SEED + 9201,
SEED + 9202): doubling a letter with a fixed second sign keeps bits per word, random invertible tables never lower them,
a table that merges two letters does (so the stop check can fire). The run stops if any table lowers bits per word of
its own input by more than 0.05.
usage: python3 -I scripts/a13_verbose.py --selftest | --gates | --real"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import os
import random
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import abbrevcombo as AC
import corpora_g10 as CG
import narrow_rule as NR
import sandhi as sd
import simple as sm
import units as un
import voy

N = sd.N
TARGETS = (5.0, 6.0, 7.0, 8.5)
EXTRA = [chr(NR.PUA_BASE + i) for i in range(8)]
DANTE_OFFSET = 90            # Dante is the second base of the A13 grid: 3 kinds x 5 n x 3 tsets x 2 p = 90 per base
STOP = 0.05
W_BAND = (0.15, 0.21)        # A13 selection: junction strength
R_MAX = 0.15                 # A13 selection: across / within
# printed in findings.md, section 85 (G1 compares at the printed precision)
S85_MS = dict(within=('%.3f', '0.181'), ratio=('%.1f', '5.5'), h2=('%.2f', '2.11'), hapax=('%.1f', '68.1'),
              types=('%d', '7041'), mlen=('%.2f', '4.99'), start=('%+.2f', '+0.81'), end=('%+.2f', '+0.56'))
S85_DANTE = dict(within=('%.3f', '0.093'), ratio=('%.1f', '3.6'), h2=('%.2f', '3.08'), hapax=('%.1f', '62.8'),
                 types=('%d', '7025'), mlen=('%.2f', '4.16'), start=('%+.2f', '+0.16'), end=('%+.2f', '+0.41'))
S85_RANGES = dict(within=('%.3f', '0.150', '0.208'), ratio=('%.1f', '1.6', '2.3'), h2=('%.2f', '3.06', '3.15'),
                  hapax=('%.1f', '63.2', '64.6'), types=('%d', '7144', '7713'), mlen=('%.2f', '4.16', '4.30'))


# ---------- bits per word ----------

def words(chs):
    return [w for l in sd.flat(chs) for w in l]


def bits(ws):
    return voy.h2(ws) * (sum(map(len, ws)) / len(ws) + 1)


def htot(ws):
    """Total plug-in entropy of the sign sequence per word: exactly invariant under an added determined sign."""
    return voy.h2(ws) * (sum(len(w) + 1 for w in ws) - 1) / len(ws)


def vocab(ws):
    c = Counter(ws)
    return len(c), sum(v == 1 for v in c.values()) / len(c)


def pct(m, k):
    return 100 * m[k] if k in ('ratio', 'hapax') else m[k]


# ---------- bases, whole text first (no cut), so that a transform can be applied before the cut ----------

def full_dante():
    """narrow_rule.load_dante without the final cut (in memory, nothing written to data/)."""
    with open('data/verse/dante.txt', encoding='utf-8') as f:
        t = ''.join(l for l in f if not re.match(r'[a-z]{2,3}:', l))
    t = t.replace('’', '').replace("'", '')
    out = []
    for ch in re.split(r'\n==[^=\n]+==\n', t)[1:]:
        cl = []
        for l in ch.split('\n'):
            if l.lstrip().startswith('<'):
                continue
            l = re.sub(r'\[p\.[^\]]*\]', ' ', l)
            if re.search(r'fonte del testo|Citazioni di questo|Decameron|Indice', l):
                continue
            ws = un.norm(l)
            if ws:
                cl.append(ws)
        if cl:
            out.append(cl)
    return out


def full_caesar():
    return sd.blocks(un.chop([un.norm(open('data/ref/latin.words', encoding='utf-8').read())]))


def full_german():
    import period_ms as pm
    import same_position as SP
    return [[l for l in pg if l] for p in pm.POOL[:6] for pg in SP.german_pages(p) if any(pg)]


def full_decameron():
    return sd.blocks(un.chop([l for l in un.chapters('data/verse/decameron.txt', True) if len(l) >= 5], 9))


LATIN = (('Данте', full_dante, NR.load_dante), ('Цезарь', full_caesar, sd.caesar),
         ('Немецкая проза', full_german, sd.german), ('Декамерон', full_decameron, NR.load_decameron))
FORMS = (('целые слова', lambda x: x), ('сокращения', sm.abbrev), ('без гласных', sm.novowels),
         ('сокр. + без гл.', lambda x: sm.novowels(sm.abbrev(x))))


def check_cut(chs, name):
    ls = sd.flat(chs)
    if any(not l for l in ls) or any(not w for l in ls for w in l):
        raise SystemExit(f'{name}: empty line or word after the cut')
    return chs


def other_bases():
    S, _, _, _ = sd.ramayana()
    T, _ = sd.torah()
    W, _ = sd.welsh_verse()
    I, _ = CG.iliad()
    P, _ = CG.pali()
    Q, _ = CG.quran('simple')
    return [('Рамаяна (с сандхи)', S), ('Тора', T), ('валлийский стих', sd.cut(W)), ('«Илиада»', I),
            ('пали', P), ('Коран, simple', Q)]


# ---------- tables ----------

def inventory(chs, extra=()):
    cnt = Counter(c for w in words(chs) for c in w)
    return sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])), list(extra)


def build(kind, chs, target, extra=()):
    av, ex = inventory(chs, extra)
    n = len(words(chs))
    if kind == 'позиц.':
        return AC.build_positional(av, ex, n, target=target)
    return AC.build_neutral(av, ex, n, target=target)


def encode(chs, enc):
    return AC.encode_pages(chs, enc)


def g2_check(src, out, enc, meta, tag):
    rt = AC.verify_roundtrip(src, out, enc, meta)
    a, b = vocab(words(src)), vocab(words(out))
    ok = rt['rate'] == 1.0 and rt['colliding_types'] == 0 and a == b
    if not ok:
        raise SystemExit(f'G2 FAILED {tag}: {rt}, vocab {a} -> {b}')
    return ok


def stop_check(src_ws, out_ws, tag):
    d = bits(out_ws) - bits(src_ws)
    if d < -STOP:
        raise SystemExit(f'STOP: {tag} lowers bits per word of its input by {-d:.3f} (> {STOP})')
    return d


# ---------- G5: the bound on a known answer ----------

def synthetic(seed, n_words=6000, k=12):
    rng = random.Random(seed)
    alph = [chr(ord('a') + i) for i in range(k)]
    trans = {a: [rng.random() ** 3 for _ in alph] for a in ['#'] + alph}
    ws = []
    for _ in range(n_words):
        L = 1 + min(7, int(rng.expovariate(1 / 3.5)))
        prev, w = '#', ''
        for _ in range(L):
            prev = rng.choices(alph, weights=trans[prev])[0]
            w += prev
        ws.append(w)
    lines = [ws[i:i + 9] for i in range(0, len(ws), 9)]
    return sd.blocks(lines), alph


def random_prefix_code(alph, rng, out='ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
    codes = {}
    for a in alph:
        while True:
            c = ''.join(rng.choice(out) for _ in range(rng.choice((1, 2, 3))))
            if all(not c.startswith(x) and not x.startswith(c) for x in codes.values()):
                codes[a] = c
                break
    return codes


def prefix_decode(w, dec):
    out, cur = [], ''
    for c in w:
        cur += c
        if cur in dec:
            out.append(dec[cur]); cur = ''
    return ''.join(out) if not cur else None


def g5():
    chs, alph = synthetic(NR.SEED + 9201)
    base = words(chs)
    b0 = bits(base)
    top = Counter(c for w in base for c in w).most_common(1)[0][0]
    dbl = {a: a + ('Z' if a == top else '') for a in alph}
    dbl_ws = [''.join(dbl[c] for c in w) for w in base]
    d_dbl = bits(dbl_ws) - b0
    d_tot = htot(dbl_ws) - htot(base)
    rng = random.Random(NR.SEED + 9202)
    ds, bad = [], 0
    for _ in range(200):
        code = random_prefix_code(alph, rng)
        dec = {v: k for k, v in code.items()}
        enc_ws = [''.join(code[c] for c in w) for w in base]
        bad += sum(prefix_decode(e, dec) != w for e, w in zip(enc_ws, base))
        ds.append(bits(enc_ws) - b0)
    two = {c: 'a' if i < len(alph) // 2 else 'b' for i, c in enumerate(alph)}
    merged = [''.join(two[c] for c in w) for w in base]
    d_merge = bits(merged) - b0
    print(f'G5 synthetic text ({len(base)} words, {len(alph)} letters): bits per word {b0:.3f}; doubling "{top}" '
          f'with a fixed second sign: total entropy per word {d_tot:+.1e} (need |x| <= 1e-9), bits per word {d_dbl:+.1e} (the '
          f'factor S / (S - 1) of the pair count); 200 random invertible tables: min {min(ds):+.3f}, max {max(ds):+.3f}, '
          f'decoding errors {bad} (need min >= -{STOP}, 0 errors); the alphabet merged into two signs {d_merge:+.3f} '
          f'(need < -{STOP}: the stop check can fire)')
    return abs(d_tot) <= 1e-9 and abs(d_dbl) <= 1e-3 and min(ds) >= -STOP and bad == 0 and d_merge < -STOP


# ---------- G1: section 85 without a table ----------

def grid_dante(dante):
    """The 90 Dante variants of the A13 grid, with their section-85 seeds."""
    out = []
    idx = DANTE_OFFSET
    for kind in NR.KINDS:
        for n in NR.NS:
            for tset in NR.TSETS:
                for p in NR.PROBS:
                    out.append(dict(kind=kind, n=n, tset=tset, p=p, seed=NR.SEED + 1000 + idx,
                                    tag=f'({kind}) n={n} {tset:<4} p={p}'))
                    idx += 1
    return out


def fmt_match(m, spec):
    bad = []
    for k, (f, want) in spec.items():
        if f % pct(m, k) != want:
            bad.append(f'{k} {f % pct(m, k)} != {want}')
    return bad


def g1(ms, base, dante):
    picked = []
    for v in grid_dante(dante):
        out, meta = NR.apply_rule(dante, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)
        m = AR.measure(out)
        if W_BAND[0] <= m['within'] <= W_BAND[1] and m['ratio'] <= R_MAX and abs(m['hapax'] - base['hapax']) <= .02:
            picked.append(dict(v, m=m, out=out, meta=meta))
    bad = fmt_match(ms, S85_MS) + [f'Данте: {x}' for x in fmt_match(base, S85_DANTE)]
    for k, (f, lo, hi) in S85_RANGES.items():
        xs = [pct(p['m'], k) for p in picked]
        if (f % min(xs), f % max(xs)) != (lo, hi):
            bad.append(f'16 variants {k}: {f % min(xs)}…{f % max(xs)} != {lo}…{hi}')
    if len(picked) != 16:
        bad.append(f'picked {len(picked)} != 16')
    print(f'G1 section 85 without a table: manuscript and Dante rows, {len(picked)} variants selected by W + R + H, '
          f'ranges as printed: ' + ('passed' if not bad else 'FAILED: ' + '; '.join(bad)))
    return not bad, picked


def g2_g4(dante):
    ok, rows = True, []
    for kind in ('позиц.', 'нейтр.'):
        for t in TARGETS:
            enc, meta = build(kind, dante, t)
            out = encode(dante, enc)
            g2_check(dante, out, enc, meta, f'{kind} {t}')
            ml = sum(map(len, words(out))) / len(words(out))
            rows.append(f'{kind} {t}: k = ({meta["k1"]}, {meta["k2"]}, {meta["k3"]}), length {ml:.3f}')
            ok &= abs(ml - t) <= 0.05
        for extra_t in (5.0,):
            enc, meta = build(kind, dante, extra_t, EXTRA)
            assert all(e in enc for e in EXTRA)
            rows.append(f'{kind} {extra_t} + 8 extra signs: k = ({meta["k1"]}, {meta["k2"]}, {meta["k3"]})')
    print('G2 every table invertible, distinct words and hapaxes unchanged: passed')
    print('G4 realised mean length within 0.05 of the target: ' + ('passed' if ok else 'FAILED'))
    for r in rows:
        print('     ' + r)
    return ok


def gates(full=True):
    ok = AR.selftest()
    print('G3 line-edge measures (a13_residual selftest): ' + ('passed' if ok else 'FAILED'))
    ok &= g5()
    print('G5 bound on a known answer: ' + ('passed' if ok else 'FAILED'))
    picked = None
    if full:
        dante = NR.load_dante()
        ms, base = AR.measure(sd.manuscript()), AR.measure(dante)
        ok1, picked = g1(ms, base, dante)
        ok &= ok1
        ok &= g2_g4(dante)
    print('GATES', 'passed' if ok else 'FAILED')
    return ok, picked


# ---------- arms ----------

def arm1(ms_ws):
    h2m, lm = voy.h2(ms_ws), sum(map(len, ms_ws)) / len(ms_ws)
    ceil = (h2m + AR.TOL['h2']) * (lm + AR.TOL['mlen'] + 1)
    print(f'\n== Плечо 1. Бюджет бит на слово (бит = h2 × (длина + 1)); рукопись {bits(ms_ws):.2f}, потолок по допускам '
          f'({h2m:.2f} + 0,15) × ({lm:.2f} + 0,3 + 1) = {ceil:.2f}')
    print(f'  {"текст":<34} {"слов":>6} {"длина":>6} {"h2":>5} {"бит":>6} {"разных":>7} {"гапаксы":>8}  вывод')
    ms_cache = {}

    def ms_vocab(n):
        if n not in ms_cache:
            ms_cache[n] = vocab(words(sd.manuscript(n)))
        return ms_cache[n]

    t, h = ms_vocab(len(ms_ws))
    print(f'  {"рукопись ZL3b, EVA":<34} {len(ms_ws):6d} {lm:6.2f} {h2m:5.2f} {bits(ms_ws):6.2f} '
          f'{100 * t / len(ms_ws):6.1f}% {100 * h:7.1f}%')
    rows = []
    texts = []
    for name, full, orig in LATIN:
        F = full()
        for fname, f in FORMS:
            chs = check_cut(sd.cut(f(F)), f'{name}, {fname}')
            if fname == 'целые слова' and chs != orig():
                raise SystemExit(f'G1: {name} whole words differ from the loader of section 85')
            texts.append((f'{name}, {fname}', chs, fname == 'целые слова'))
    texts += [(n, check_cut(c, n), True) for n, c in other_bases()]
    for name, chs, is_whole in texts:
        ws = words(chs)
        n = len(ws)
        L, H2, B = sum(map(len, ws)) / n, voy.h2(ws), bits(ws)
        ty, hp = vocab(ws)
        mt, mh = ms_vocab(n)
        voc = abs(ty / mt - 1) <= AR.TOL['types'] and abs(hp - mh) <= AR.TOL['hapax']
        verdict = ('закрыта (бит > потолка)' if B > ceil else 'проходит по бюджету' if voc
                   else 'по битам проходит, словарь нет')
        rows.append(dict(name=name, bits=B, voc=voc, verdict=verdict, whole=is_whole))
        note = '' if n == N else f' (рукопись на {n} словах: разных {mt}, гапаксы {100 * mh:.1f}%)'
        print(f'  {name:<34} {n:6d} {L:6.2f} {H2:5.2f} {B:6.2f} {100 * ty / n:6.1f}% {100 * hp:7.1f}%  {verdict}{note}')
    whole = [r for r in rows if r['whole']]
    short = [r for r in rows if not r['whole']]
    print(f'  целыми словами по бюджету проходят: {sum(r["verdict"] == "проходит по бюджету" for r in whole)} из '
          f'{len(whole)}; укороченные виды: по битам {sum(r["bits"] <= ceil for r in short)} из {len(short)}, '
          f'по бюджету (биты и словарь) {sum(r["verdict"] == "проходит по бюджету" for r in short)}')
    return ceil


def arm2(dante, ms):
    base_ws = words(dante)
    b0 = bits(base_ws)
    bm = AR.measure(dante)
    print(f'\n== Плечо 2. Настоящие таблицы на Данте (основа: {b0:.2f} бит на слово, h2 {bm["h2"]:.2f}, стык '
          f'{bm["within"]:.3f}, перенос {100 * bm["ratio"]:.1f}%)')
    print(f'  {"таблица":<16} {"k1,k2,k3":>10} {"длина":>6} {"h2":>5} {"бит":>6} {"прибавка":>8} {"стык":>6} '
          f'{"перен":>6} {"разных":>6} {"гап.":>6}  h2 в допуске')
    for kind in ('позиц.', 'нейтр.'):
        for t in TARGETS:
            enc, meta = build(kind, dante, t)
            out = encode(dante, enc)
            ws = words(out)
            d = stop_check(base_ws, ws, f'{kind} {t}')
            m = AR.measure(out)
            ok = abs(m['h2'] - ms['h2']) <= AR.TOL['h2']
            print(f'  {kind + " " + str(t):<16} {meta["k1"]:>3},{meta["k2"]:>2},{meta["k3"]:>2} {m["mlen"]:6.2f} '
                  f'{m["h2"]:5.2f} {bits(ws):6.2f} {d:+8.2f} {m["within"]:6.3f} {100 * m["ratio"]:5.1f}% '
                  f'{m["types"]:6d} {100 * m["hapax"]:5.1f}%  {"да" if ok else "нет"}')


def pairs_within(chs):
    return sum(len(l) - 1 for l in sd.flat(chs) if l)


def holds(m):
    return W_BAND[0] <= m['within'] <= W_BAND[1] and m['ratio'] <= R_MAX


def arm3(dante, picked):
    print('\n== Плечо 3. Порядок слоёв на 16 вариантах раздела 85 (длина 5,0; таблица с 8 добавочными знаками, одна '
          'и та же в обоих порядках)')
    npairs = pairs_within(dante)
    for kind in ('позиц.', 'нейтр.'):
        enc, meta = build(kind, dante, 5.0, EXTRA)
        encD = encode(dante, enc)
        g2_check(dante, encD, enc, meta, f'{kind} 5.0 + extra')
        stop_check(words(dante), words(encD), f'{kind} 5.0 + extra on Dante')
        print(f'\n  -- {kind} (k = {meta["k1"]}, {meta["k2"]}, {meta["k3"]})')
        print(f'  {"вариант":<24} {"без табл.":>9} | {"правило → таблица":^30} | {"таблица → правило":^30}')
        print(f'  {"":<24} {"стык":>9} | {"стык":>6} {"перен":>6} {"бит":>6} {"срабат.":>9} | {"стык":>6} '
              f'{"перен":>6} {"бит":>6} {"срабат.":>9}')
        cnt = Counter()
        falls = []
        for v in picked:
            rt = encode(v['out'], enc)
            if any(c not in enc for w in words(v['out']) for c in w):
                raise SystemExit('rule -> table: a sign without a code')
            stop_check(words(v['out']), words(rt), f'{kind} after {v["tag"]}')
            m_rt = AR.measure(rt)
            tr, meta_tr = NR.apply_rule(encD, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)
            m_tr = AR.measure(tr)
            e_rt = v['meta']['eligible'] / npairs
            e_tr = meta_tr['eligible'] / pairs_within(encD)
            cnt['rt'] += holds(m_rt)
            cnt['tr'] += holds(m_tr)
            falls.append(v['m']['within'] / m_rt['within'] if m_rt['within'] > 0 else float('inf'))
            print(f'  {v["tag"]:<24} {v["m"]["within"]:9.3f} | {m_rt["within"]:6.3f} {100 * m_rt["ratio"]:5.1f}% '
                  f'{bits(words(rt)):6.2f} {100 * e_rt:8.1f}% | {m_tr["within"]:6.3f} {100 * m_tr["ratio"]:5.1f}% '
                  f'{bits(words(tr)):6.2f} {100 * e_tr:8.1f}%')
        falls.sort()
        for key, name in (('rt', 'правило → таблица'), ('tr', 'таблица → правило')):
            c = cnt[key]
            verdict = 'держится' if c >= 12 else 'не держится' if c <= 4 else 'не решено'
            print(f'  {name}: стык в допуске A13 (W {W_BAND[0]}–{W_BAND[1]}, перенос ≤ {int(100 * R_MAX)} %) '
                  f'у {c} из {len(picked)} — {verdict}')
        print(f'  падение стыка в порядке «правило → таблица» (без таблицы / с таблицей): медиана '
              f'{falls[len(falls) // 2]:.1f}, от {falls[0]:.1f} до {falls[-1]:.1f}; не меньше чем втрое у '
              f'{sum(f >= 3 for f in falls)} из {len(falls)}')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    if '--selftest' in args:
        ok, _ = gates(full=False)
        sys.exit(0 if ok else 1)
    ok, picked = gates(full=True)
    if not ok:
        sys.exit(1)
    if '--gates' in args:
        return
    ms_chs = sd.manuscript()
    ms = AR.measure(ms_chs)
    dante = NR.load_dante()
    arm1(words(ms_chs))
    arm2(dante, ms)
    arm3(dante, picked)


if __name__ == '__main__':
    main()
