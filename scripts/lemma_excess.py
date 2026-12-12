"""Section 139: which part of the page excess the forms of one lemma carry in German scribes, and whether any scribe
has enough of it for the manuscript.

Section 138: the 'family code + form sign' code on the ReF manuscripts with the highest page excess gives the
manuscript's composition but cuts the excess to 0.12-0.45 of the base's. Stated (not tested): the code carries only
pairs of forms of one lemma. And 138 selected by the total excess, not by the part the code can carry.
  split    one-sign pairs (voy.near) on a page against 5 partner pages of the same manuscript (section-118 count),
           each pair in one class: LF one lemma + part of speech and one form (morph), other spelling; L one lemma,
           other form; R other lemmas. A type takes its most frequent (lemma|pos, morph); a word without lemma is its
           own lemma. Class excess = (same rate - other rate) of the class / other rate of all pairs, so LF + L + R =
           page / other - 1 (the 'стр.*' of section 138). 'Lemma excess' = LF + L.
  check    section-138 code (grid 137, with the rule; line_ladder page / other from data/lb/rb1.txt) against the lemma
           excess and against the total excess of the base on its 11 manuscripts: Spearman correlations.
  select   all ReF candidates (as section 138) by lemma excess; into the code those with lemma excess >= 0.162, at
           most 6, not already coded in 138; the next 6 not coded in 138 are the description set.
Gates: G1 LF + L + R = total for every manuscript (1e-9), F229 total 0.235 (section 138 'стр.*' 1.235); G2 planted
families (section 137 text, lemma = family, form = word): R share <= 0.1 of the excess, shuffled |total| <= 0.03;
G3 the split of all candidates, selection; G4 the 138 check (correlations, ratio code / lemma excess); G5 the
section-137 planted answer and the section-93 candidate.
Rule (findings.md, section 139, before the run): the 138 explanation is 'confirmed' if on the 11 manuscripts
Spearman(code excess, lemma excess) >= 0.6 and above Spearman(code excess, total excess). 'A scribe has enough' if
some lemma excess >= 0.162; if none, 'none of the scribes has it' and no code is run. New selected bases are judged
as section 138 (grid 137).
usage: python3 -I scripts/lemma_excess.py --gates | --real"""
import multiprocessing
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import family_code as FC
import line_set as LS
import near_anatomy as NA
import nomenclator_anatomy as NAN
import numeral_systems as NS
import period_ms as pm
import ref_bases_code as RB
import sandhi as sd
import stem_form_code as S

CLS = ('ЛФ', 'Л', 'Р')
LEMMA_MIN = 0.162
N_SEL = 6
CODED_138 = ['ref-rub/F229', 'ref-mlu/F120', 'ref-mlu/F251', 'ref-mlu/F264', 'ref-mlu/F243', 'ref-mlu/F110',
             'ref-mlu/F312', 'ref-mlu/F306', 'ref-mlu/F002', 'ref-mlu/F245', 'ref-rub/F159']


def load(path):
    """RB.load with (lemma|pos, morph) per word."""
    _, pg, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    nl = Counter(ti for p in pg for l in p['lines'] for ti in {ti for _, ti in l})
    pages, an, n = [], defaultdict(Counter), 0
    for p in pg:
        if n >= sd.N:
            break
        lines, seen, pa = [], set(), defaultdict(Counter)
        for l in p['lines']:
            ws = []
            for _, ti in l:
                if ti in seen or nl[ti] != 1:
                    continue
                seen.add(ti)
                for asc, lemma, pos, morph in annos[ti]:
                    a = pm.clean(asc)
                    if re.search(r'[^\W\d_]', a):
                        ws.append(a)
                        pa[a][(f'{lemma.lower()}|{pos}', morph) if lemma else ('#' + a, '')] += 1
            if ws:
                lines.append(ws)
        if sum(map(len, lines)) >= 50:
            pages.append(lines)
            n += sum(map(len, lines))
            for a, c in pa.items():
                an[a].update(c)
    return pages, an


def classify(an):
    best = {w: c.most_common(1)[0][0] for w, c in an.items()}

    def cls(a, b):
        la, fa = best[a]
        lb, fb = best[b]
        return 'ЛФ' if la == lb and fa == fb else 'Л' if la == lb else 'Р'
    return cls


