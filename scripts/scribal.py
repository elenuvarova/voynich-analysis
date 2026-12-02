"""Section 32, step 3. Scribal habits of about 1400 laid on period texts: can a readable shorthand give the
manuscript's profile?

Transforms of a plain word stream (applied before lines and pages are cut):
  слитно K       the K most frequent words of up to 5 letters (function words) become one sign each (A, B, ...),
                 written onto the next word; at most two signs in a row, a third is left standing alone
  обрезка M      a content word keeps its start (letters up to and including the consonants after the first vowel
                 group: hostes -> host) and gets one sign for its ending (the M most frequent final two-letter
                 endings each have a sign, all others share one); words that are only a start stay whole
  2+1            a content word keeps its first two and its last letter (a contraction)
  combinations, and two controls: function words deleted (exit 'в'); K random words of matched frequency
  rank fused instead of the function words.
Measures: abbrevcombo.measure (distinct share, hapax, h2, length, junction, chain ratio, '±1' and '='),
units.space (space predictability, F1), frequent units by pagecov (150+, flat of 31, sigma_пор, median sigma).
Success, written before the run (section 32): at least 31 units with 150+ tokens, at most 3 flat of 31, and at
least 4 of 5 targets: h2 2.0-2.3, length 4.5-5.5, hapax 60-75 %, junction 0.12-0.25 bit, space 70-85 %.
usage: python3 -I scripts/scribal.py [ReF dir]"""
import os
import random
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy
import units as un
import simple as sm
import abbrevcombo as ac
import pagecov as pc
import period_ms as pm

SIGNS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ΓΔΘΛΞΠΣΦΨΩβγδζθκλμξπρστφχψω'   # 30 function + 21 ending signs fit apart
VOW = 'aeiouyäöüâêîôûáéíóúàèìòùů'
START = re.compile(rf'^[^{VOW}]*[{VOW}]+[^{VOW}]*')


def function_words(ws, K, maxlen=5):
    c = Counter(ws)
    return [w for w, _ in sorted(c.items(), key=lambda x: (-x[1], x[0])) if len(w) <= maxlen][:K]


def matched_random(ws, fw, rng):
    """For each function word a random longer word of similar frequency rank."""
    ranked = [w for w, _ in sorted(Counter(ws).items(), key=lambda x: (-x[1], x[0]))]
    rank = {w: i for i, w in enumerate(ranked)}
    used, out = set(fw), []
    for f in fw:
        r = rank[f]
        cand = [w for w in ranked[max(0, r - 15): r + 40] if len(w) > 5 and w not in used]
        w = rng.choice(cand) if cand else ranked[min(len(ranked) - 1, r + 1)]
        used.add(w); out.append(w)
    return out


def fuse(ws, fw):
    sign = {w: SIGNS[i] for i, w in enumerate(fw)}
    out, pend = [], []
    for w in ws:
        if w in sign:
            pend.append(sign[w])
            if len(pend) > 2:
                out.append(pend.pop(0))
        else:
            out.append(''.join(pend) + w); pend = []
    out += pend
    return out


def truncate(ws, M, keep=(), mode='start'):
    """Content words -> start + ending sign; `keep` (function words or signs) unchanged."""
    content = [w for w in ws if w not in keep]
    ends = Counter(w[-2:] for w in content if len(w) >= 4)
    top = [e for e, _ in sorted(ends.items(), key=lambda x: (-x[1], x[0]))[:M]]
    sign = {e: SIGNS[len(SIGNS) - 1 - i] for i, e in enumerate(top)}
    other = SIGNS[len(SIGNS) - 1 - M]
    out = []
    for w in ws:
        if w in keep:
            out.append(w); continue
        if mode == '2+1':
            out.append(w if len(w) <= 3 else w[:2] + w[-1]); continue
        m = START.match(w)
        st = m.group(0) if m else w
        out.append(st if st == w else st + sign.get(w[-2:], other))
    return out


