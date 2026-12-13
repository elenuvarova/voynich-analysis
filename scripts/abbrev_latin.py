"""Letter writing with section-142 abbreviations on non-German bases (Latin, Italian, French Wikipedia 9/29, Dante 9/29).

Section 142 showed on German ReF manuscripts (F229, F120) that abbreviation schemes before the section-141 letter table
give either the bit budget (novowels on F120) or the page excess (truncation, endings), never both ('бюджет или
страница'). Here the same pipeline is run on non-German bases whose pages keep a topic:
  bases   Latin, Italian, French Wikipedia samples in the 9/29 cut with template_filter (near_lb, sections 117-118),
          and Dante (near_lb.dante_words, same filter and cut). A base enters the rule if its own page / other
          (line_ladder, without writing) >= 1.162 (half of the manuscript's excess); the rest are description.
  schemes C0..C5 of section 142 (abbrev_writing.scheme) unchanged, then the letter table of section 141
          (spelling_writing.best_table, unit 'буквы'), then without and with scribal rule A (spelling_writing.rule_on).
  judging section 142 (abbrev_writing.judge): 'в бюджете', 'сохраняет страницу', 'даёт сходство', verdict over rule bases.
  pairs   for each base x scheme: share of base one-sign type pairs merged or broken by the scheme
          (spelling_writing.kept_pairs), share still kept after the letter table, and what share of base / lost pairs
          differ by a vowel (pure vowel difference vs at least one vowel; ASCII aeiouy vs with diacritics).
Gates (before the main run):
  G0  section-93 candidate (SW.setup) and base selection without writing (po >= 1.162).
  G1  on F229 this code repeats rows C0 and C2 (without and with rule A) of section 142 (data/lb/ab1.txt, 3 decimals).
  G2  identity writing of each base repeats its page / other (and kept_pairs == 1.0).
  G3  a base shuffled across the whole text (Latin, fixed seed) gives page / other in [0.95, 1.05] under every scheme
      (without and with rule A).
  G4  all letter tables invertible (checked inside SW.best_table via UB.check_table), non-dropping schemes are functions
      of the word (AB.is_function), and word-level scheme maps match AB.scheme exactly.
usage: python3 -I scripts/abbrev_latin.py [--gates]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py)
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_verbose as AV
import abbrev_writing as AB
import code_pair_anatomy as CP
import family_code_bases as FB
import line_set as LS
import narrow_rule as NR
import near_lb as NL
import ref_bases_code as RB
import simple as SM
import spelling_writing as SW
import unit_budget as UB

G = SW.G
SCHEMES = AB.SCHEMES
PAGE_MIN = SW.PAGE_MIN
SEED_SHUF = NR.SEED + 14401
VOW_ASCII = SM.VOW
VOW_ALL = SM.VOW | set('àâäèéêìîïòôöùûüœ')
BASE_NAMES = ('Latin', 'Italian', 'French', 'Данте')
SHUF_BASE = 'Latin'
BASES = {}
SHUF_PAGES = None


# ---------- bases ----------

def load_base(name):
    if name == 'Данте':
        L = NL.cut(NL.template_filter(NL.dante_words()))
        return NL.pages_of(L)
    return FB.wiki_base(name)


def load_all_bases():
    for name in BASE_NAMES:
        BASES[name] = load_base(name)


def build_shuf_base(name):
    pages, _ = BASES[name]
    ws = [w for pg in pages for l in pg for w in l]
    sh = ws[:]
    random.Random(SEED_SHUF).shuffle(sh)
    return NL.pages_of(NL.cut(sh))


# ---------- scheme mapping & pair anatomy ----------

def scheme_word_map(pages, s, ab):
    """Exact type -> abbreviated-word map ('' if dropped) matching AB.scheme(pages, s)."""
    ws = [w for pg in pages for l in pg for w in l]
    types = set(ws)
    if s == 'С0':
        m = {w: w for w in types}
    elif s == 'С2':
        m = {w: ''.join(c for c in w if c not in SM.VOW) for w in types}
    elif s == 'С3':
        ab1 = SM.abbrev(pages)
        m1 = {}
        for p0, p1 in zip(pages, ab1):
            for l0, l1 in zip(p0, p1):
                for w0, w1 in zip(l0, l1):
                    m1[w0] = w1
        m = {w: ''.join(c for c in m1[w] if c not in SM.VOW) for w in types}
    else:
        assert AB.is_function(pages, ab), f'scheme {s} is not a function of the word'
        m = {}
        for p0, p1 in zip(pages, ab):
            for l0, l1 in zip(p0, p1):
                for w0, w1 in zip(l0, l1):
                    m[w0] = w1
    if s in ('С2', 'С3'):
        rebuilt = AB.clean([[[m[w] for w in l] for l in pg] for pg in pages])
        assert rebuilt == ab, f'word map mismatch for {s}'
    return m


def diff_chars(a, b):
    """Return ('sub', c1, c2) or ('ins', c, None) for a one-sign pair (a, b)."""
    if len(a) == len(b):
        i = next(k for k in range(len(a)) if a[k] != b[k])
        return 'sub', a[i], b[i]
    hi, lo = (a, b) if len(a) > len(b) else (b, a)
    i = next(k for k in range(len(hi)) if hi[:k] + hi[k + 1:] == lo)
    return 'ins', hi[i], None


def is_pure_vowel(d, vow):
    kind, c1, c2 = d
    return (c1 in vow) if kind == 'ins' else (c1 in vow and c2 in vow)


def is_any_vowel(d, vow):
    kind, c1, c2 = d
    return (c1 in vow) if kind == 'ins' else (c1 in vow or c2 in vow)


def pair_stats(pages, s, ab, wenc):
    ws = [w for pg in pages for l in pg for w in l]
    ab_map = scheme_word_map(pages, s, ab)
    tab_map = {w: (wenc[ab_map[w]] if ab_map[w] else '') for w in ab_map}
    kept_s = SW.kept_pairs(ws, ab_map)
    kept_tab = SW.kept_pairs(ws, tab_map)

    nb = CP.near_sets(sorted(set(ws)))
    ne = CP.near_sets(sorted(set(ab_map.values())))

    n_tot = n_kept = n_merged = n_broken = 0
    base_pv_a = base_av_a = base_pv_u = base_av_u = 0
    lost_pv_a = lost_av_a = lost_pv_u = lost_av_u = 0
    merg_pv_a = merg_pv_u = 0

    for a, st in nb.items():
        for b in st:
            if a >= b:
                continue
            n_tot += 1
            d = diff_chars(a, b)
            pva = is_pure_vowel(d, VOW_ASCII)
            ava = is_any_vowel(d, VOW_ASCII)
            pvu = is_pure_vowel(d, VOW_ALL)
            avu = is_any_vowel(d, VOW_ALL)
            base_pv_a += pva
            base_av_a += ava
            base_pv_u += pvu
            base_av_u += avu

            fa, fb = ab_map[a], ab_map[b]
            if s == 'С2':
                assert (fa == fb) == pva, f'С2 merge vs pure-vowel mismatch on ({a}, {b})'
            if fb in ne.get(fa, ()):
                n_kept += 1
            elif fa == fb:
                n_merged += 1
                lost_pv_a += pva
                lost_av_a += ava
                lost_pv_u += pvu
                lost_av_u += avu
                merg_pv_a += pva
                merg_pv_u += pvu
            else:
                n_broken += 1
                lost_pv_a += pva
                lost_av_a += ava
                lost_pv_u += pvu
                lost_av_u += avu

    assert n_tot > 0 and abs(n_kept / n_tot - kept_s) <= 1e-12
    n_lost = n_merged + n_broken
    return dict(
        n_tot=n_tot,
        kept_s=kept_s,
        lost_s=n_lost / n_tot,
        merged_s=n_merged / n_tot,
        broken_s=n_broken / n_tot,
        kept_tab=kept_tab,
        base_pv_a=base_pv_a / n_tot,
        base_av_a=base_av_a / n_tot,
        base_pv_u=base_pv_u / n_tot,
        base_av_u=base_av_u / n_tot,
        lost_pv_a=lost_pv_a / n_lost if n_lost else float('nan'),
        lost_av_a=lost_av_a / n_lost if n_lost else float('nan'),
        lost_pv_u=lost_pv_u / n_lost if n_lost else float('nan'),
        lost_av_u=lost_av_u / n_lost if n_lost else float('nan'),
        merg_pv_a=merg_pv_a / n_merged if n_merged else float('nan'),
        merg_pv_u=merg_pv_u / n_merged if n_merged else float('nan'),
    )


# ---------- core pipeline ----------

def run_scheme(pages, keys, base_x, s, with_pairs=False):
    ab = AB.scheme(pages, s)
    assert all(ab), f'empty page after scheme {s}'
    ab_keys = [keys[0]] * len(ab)
    ws = [w for pg in ab for l in pg for w in l]
    r, codes = SW.best_table(ws, 'буквы')
    wenc = {w: ''.join(codes[u] for u in UB.cut(w, 'буквы')) for w in set(ws)}
    enc = [[[wenc[w] for w in l] for l in pg] for pg in ab]
    _, _, n0 = AB.vocab(pages)
    sh, hx, n1 = AB.vocab(enc)
    out = dict(
        table=f'{r["kind"]} END {r["e"]} MID {r["m"]} цель {r["target"]} {r["order"]}',
        w=SW.row(enc, ab_keys, base_x),
        share_t=sh,
        hapax=hx,
        merged=1 - n1 / n0,
    )
    ruled, ngood = SW.rule_on(enc)
    out['r'] = SW.row(ruled, ab_keys, base_x)
    out['core'] = ngood
    if with_pairs:
        out['pairs'] = pair_stats(pages, s, ab, wenc)
    return out


# ---------- parallel workers ----------

def _base_job(name):
    pages, keys = BASES[name]
    base_x = SW.strx(pages)
    b = SW.row(pages, keys, base_x)
    ident = [[[w for w in l] for l in pg] for pg in pages]
    i = SW.row(ident, keys, base_x)
    ws = [w for pg in pages for l in pg for w in l]
    kp_id = SW.kept_pairs(ws, {w: w for w in set(ws)})
    sh, hx, nt = AB.vocab(pages)
    return name, dict(base=b, ident=i, kp_id=kp_id, base_x=base_x, nwords=len(ws), types=nt, share_t=sh, hapax=hx)


def _gate_job(arg):
    kind, tag, s = arg
    if kind == 'f229':
        pages, _ = RB.load('ref-rub/F229')
        keys = [('-', 'ref-rub/F229')] * len(pages)
        base_x = SW.strx(pages)
        return (kind, tag, s), run_scheme(pages, keys, base_x, s, with_pairs=False)
    pages, keys = SHUF_PAGES
    base_x = SW.strx(pages)
    return (kind, tag, s), run_scheme(pages, keys, base_x, s, with_pairs=False)


def _main_job(arg):
    name, s = arg
    pages, keys = BASES[name]
    base_x = SW.strx(pages)
    return (name, s), run_scheme(pages, keys, base_x, s, with_pairs=True)


# ---------- reference parser for G1 (data/lb/ab1.txt) ----------

def parse_ab1_f229():
    ref = {}
    in_f229 = False
    with open('data/lb/ab1.txt', encoding='utf-8') as f:
        for line in f:
            if line.startswith('== '):
                in_f229 = line.startswith('== ref-rub/F229')
                continue
            if not in_f229:
                continue
            for tag in ('С0 + A', 'С0', 'С2 + A', 'С2'):
                pref = f'  {tag:<34} '
                if line.startswith(pref):
                    rest = line[len(pref):].split()
                    ref[tag] = tuple(rest[:9])  # h2, mlen, bits, po, x, share, rare, FF, lp
                    break
    return ref


def fmt_nums(v):
    return (
        f'{v["h2"]:.2f}', f'{v["mlen"]:.2f}', f'{v["bits"]:.2f}',
        f'{v["po"]:.3f}', f'{v["x"]:.3f}', f'{v["share"]:.2f}',
        f'{v["rare"]:.2f}', f'{v["FF"]:.2f}', f'{v["lp"]:.3f}',
    )


# ---------- gates ----------

def gates():
    global SHUF_PAGES
    ok0 = SW.setup()
    ms = G['ms']
    msw = [w for l in SW.sd.flat(SW.sd.manuscript()) for w in l]
    c = Counter(msw)
    G['vt'] = (len(c) / len(msw), sum(v == 1 for v in c.values()) / len(c))

    load_all_bases()
    SHUF_PAGES = build_shuf_base(SHUF_BASE)

    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        B = dict(pool.map(_base_job, BASE_NAMES))
        g_jobs = [('f229', 'F229', 'С0'), ('f229', 'F229', 'С2')] + [('shuf', SHUF_BASE, s) for s in SCHEMES]
        GR = dict(pool.map(_gate_job, g_jobs))

    print(f'G0 кандидат раздела 93 {"✓" if ok0 else "✗"}')
    print(f'\n== Ворота: отбор основ без записи (нарезка 9/29, порог «страница / другая» ≥ {PAGE_MIN:.3f})')
    print(f'  {"текст":<34} {"h2":>5} {"длина":>5} {"бит":>6} {"стр/др":>6} {"стр.*":>6} {"доля":>6} '
          f'{"редк":>6} {"FF":>5} {"стр/стр":>6}')
    rule_bases, desc_bases = [], []
    for name in BASE_NAMES:
        b = B[name]['base']
        in_rule = b['po'] >= PAGE_MIN
        (rule_bases if in_rule else desc_bases).append(name)
        status = 'в правило' if in_rule else 'описание'
        print(SW.fmt(name, b) + f'  {status}  [слов {B[name]["nwords"]}, разных {B[name]["share_t"]:.3f}, '
                                f'гапаксы {B[name]["hapax"]:.3f}]')
    print(f'  в правило ({len(rule_bases)}): {", ".join(rule_bases) or "нет"}; '
          f'описание ({len(desc_bases)}): {", ".join(desc_bases) or "нет"}')

    # G1: F229 C0 and C2 vs data/lb/ab1.txt
    ref = parse_ab1_f229()
    ok1 = True
    print('\n== Ворота: проверка на известном ответе')
    for s in ('С0', 'С2'):
        for t, tag in (('w', s), ('r', s + ' + A')):
            got = fmt_nums(GR[('f229', 'F229', s)][t])
            want = ref.get(tag)
            match = got == want
            ok1 &= match
            print(f'  G1 F229 {tag:<6}: получено {got}  |  ab1.txt {want}  {"✓" if match else "✗"}')
    print(f'G1 F229 повторяет С0 и С2 раздела 142 (data/lb/ab1.txt, 3 знака): {"✓" if ok1 else "✗"}')

    # G2: identity writing of every base repeats its page / other
    ok2 = True
    for name in BASE_NAMES:
        b, i = B[name]['base'], B[name]['ident']
        same = (abs(i['po'] - b['po']) <= 1e-9 and abs(i['x'] - b['x']) <= 1e-9
                and (i['rare'], i['FF'], i['lp']) == (b['rare'], b['FF'], b['lp'])
                and B[name]['kp_id'] == 1.0)
        ok2 &= same
        print(f'  G2 тождество {name:<8}: стр/др {i["po"]:.3f} / {b["po"]:.3f}, стр.* {i["x"]:.3f} / {b["x"]:.3f}, '
              f'kept_pairs {B[name]["kp_id"]:.2f} {"✓" if same else "✗"}')
    print(f'G2 тождественная запись повторяет «страница / другая» у всех основ: {"✓" if ok2 else "✗"}')

    # G3: shuffled base gives po in [0.95, 1.05] under every scheme
    ok3 = True
    shuf_parts = []
    for s in SCHEMES:
        ow = GR[('shuf', SHUF_BASE, s)]['w']['po']
        orr = GR[('shuf', SHUF_BASE, s)]['r']['po']
        m = (0.95 <= ow <= 1.05) and (0.95 <= orr <= 1.05)
        ok3 &= m
        shuf_parts.append(f'{s}: {ow:.3f} / {orr:.3f}{"" if m else "!"}')
    print(f'G3 перемешанный {SHUF_BASE} (зерно {SEED_SHUF}, без A / с A, нужно 0,95–1,05):')
    for part in shuf_parts:
        print(f'  {part}')
    print(f'  все схемы в пределах 0,95–1,05: {"✓" if ok3 else "✗"}')

    # G4: non-dropping schemes are functions of word + tables invertible
    lat_p, _ = BASES['Latin']
    fn_ok = {t: AB.is_function(lat_p, AB.scheme(lat_p, t)) for t in SCHEMES[1:] if t not in ('С2', 'С3')}
    ok4 = all(fn_ok.values())
    print(f'G4 все таблицы обратимы (UB.check_table); функции слова на Latin: {fn_ok} {"✓" if ok4 else "✗"}')

    ok = ok0 and ok1 and ok2 and ok3 and ok4
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, B, rule_bases, desc_bases


# ---------- main run ----------

def real():
    ok, B, rule_bases, desc_bases = gates()
    if not ok:
        sys.exit(1)

    jobs = [(name, s) for name in BASE_NAMES for s in SCHEMES]
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        R = dict(pool.map(_main_job, jobs))

    ms, mm, ci, vt = G['ms'], G['mm'], G['ci'], G['vt']
    print(f'\nрукопись: h2 {ms["h2"]:.2f}, длина {ms["mlen"]:.2f}, бит {AV.bits([w for l in SW.sd.flat(SW.sd.manuscript()) for w in l]):.2f}, '
          f'«страница / другая» {mm["po"]:.3f} (порог {PAGE_MIN:.3f}), «строка / страница» {mm["lp"]:.3f}; '
          f'с редким {ci["rare"][0]:.2f}–{ci["rare"][1]:.2f}, FF {ci["FF"][0]:.2f}–{ci["FF"][1]:.2f}; '
          f'доля разных слов {vt[0]:.3f}, гапаксы {vt[1]:.3f}')
    print(f'  {"текст":<34} {"h2":>5} {"длина":>5} {"бит":>6} {"стр/др":>6} {"стр.*":>6} {"доля":>6} '
          f'{"редк":>6} {"FF":>5} {"стр/стр":>6}')

    for name in BASE_NAMES:
        role = 'правило' if name in rule_bases else 'описание'
        print(f'\n== {name} ({role})')
        print(SW.fmt('основа', B[name]['base']))
        for s in SCHEMES:
            o = R[(name, s)]
            for t, tag in (('w', s), ('r', s + ' + A')):
                extra = (f'  [разных {o["share_t"]:.3f}, гапаксы {o["hapax"]:.3f}, слито {o["merged"]:.2f}, '
                         f'табл.: {o["table"]}]' if t == 'w' else f'  [ядро 93 у {o["core"]} из 16]')
                print(SW.fmt(tag, o[t], AB.judge(o[t])) + extra)

    # Item 3: pair retention, merging, breaking, and vowel shares
    print('\n== Пункт 3. Пары типов основы на один знак: сохранены, слиты, разорваны и доля различий гласной')
    print('  (строг. гл. = вставка/выпадение гласной или замена гласной на гласную; ≥1 гл. = хотя бы одна буква гласная;')
    print('   aeiouy = simple.VOW; все гл. = aeiouy + диакритики àâäèéêìîïòôöùûüœ)')
    for name in BASE_NAMES:
        p0 = R[(name, 'С0')]['pairs']
        role = 'правило' if name in rule_bases else 'описание'
        print(f'\n== {name} ({role}): пар на один знак в основе {p0["n_tot"]}; '
              f'различаются гласной в основе — строг. aeiouy {p0["base_pv_a"]:.3f} (все гл. {p0["base_pv_u"]:.3f}), '
              f'≥1 гл. aeiouy {p0["base_av_a"]:.3f} (все гл. {p0["base_av_u"]:.3f})')
        print(f'  {"схема":<8} {"сохр.сх":>7} {"пот.сх":>7} {"слито":>7} {"разорв":>7} {"сохр.тб":>7} | '
              f'{"пот:стр.a":>9} {"пот:стр.в":>9} {"пот:≥1.a":>8} {"пот:≥1.в":>8} | {"сл:стр.a":>8}')
        for s in SCHEMES:
            p = R[(name, s)]['pairs']
            print(f'  {s:<8} {p["kept_s"]:7.3f} {p["lost_s"]:7.3f} {p["merged_s"]:7.3f} {p["broken_s"]:7.3f} '
                  f'{p["kept_tab"]:7.3f} | {p["lost_pv_a"]:9.3f} {p["lost_pv_u"]:9.3f} '
                  f'{p["lost_av_a"]:8.3f} {p["lost_av_u"]:8.3f} | {p["merg_pv_a"]:8.3f}')

    # Verdict over rule bases (section 142 rule, SCHEMES[1:])
    rows = [(name, s, t, AB.judge(R[(name, s)][t])) for name in rule_bases for s in SCHEMES[1:] for t in ('w', 'r')]
    sim = [r[:3] for r in rows if r[3]['sim']]
    both = [r[:3] for r in rows if r[3]['bud'] and r[3]['keep']]
    bud = [r[:3] for r in rows if r[3]['bud']]
    keep = [r[:3] for r in rows if r[3]['keep']]
    verdict = ('даёт сходство' if sim else 'совмещает страницу и бюджет' if both else
               'бюджет или страница' if bud and keep else 'ни то, ни другое')

    print(f'\n== Итог по основам правила ({", ".join(rule_bases)}; схемы С1–С5)')
    print(f'в бюджете ({len(bud)}): {bud}')
    print(f'сохраняют страницу ({len(keep)}): {keep}')
    print(f'и то и другое ({len(both)}): {both}')
    print(f'дают сходство ({len(sim)}): {sim}')

    voc = [(name, s) for name in rule_bases for s in SCHEMES[1:]
           if AB.judge(R[(name, s)]['w'])['bud']
           and abs(R[(name, s)]['share_t'] / vt[0] - 1) <= 0.10
           and abs(R[(name, s)]['hapax'] - vt[1]) <= 0.05]
    rare = [(name, s, t) for name in rule_bases for s in SCHEMES[1:] for t in ('w', 'r')
            if R[(name, s)][t]['rare'] <= 0.10]
    print(f'в бюджете и со словарём рукописи: {voc}')
    print(f'с редким ≤ 0,10: {rare}')

    # Also report any description rows that combine budget and page (for completeness, as in section 142)
    desc_both = [(name, s, t) for name in desc_bases for s in SCHEMES[1:] for t in ('w', 'r')
                 if AB.judge(R[(name, s)][t])['bud'] and AB.judge(R[(name, s)][t])['keep']]
    desc_bud = [(name, s, t) for name in desc_bases for s in SCHEMES[1:] for t in ('w', 'r')
                if AB.judge(R[(name, s)][t])['bud']]
    print(f'описание — в бюджете ({len(desc_bud)}): {desc_bud}')
    print(f'описание — и то и другое ({len(desc_both)}): {desc_both}')
    print(f'\nИТОГ по правилу: {verdict}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    real()
