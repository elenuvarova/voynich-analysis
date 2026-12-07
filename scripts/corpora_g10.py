"""Section 83. The junction on more languages that write it (corpora of report G10): strength, the within-language control
and the reset at the line, with the measures of section 64 (sandhi.measure: (a) and (c); the K80 count of (b) is not
used, section 73).

Texts (scripts/fetch_g10.sh; third-party texts are not committed; each cut to the first 34 857 words, as section 64):
  Iliad (Perseus canonical-greekLit, tlg0012.tlg001.perseus-grc2), line = verse, chapter = book;
  Pali verse (SuttaCentral bilara-data, root/pli/ms: Dhammapada, Theragatha, Therigatha), line = half-verse (two padas),
      chapter = file (vagga or poem);
  Quran (Tanzil): 'simple' (assimilation across the word boundary shown: no sukun on the first word, shadda on the
      next) and 'simple-plain' (the same 82 826 words, assimilation not shown), line = ayah, chapter = sura;
  Irish, Welsh, Scottish Gaelic (Universal Dependencies: UD_Irish-IDT, UD_Welsh-CCG, UD_Scottish_Gaelic-ARCOSG,
      train + dev + test in file order), line = sentence (no cross-line measure), each as written and with the initial
      mutation undone by the annotation: Irish Form=Len/Ecl/HPref, Welsh Mutation=SM/NM/AM, Gaelic (no mutation
      feature) lenition and h-/t-/n- prefixes compared with the lemma.
Signs: Greek letters without accents; a rough breathing on one of the first two letters = a sign 'h' before the word;
  final sigma = sigma; the elision mark = its own sign. Pali as the Sanskrit of section 64 (aspirates one sign; m with dot
  above = anusvara). Arabic: a letter (with shadda) is a sign, each vowel sign, sukun, tanwin and superscript alef a sign;
  tatweel and the Quranic pause marks dropped (tokens that are only a pause mark are dropped). Irish and Gaelic as the
  Irish of section 64, Welsh as its Welsh.
Control of the measure at the line ('re-cut'): every text with lines is cut again into lines of 9 words inside the
  chapter (the first line of 4), regardless of verse; its cross-line ratio shows whether this text can show a junction that does not stop.
Rule, gates and expectations: findings.md, section 83, written before the run.
usage: python3 -I scripts/corpora_g10.py [--selftest] [--real]"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/ is on the path: scripts/struct.py shadows it)
import glob
import json
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naibbe as NB
import sandhi as sd
import voy

N = sd.N
D = 'data/g10'
PER = 9


# ---------- signs ----------

GR_ELISION = {'ʼ', '’', "'", '᾽', '᾿'}
ROUGH = '̔'


def gr_signs(w):
    """Greek word -> signs: lower case, accents dropped, rough breathing on the first two letters -> 'h' in front
    (not on rho), final sigma -> sigma, the elision mark a sign of its own at the end."""
    w = unicodedata.normalize('NFD', w.lower())
    letters, rough, elided = [], False, False
    for c in w:
        if c in GR_ELISION:
            elided = True
        elif 'α' <= c <= 'ω' or c == 'ς':
            letters.append('σ' if c == 'ς' else c)
        elif c == ROUGH and 0 < len(letters) <= 2 and letters[-1] != 'ρ':
            rough = True
    if not letters:
        return []
    return (['h'] if rough else []) + letters + (['ʼ'] if elided else [])


def pi_signs(w):
    w = unicodedata.normalize('NFC', w.lower()).replace('ṁ', 'ṃ')
    return sd.sa_signs(w)


AR_SHADDA = 'ّ'
AR_VOWELS = set('ًٌٍَُِْٰ')
AR_DROP = set('ـ') | {chr(c) for c in range(0x06D6, 0x06EE)}


def ar_signs(w):
    out, last = [], None
    for c in unicodedata.normalize('NFC', w):
        if c in AR_DROP:
            continue
        if c == AR_SHADDA:                     # NFC puts shadda after a vowel sign: it belongs to the letter
            if last is not None: out[last] += c
        elif c in AR_VOWELS:
            if out: out.append(c)
        elif unicodedata.category(c) == 'Lo':
            out.append(c); last = len(out) - 1
    return out if any(unicodedata.category(s[0]) == 'Lo' for s in out) else []


# ---------- undoing the written initial mutation (Celtic UD) ----------

GA_ECL = (('bhf', 'f'), ('mb', 'b'), ('gc', 'c'), ('nd', 'd'), ('ng', 'g'), ('bp', 'p'), ('dt', 't'), ('n-', ''))
LEN = set('bcdfgmpst')


def ga_undo(form, feats):
    """Irish: undo lenition (h after the first consonant), eclipsis and h-prefix as the UD Form feature marks them."""
    f = form
    lo = f.lower()
    if 'Form=Len' in feats and len(f) > 2 and lo[0] in LEN and lo[1] == 'h':
        return f[0] + f[2:]
    if 'Form=Ecl' in feats:
        for m, r in GA_ECL:
            if lo.startswith(m) and len(f) > len(m):
                return r + f[len(m):]
        if lo[0] == 'n' and len(f) > 1 and f[1].isupper():           # nÉireann
            return f[1:]
    if 'Form=HPref' in feats and lo[:1] == 'h' and len(f) > 1:
        return f[2:] if f[1] == '-' else f[1:]
    return f


CY_MUT = {'SM': (('ll', 'l'), ('rh', 'r'), ('c', 'g'), ('p', 'b'), ('t', 'd'), ('b', 'f'), ('d', 'dd'), ('m', 'f'),
                 ('g', '')),
          'NM': (('c', 'ngh'), ('p', 'mh'), ('t', 'nh'), ('g', 'ng'), ('b', 'm'), ('d', 'n')),
          'AM': (('c', 'ch'), ('p', 'ph'), ('t', 'th'))}
VOW = set('aeiouwyâêîôûŵŷáéíóúàèìòù')


def cy_undo(form, lemma, feats):
    """Welsh: replace the mutated initial by the lemma's radical, by the table of the Mutation value."""
    m = re.search(r'Mutation=(\w+)', feats)
    lo, le = form.lower(), lemma.lower()
    if not m:
        return form
    if m.group(1) == 'AM' and le[:1] in VOW and lo[:1] == 'h' and lo[1:2] == le[:1]:   # h-prothesis
        return form[1:]
    for rad, mut in CY_MUT.get(m.group(1), ()):
        if le.startswith(rad) and lo.startswith(mut) and (mut or not lo.startswith(rad)):
            return rad + form[len(mut):]
    return form


