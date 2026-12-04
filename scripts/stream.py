"""Section 60. Ciphers with a running key (the Enigma family) as a hypothesis, and the one-time pad.

Plaintexts: Caesar (lines of 9 words) and Dante (verse lines, interlanguage links removed), 34 857 words each, letters a-z (j -> i, accents dropped),
word spaces kept (the most favourable setting: word lengths and boundaries survive the cipher).
Ciphers, each a substitution that changes along the text:
  Alberti   — a mixed alphabet on a disk, turned to a new setting every 3-4 words (c. 1467);
  Trithemius — the tabula recta read progressively: shift +1 at every letter (1508);
  Vigenere  — a periodic key of 7 letters (1553, Bellaso);
  running key — the key is the text of the Aeneid;
  one-time pad — a random key;
  rotor     — a toy rotor machine: three random rotors with odometer stepping and a reflector (no plugboard).
Each in three key modes:
  stream    — one key setting, the key runs on across lines;
  depth     — every line starts again from the same setting (messages 'in depth'; for the pad: the pad reused);
  indicator — every line gets its own random setting, written in clear as one letter before the first word.
Plus the strongest form of the pad: the pad's ciphertext cut into pieces of 1-2 letters, each piece written as a word
from the slot table of section 5 (codebook.py), three homophones per piece (as Naibbe).
Measures (the manuscript by the same code): h2, share of hapaxes among types, mean word length (manuscript in EVA
glyphs, as in section 55), Zipf slope, share of distinct words, repeats and one-sign-apart neighbours per 1000, index
of coincidence of letters, junction excess (section 11, as in naibbe.py). Rules (written before the run, section 60 of
findings.md): (1) h2 within 0.15, hapax within 5 points, mean length within 0.3, Zipf within 0.2; (2) junction at least
half the manuscript's. Texts that pass (1) go on to the bifolium link (32g) through pagerates_timm.
Every text is written to data/stream/ (one line per line) for section 61.
usage: python3 -I scripts/stream.py [--selftest]"""
import os
import random
import re
import string
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naibbe as NB
import pagecov as pc
import units as un
import voy

A = string.ascii_lowercase
OUT = 'data/stream'
N = un.N
SEED = 6000


# ---------- plaintexts ----------

def take(lines, n=N):
    out, k = [], 0
    for l in lines:
        if k >= n: break
        l = l[:n - k]; out.append(l); k += len(l)
    return out


def caesar():
    return take(un.chop([un.norm(open('data/ref/latin.words', encoding='utf-8').read())]))


def dante():
    """Dante without the Wikisource interlanguage links ('fr:La Divine Comédie...', 443 lines, 4.6 % of the words),
    which the loader of the earlier sections keeps."""
    os.makedirs(OUT, exist_ok=True)
    clean = f'{OUT}/dante_clean.txt'
    with open('data/verse/dante.txt', encoding='utf-8') as f, open(clean, 'w', encoding='utf-8') as g:
        g.writelines(l for l in f if not re.match(r'[a-z]{2,3}:', l))
    return take(un.chapters(clean, True))


def aeneid_letters():
    t = ''.join(un.norm(open('data/verse/aeneid.txt', encoding='utf-8').read()))
    return [A.index(c) for c in t]


# ---------- ciphers: reset(setting), word() at every word boundary, enc(x) -> y, dec(y) -> x ----------

class Shift:
    """Base: every letter is shifted by k(), a per-letter key that step() advances."""
    def enc(self, x):
        y = (x + self.k()) % 26; self.step(); return y

    def dec(self, y):
        x = (y - self.k()) % 26; self.step(); return x

    def word(self):
        pass


class Trithemius(Shift):
    name = 'Тритемий'
    def __init__(self, rng): pass
    def reset(self, s): self.i = s
    def k(self): return self.i
    def step(self): self.i += 1


class Vigenere(Shift):
    name = 'Виженер, ключ 7'
    def __init__(self, rng): self.key = [rng.randrange(26) for _ in range(7)]
    def reset(self, s): self.i = s
    def k(self): return self.key[self.i % len(self.key)]
    def step(self): self.i += 1


class Running(Shift):
    name = 'бегущий ключ («Энеида»)'
    KEY = None
    def __init__(self, rng):
        if Running.KEY is None: Running.KEY = aeneid_letters()
    def reset(self, s): self.i = 997 * s
    def k(self): return Running.KEY[self.i % len(Running.KEY)]
    def step(self): self.i += 1


class Pad(Shift):
    name = 'одноразовый блокнот'
    def __init__(self, rng): self.seed = rng.randrange(10 ** 9)
    def reset(self, s): self.r = random.Random(self.seed + s); self.cur = self.r.randrange(26)
    def k(self): return self.cur
    def step(self): self.cur = self.r.randrange(26)


