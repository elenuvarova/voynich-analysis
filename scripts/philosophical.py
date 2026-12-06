"""Section 66. A philosophical language (Friedman's hypothesis): a word built from a code of its class of ideas,
a code of its kind within the class, and an ending, after Wilkins's Real Character (1668).

Source text: Culpeper's Complete Herbal (1653), the herbs, first 34 857 words, lines of 9 words, pages of 29 lines.
Table of ideas: Roget's Thesaurus (1911 ed.): 6 classes, 37 sections,
about 1000 numbered heads. A word belongs to the first head it is listed under.
Word rule (fixed before the run, no fitting to the manuscript):
  section of the thesaurus      -> genus syllable: consonant + vowel (8 x 5 = 40 slots; 37 used, the last 3 = 'herb');
  rank of the head in its section -> difference consonant (11) + species vowel (9);
  word form (-s, -ed, -ing, -ly, -er/-est) -> one ending sign;
  100 English function words    -> particles of one vowel + one of 4 signs;
  words not in the thesaurus (plant names, archaic words) -> codes in the 3 herb genera in order of first appearance;
    past 3 x 99 of them a further difference syllable is added.
Controls on the same text: English as is; a random code — every lemma gets a random code of the same shape,
endings and particles as in the philosophical code (the difference = what the table of ideas itself contributes).
Measures: the battery and rule of section 60 (stream.measures, stream.verdict), the bifolium link (pagerates_leaf,
section 32g, on pagerates_timm.bind), the unified score of section 63 (bans.evaluate, with the bifolium step).
usage: python3 -I scripts/philosophical.py --selftest | --real"""
import os
import random
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stream as ST
import units as un
import voy

D = 'data/philosophical'
SEED = 6600
GEN_C, GEN_V = 'bdgptkzs', 'aeiou'                        # 40 genera
DIF_C = 'bcdfgklmnpr'                                     # 11 differences (the largest section has 99 heads)
SPE_V = 'aeiouywjx'                                       # 9 species
ENDS = (('ing', 'm'), ('ed', 'h'), ('est', 'f'), ('er', 'f'), ('ly', 'v'), ('es', 'l'), ('s', 'l'))
PART_V, PART_C = 'aeiouy', 'qhvf'
FUNC = """the of and to a in it is be that or with for as are this by which they them their his her he she
not but from at on if will may have has had being was were been an so also into then than there these those
some any all such other more most much many very when where while being both each either nor no
its upon do doth does did shall should would can could must one two you your we our us me my him who whom
what how after before about against under over through up out""".split()
FUNC = list(dict.fromkeys(FUNC))[:100]


# ---------- texts ----------

def culpeper(path=f'{D}/culpeper.txt'):
    t = open(path, encoding='utf-8').read()
    t = t[t.index('    AMARA DULCIS.'):]
    t = t[:t.index('*** END OF')]
    heads = set()
    for h in re.findall(r'^ {4}([A-Z][A-Z \-’\',.]+)\.\s*$', t, re.M):
        heads |= set(un.norm(h))
    words = un.norm(t.replace('’', "'").replace("'s ", ' '))
    return un.take(un.chop([words])), heads


def roget(path=f'{D}/roget.txt'):
    """word -> (section index 0..36, rank of the head in its section)."""
    t = open(path, encoding='utf-8').read()
    t = t[t.index('CLASS I\n'):]
    end = t.find('*** END OF')
    t = t[:end if end > 0 else len(t)]
    table, sec, rank = {}, -1, 0
    for line in t.split('\n'):
        if re.match(r'^SECTION [IVX]+\.', line):
            sec += 1; rank = -1; continue
        m = re.match(r'^(\d+)[a-z]?\. [^—]*—', line)
        if m:
            rank += 1; line = line[m.end():]
        if sec < 0 or rank < 0: continue
        line = re.sub(r'\[[^\]]*\]', ' ', line)
        line = re.sub(r'\b(N|V|Adj|Adv|Phr|Int|Prep|Conj)\.', ' ', line)
        for w in re.findall(r'[A-Za-z]+', line):
            w = w.lower()
            if len(w) > 1 and w not in table: table[w] = (sec, rank)
    return table


# ---------- the code ----------

def split_form(w, known):
    if w in known: return w, ''
    for suf, sign in ENDS:
        if w.endswith(suf) and len(w) > len(suf) + 2:
            st = w[:-len(suf)]
            for cand in (st, st + 'e', st[:-1] if len(st) > 3 and st[-1] == st[-2] else None, st[:-1] + 'y' if suf in ('es', 'ed', 'er', 'est') and st.endswith('i') else None):
                if cand and cand in known: return cand, sign
    return w, ''