def gd_undo(form, lemma, feats):
    """Scottish Gaelic (no mutation feature): lenition = h after the lemma's first consonant; h-, t-, n- prefixes
    absent from the lemma."""
    lo, le = form.lower(), lemma.lower()
    for p in ('h-', 't-', 'n-'):
        if lo.startswith(p) and not le.startswith(p) and len(form) > 2:
            return form[2:]
    if (len(lo) > 2 and le[:1] in LEN and lo[0] == le[0] and lo[1] == 'h' and le[1:2] != 'h'):
        return form[0] + form[2:]
    return form


# ---------- texts: chapters -> lines -> words (one private-use character per sign) ----------

def iliad(n=N):
    raw = open(f'{D}/iliad.xml', 'rb').read()
    if b'<!ENTITY' in raw:
        raise SystemExit('iliad.xml: unexpected entity declaration')
    root = ET.fromstring(raw)
    code = sd.Code()
    out = []
    for div in root.iter():
        if not (div.tag.endswith('}div') and div.get('subtype') == 'Book'):
            continue
        cl = []
        for l in div.iter():
            if not l.tag.endswith('}l'):
                continue
            text = ''.join(l.itertext())
            ws = [gr_signs(w) for w in text.split()]
            ws = [code(w) for w in ws if w]
            if ws: cl.append(ws)
        if cl: out.append(cl)
    return sd.cut(out, n), code


PI_BOOKS = ('dhp', 'thag', 'thig')


