"""Test 19 follow-up: agglutinative languages (Turkish and Finnish) across word, syllable,
unsupervised morpheme (Morfessor 2.0 Baseline), and stem+suffix cuts.

usage: python3 -I scripts/agglut.py [pages.json] [latin.words] [tr.txt] [fi.txt]
"""
import os
import sys
import re
import math
import random
import unicodedata
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import units

LOG2 = math.log(2)

TR_VOWELS = 'aeıioöuüâîû'
TR_VOWELS_Y = 'aeiouyıöüäâîû'  # literal voy.syl + ıöüä (treats y as vowel)
FI_VOWELS = 'aeiouyäö'

TR_GOLD = [
    ('durumda', ['durum', 'da']),
    ('geliyor', ['gel', 'iyor']),
    ('gerekli', ['gerek', 'li']),
    ('dünyanın', ['dünya', 'nın']),
    ('türkiyeye', ['türkiye', 'ye']),
    ('ediyoruz', ['ed', 'iyor', 'uz']),
    ('çalışmaları', ['çalış', 'ma', 'lar', 'ı']),
    ('partisi', ['parti', 'si']),
    ('virüsün', ['virüs', 'ün']),
    ('verilen', ['ver', 'il', 'en']),
    ('söyleyen', ['söyle', 'yen']),
    ('konuyla', ['konu', 'yla']),
    ('ülkenin', ['ülke', 'nin']),
    ('insanlar', ['insan', 'lar']),
    ('nedenle', ['neden', 'le']),
    ('ediyorum', ['ed', 'iyor', 'um']),
    ('tamamen', ['tamam', 'en']),
    ('yükseldi', ['yüksel', 'di']),
    ('getiren', ['getir', 'en']),
    ('merkezi', ['merkez', 'i']),
    ('sonuçları', ['sonuç', 'lar', 'ı']),
    ('konuşan', ['konuş', 'an']),
    ('hastaneye', ['hastane', 'ye']),
    ('kullanılan', ['kullan', 'ıl', 'an']),
    ('sistemi', ['sistem', 'i']),
    ('ülkemizde', ['ülke', 'miz', 'de']),
    ('medyada', ['medya', 'da']),
    ('ticaret', ['ticaret']),
    ('pandemi', ['pandemi']),
    ('transfer', ['transfer']),
]

FI_GOLD = [
    ('maailman', ['maailma', 'n']),
    ('maailmassa', ['maailma', 'ssa']),
    ('suomessa', ['suome', 'ssa']),
    ('suomesta', ['suome', 'sta']),
    ('suomessakin', ['suome', 'ssa', 'kin']),
    ('helsingissä', ['helsingi', 'ssä']),
    ('koulussa', ['koulu', 'ssa']),
    ('talossa', ['talo', 'ssa']),
    ('kaupungissa', ['kaupungi', 'ssa']),
    ('kaupungin', ['kaupungi', 'n']),
    ('valtion', ['valtio', 'n']),
    ('poliisin', ['poliisi', 'n']),
    ('vuodessa', ['vuode', 'ssa']),
    ('vuodesta', ['vuode', 'sta']),
    ('päivänä', ['päivä', 'nä']),
    ('paikalla', ['paika', 'lla']),
    ('paikalle', ['paika', 'lle']),
    ('tavalla', ['tava', 'lla']),
    ('keväällä', ['kevää', 'llä']),
    ('puheessaan', ['puhee', 'ssa', 'an']),
    ('jatkossakin', ['jatko', 'ssa', 'kin']),
    ('kesäkuussa', ['kesä', 'kuu', 'ssa']),
    ('koronaviruksen', ['korona', 'virukse', 'n']),
    ('pääministeri', ['pää', 'ministeri']),
    ('koronakriisin', ['korona', 'kriisi', 'n']),
    ('tulevat', ['tule', 'vat']),
    ('tekemään', ['teke', 'mään']),
    ('presidentti', ['presidentti']),
    ('ministeri', ['ministeri']),
    ('kaupunki', ['kaupunki']),
]