class Alberti:
    name = 'диск Альберти'
    def __init__(self, rng):
        self.disk = list(range(26)); rng.shuffle(self.disk)
        self.inv = [0] * 26
        for i, v in enumerate(self.disk): self.inv[v] = i
        self.seed = rng.randrange(10 ** 9)

    def reset(self, s):
        self.r = random.Random(self.seed + s); self.s = s; self.left = self.r.choice((3, 4))

    def word(self):
        self.left -= 1
        if self.left == 0:
            self.s = self.r.randrange(26); self.left = self.r.choice((3, 4))

    def enc(self, x): return self.disk[(x + self.s) % 26]
    def dec(self, y): return (self.inv[y] - self.s) % 26


class Rotor:
    name = 'роторная машина'
    def __init__(self, rng):
        self.R = []
        for _ in range(3):
            p = list(range(26)); rng.shuffle(p); self.R.append(p)
        self.Ri = []
        for p in self.R:
            q = [0] * 26
            for i, v in enumerate(p): q[v] = i
            self.Ri.append(q)
        ls = list(range(26)); rng.shuffle(ls)
        self.F = [0] * 26
        for a, b in zip(ls[0::2], ls[1::2]): self.F[a], self.F[b] = b, a

    def reset(self, s): self.pos = [s % 26, 0, 0]

    def word(self): pass

    def _step(self):
        for i in range(3):
            self.pos[i] = (self.pos[i] + 1) % 26
            if self.pos[i]: break

    def enc(self, x):
        self._step()
        c = x
        for p, R in zip(self.pos, self.R): c = (R[(c + p) % 26] - p) % 26
        c = self.F[c]
        for p, Ri in zip(reversed(self.pos), reversed(self.Ri)): c = (Ri[(c + p) % 26] - p) % 26
        return c

    dec = enc   # with a reflector the machine is its own inverse


CIPHERS = (Alberti, Trithemius, Vigenere, Running, Pad, Rotor)
MODES = ('подряд', 'глубина', 'индикатор')


def encipher(lines, C, mode, seed=SEED, decrypt=False):
    c = C(random.Random(seed + 1))
    out, ind = [], random.Random(seed + 2)
    if mode == 'подряд': c.reset(0)
    for l in lines:
        s = None
        if mode == 'глубина': c.reset(0)
        elif mode == 'индикатор':
            s = ind.randrange(26); c.reset(s)
        f = c.dec if decrypt else c.enc
        ws = []
        for w in l:
            ws.append(''.join(A[f(A.index(ch))] for ch in w)); c.word()
        if s is not None and ws and not decrypt: ws[0] = A[s] + ws[0]
        out.append(ws)
    return out


# ---------- the pad written in words (section 5 table, 1-2 letter pieces, three homophones) ----------

S1 = ['', 'o', 'qo', 'y', 'd', 's', 'ch', 'sh']
S2 = ['', 'k', 't', 'ke', 'te', 'kee', 'ee', 'e', 'cth', 'ckh', 'p', 'l', 'a', 'cho', 'che', 'f']
S2b = ['', 'o', 'e', 'a']
S3 = ['y', 'dy', 'ol', 'ar', 'aiin', 'ain', 'al', 'or', 'edy', 'ey', 'am', 'r', 'iin', 's', 'l', 'in']


def code(k):
    d3 = k % len(S3); k //= len(S3); d2 = k % len(S2); k //= len(S2); db = k % len(S2b); k //= len(S2b)
    return S1[k % len(S1)] + S2[d2] + S2b[db] + S3[d3]


def pad_words(lines, seed=SEED, homo=3):
    rng = random.Random(seed + 3)
    pieces = []
    for l in encipher(lines, Pad, 'подряд', seed):
        pl = []
        for w in l:
            i = 0
            while i < len(w):
                k = 1 if rng.random() < .5 or i == len(w) - 1 else 2
                pl.append(w[i:i + k]); i += k
        pieces.append(pl)
    rank = {u: i for i, (u, _) in enumerate(Counter(u for l in pieces for u in l).most_common())}
    out = [[code(rank[u] * homo + rng.randrange(homo)) for u in l] for l in pieces]
    # keep the plaintext's line count, cut to N words
    return take(out)


# ---------- measures ----------

def kappa(ws):
    c = Counter(ch for w in ws for ch in w); n = sum(c.values())
    return sum(v * (v - 1) for v in c.values()) / (n * (n - 1))


