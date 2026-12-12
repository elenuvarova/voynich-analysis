"""Section 140: where the 'family code + form sign' code loses the page excess of its base.

Sections 138-139: on 11 ReF manuscripts the code (grid 137, scribal rule A on top) keeps 0.12-0.45 of the base's page
excess, and the code's excess is unrelated to the base's one-lemma excess (Spearman 0.05). Here three texts of one
manuscript: O the base, K0 the code without the rule, K1 the code with the rule (section 138, same codes and rule).
Counts as section 139 (one-sign pairs voy.near, 5 partner pages, section-118 count; the partner pages depend only on
the number of pages, so they are the same for O, K0 and K1). Excess of a class = (same rate - other rate) / other rate
of all pairs of the level the class is measured in.
  O -> K0   K0 is a bijection of the base's types, so every pair of base types is one pair: kept (one sign apart in O
            and in K0), lost (in O only), new (in K0 only). Kept and lost split into LF / L / R (section 139); new into
            one lemma or 'neighbour families' (other lemmas). Code pairs: differing sign is the form sign (same family
            code) or in the family code.
  K0 -> K1  token by token (the rule changes signs, not positions): a pair of joint types (K0 code, K1 code) is kept,
            destroyed or created by the rule.
Shares (medians over 11): loss to the hand-out = (O - K0) / (O - K1), loss to the rule = (K0 - K1) / (O - K1).
Gates: G1 K1 repeats section 138 (line_ladder page / other, 3 decimals, data/lb/rb1.txt); G2 class sums equal the
totals (1e-9), the code pages equal the pages of section 139; G3 known answers: identity code (all kept, nothing lost
or new), shuffled K0 (|excess| <= 0.03), planted families of section 129 with the section-137 code (nothing of one
lemma lost or new); G4 section-139 split of F229 (0.235) and the section-137 planted answer. The table of the 11 is
printed with the gates (a split of known codes).
Rule (findings.md, section 140, before the run): 'the hand-out loses' if median loss to the hand-out >= 0.6, 'the
rule loses' if median loss to the rule >= 0.6, else 'both'; 'the hand-out breaks pairs of other lemmas' if lost R >=
0.5 of all lost excess in most manuscripts; 'the code's excess rests on neighbour families' if new other-lemma
excess >= 0.3 of the K0 excess in most manuscripts.
usage: python3 -I scripts/code_pair_anatomy.py --gates | --real"""
import multiprocessing
import os
import random
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import family_code as FC
import family_code_bases as FB
import lemma_excess as LE
import line_set as LS
import narrow_rule as NR
import near_anatomy as NA
import numeral_systems as NS
import ref_bases_code as RB
import sandhi as sd
import stem_form_code as S
import unit_budget as UB
import word_code_families as W

MS = LE.CODED_138
G = {}


def counts(flat, nbr, lab):
    """flat: pages of items; nbr: item -> set of items (symmetric); lab(a, b) -> label or None.
    -> same, other (Counters by label), S_, O_ (as lemma_excess.split)."""
    cnt = [Counter(p) for p in flat]
    rng = random.Random(NA.SEED_OTHER)
    same, other = Counter(), Counter()
    S_ = O_ = 0
    for pi, c in enumerate(cnt):
        n = len(flat[pi])
        S_ += n * (n - 1) / 2
        for a, ca in c.items():
            for b in nbr.get(a, ()):
                if a < b and b in c:
                    k = lab(a, b)
                    if k:
                        same[k] += ca * c[b]
        cand = [q for q in range(len(flat)) if q != pi]
        for _ in range(NA.PARTNERS):
            q = cand[rng.randrange(len(cand))]
            cq = cnt[q]
            O_ += n * len(flat[q])
            for a, ca in c.items():
                for b in nbr.get(a, ()):
                    if b in cq:
                        k = lab(a, b)
                        if k:
                            other[k] += ca * cq[b]
    return same, other, S_, O_


def ex(same, other, S_, O_, ks, norm):
    """excess of the labels ks in units of the other rate of the labels norm."""
    o = sum(other[k] for k in norm) / O_
    return (sum(same[k] for k in ks) / S_ - sum(other[k] for k in ks) / O_) / o


def near_sets(types):
    return {t: {u for u, _ in v} for t, v in NA.neighbours(Counter(types)).items()}