def load_tr(path):
    """Turkish-aware lowercasing (İ->i, I->ı), preserve diacritics, glue internal apostrophes."""
    raw = unicodedata.normalize('NFC', open(path, encoding='utf-8').read())
    low = raw.replace('İ', 'i').replace('I', 'ı').lower()
    low = re.sub(r"(?<=[a-zçğıöşüâîû])['’](?=[a-zçğıöşüâîû])", '', low)
    return re.findall(r'[a-zçğıöşüâîû]+', low)


def load_fi(path):
    """Finnish lowercasing, preserve ä/ö/å/š/ž, glue internal apostrophes."""
    raw = unicodedata.normalize('NFC', open(path, encoding='utf-8').read())
    low = raw.lower()
    low = re.sub(r"(?<=[a-zäöåšž])['’](?=[a-zäöåšž])", '', low)
    return re.findall(r'[a-zäöåšž]+', low)


def load_lat(path):
    return open(path, encoding='utf-8').read().split()


def syl_lang(w, vowels):
    """Onset consonants + vowel nucleus (voy.syl generalized to language vowel set)."""
    p = re.findall(rf'[^{vowels}]*(?:ae|au|oe|[{vowels}])', w)
    if not p:
        return [w]
    p[-1] += w[len(''.join(p)):]
    return p


def _log2_fact(n):
    return math.lgamma(n + 1) / LOG2


def _log2_comb(n, k):
    if k < 0 or k > n:
        return 0.0
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / LOG2


def _xlogx(x):
    return x * math.log2(x) if x > 1 else 0.0


