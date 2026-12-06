"""Section 64. The junction in languages where it is written: Sanskrit sandhi, Hebrew begadkefat, Welsh and Irish
mutations. Does a living language reach the manuscript's junction (0.18 bit), is it carried by a few pairs, and does it
stop at the line?

Texts (scripts/fetch_sandhi.sh; each cut to the first 34 857 words, the size of the manuscript's paragraph text):
  Ramayana (DCS) with sandhi, line = half-verse; the same words in pausal (unsandhied) form, word boundaries kept;
  the Torah (WLC) pointed, line = verse; the same consonants without points;
  Welsh cywyddau of Dafydd ap Gwilym and Iolo Goch (14th c.), line = verse (smaller: the manuscript is cut to the same
  size for its rule);
  Welsh and Irish prose (Leipzig, Wikipedia 2021; line = sentence, sentences are shuffled, no cross-line measure);
  Caesar (lines of 9 words), Dante (verse, interlanguage links removed), German prose 1400-1450 (6 manuscripts).
Signs: Sanskrit IAST with aspirates and ai/au as one sign; Hebrew consonant (with shin/sin dot and dagesh) + every
vowel point as a sign, accents dropped; Welsh ch dd ff ng ll ph rh th as one sign; Irish lenition digraphs and initial
eclipsis as one sign. Every sign becomes one private-use character, so the earlier code (which counts characters) runs
unchanged. The manuscript: EVA characters, as in sections 55 and 60.
Measures:
  (a) junction excess, last sign of a word -> first sign of the next in the line, over in-line shuffles (naibbe.junction,
      as section 60), and its share of H(first sign);
  (b) the number of end -> start pairs that carry 80 % of the positive junction (junction_table, section 57e);
  (c) across the line: the same pair for the last word of a line and the first word of the next line of the same
      chapter (for the manuscript: the same paragraph); null = first words permuted among the lines of the chapter;
      ratio across / within;
  (d) where the choice is explicit, the reset test of section 45: Hebrew dagesh on an initial b g d k p t by the
      previous word's last sign; Sanskrit outcome of a final -h (visarga) by the next word's first sign;
  (e) the junction step of the unified count of section 63 (bans.evaluate, step 3 - step 2), dB per word.
Rule (findings.md, section 64, written before the run): analogue if (a) is at least half the manuscript's both in bits
and as a share of H(first sign), and (c) the ratio is at most 1/4; 'analogue in strength but not at the line' if only (a).
usage: python3 -I scripts/sandhi.py [--selftest] [--real]"""
import contextlib
import glob
import io
import math
import os
import random
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bans
import choice_context as CC
import junction_table as JT
import naibbe as NB
import units as un
import voy

N = un.N
SEED = 6400
NPERM = 200
D = 'data/sandhi'


# ---------- signs -> one character each ----------

class Code:
    """Sign strings -> private-use characters, in order of first appearance."""
    def __init__(self):
        self.m = {}

    def __call__(self, signs):
        out = []
        for s in signs:
            if s not in self.m:
                self.m[s] = chr(0xE000 + len(self.m))
            out.append(self.m[s])
        return ''.join(out)


def greedy(s, multi):
    out, i = [], 0
    while i < len(s):
        for m in multi:
            if s.startswith(m, i):
                out.append(m); i += len(m); break
        else:
            out.append(s[i]); i += 1
    return out


SA_MULTI = ('kh', 'gh', 'ch', 'jh', 'ṭh', 'ḍh', 'th', 'dh', 'ph', 'bh', 'ai', 'au')
SA_OK = set("aāiīuūṛṝḷeoṃḥkgṅcjñṭḍṇtdnpbmyrlvśṣsh'")


def sa_signs(w):
    w = unicodedata.normalize('NFC', w.lower())
    return greedy(''.join(c for c in w if c in SA_OK), SA_MULTI)


def strip_marks(w):
    return unicodedata.normalize('NFC', ''.join(c for c in unicodedata.normalize('NFD', w)
                                                if not unicodedata.combining(c)))