def split_o_k0(flat, codes, cls, lemma_of):
    """flat: base pages (words). -> dict of excesses."""
    ts = sorted({w for p in flat for w in p})
    nb_o = near_sets(ts)
    dec = {codes[w]: w for w in ts}
    nb_c = {dec[x]: {dec[y] for y in s} for x, s in near_sets([codes[w] for w in ts]).items()}
    nbr = defaultdict(set)
    for d in (nb_o, nb_c):
        for a, s in d.items():
            nbr[a] |= s

    def lab(a, b):
        o, k = b in nb_o.get(a, ()), b in nb_c.get(a, ())
        if o:
            short = '' if k or min(len(codes[a]), len(codes[b])) >= 3 else 'к'
            return ('П' if k else 'Т') + cls(a, b) + short
        if k:
            ca, cb = codes[a], codes[b]
            where = 'ф' if len(ca) == len(cb) and ca[:-1] == cb[:-1] else 'с'
            return ('НЛ' if lemma_of[a] == lemma_of[b] else 'НС') + where
        return None
    sm, ot, S_, O_ = counts(flat, nbr, lab)
    base = ['П' + c for c in LE.CLS] + ['Т' + c + z for c in LE.CLS for z in ('', 'к')]
    kept = ['П' + c for c in LE.CLS]
    new = [n + w for n in ('НЛ', 'НС') for w in 'фс']
    code = kept + new
    r = dict(O=ex(sm, ot, S_, O_, base, base), K0=ex(sm, ot, S_, O_, code, code))
    for k in base:
        r['O:' + k] = ex(sm, ot, S_, O_, [k], base)
    for c in LE.CLS:
        r['O:Т' + c + '*'] = r['O:Т' + c] + r['O:Т' + c + 'к']
    r['O:к'] = sum(r['O:Т' + c + 'к'] for c in LE.CLS)
    for k in code:
        r['K:' + k] = ex(sm, ot, S_, O_, [k], code)
    r['sums'] = (abs(sum(r['O:' + k] for k in base) - r['O']), abs(sum(r['K:' + k] for k in code) - r['K0']))
    return r


def split_k0_k1(enc_flat, out_flat):
    j = [list(zip(a, b)) for a, b in zip(enc_flat, out_flat)]
    joint = sorted({t for p in j for t in p})
    n0 = near_sets(sorted({t[0] for t in joint}))
    n1 = near_sets(sorted({t[1] for t in joint}))
    by0, by1 = defaultdict(list), defaultdict(list)
    for t in joint:
        by0[t[0]].append(t)
        by1[t[1]].append(t)
    nbr = {}
    for t in joint:
        s = {u for y in n0.get(t[0], ()) for u in by0[y]} | {u for y in n1.get(t[1], ()) for u in by1[y]}
        if s:
            nbr[t] = s

    def lab(a, b):
        z0, z1 = b[0] in n0.get(a[0], ()), b[1] in n1.get(a[1], ())
        return 'сохр' if z0 and z1 else 'разр' if z0 else 'созд' if z1 else None
    sm, ot, S_, O_ = counts(j, nbr, lab)
    k0, k1 = ['сохр', 'разр'], ['сохр', 'созд']
    return {'K0r': ex(sm, ot, S_, O_, k0, k0), 'K1': ex(sm, ot, S_, O_, k1, k1),
            'сохр': ex(sm, ot, S_, O_, ['сохр'], k0), 'разр': ex(sm, ot, S_, O_, ['разр'], k0),
            'созд': ex(sm, ot, S_, O_, ['созд'], k0)}


def code_of(pages, lem):
    ref, picked, cand, ms = G['ref'], G['picked'], G['cand'], G['ms']
    ws = [w for p in pages for l in p for w in l]
    us, cnt = UB.unit_counts(ws, 'слова')
    c = dict(zip(us, cnt))
    fams = FB.fam_lemma(us, lem)
    s, codes, sub, wl = RB.grid_code(fams, c, ws, ref, 'сетка 137')
    S.check(sub, codes, wl)
    enc = [[[codes[w] for w in l] for l in p] for p in pages]
    good = [v for v in picked if W.holds93(AR.measure(
        NR.apply_rule(enc, v['kind'], v['n'], v['tset'], v['p'], v['seed'], cross=False)[0]), ms)]
    rule = cand if cand in good else (good[0] if good else cand)
    out = NR.apply_rule(enc, rule['kind'], rule['n'], rule['tset'], rule['p'], rule['seed'], cross=False)[0]
    return codes, enc, out, FB.measure(out, [('-', 'x')] * len(out))