def train_morfessor(words, seed=42, max_epochs=15, alpha=1.0, min_gain=1e-4):
    """Exact type-based MDL Morfessor 2.0 Baseline with canonical binary split tree."""
    types = sorted(set(words))
    w_count = len(types)

    ch_cnt = Counter()
    for w in types:
        ch_cnt.update(w)
        ch_cnt['#'] += 1
    ch_tot = sum(ch_cnt.values())
    ch_cost = {c: -math.log2(v / ch_tot) for c, v in ch_cnt.items()}
    eom = ch_cost['#']

    def morph_lex_cost(m):
        return sum(ch_cost[c] for c in m) + eom

    rcount = Counter({w: 1 for w in types})
    split = {}
    leaf_c = Counter({w: 1 for w in types})
    m_count = w_count
    total_tok = w_count
    raw_lex = sum(morph_lex_cost(w) for w in types)
    sum_c_log_c = 0.0
    w_log_w = _xlogx(w_count)

    def total_cost(rlex, mc, ntok, sclc):
        lex = rlex - _log2_fact(mc) + _log2_comb(ntok - 1, mc - 1)
        n_all = ntok + w_count
        corp = _xlogx(n_all) - w_log_w - sclc
        return lex + alpha * corp

    def inc_leaf(m, d):
        nonlocal m_count, total_tok, raw_lex, sum_c_log_c
        c = leaf_c[m]
        if c == 0:
            m_count += 1
            raw_lex += morph_lex_cost(m)
        else:
            sum_c_log_c -= _xlogx(c)
        c += d
        leaf_c[m] = c
        sum_c_log_c += _xlogx(c)
        total_tok += d

    def dec_leaf(m, d):
        nonlocal m_count, total_tok, raw_lex, sum_c_log_c
        c = leaf_c[m]
        sum_c_log_c -= _xlogx(c)
        c -= d
        if c == 0:
            del leaf_c[m]
            m_count -= 1
            raw_lex -= morph_lex_cost(m)
        else:
            leaf_c[m] = c
            sum_c_log_c += _xlogx(c)
        total_tok -= d

    def add_tree(s, d):
        rcount[s] += d
        if s in split:
            a, b = split[s]
            add_tree(a, d)
            add_tree(b, d)
        else:
            inc_leaf(s, d)

    def rem_tree(s, d):
        rcount[s] -= d
        if s in split:
            a, b = split[s]
            rem_tree(a, d)
            rem_tree(b, d)
            if rcount[s] == 0:
                del split[s]
                del rcount[s]
        else:
            dec_leaf(s, d)
            if rcount[s] == 0:
                del rcount[s]

    def leaves_of(s):
        if s not in split:
            return [s]
        a, b = split[s]
        return leaves_of(a) + leaves_of(b)

    def eval_delta(add_leaves_counts):
        dm = 0
        dl = 0.0
        ds = 0.0
        dt = 0
        for m, d in add_leaves_counts.items():
            c = leaf_c.get(m, 0)
            if c == 0:
                dm += 1
                dl += morph_lex_cost(m)
            ds += _xlogx(c + d) - _xlogx(c)
            dt += d
        return total_cost(raw_lex + dl, m_count + dm, total_tok + dt, sum_c_log_c + ds)

    def optimize_node(s):
        c = rcount[s]
        rem_tree(s, c)
        best_cost = eval_delta({s: c})
        best_i = 0
        if len(s) >= 2:
            for i in range(1, len(s)):
                a, b = s[:i], s[i:]
                lc = Counter()
                for m in leaves_of(a):
                    lc[m] += c
                for m in leaves_of(b):
                    lc[m] += c
                cost = eval_delta(lc)
                if cost < best_cost:
                    best_cost = cost
                    best_i = i
        if best_i == 0:
            add_tree(s, c)
            return
        a, b = s[:best_i], s[best_i:]
        split[s] = (a, b)
        rcount[s] = c
        add_tree(a, c)
        add_tree(b, c)
        if len(a) >= 2:
            optimize_node(a)
        if b != a and len(b) >= 2:
            optimize_node(b)

    rng = random.Random(seed)
    prev = total_cost(raw_lex, m_count, total_tok, sum_c_log_c)
    epochs_run = 0
    for ep in range(max_epochs):
        epochs_run = ep + 1
        order = types[:]
        rng.shuffle(order)
        for w in order:
            optimize_node(w)
        now = total_cost(raw_lex, m_count, total_tok, sum_c_log_c)
        if (prev - now) / abs(prev) < min_gain:
            break
        prev = now

    # Verify accounting invariants
    recomp = Counter(m for w in types for m in leaves_of(w))
    assert recomp == leaf_c
    assert sum(leaf_c.values()) == total_tok
    assert len(leaf_c) == m_count
    assert abs(sum(morph_lex_cost(m) for m in leaf_c) - raw_lex) < 1e-5
    assert abs(sum(_xlogx(v) for v in leaf_c.values()) - sum_c_log_c) < 1e-5

    seg = {w: leaves_of(w) for w in types}
    info = dict(types=w_count, epochs=epochs_run, lex=m_count, tok=total_tok, cost=prev)
    return seg, leaf_c, info


def classify_suffixes(seg, min_noninit=5, min_ratio=0.7):
    init_c = Counter()
    noninit_c = Counter()
    for ms in seg.values():
        init_c[ms[0]] += 1
        for m in ms[1:]:
            noninit_c[m] += 1
    sufs = {m for m, ni in noninit_c.items() if ni >= min_noninit and ni / (ni + init_c[m]) >= min_ratio}
    top = sorted(sufs, key=lambda m: -noninit_c[m])
    return sufs, top


def split_stem_suffixes(ms, sufs):
    j = len(ms)
    while j > 1 and ms[j - 1] in sufs:
        j -= 1
    return ''.join(ms[:j]), ms[j:]


def cut_morph_modes(lines, seg, sufs):
    m_all, m_together, m_each = [], [], []
    for l in lines:
        ua, ut, ue = [], [], []
        for w in l:
            ms = seg[w]
            ua.extend(ms)
            st, tl = split_stem_suffixes(ms, sufs)
            if tl:
                ut.extend([st, ''.join(tl)])
                ue.append(st)
                ue.extend(tl)
            else:
                ut.append(st)
                ue.append(st)
        m_all.append(ua)
        m_together.append(ut)
        m_each.append(ue)
    return m_all, m_together, m_each