def syllables(sec, rank):
    g = GEN_C[sec // 5] + GEN_V[sec % 5]
    return g + DIF_C[(rank // 9) % 11] + SPE_V[rank % 9]


class Coder:
    """mode 'phil': the table of ideas; mode 'random': the same shape, codes drawn at random per lemma."""
    def __init__(self, table, heads, mode='phil', seed=SEED + 1):
        self.table, self.heads, self.mode = table, heads, mode
        self.rng = random.Random(seed)
        self.herb, self.rand = {}, {}
        self.part = {w: PART_V[i % 6] + PART_C[i // 6 % 4] * (1 + i // 24) for i, w in enumerate(FUNC)}

    def lemma_code(self, lem):
        if self.mode == 'random':
            if lem not in self.rand:
                self.rand[lem] = syllables(self.rng.randrange(40), self.rng.randrange(99))
            return self.rand[lem]
        if lem in self.table and lem not in self.heads:
            return syllables(*self.table[lem])
        if lem not in self.herb:
            n = len(self.herb)
            c = syllables(37 + n % 3, (n // 3) % 99)
            if n >= 297: c += DIF_C[(n // 297) % 11] + SPE_V[(n // 3267) % 9]
            self.herb[lem] = c
        return self.herb[lem]

    def word(self, w):
        if w in self.part: return self.part[w]
        lem, end = split_form(w, self.table)
        return self.lemma_code(lem) + end

    def lines(self, lines):
        return [[self.word(w) for w in l] for l in lines]


# ---------- measures ----------

def write_lines(path, lines):
    ST.write(path, lines)
    return path


def run(name, lines, M, tag, n_boot):
    import bans
    import pagerates_leaf as L
    import pagerates_timm as PT
    m = ST.measures(lines)
    ST.show(name, m, M)
    path = write_lines(f'{D}/{tag}.txt', lines)
    L.analyse(PT.bind(PT.gen_pages(lines)), n_boot, label=f'{name}: лист, разворот, двойной лист (32г)')
    bans.evaluate(bans.lines_file(path, bind=True), with_bif=True, label=name)
    return m


# ---------- self-test ----------

def selftest():
    ok = True
    table = {'heat': (5, 3), 'warm': (5, 4), 'cold': (5, 12), 'leaf': (30, 0)}
    c = Coder(table, set())
    got = [c.word(w) for w in ('heat', 'heats', 'heated', 'warmly', 'cold', 'the', 'betony', 'betony', 'mallow')]
    want0 = syllables(5, 3)
    print('  примеры:', ' '.join(got))
    checks = [got[0] == want0, got[1] == want0 + 'l', got[2] == want0 + 'h', got[3] == syllables(5, 4) + 'v',
              got[0][:2] == got[3][:2] == got[4][:2], got[0][2] != got[4][2] or got[0][3] != got[4][3],
              got[6] == got[7] and got[6] != got[8], len(got[5]) == 2]
    print('  род один, вид разный; окончания; травы по порядку появления; частицы:', checks)
    ok &= all(checks)
    # different lemmas never share a code (within the slots used here)
    codes = [syllables(s, r) for s in range(40) for r in range(99)]
    u = len(set(codes)) == len(codes)
    print(f'  {len(codes)} кодов без повторов: {u}')
    ok &= u
    # the random coder keeps the shape
    r = Coder(table, set(), 'random')
    shape = all(len(r.word(w)) == len(c.word(w)) for w in ('heat', 'heats', 'warmly', 'the'))
    print('  случайный код той же длины:', shape)
    ok &= shape
    # known answer for the neighbour measure: a table where neighbours differ in one sign gives more ±1 pairs
    rng = random.Random(SEED + 2)
    ws = ['w%d' % rng.randrange(400) for _ in range(5000)]
    lemmas = sorted(set(ws))
    near_t = {w: (i // 99 % 37, i % 99) for i, w in enumerate(lemmas)}
    a = Coder(near_t, set()).lines([ws])[0]
    b = Coder(near_t, set(), 'random').lines([ws])[0]
    fa, fb = voy.fingerprint(a)['near'], voy.fingerprint(b)['near']
    print(f'  соседи ±1 знак: по таблице {fa:.1f}, случайно {fb:.1f} (на 1000 слов)')
    ok &= fa > fb
    print('самопроверка ' + ('пройдена' if ok else 'НЕ ПРОЙДЕНА'))
    return ok


def main():
    if '--selftest' in sys.argv:
        sys.exit(0 if selftest() else 1)
    lines, heads = culpeper()
    table = roget()
    n = sum(map(len, lines))
    covered = sum(1 for l in lines for w in l if w in FUNC or split_form(w, table)[0] in table)
    print(f'тезаурус: {len(table)} слов, разделов {1 + max(s for s, _ in table.values())}, '
          f'статей в самом большом разделе {1 + max(r for _, r in table.values())}')
    print(f'травник: {n} слов, {len(heads)} слов в заголовках трав; в тезаурусе или служебные: {covered / n:.1%}')
    phil = Coder(table, heads)
    pl = phil.lines(lines)
    print(f'пример: {" ".join(lines[0])}\n     -> {" ".join(pl[0])}')
    M = ST.measures([l['words'] for l in voy.lines(voy.load('data/pages.json'))], glyph_len=True)
    print(ST.HEAD)
    ST.show('рукопись Войнича', M)
    for name, ls, tag in (('Калпепер, английский', lines, 'english'),
                          ('Калпепер, философский язык', pl, 'philosophical'),
                          ('Калпепер, случайный код', Coder(table, heads, 'random').lines(lines), 'random')):
        print()
        m = run(name, ls, M, tag, 300)
        r1, r2 = ST.verdict(m, M)
        print(f'  по правилу: словарь как у рукописи {"да" if all(r1) else "нет"}; '
              f'стык не меньше половины {"да" if r2 else "нет"}')


if __name__ == '__main__':
    main()