def transforms(ws, rng):
    f15, f30 = function_words(ws, 15), function_words(ws, 30)
    rnd30 = matched_random(ws, f30, rng)
    return [
        ('как есть', ws),
        ('слитно 15', fuse(ws, f15)),
        ('слитно 30', fuse(ws, f30)),
        ('обрезка 10', truncate(ws, 10, keep=set(f30))),
        ('обрезка 20', truncate(ws, 20, keep=set(f30))),
        ('2+1', truncate(ws, 0, keep=set(f30), mode='2+1')),
        ('слитно 15 + обрезка 10', fuse(truncate(ws, 10, keep=set(f15)), f15)),
        ('слитно 30 + обрезка 20', fuse(truncate(ws, 20, keep=set(f30)), f30)),
        ('слитно 30 + 2+1', fuse(truncate(ws, 0, keep=set(f30), mode='2+1'), f30)),
        ('контроль: служебные удалены', [w for w in ws if w not in set(f30)]),
        ('контроль: слиты случайные 30', fuse(ws, rnd30)),
    ]


def targets(m, sp):
    hits = [2.0 <= m['h2'] <= 2.3, 4.5 <= m['mean'] <= 5.5, 0.60 <= m['hapax'] <= 0.75, 0.12 <= m['edge'] <= 0.25,
            0.70 <= sp <= 0.85]
    return sum(hits), ''.join(c if h else '.' for c, h in zip('HLГСП', hits))


def row(name, stream, n=un.N):
    pages = sm.take_pages(sm.paged(un.chop([stream])), n)
    m = ac.measure(pages)
    lines_ = [l for p in pages for l in p if l]
    sp, f1 = un.space(lines_, random.Random(32))
    fr = pm.frequent(pc.prose_pages(stream[:35000]))
    nt, flags = targets(m, sp)
    ok = fr['n150'] >= 31 and fr['nflat'] <= 3 and nt >= 4
    print(f"  {name:32s} {m['n']:6d} {m['ttr']:6.1%} {m['hapax']:5.0%} {m['h2']:5.2f} {m['mean']:5.2f} {m['edge']:6.3f} "
          f"{sp:5.0%} {f1:5.2f} {m['cr']:5.2f} {m['near_d'][0]:5.2f} {m['eq_d'][1]:5.2f}   {fr['n150']:4d} {fr['cover']:6.1%} "
          f"{fr['msig']:5.2f} {fr['nflat']:2d}/{fr['ntop']:<2d} {fr['sdet']:5.2f}  {nt}/5 {flags} {'УДАЧА' if ok else ''}",
          flush=True)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    ref = a[0] if a else pm.REF
    lat = open('data/ref/latin.words', encoding='utf-8').read().split()
    boc = [w for l in un.chapters('data/verse/decameron.txt') if len(l) >= 5 for w in l]
    head, pages, annos = pm.load(os.path.join(ref, 'ref-mlu/F116.xml'))
    de = [w for pg in pm.level_lines(pages, annos, 'раскрыто') for l in pg for w in l]
    hdr = (f"  {'преобразование':32s} {'слов':>6s} {'разных':>6s} {'гап':>5s} {'h2':>5s} {'длина':>5s} {'стык':>6s} "
           f"{'пробел':>5s} {'F1':>5s} {'цеп×':>5s} {'±1:1':>5s} {'=2':>5s}   {'150+':>4s} {'покр.':>6s} {'σ31':>5s} "
           f"{'ровн':>5s} {'σпор':>5s}  цели")
    V = [l['words'] for l in voy.lines(voy.load('data/pages.json')) if l['words']]
    vstream = [w for l in V for w in l]
    for title, ws, n in [('Цезарь', lat, un.N), ('Боккаччо', boc, un.N), ('F116, раскрыто', de, len(de))]:
        print(f'\n== {title}: {len(ws)} слов, мерится {min(n, len(ws))}')
        print(hdr)
        row('Войнич (те же условия)', vstream, n)
        for name, st in transforms(ws, random.Random(32)):
            row(name, st, n)


if __name__ == '__main__':
    main()