def _bounds(ms):
    pos, idx = set(), 0
    for m in ms[:-1]:
        idx += len(m)
        pos.add(idx)
    return pos


def eval_gold(label, gold, seg):
    print(f"\n== оценка нарезки на морфемы: {label} ({len(gold)} слов)")
    tp = fp = fn = exact = 0
    for w, g in gold:
        assert ''.join(g) == w, f"Gold mismatch: {w} vs {g}"
        assert w in seg, f"Word missing in corpus: {w}"
        p = seg[w]
        bg, bp = _bounds(g), _bounds(p)
        tp += len(bg & bp)
        fp += len(bp - bg)
        fn += len(bg - bp)
        if bg == bp:
            exact += 1
        mark = 'OK' if bg == bp else '!='
        print(f"  {mark} {w:16s} ручная={'+'.join(g):22s} морфессор={'+'.join(p)}")
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    print(f"  итого: TP={tp} FP={fp} FN={fn} | точность={prec:.1%} полнота={rec:.1%} F1={f1:.1%} | целиком={exact}/{len(gold)}")


def row_stats(lines):
    lines = [l for l in units.take(lines) if l]
    us = [u for l in lines for u in l]
    c = Counter(us)
    rng = random.Random(19)
    e, h = units.excess(lines, lambda a, b: (a[-1], b[0]), rng)
    s, f1 = units.space(lines, rng)
    return dict(n=len(us), types=len(c) / len(us), hapax=sum(v == 1 for v in c.values()) / len(c),
                length=sum(map(len, us)) / len(us), edge=e, share=e / h, space=s, f1=f1)