def pali_files():
    def key(f):
        b = os.path.basename(f).split('_')[0]
        book = re.match(r'[a-z]+', b).group()
        return PI_BOOKS.index(book), [int(x) for x in re.findall(r'\d+', b)]
    return sorted((f for f in glob.glob(f'{D}/pli/*.json')
                   if re.match(r'[a-z]+', os.path.basename(f)).group() in PI_BOOKS), key=key)


def pali(n=N):
    """Pada segments (key tail 'p' in the Dhammapada, 'v.p' in the gathas, p >= 1; headings and colophons with '…'
    dropped); a line = padas 1+2, 3+4, 5+6 of a verse."""
    code = sd.Code()
    out = []
    for f in pali_files():
        d = json.load(open(f, encoding='utf-8'))
        verses = {}
        for k, v in d.items():
            vid, tail = k.split(':')
            parts = tail.split('.')
            if '…' in v or any(p == '0' for p in parts) or len(parts) > 2:
                continue
            if len(parts) == 1:
                verse, pada = vid, int(parts[0])
            else:
                verse, pada = (vid, int(parts[0])), int(parts[1])
            verses.setdefault(verse, []).append((pada, v))
        cl = []
        for verse, padas in verses.items():
            padas.sort()
            for i in range(0, len(padas), 2):
                text = ' '.join(t for _, t in padas[i:i + 2])
                ws = [pi_signs(w) for w in text.split()]
                ws = [code(w) for w in ws if w]
                if ws: cl.append(ws)
        if cl: out.append(cl)
    return sd.cut(out, n), code


def quran(kind, n=N):
    code = sd.Code()
    out, cur, sura = [], [], None
    for l in open(f'{D}/quran-{kind}.txt', encoding='utf-8'):
        p = l.rstrip('\n').split('|')
        if len(p) != 3 or not p[0].isdigit():
            continue
        if p[0] != sura:
            if cur: out.append(cur)
            cur, sura = [], p[0]
        ws = [ar_signs(w) for w in p[2].split()]
        ws = [code(w) for w in ws if w]
        if ws: cur.append(ws)
    if cur: out.append(cur)
    return sd.cut(out, n), code


UD = {'ga': 'ga_idt', 'cy': 'cy_ccg', 'gd': 'gd_arcosg'}


def ud(lang, undo, n=N):
    """-> (chapters of one line per sentence, code, tokens changed by undo, word tokens)."""
    sign = sd.cy_signs if lang == 'cy' else sd.ga_signs
    code = sd.Code()
    lines, changed, total = [], 0, 0
    for part in ('train', 'dev', 'test'):
        cur = []
        for l in open(f'{D}/ud/{UD[lang]}-ud-{part}.conllu', encoding='utf-8'):
            c = l.rstrip('\n').split('\t')
            if not l.strip():
                if cur: lines.append(cur)
                cur = []
                continue
            if len(c) != 10 or not c[0].isdigit() or c[3] in ('PUNCT', 'SYM', 'NUM'):
                continue
            form = c[1]
            if undo:
                new = (ga_undo(form, c[5]) if lang == 'ga' else cy_undo(form, c[2], c[5]) if lang == 'cy'
                       else gd_undo(form, c[2], c[5]))
                changed += new != form
                form = new
            s = sign(form)
            if s:
                cur.append(code(s)); total += 1
        if cur: lines.append(cur)
    lines = [l for l in lines if len(l) >= 2]
    return sd.cut([[l] for l in lines], n), code, changed, total