CY_MULTI = ('ch', 'dd', 'ff', 'ng', 'll', 'ph', 'rh', 'th')


def cy_signs(w):
    w = re.sub(r"[^a-z]", '', strip_marks(w.lower()))
    return greedy(w, CY_MULTI)


GA_INIT = ('bhf', 'n-', 't-', 'mb', 'gc', 'nd', 'bp', 'dt', 'ng')
GA_MULTI = ('bh', 'ch', 'dh', 'fh', 'gh', 'mh', 'ph', 'sh', 'th')


def ga_signs(w):
    w = re.sub(r"[^a-z\-]", '', strip_marks(w.lower())).strip('-')
    head = []
    for m in GA_INIT:
        if w.startswith(m) and len(w) > len(m):
            head, w = [m], w[len(m):]; break
    return head + greedy(w.replace('-', ''), GA_MULTI)


HE_VOWELS = {0x5B0, 0x5B1, 0x5B2, 0x5B3, 0x5B4, 0x5B5, 0x5B6, 0x5B7, 0x5B8, 0x5B9, 0x5BA, 0x5BB, 0x5C7}
HE_SAME = {0x5BA: 0x5B9, 0x5C7: 0x5B8}          # holam haser for vav = holam; qamats qatan = qamats
DAGESH, SHIN, SIN = 0x5BC, 0x5C1, 0x5C2
BGDKPT = set('בגדכפת')


def he_signs(w, pointed=True):
    """A letter (with shin/sin dot and dagesh, if pointed) is a sign; each vowel point after it is a sign."""
    out = []
    for c in w:
        o = ord(c)
        if 0x5D0 <= o <= 0x5EA:
            out.append([c, '', []])
        elif not out or not pointed:
            continue
        elif o == DAGESH:
            out[-1][1] += 'ּ'
        elif o in (SHIN, SIN):
            out[-1][0] += c
        elif o in HE_VOWELS:
            out[-1][2].append(chr(HE_SAME.get(o, o)))
    signs = []
    for let, dag, vs in out:
        signs.append(let + dag if pointed else let[0])
        signs += vs
    return signs


# ---------- texts: chapters -> lines -> words (each word a string, one character per sign) ----------

def cut(chapters, n=N):
    out, k = [], 0
    for ch in chapters:
        cl = []
        for l in ch:
            if k >= n: break
            l = l[:n - k]
            if l: cl.append(l); k += len(l)
        if cl: out.append(cl)
        if k >= n: break
    return out