def main():
    pages_path = sys.argv[1] if len(sys.argv) > 1 else 'data/pages.json'
    latin_path = sys.argv[2] if len(sys.argv) > 2 else 'data/ref/latin.words'
    tr_path = sys.argv[3] if len(sys.argv) > 3 else 'data/redup/tr.txt'
    fi_path = sys.argv[4] if len(sys.argv) > 4 else 'data/agglut/fi.txt'

    pages = voy.load(pages_path)
    V = [l['words'] for l in voy.lines(pages) if len(l['words']) >= 2]

    lat_words = load_lat(latin_path)
    tr_words = load_tr(tr_path)
    fi_words = load_fi(fi_path)

    print("== корпуса и обучение Morfessor Baseline (split-tree MDL, alpha=1.0, seed=42)")
    models = {}
    for code, label, ws in [('lat', 'Латынь', lat_words), ('tr', 'Турецкий', tr_words), ('fi', 'Финский', fi_words)]:
        seg, lc, info = train_morfessor(ws, seed=42, alpha=1.0)
        sufs, top = classify_suffixes(seg)
        n_split = sum(1 for w in ws if len(seg[w]) > 1)
        n_suf1 = sum(1 for w in ws if split_stem_suffixes(seg[w], sufs)[1])
        n_suf2 = sum(1 for w in ws if len(split_stem_suffixes(seg[w], sufs)[1]) >= 2)
        print(f"  {label:10s} слов={len(ws):6d} типов={info['types']:5d} эпох={info['epochs']:2d} "
              f"лексикон={info['lex']:5d} морфов={info['tok']:5d} "
              f"(режется={n_split / len(ws):.1%}, с суфф.={n_suf1 / len(ws):.1%}, >=2 суфф.={n_suf2 / len(ws):.1%})")
        print(f"    суффиксов={len(sufs)}, частые: {', '.join(top[:15])}")
        models[code] = (seg, sufs)

    eval_gold('Турецкий', TR_GOLD, models['tr'][0])
    eval_gold('Финский', FI_GOLD, models['fi'][0])

    # Latin known-answer diagnostic
    lat_seg, lat_sufs = models['lat']
    lat_vow = set('aeiouy')
    n19 = sum(1 for w in lat_words if len(voy.syl(w)) > 1)
    b19_v = sum(1 for w in lat_words for s in [voy.syl(w)] if len(s) > 1 and ''.join(s[:-1])[-1] in lat_vow)
    nm = sum(1 for w in lat_words if len(lat_seg[w]) > 1)
    bm_tot = sum(len(lat_seg[w]) - 1 for w in lat_words)
    bm_v = sum(1 for w in lat_words for m in lat_seg[w][:-1] if m[-1] in lat_vow)
    print("\n== проверка на известном ответе (латынь: нарезка теста 19 против Morfessor)")
    print(f"  тест 19 (основа+окончание): делится {n19 / len(lat_words):.1%} слов, гласная слева от внутреннего стыка в {b19_v / n19:.1%}")
    print(f"  Morfessor (морфемы):        делится {nm / len(lat_words):.1%} слов, гласная слева от внутреннего стыка в {bm_v / bm_tot:.1%}")

    # Build chopped lines (9 words per prose line, as in test 19)
    lat_lines = units.chop([lat_words])
    tr_lines = units.chop([tr_words])
    fi_lines = units.chop([fi_words])

    lat_m, lat_s1, lat_se = cut_morph_modes(lat_lines, *models['lat'])
    tr_m, tr_s1, tr_se = cut_morph_modes(tr_lines, *models['tr'])
    fi_m, fi_s1, fi_se = cut_morph_modes(fi_lines, *models['fi'])

    rows = [
        ('Войнич (запятая режет)', V),
        None,
        ('Латынь: слова', lat_lines),
        ('Латынь: слоги', units.cut(lat_lines, 'слоги')),
        ('Латынь: основа + окончание (тест 19)', units.cut(lat_lines, 'основа + окончание')),
        ('Латынь: морфемы (Morfessor)', lat_m),
        ('Латынь: основа + суффиксы вместе', lat_s1),
        ('Латынь: основа + каждый суффикс', lat_se),
        None,
        ('Турецкий: слова', tr_lines),
        ('Турецкий: слоги', [[s for w in l for s in syl_lang(w, TR_VOWELS)] for l in tr_lines]),
        ('Турецкий: слоги (y как гласная)', [[s for w in l for s in syl_lang(w, TR_VOWELS_Y)] for l in tr_lines]),
        ('Турецкий: морфемы (Morfessor)', tr_m),
        ('Турецкий: основа + суффиксы вместе', tr_s1),
        ('Турецкий: основа + каждый суффикс', tr_se),
        None,
        ('Финский: слова', fi_lines),
        ('Финский: слоги', [[s for w in l for s in syl_lang(w, FI_VOWELS)] for l in fi_lines]),
        ('Финский: морфемы (Morfessor)', fi_m),
        ('Финский: основа + суффиксы вместе', fi_s1),
        ('Финский: основа + каждый суффикс', fi_se),
    ]

    print("\n== сводная таблица (34 857 единиц, строки прозы по 9 слов)")
    print(f"  {'текст':40s}{'единиц':>7s}{'разных':>8s}{'гапакс':>8s}{'длина':>7s}{'стык':>8s}{'доля':>7s}{'пробел':>8s}{'F1':>6s}")
    checks = []
    for item in rows:
        if item is None:
            print()
            continue
        name, ls = item
        units.row(name, ls, random.Random(19))
        st = row_stats(ls)
        ok_t = 0.15 <= st['types'] <= 0.25
        ok_h = 0.60 <= st['hapax'] <= 0.75
        ok_e = 0.15 <= st['edge'] <= 0.25
        ok_s = 0.70 <= st['space'] <= 0.85
        checks.append((name, ok_t, ok_h, ok_e, ok_s))

    print("\n== попадание в коридор рукописи (разных 15-25%, гапаксов 60-75%, стык 0.15-0.25, пробел 70-85%)")
    for name, ok_t, ok_h, ok_e, ok_s in checks:
        hits = ok_t + ok_h + ok_e + ok_s
        flags = ''.join(ch if ok else '.' for ch, ok in [('Р', ok_t), ('Г', ok_h), ('С', ok_e), ('П', ok_s)])
        print(f"  {name:40s} [{flags}] ({hits}/4)")


if __name__ == '__main__':
    main()