def _job(p):
    pages, lem = RB.load(p)
    lpages, an = LE.load(p)
    flat = [[w for l in pg for w in l] for pg in pages]
    same_pages = flat == [[w for l in pg for w in l] for pg in lpages]
    cls = LE.classify(an)
    best = {w: c.most_common(1)[0][0][0] for w, c in an.items()}
    codes, enc, out, v = code_of(pages, lem)
    r = split_o_k0(flat, codes, cls, best)
    r.update(split_k0_k1([[w for l in pg for w in l] for pg in enc], [[w for l in pg for w in l] for pg in out]))
    r['po'] = v['po']
    r['same_pages'] = same_pages
    if p == 'ref-rub/F229':
        r['ident'] = split_o_k0(flat, {w: w for w in codes}, cls, best)
        fl = [codes[w] for pg in flat for w in pg]
        random.Random(NA.SEED_OTHER + 140).shuffle(fl)
        sh, i = [], 0
        for pg in flat:
            sh.append(fl[i:i + len(pg)])
            i += len(pg)
        sm, ot, S_, O_ = counts(sh, near_sets(sorted(set(fl))), lambda a, b: 'x')
        r['shuf'] = ex(sm, ot, S_, O_, ['x'], ['x'])
    return p, r


def planted():
    pages, fams = FC.planted(random.Random(FC.SEED_PLANT))
    ws = [w for p in pages for w in p]
    c = Counter(ws)
    fams = [[u for u in f if u in c] for f in fams]
    fams = [f for f in fams if f]
    fam_of = {u: i for i, f in enumerate(fams) for u in f}
    _, codes, _, _ = S.stem_form_code(fams, c, ws, G['ref'])
    cls = lambda a, b: 'ЛФ' if a == b else 'Л' if fam_of[a] == fam_of[b] else 'Р'  # noqa: E731
    return split_o_k0(pages, codes, cls, fam_of)


def setup():
    G['ms'] = AR.measure(sd.manuscript())
    G['ref'] = NS.lendist(NS.ms_words())
    ok, G['picked'], G['cand'] = W.g1(NR.load_dante(), G['ms'])
    return ok


def table(R):
    print(f'\n  {"рукопись":<14} {"О":>6} {"К0":>6} {"К1":>6} | {"пот.ЛФ":>6} {"пот.Л":>6} {"пот.Р":>6} {"пот.к":>6} | '
          f'{"пер.ЛФ":>6} {"пер.Л":>6} {"пер.Р":>6} {"нов.Л":>6} {"нов.С":>6} {"нов.ф":>6} {"нов.с":>6} | '
          f'{"сохр":>6} {"разр":>6} {"созд":>6} | {"разд.":>6} {"прав.":>6}')
    for p in MS:
        r = R[p]
        sf = r['K:НЛф'] + r['K:НСф']
        d = r['O'] - r['K1']
        r['pr'], r['pp'] = (r['O'] - r['K0']) / d, (r['K0'] - r['K1']) / d
        print(f'  {p:<14} {r["O"]:6.3f} {r["K0"]:6.3f} {r["K1"]:6.3f} | {r["O:ТЛФ*"]:6.3f} {r["O:ТЛ*"]:6.3f} '
              f'{r["O:ТР*"]:6.3f} {r["O:к"]:6.3f} | {r["K:ПЛФ"]:6.3f} {r["K:ПЛ"]:6.3f} {r["K:ПР"]:6.3f} '
              f'{r["K:НЛф"] + r["K:НЛс"]:6.3f} {r["K:НСф"] + r["K:НСс"]:6.3f} {sf:6.3f} '
              f'{r["K:НЛс"] + r["K:НСс"]:6.3f} | {r["сохр"]:6.3f} {r["разр"]:6.3f} {r["созд"]:6.3f} | '
              f'{r["pr"]:6.2f} {r["pp"]:6.2f}')
    print('  О, К0, К1 — избыток «стр.*» − 1; пот./пер. — потеряно / перенесено (пот. в единицах основы, пер. и нов. '
          'в единицах К0); нов.С — соседние семьи; пот.к — потеряно, потому что один из кодов короче 3 знаков (voy.near их не сравнивает); нов.ф / нов.с — новые пары, где знак отличается в знаке формы / в '
          'коде семьи; сохр / разр / созд — правило писца, в единицах К0; разд. / '
          'прав. — доля потери О → К1 на раздаче / на правиле')