def ramayana(n=N):
    """-> (with sandhi, unsandhied, rows for the visarga test). A surface word = a token of the '# text' line; its
    unsandhied form = the unsandhied forms of its members joined (word boundaries stay those of the edition)."""
    code = Code()
    S, U, R = [], [], []
    k = 0
    for f in sorted(glob.glob(f'{D}/dcs/*.conllu')):
        cs, cu, cr = [], [], []
        surf, rows = None, []

        def flush():
            if surf is None: return
            toks, unsd, inside = [], [], set()
            for r in rows:
                if '-' in r[0]:
                    a, b = map(int, r[0].split('-'))
                    inside |= set(range(a, b + 1)); toks.append(r[1]); unsd.append([])
                elif int(r[0]) in inside:
                    unsd[-1].append(r[2])
                else:
                    toks.append(r[1]); unsd.append([r[2]])
            if [unicodedata.normalize('NFC', t) for t in toks] != [unicodedata.normalize('NFC', t) for t in surf]:
                skipped[0] += 1; return
            ws = [sa_signs(t) for t in toks]
            us = [sa_signs(''.join(u)) for u in unsd]
            if not all(ws) or not all(us): skipped[0] += 1; return
            cs.append([code(w) for w in ws]); cu.append([code(u) for u in us])
            cr.append([(code(w), code(u), unsd[i][-1]) for i, (w, u) in enumerate(zip(ws, us))])

        for line in open(f, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.startswith('# text = '):
                flush(); surf, rows = line[9:].split(), []
            elif line and line[0].isdigit():
                c = line.split('\t')
                m = re.search(r'Unsandhied=([^|]+)', c[9])
                rows.append((c[0], c[1], m.group(1) if m else c[1]))
        flush()
        S.append(cs); U.append(cu); R.append(cr)
        k += sum(map(len, cs))
        if k >= n: break
    return cut(S, n), cut(U, n), R, code


skipped = [0]


def torah(n=N, pointed=True):
    """Verses of Genesis... (WLC); ketiv replaced by qere; '/' morpheme marks removed. Chapter = chapter."""
    code = Code()
    out = []
    for b in ('Gen', 'Exod', 'Lev', 'Num', 'Deut'):
        raw = open(f'{D}/wlc/{b}.xml', 'rb').read()
        if b'<!ENTITY' in raw or b'<!DOCTYPE' in raw:     # downloaded file: no entity definitions expected
            raise SystemExit(f'{b}.xml: unexpected DTD or entity declaration')
        root = ET.fromstring(raw)
        for ch in root.iter():
            if not ch.tag.endswith('}chapter'): continue
            cl = []
            for v in ch:
                if not v.tag.endswith('}verse'): continue
                ws = []
                for el in v:
                    tag = el.tag.split('}')[1]
                    if tag == 'w' and el.get('type') != 'x-ketiv':
                        ws.append(el.text or '')
                    elif tag == 'note' and el.get('type') == 'variant':
                        for r in el.iter():
                            if r.tag.endswith('}rdg') and r.get('type') == 'x-qere':
                                ws += [x.text or '' for x in r if x.tag.endswith('}w')]
                sg = [he_signs(w.replace('/', ''), pointed) for w in ws]
                l = [code(s) for s in sg if s]
                if l: cl.append(l)
            out.append(cl)
    return cut(out, n), code


def welsh_verse():
    code = Code()
    out = []
    for path in (f'{D}/dafydd.txt', f'{D}/iolo.txt'):
        t = open(path, encoding='utf-8').read()
        for title, body in zip(re.findall(r'\n==([^=\n]+)==\n', t), re.split(r'\n==[^=\n]+==\n', t)[1:]):
            if '/' not in title: continue
            cl = []
            for l in body.split('\n'):
                letters = [c for c in l if c.isalpha()]
                if (not letters or re.search(r'\d|golygu|Public domain|Nodiadau', l)
                        or sum(c.isupper() for c in letters) > .5 * len(letters)):
                    continue
                ws = [cy_signs(w) for w in re.split(r"[\s—–]+", l)]
                ws = [code(w) for w in ws if w]
                if len(ws) >= 3: cl.append(ws)
            if cl: out.append(cl)
    return out, code


def leipzig(path, signs, n=N):
    code = Code()
    lines = []
    for s in open(path, encoding='utf-8'):
        ws = [code(signs(w)) for w in re.findall(r"[^\W\d_](?:[^\W\d_'’\-]|['’\-](?=[^\W\d_]))*", s)]
        ws = [w for w in ws if w]
        if len(ws) >= 2: lines.append(ws)
    return cut([[l] for l in lines], n)


def blocks(lines, per=29):
    return [lines[i:i + per] for i in range(0, len(lines), per)]


def caesar():
    import stream
    return blocks(stream.caesar())


def dante():
    import stream
    stream.dante()                                   # writes data/stream/dante_clean.txt
    t = open('data/stream/dante_clean.txt', encoding='utf-8').read().replace('’', '').replace("'", '')
    out = []
    for ch in re.split(r'\n==[^=\n]+==\n', t)[1:]:
        cl = []
        for l in ch.split('\n'):
            if l.lstrip().startswith('<'): continue
            l = re.sub(r'\[p\.[^\]]*\]', ' ', l)
            if re.search(r'fonte del testo|Citazioni di questo|Decameron|Indice', l): continue
            ws = un.norm(l)
            if ws: cl.append(ws)
        if cl: out.append(cl)
    return cut(out)


def german():
    import period_ms as pm
    import same_position as SP
    return cut([[l for l in pg if l] for p in pm.POOL[:6] for pg in SP.german_pages(p) if any(pg)])


def manuscript(n=N):
    """Paragraph lines of the manuscript; chapter = a paragraph (the cross-line pairs stay inside a paragraph)."""
    out, cur, page = [], [], None
    for l in voy.lines(voy.load('data/pages.json')):
        if l['page'] != page or l['par']:
            if cur: out.append(cur)
            cur, page = [], l['page']
        if l['words']: cur.append(l['words'])
    if cur: out.append(cur)
    return cut(out, n)


# ---------- measures ----------

def flat(chs):
    return [l for ch in chs for l in ch]


def across(chs, seed=SEED + 1, n_perm=NPERM):
    """Last sign of a line's last word -> first sign of the next line's first word, same chapter;
    null = the second elements permuted inside the chapter. -> (excess, above 95 %, pairs)."""
    byc = [[(a[-1][-1], b[0][0]) for a, b in zip(ch, ch[1:])] for ch in chs]
    byc = [p for p in byc if len(p) >= 2]
    obs = voy.mi([x for p in byc for x in p])
    rng = random.Random(seed)
    null = []
    for _ in range(n_perm):
        sh = []
        for p in byc:
            ys = [y for _, y in p]; rng.shuffle(ys); sh += [(x, y) for (x, _), y in zip(p, ys)]
        null.append(voy.mi(sh))
    m = sum(null) / n_perm
    return obs - m, obs > sorted(null)[int(.95 * n_perm)], sum(map(len, byc))


def k80(lines):
    r = JT.analyse(JT.wrap(lines), 'eva')
    vals = [r['d'][p] for p in JT.ordered(r)]
    pos = sum(v for v in vals if v > 0)
    return JT.crossing(vals, .8 * pos), sum(1 for v in vals if v > 0)


def bans_step(chs):
    pages = [dict(name=str(i), lines=p, q=None, b=None) for i, p in enumerate(blocks(flat(chs)))]
    with contextlib.redirect_stdout(io.StringIO()):
        r = bans.evaluate(pages)
    return r[('3', '2')]


def measure(chs, with_lines=True):
    ls = [l for l in flat(chs) if l]
    within = NB.junction(ls)
    h = voy.entropy([b[0] for l in ls for b in l[1:]])
    out = dict(n=sum(map(len, ls)), within=within, share=within / h)
    out['k80'], out['kpos'] = k80(ls)
    if with_lines:
        out['across'], out['sig'], out['npairs'] = across(chs)
        out['ratio'] = out['across'] / within if within > 0 else float('nan')
    out['bans'] = bans_step(chs)
    return out


def verdict(m, M):
    a = m['within'] >= M['within'] / 2 and m['share'] >= M['share'] / 2
    if 'ratio' not in m:
        return a, None, ('по силе да; строки нет' if a else 'нет')
    c = m['ratio'] <= .25
    return a, c, 'аналог есть' if a and c else 'по силе, но не по строке' if a else 'нет'


HEAD = (f"  {'текст':40s}{'слов':>7s}{'стык':>7s}{'доля H':>8s}{'пар 80%':>8s}{'перенос':>9s}{'отнош.':>8s}"
        f"{'ступень 3, дБ':>22s}  (а) (в)  по правилу")


def show(name, m, M=None):
    acr = f"{m['across']:+8.3f}{'*' if m['sig'] else ' '}{m['ratio']:8.2f}" if 'ratio' in m else f"{'—':>9s}{'—':>8s}"
    t, lo, hi = m['bans']
    s = (f"  {name:40s}{m['n']:7d}{m['within']:7.3f}{m['share']:8.1%}{str(m['k80']):>8s}{acr}"
         f"{t:+8.3f} [{lo:+.3f}…{hi:+.3f}]")
    if M is not None:
        a, c, v = verdict(m, M)
        s += f"  {'да ' if a else 'нет'} {'—  ' if c is None else 'да ' if c else 'нет'} {v}"
    print(s, flush=True)


# ---------- the explicit choices (d): reset test of section 45 ----------

def reset(tokens, label, n_perm=NPERM, seed=SEED + 2):
    """tokens: w = choice, s = stratum, base, p = (at the break or not, ending). I(choice; break | base, s, ending);
    thresholds of section 45: >= 10 mbit and above 95 %: stops at the line; < 5 mbit or not above 95 %: does not."""
    G = CC.groups(tokens, lambda t: t['base'])
    x = CC.cell_cmi(tokens, G, (0,), (1,), n_perm, random.Random(seed))
    nb_ = sum(1 for g in G for i in g if tokens[i]['p'][0] == 'перенос')
    v = 'обрывается' if x[1] and x[0] >= .010 else 'не обрывается' if not x[1] or x[0] < .005 else 'неопределённо'
    print(f'   {label}: слов {sum(map(len, G))}, у переноса {nb_}; избыток «перенос» при том же окружении '
          f'{x[0] * 1000:+.1f} мбит{"*" if x[1] else ""} -> {v}', flush=True)
    return x, v


def he_end(sign):
    """Class of a word's last sign, as the begadkefat rule states it (fixed after the known-answer check, before the run
    on the real text; with the sign itself the cells were too small): a vowel point other than sheva, shuruk, or a
    mater lectionis without dagesh/mappiq = vowel; otherwise consonant."""
    if sign == 'וּ' or (sign[0] in 'אהוי' and 'ּ' not in sign):
        return 'гласная'
    if len(sign) == 1 and ord(sign) in HE_VOWELS and sign != 'ְ':
        return 'гласная'
    return 'согласная'


def dagesh_tokens(chs, inv):
    """Hebrew: words that begin with b g d k p t; choice = dagesh or not; ending = class of the previous word's last
    sign (inside the verse) or of the previous verse's last sign (verse-initial words)."""
    T = []
    for ci, ch in enumerate(chs):
        for li, l in enumerate(ch):
            for i, w in enumerate(l):
                first = inv[w[0]]
                if first[0] not in BGDKPT: continue
                if i == 0:
                    if li == 0: continue
                    T.append(dict(w='ּ' in first, s=0, base=first[0], p=('перенос', he_end(inv[ch[li - 1][-1][-1]]))))
                else:
                    T.append(dict(w='ּ' in first, s=0, base=first[0], p=('строка', he_end(inv[l[i - 1][-1]]))))
    return T


def visarga_tokens(R, inv):
    """Sanskrit: words whose last member ends in -h (visarga) in pausal form; choice = the written last sign; base =
    the last two pausal signs; ending = first sign of the next word (in the half-verse) or of the next half-verse."""
    T = []
    for ch in R:
        for li, l in enumerate(ch):
            for i, (w, u, last) in enumerate(l):
                if not last.endswith('ḥ'): continue
                if i + 1 < len(l):
                    nxt, where = l[i + 1][0], 'строка'
                elif li + 1 < len(ch):
                    nxt, where = ch[li + 1][0][0], 'перенос'
                else:
                    continue
                T.append(dict(w=inv[w[-1]], s=0, base=''.join(inv[c] for c in u[-2:]), p=(where, inv[nxt[0]])))
    return T


def planted_choice(T, cross, sd=1.0, seed=SEED + 3):
    """The choice redrawn from weights that depend on the ending; at the break the ending is replaced by a pause
    ('^') unless cross."""
    rng = random.Random(seed)
    forms = sorted({t['w'] for t in T}, key=str)
    cnt = Counter(t['w'] for t in T)
    beta, out = {}, []
    for t in T:
        key = t['p'][1] if cross or t['p'][0] == 'строка' else '^'
        wts = []
        for v in forms:
            if (v, key) not in beta:
                beta[(v, key)] = rng.gauss(0, sd)
            wts.append(cnt[v] * math.exp(beta[(v, key)]))
        out.append(dict(t, w=rng.choices(forms, weights=wts)[0]))
    return out


# ---------- known answers ----------

MUT = dict(c='g', p='b', t='d', s='z', f='v', m='v')


def plant_mutation(chs, cross, seed=SEED + 4):
    """Caesar's words shuffled over the whole text (no junction left), then a mutation: after a word ending in a vowel,
    an initial c p t s f m becomes g b d z v v. At the start of a line the previous line's last word counts (cross) or
    the line starts unmutated (reset)."""
    ws = [w for l in flat(chs) for w in l]
    rng = random.Random(seed); rng.shuffle(ws)
    it = iter(ws)
    out = [[[next(it) for _ in l] for l in ch] for ch in chs]
    res = []
    for ch in out:
        prev, cl = None, []
        for l in ch:
            nl = []
            for i, w in enumerate(l):
                before = nl[-1] if i else (prev if cross else None)
                if before and before[-1] in 'aeiou' and w[0] in MUT and len(w) > 1:
                    w = MUT[w[0]] + w[1:]
                nl.append(w)
            prev = nl[-1]; cl.append(nl)
        res.append(cl)
    return res


def selftest():
    ok = True
    for f, w, exp in ((sa_signs, 'caikapriyadarśanaḥ', ['c', 'ai', 'k', 'a', 'p', 'r', 'i', 'y', 'a', 'd', 'a', 'r', 'ś', 'a', 'n', 'a', 'ḥ']),
                      (sa_signs, "'nasūyakaḥ", ["'", 'n', 'a', 's', 'ū', 'y', 'a', 'k', 'a', 'ḥ']),
                      (sa_signs, 'bhīṣmo', ['bh', 'ī', 'ṣ', 'm', 'o']),
                      (cy_signs, "Fy nghrair", ['f', 'y', 'ng', 'h', 'r', 'a', 'i', 'r']),
                      (cy_signs, 'ddiwedd', ['dd', 'i', 'w', 'e', 'dd']),
                      (ga_signs, 'bhfuil', ['bhf', 'u', 'i', 'l']),
                      (ga_signs, 'gcathair', ['gc', 'a', 'th', 'a', 'i', 'r']),
                      (ga_signs, 'n-Éireann', ['n-', 'e', 'i', 'r', 'e', 'a', 'n', 'n']),
                      (he_signs, 'בְּ/רֵאשִׁ֖ית'.replace('/', ''), ['בּ', 'ְ', 'ר', 'ֵ', 'א', 'שׁ', 'ִ', 'י', 'ת'])):
        got = f(w)
        good = got == exp
        ok &= good
        print(f'  знаки {w!r}: {got} {"верно" if good else "НЕВЕРНО, ждала " + str(exp)}')
    got = he_signs('בְּרֵאשִׁ֖ית', pointed=False)
    ok &= got == ['ב', 'ר', 'א', 'ש', 'י', 'ת']
    print(f'  без огласовки: {got}')

    print('\n  (в) на известном ответе: Цезарь, слова перемешаны по всему тексту, заложена мутация начала слова '
          '(после гласной c p t s f m -> g b d z v v)')
    print(HEAD)
    C = caesar()
    m0 = measure(C)
    sh = random.Random(SEED + 5)
    ws = [w for l in flat(C) for w in l]; sh.shuffle(ws); it = iter(ws)
    Cs = [[[next(it) for _ in l] for l in ch] for ch in C]
    ms = measure(Cs)
    show('Цезарь, перемешан, без правила', ms)
    mx = measure(plant_mutation(C, cross=True))
    show('то же + мутация, и через перенос', mx)
    mr = measure(plant_mutation(C, cross=False))
    show('то же + мутация, начало строки без мутации', mr)
    show('Цезарь как есть (не перемешан)', m0)
    good = mx['ratio'] > .25 and mr['ratio'] <= .25 and abs(ms['within']) < .01
    ok &= good
    print(f'  ожидание: «через перенос» отношение больше 1/4, «без мутации в начале» не больше 1/4, '
          f'у перемешанного стык около 0 — {"сбылось" if good else "НЕ СБЫЛОСЬ"}')

    print('\n  (г) на известном ответе: выбор переписан заново по окружению; ждём «обрывается», если в начале строки '
          'окружение заменено паузой, и «не обрывается», если нет')
    T, tc = torah(n=10 ** 9)                         # (d) uses the whole Torah: few verse-initial b g d k p t
    inv = {v: k for k, v in tc.m.items()}
    DT = dagesh_tokens(T, inv)
    S, U, R, sc = ramayana()
    sinv = {v: k for k, v in sc.m.items()}
    VT = visarga_tokens(R, sinv)
    for name, toks in (('иврит, дагеш', DT), ('санскрит, конечный -ḥ', VT)):
        for cross in (False, True):
            for sd in (1.0, 0.5):
                _, v = reset(planted_choice(toks, cross, sd), f'{name}, {"и через перенос" if cross else "только внутри строки"}, σ {sd}')
                if sd == 1.0:
                    good = (v == 'обрывается') != cross and v != 'неопределённо'
                    ok &= good
    print(f'  (строк санскрита, не совпавших со строкой разбора и пропущенных: {skipped[0]})')
    print('самопроверка ' + ('пройдена' if ok else 'НЕ ПРОЙДЕНА'))
    return ok


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__); return
    M = measure(manuscript())
    print(HEAD)
    show('рукопись Войнича', M)
    S, U, R, sc = ramayana()
    T, tc = torah()
    T0, _ = torah(pointed=False)
    rows = [('«Рамаяна», с сандхи', S, True), ('«Рамаяна», без сандхи', U, True),
            ('Тора, с огласовкой', T, True), ('Тора, без огласовки', T0, True)]
    for name, chs, wl in rows:
        show(name, measure(chs, wl), M)
    CY, _ = welsh_verse()
    ncy = sum(len(w) for ch in CY for w in ch)
    for name, path, f in (('валлийский, проза', f'{D}/cy.txt', cy_signs), ('ирландский, проза', f'{D}/ga.txt', ga_signs)):
        show(name, measure(leipzig(path, f), with_lines=False), M)
    for name, chs in (('Цезарь, строки по 9 слов', caesar()), ('Данте', dante()),
                      ('немецкая проза 1400–1450, 6 рукописей', german())):
        show(name, measure(chs), M)
    print(f'\n  валлийские стихи меньше ({ncy} слов); рукопись для их правила урезана до того же объёма')
    Mc = measure(manuscript(ncy))
    show('рукопись Войнича, тот же объём', Mc)
    show('валлийские стихи XIV в. (Давид ап Гвилим, Иоло Гох)', measure(CY), Mc)
    print('\n  (стык и перенос — избыток над перемешиванием, бит на пару; * — выше 95 % перестановок; «доля H» — от '
          'неопределённости первого знака; «пар 80 %» — сколько пар «конец → начало» дают 80 % положительной связи; '
          '«ступень 3» — стык в едином счёте раздела 63, 95 % интервал)')

    print('\n== (г) явный выбор: обрывает ли строка правило (проверка раздела 45)')
    TF, tfc = torah(n=10 ** 9)
    reset(dagesh_tokens(TF, {v: k for k, v in tfc.m.items()}),
          'Тора целиком: дагеш в начальной b g d k p t по концу предыдущего слова (гласная / согласная)')
    reset(visarga_tokens(R, {v: k for k, v in sc.m.items()}), '«Рамаяна»: исход конечного -ḥ по первому знаку следующего слова')


if __name__ == '__main__':
    main()