def recut(chs, per=PER):
    """The same words, each chapter cut again regardless of verse: a first line of per // 2 words, then lines of `per`
    (the offset moves the cuts even in a text already cut every `per` words; fixed after the known-answer check)."""
    out = []
    for ch in chs:
        ws = [w for l in ch for w in l]
        cuts = [0] + list(range(per // 2, len(ws), per)) + [len(ws)]
        out.append([ws[a:b] for a, b in zip(cuts, cuts[1:]) if b > a])
    return out


# ---------- measures ----------

def measure(chs, with_lines=True):
    ls = [l for l in sd.flat(chs) if l]
    within = NB.junction(ls)
    h = voy.entropy([b[0] for l in ls for b in l[1:]])
    out = dict(n=sum(map(len, ls)), within=within, share=within / h, lines=len(ls))
    if with_lines:
        out['across'], out['sig'], out['npairs'] = sd.across(chs)
        out['ratio'] = out['across'] / within if within > 0 else float('nan')
    return out


HEAD = (f"  {'текст':46s}{'слов':>7s}{'строк':>7s}{'стык':>7s}{'доля H':>8s}{'перенос':>9s}{'отнош.':>8s}"
        f"{'  9 слов: отнош.':>17s}")


def show(name, m, r=None):
    acr = (f"{m['across']:+8.3f}{'*' if m['sig'] else ' '}{m['ratio']:8.2f}" if 'ratio' in m
           else f"{'—':>9s}{'—':>8s}")
    rc = f"{r['ratio']:17.2f}" if r is not None else f"{'—':>17s}"
    print(f"  {name:46s}{m['n']:7d}{m['lines']:7d}{m['within']:7.3f}{m['share']:8.1%}{acr}{rc}", flush=True)


# ---------- known answers ----------

def selftest():
    ok = True

    def check(label, got, exp):
        nonlocal ok
        good = got == exp
        ok &= good
        print(f'  {label}: {got!r} {"верно" if good else "НЕВЕРНО, ждала " + repr(exp)}')

    check('греч. δʼ', gr_signs('δʼ'), ['δ', 'ʼ'])
    check('греч. ἡρώων', gr_signs('ἡρώων'), ['h', 'η', 'ρ', 'ω', 'ω', 'ν'])
    check('греч. οἱ', gr_signs('οἱ'), ['h', 'ο', 'ι'])
    check('греч. ῥέα (у ρ придыхание не знак)', gr_signs('ῥέα'), ['ρ', 'ε', 'α'])
    check('греч. ἄλγεʼ', gr_signs('ἄλγεʼ'), ['α', 'λ', 'γ', 'ε', 'ʼ'])
    check('греч. πολλὰς,', gr_signs('πολλὰς,'), ['π', 'ο', 'λ', 'λ', 'α', 'σ'])
    check('пали dukkhamanveti,', pi_signs('dukkhamanveti,'), ['d', 'u', 'k', 'kh', 'a', 'm', 'a', 'n', 'v', 'e', 't', 'i'])
    check('пали nadantānaṁ', pi_signs('nadantānaṁ'), ['n', 'a', 'd', 'a', 'n', 't', 'ā', 'n', 'a', 'ṃ'])
    check('араб. مِّن', ar_signs('مِّن'), ['مّ', 'ِ', 'ن'])
    check('араб. مِنْ', ar_signs('مِنْ'), ['م', 'ِ', 'ن', 'ْ'])
    check('араб. знак паузы ۖ', ar_signs('ۖ'), [])
    check('ирл. ghrian (Len)', ga_undo('ghrian', 'Form=Len'), 'grian')
    check('ирл. bhfuil (Ecl)', ga_undo('bhfuil', 'Form=Ecl'), 'fuil')
    check('ирл. gcathair (Ecl)', ga_undo('gcathair', 'Form=Ecl'), 'cathair')
    check('ирл. nÉireann (Ecl)', ga_undo('nÉireann', 'Form=Ecl'), 'Éireann')
    check('ирл. hoíche (HPref)', ga_undo('hoíche', 'Form=HPref'), 'oíche')
    check('ирл. bheidh без признака', ga_undo('bheidh', 'Mood=Ind'), 'bheidh')
    check('валл. gynulleidfa (SM)', cy_undo('gynulleidfa', 'cynulleidfa', 'Mutation=SM'), 'cynulleidfa')
    check('валл. roi (SM)', cy_undo('roi', 'rhoi', 'Mutation=SM|Form=Vnoun'), 'rhoi')
    check('валл. Fercher (SM)', cy_undo('Fercher', 'Mercher', 'Mutation=SM'), 'mercher')
    check('валл. ddangos (SM)', cy_undo('ddangos', 'dangos', 'Mutation=SM'), 'dangos')
    check('валл. wneud (SM, g -> ∅)', cy_undo('wneud', 'gwneud', 'Mutation=SM'), 'gwneud')
    check('валл. nghrair (NM)', cy_undo('nghrair', 'crair', 'Mutation=NM'), 'crair')
    check('валл. thad (AM)', cy_undo('thad', 'tad', 'Mutation=AM'), 'tad')
    check('валл. hiaith (AM, h-)', cy_undo('hiaith', 'iaith', 'Mutation=AM'), 'iaith')
    check('гэл. ghabh', gd_undo('ghabh', 'gabh', ''), 'gabh')
    check('гэл. h-eileanan', gd_undo('h-eileanan', 'eilean', ''), 'eileanan')
    check('гэл. thig (лемма с h)', gd_undo('thig', 'thig', ''), 'thig')
    check('пересечка: 20 слов, 4 + 9 + 7', recut([[[1, 2, 3], list(range(4, 21))]]),
          [[[1, 2, 3, 4], list(range(5, 14)), list(range(14, 21))]])

    print('\n  на известном ответе: Цезарь, слова перемешаны, заложена мутация, которая в начале строки не пишется '
          '(раздел 64): стык выше, чем без правила; на строке обрывается; после пересечки по 9 слов — не обрывается')
    print(HEAD)
    C = sd.caesar()
    import random
    rng = random.Random(sd.SEED + 5)
    ws = [w for l in sd.flat(C) for w in l]; rng.shuffle(ws); it = iter(ws)
    Cs = [[[next(it) for _ in l] for l in ch] for ch in C]
    m0 = measure(Cs)
    show('Цезарь перемешан, без правила', m0)
    stop = sd.plant_mutation(C, cross=False)
    ms = measure(stop)
    rs = measure(recut(stop))
    show('+ мутация, начало строки без неё', ms, rs)
    good = (ms['within'] > m0['within'] + .05 and ms['ratio'] <= .25 and rs['ratio'] > .5)
    ok &= good
    print(f'  ожидание: стык с правилом выше, чем без, больше чем на 0,05; отношение не больше 1/4; после пересечки '
          f'больше 1/2 — {"сбылось" if good else "НЕ СБЫЛОСЬ"}')
    print('самопроверка ' + ('пройдена' if ok else 'НЕ ПРОЙДЕНА'))
    return ok


def main():
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(0 if selftest() else 1)
    if '--real' not in args:
        print(__doc__); return
    print(HEAD)
    M = measure(sd.manuscript())
    show('рукопись Войнича', M, measure(recut(sd.manuscript())))
    rows = []
    IL, _ = iliad()
    rows.append(('«Илиада» (строка = стих)', IL, True))
    PI, _ = pali()
    rows.append(('пали: Дхаммапада, Тхера- и Тхеригатха', PI, True))
    QS, _ = quran('simple')
    QP, _ = quran('simple-plain')
    rows.append(('Коран, simple (уподобление показано)', QS, True))
    rows.append(('Коран, simple-plain (не показано)', QP, True))
    res = {}
    for name, chs, wl in rows:
        res[name] = measure(chs, wl)
        show(name, res[name], measure(recut(chs)))
    for lang, label in (('ga', 'ирландский'), ('cy', 'валлийский'), ('gd', 'шотландский гэльский')):
        for undo in (False, True):
            chs, _, changed, total = ud(lang, undo)
            name = f'{label}, UD, {"мутация снята" if undo else "как написано"}'
            res[name] = measure(chs, with_lines=False)
            show(name, res[name])
            if undo:
                print(f'      (снято у {changed} из {total} слов всего корпуса)')
    small = {k: v for k, v in res.items() if v['n'] < N}
    for name, m in small.items():
        Mc = measure(sd.manuscript(m['n']))
        show(f'рукопись, тот же объём ({m["n"]} слов)', Mc, None)
    print('\n  (стык и перенос — избыток над перемешиванием, бит на пару; * — выше 95 % перестановок; «доля H» — от '
          'неопределённости первого знака; «9 слов» — те же слова, нарезанные по 9 внутри главы без учёта стиха)')


if __name__ == '__main__':
    main()