def split(flat, cls):
    """flat: pages of words (one manuscript). -> {class: excess}, total."""
    ws = [w for p in flat for w in p]
    nb = NA.neighbours(Counter(ws))
    cnt = [Counter(p) for p in flat]
    rng = random.Random(NA.SEED_OTHER)
    same, other = Counter(), Counter()
    S_ = O_ = 0
    for pi, c in enumerate(cnt):
        n = len(flat[pi])
        S_ += n * (n - 1) / 2
        for a, ca in c.items():
            for b, _ in nb.get(a, ()):
                if a < b and b in c:
                    same[cls(a, b)] += ca * c[b]
        cand = [q for q in range(len(flat)) if q != pi]
        for _ in range(NA.PARTNERS):
            q = cand[rng.randrange(len(cand))]
            cq = cnt[q]
            O_ += n * len(flat[q])
            for a, ca in c.items():
                for b, _ in nb.get(a, ()):
                    if b in cq:
                        other[cls(a, b)] += ca * cq[b]
    o_all = sum(other.values()) / O_
    ex = {k: (same[k] / S_ - other[k] / O_) / o_all for k in CLS}
    return ex, sum(same.values()) / S_ / o_all - 1


def _job(path):
    try:
        pages, an = load(path)
    except Exception:  # noqa: BLE001  (unreadable files are reported by section 138)
        return path, None
    nw = sum(len(l) for p in pages for l in p)
    wa = sum(sum(c.values()) for c in an.values())
    wl = sum(n for c in an.values() for (k, _), n in c.items() if not k.startswith('#'))
    if nw < RB.MIN_WORDS or not wa or wl / wa < RB.MIN_LEMMA or len(pages) < 10:
        return path, None
    flat = [[w for l in p for w in l] for p in pages]
    ex, tot = split(flat, classify(an))
    return path, dict(ex=ex, tot=tot, lemma=ex['ЛФ'] + ex['Л'], types=len({w for p in flat for w in p}))


def spearman(x, y):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for k, i in enumerate(o):
            r[i] = k
        return r
    a, b = rk(x), rk(y)
    n = len(x)
    return 1 - 6 * sum((p - q) ** 2 for p, q in zip(a, b)) / (n * (n * n - 1))


def code_138():
    out, cur = {}, None
    for l in open('data/lb/rb1.txt', encoding='utf-8'):
        m = re.match(r'== (\S+) \(', l)
        if m:
            cur = m.group(1)
        elif cur and l.strip().startswith('сетка 137, с правилом'):
            out[cur] = float(l.split('с правилом')[1].split()[0])
    return out


def gates():
    rng = random.Random(FC.SEED_PLANT)
    pages, fams = FC.planted(rng)
    fam_of = {u: i for i, f in enumerate(fams) for u in f}
    cls = lambda a, b: 'ЛФ' if a == b else 'Л' if fam_of[a] == fam_of[b] else 'Р'  # noqa: E731
    ex, tot = split(pages, cls)
    fl = [w for p in pages for w in p]
    random.Random(FC.SEED_PLANT + 5).shuffle(fl)
    _, tot_sh = split([fl[i:i + 261] for i in range(0, len(fl), 261)], cls)
    ok2 = ex['Р'] <= 0.1 * tot and abs(tot_sh) <= 0.03
    print(f'G2 заложенные семьи: избыток {tot:.3f} = ЛФ {ex["ЛФ"]:.3f} + Л {ex["Л"]:.3f} + Р {ex["Р"]:.3f} '
          f'(Р ≤ 10 %); перемешано {tot_sh:+.3f} (|·| ≤ 0,03) {"✓" if ok2 else "✗"}')
    with multiprocessing.get_context('fork').Pool(LS.WORKERS) as pool:
        R = [x for x in pool.map(_job, RB.files()) if x[1]]
    R = dict(R)
    ok1 = all(abs(sum(v['ex'].values()) - v['tot']) <= 1e-9 for v in R.values()) and \
        f'{R["ref-rub/F229"]["tot"]:.3f}' == '0.235'
    print(f'G1 ЛФ + Л + Р = весь избыток у всех {len(R)} рукописей; F229 весь избыток {R["ref-rub/F229"]["tot"]:.3f} '
          f'(0,235) {"✓" if ok1 else "✗"}')
    order = sorted(R, key=lambda p: (-R[p]['lemma'], p))
    print('G3 разбор избытка страницы без кода (по убыванию избытка одной леммы)')
    print(f'  {"рукопись":<16} {"разных":>7} {"весь":>7} {"ЛФ":>7} {"Л":>7} {"Р":>7} {"одна лемма":>10} {"доля Р":>7}')
    sel = [p for p in order if R[p]['lemma'] >= LEMMA_MIN and p not in CODED_138][:N_SEL]
    desc = [p for p in order if p not in sel and p not in CODED_138][:N_SEL]
    for p in order:
        v = R[p]
        tag = ('в код' if p in sel else 'описание' if p in desc else 'посчитана в 138' if p in CODED_138 else '')
        print(f'  {p:<16} {v["types"]:7d} {v["tot"]:7.3f} {v["ex"]["ЛФ"]:7.3f} {v["ex"]["Л"]:7.3f} {v["ex"]["Р"]:7.3f} '
              f'{v["lemma"]:10.3f} {v["ex"]["Р"] / v["tot"] if v["tot"] > 0 else float("nan"):7.2f}  {tag}')
    best = order[0]
    print(f'  наибольший избыток одной леммы: {best} {R[best]["lemma"]:.3f} (порог {LEMMA_MIN}, рукопись Войнича 0,324); '
          f'с избытком одной леммы ≥ {LEMMA_MIN}: {sum(R[p]["lemma"] >= LEMMA_MIN for p in R)}; отобрано в код {sel}')
    c138 = code_138()
    ps = [p for p in CODED_138 if p in c138 and p in R]
    code = [c138[p] - 1 for p in ps]
    rl = spearman(code, [R[p]['lemma'] for p in ps])
    rt = spearman(code, [R[p]['tot'] for p in ps])
    conf = rl >= 0.6 and rl > rt
    print(f'G4 раздел 138 ({len(ps)} рукописей): Спирмен(избыток кода, избыток одной леммы) {rl:.2f}, '
          f'(избыток кода, весь избыток) {rt:.2f} → объяснение {"подтверждено" if conf else "не подтверждено"}')
    for p in ps:
        print(f'  {p:<16} код {code[ps.index(p)]:.3f}; одна лемма {R[p]["lemma"]:.3f}; весь {R[p]["tot"]:.3f}; '
              f'доля Р {R[p]["ex"]["Р"] / R[p]["tot"]:.2f}')
    ok5 = S.g1(NS.lendist(NS.ms_words()))
    ok = ok1 and ok2 and ok5
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok, R, sel, desc, conf