def gates():
    ok5 = setup()
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        R = dict(pool.map(_job, MS))
    c138 = LE.code_138()
    bad = [p for p in MS if f'{R[p]["po"]:.3f}' != f'{c138[p]:.3f}']
    ok1 = not bad
    print(f'G1 К1 повторяет раздел 138 («страница / другая» у 11 рукописей) {"✓" if ok1 else "✗ " + str(bad)}')
    mx = max(max(R[p]['sums']) for p in MS)
    k0r = max(abs(R[p]['K0'] - R[p]['K0r']) for p in MS)
    ok2 = mx <= 1e-9 and k0r <= 1e-9 and all(R[p]['same_pages'] for p in MS)
    print(f'G2 суммы классов: расхождение {mx:.1e}; К0 двумя путями {k0r:.1e}; страницы как в разделе 139 '
          f'{"да" if all(R[p]["same_pages"] for p in MS) else "нет"} {"✓" if ok2 else "✗"}')
    idn, sh = R['ref-rub/F229']['ident'], R['ref-rub/F229']['shuf']
    lost = sum(abs(idn['O:Т' + c + '*']) for c in LE.CLS)
    newi = sum(abs(idn['K:' + k]) for k in ('НЛф', 'НЛс', 'НСф', 'НСс'))
    pl = planted()
    pl_bad = abs(pl['O:ТЛФ']) + abs(pl['O:ТЛ']) + abs(pl['K:НЛф']) + abs(pl['K:НЛс'])  # codes >= 3 signs
    ok3 = lost == 0 and newi == 0 and abs(idn['O'] - idn['K0']) <= 1e-9 and abs(sh) <= 0.03 and pl_bad == 0
    print(f'G3 тождественный код F229: потеряно {lost:.3f}, новых {newi:.3f}, О = К0 {idn["O"]:.3f}; перемешанный К0 '
          f'{sh:+.3f} (|·| ≤ 0,03); заложенные семьи: О {pl["O"]:.3f}, К0 {pl["K0"]:.3f}, потеряно Р {pl["O:ТР*"]:.3f}, из-за кодов короче 3 знаков {pl["O:к"]:.3f}, '
          f'новые соседние семьи {pl["K:НСф"] + pl["K:НСс"]:.3f}, одной леммы потеряно при кодах от 3 знаков / новых {pl_bad:.3f} '
          f'{"✓" if ok3 else "✗"}')
    ok4 = f'{R["ref-rub/F229"]["O"]:.3f}' == '0.235'
    print(f'G4 разбор основы F229 {R["ref-rub/F229"]["O"]:.3f} (раздел 139: 0,235) {"✓" if ok4 else "✗"}')
    table(R)
    ok = ok1 and ok2 and ok3 and ok4 and ok5
    print(f'\nВорота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R


def real():
    ok, R = gates()
    if not ok:
        sys.exit(1)
    mr = statistics.median(R[p]['pr'] for p in MS)
    mp = statistics.median(R[p]['pp'] for p in MS)
    verdict = 'теряет раздача' if mr >= 0.6 else 'теряет правило писца' if mp >= 0.6 else 'обе'
    nR = sum(R[p]['O:ТР*'] >= 0.5 * sum(R[p]['O:Т' + c + '*'] for c in LE.CLS) for p in MS)
    nS = sum(R[p]['K:НСф'] + R[p]['K:НСс'] >= 0.3 * R[p]['K0'] for p in MS)
    k06 = sum(R[p]['K0'] >= 0.6 * R[p]['O'] for p in MS)
    cr = sum(R[p]['созд'] > R[p]['разр'] for p in MS)
    kl = sum(R[p]['K:ПЛФ'] + R[p]['K:ПЛ'] >= 0.5 * R[p]['K0'] for p in MS)
    print(f'\nмедиана доли потери на раздаче {mr:.2f}, на правиле {mp:.2f}')
    print(f'К0 ≥ 0,6 от О: {k06} из 11; потерянный Р ≥ половины потерянного: {nR} из 11; соседние семьи ≥ 0,3 '
          f'избытка К0: {nS} из 11; правило создаёт больше, чем разрушает: {cr} из 11; перенесённые пары одной леммы '
          f'≥ 0,5 избытка К0: {kl} из 11')
    print(f'\nИТОГ по правилу: {verdict}; раздача {"рвёт" if nR > 5 else "не рвёт"} пары разных лемм; избыток кода '
          f'{"держится" if nS > 5 else "не держится"} на соседних семьях')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