def measures(lines, glyph_len=False):
    ws = [w for l in lines for w in l]
    f = voy.fingerprint(ws)
    ln = sum(len(pc.glyphs(w)) if glyph_len else len(w) for w in ws) / len(ws)
    return dict(n=len(ws), ttr=f['ttr'], hapax=f['hapax'], h2=f['h2'], mean=ln, zipf=f['zipf'], reps=f['reps'],
                near=f['near'], kappa=kappa(ws), junction=NB.junction([l for l in lines if l]))


def verdict(m, M):
    r1 = (abs(m['h2'] - M['h2']) <= .15, abs(m['hapax'] - M['hapax']) <= .05, abs(m['mean'] - M['mean']) <= .3,
          abs(m['zipf'] - M['zipf']) <= .2)
    r2 = m['junction'] >= M['junction'] / 2
    return r1, r2


def write(path, lines):
    with open(path, 'w', encoding='utf-8') as f:
        for l in lines:
            if l: f.write(' '.join(l) + '\n')


HEAD = (f"  {'текст':44s}{'слов':>7s}{'разных':>8s}{'гапакс':>8s}{'h2':>6s}{'длина':>7s}{'Ципф':>7s}"
        f"{'повт':>6s}{'±1':>6s}{'κ':>7s}{'стык':>7s}  по правилу (h2 гап дл Ципф | стык)")


def show(name, m, M=None):
    s = (f"  {name:44s}{m['n']:7d}{m['ttr']:8.1%}{m['hapax']:8.1%}{m['h2']:6.2f}{m['mean']:7.2f}{m['zipf']:7.2f}"
         f"{m['reps']:6.1f}{m['near']:6.1f}{m['kappa']:7.4f}{m['junction']:7.3f}")
    if M is not None:
        r1, r2 = verdict(m, M)
        s += '  ' + ' '.join('да ' if x else 'нет' for x in r1) + ' | ' + ('да' if r2 else 'нет')
    print(s)


# ---------- self-test ----------

def selftest():
    sample = caesar()[:300] + dante()[:300]
    ok = True
    for C in CIPHERS:
        for mode in MODES:
            e = encipher(sample, C, mode)
            if mode == 'индикатор':
                e = [[l[0][1:]] + l[1:] if l else l for l in e]
            d = encipher(e, C, mode, decrypt=True)
            good = d == sample
            ok &= good
            print(f'  {C.name:26s}{mode:11s} расшифровка {"совпала" if good else "НЕ совпала"}')
    r = Rotor(random.Random(1)); r.reset(0)
    selfenc = sum(r.enc(x) == x for x in [i % 26 for i in range(26000)])
    print(f'  роторная машина: буква в саму себя {selfenc} из 26000 (у машины с отражателем должно быть 0)')
    ok &= selfenc == 0
    pw = pad_words(sample)
    print(f'  блокнот словами: {sum(map(len, pw))} слов, разных {len(set(w for l in pw for w in l))}; '
          f'пример: {" ".join(pw[0][:8])}')
    print('самопроверка ' + ('пройдена' if ok else 'НЕ ПРОЙДЕНА'))
    return ok


def main():
    if '--selftest' in sys.argv:
        sys.exit(0 if selftest() else 1)
    os.makedirs(OUT, exist_ok=True)
    M = measures([l['words'] for l in voy.lines(voy.load('data/pages.json'))], glyph_len=True)
    print(HEAD)
    show('рукопись Войнича', M)
    passed = []
    for tname, lines in (('Цезарь', caesar()), ('Данте', dante())):
        print()
        show(tname + ': открытый текст', measures(lines), M)
        write(f'{OUT}/{tname}_plain.txt', lines)
        for C in CIPHERS:
            for mode in MODES:
                e = encipher(lines, C, mode)
                m = measures(e)
                name = f'{tname}: {C.name}, {mode}'
                show(name, m, M)
                write(f'{OUT}/{tname}_{C.__name__}_{mode}.txt', e)
                if all(verdict(m, M)[0]): passed.append((name, e))
        pw = pad_words(lines)
        m = measures(pw)
        show(f'{tname}: блокнот словами (таблица раздела 5)', m, M)
        write(f'{OUT}/{tname}_padwords.txt', pw)
        if all(verdict(m, M)[0]): passed.append((f'{tname}: блокнот словами', pw))
    print('\nправило 1 (h2, гапаксы, длина, Ципф) прошли: ' + (', '.join(n for n, _ in passed) or 'ни один текст'))
    if passed:
        import pagerates_leaf as L
        import pagerates_timm as PT
        for name, e in passed:
            L.analyse(PT.bind(PT.gen_pages(e)), 300, label=f'{name}: лист, разворот, двойной лист (32г)')


if __name__ == '__main__':
    main()