def real():
    ok, R, sel, desc, conf = gates()
    if not ok:
        sys.exit(1)
    if not sel:
        print(f'\nИТОГ по правилу: объяснение раздела 138 {"подтверждено" if conf else "не подтверждено"}; '
              f'ни у одного из {len(R)} писцов избыток одной леммы не достигает {LEMMA_MIN} — код не считается')
        return
    import a13_residual as AR
    import narrow_rule as NR
    import word_code_families as W
    ms = AR.measure(sd.manuscript())
    _, picked, cand = W.g1(NR.load_dante(), ms)
    ref = NS.lendist(NS.ms_words())
    mm = NAN.ms_measures()
    ci = NAN.boot(mm['C'])
    ex_po, ex_lp = mm['po'] - 1, mm['lp'] - 1
    J, D = [], []
    for p in sel + desc:
        pages, lem = RB.load(p)
        r = RB.code_rows(pages, [('-', p)] * len(pages), lem, ref, 'сетка 137', picked, cand, ms)
        if r is None:
            print(f'{p}: не вмещается')
            continue
        v = r['v']
        cc = v['comp']
        page = 0.5 <= (v['po'] - 1) / ex_po <= 2
        comp = ci['rare'][0] <= cc['rare'] <= ci['rare'][1] and ci['FF'][0] <= cc['FF'] <= ci['FF'][1]
        line = 0.5 <= (v['lp'] - 1) / ex_lp <= 2
        print(NAN.fmt(f'{p} ({"правило" if p in sel else "описание"})', v)
              + f'  стр. {"да" if page else "нет"}, состав {"да" if comp else "нет"}, строка {"да" if line else "нет"}')
        (J if p in sel else D).append(dict(page=page, comp=comp, line=line))
    full = any(x['page'] and x['comp'] and x['line'] for x in J)
    pg, cp = any(x['page'] for x in J), any(x['comp'] for x in J)
    v = ('даёт сходство' if full else 'даёт страницу, но не состав' if pg and not cp
         else 'даёт состав, но не страницу' if cp and not pg else 'страницу и состав порознь' if pg and cp else 'не даёт')
    guard = (f'; защита: состав у {sum(x["comp"] for x in D)} из {len(D)} описаний' if full else '')
    print(f'\nИТОГ по правилу: объяснение раздела 138 {"подтверждено" if conf else "не подтверждено"}; новые основы: {v}'
          f'{guard}')


if __name__ == '__main__':
    if '--gates' in sys.argv:
        sys.exit(0 if gates()[0] else 1)
    elif '--real' in sys.argv:
        real()
    else:
        print(__doc__)
