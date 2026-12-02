"""Section 39. Choice inside a family vs rate of the family (pagerates_family, section 36) in twelve German
manuscripts of 1400-1450 (ReF, period_ms.POOL), stratum = manuscript, the manuscripts' own pages (no bifolium data).
Families: by form - a word is spelling (expanded, the scribe's orthography) + lemma + part of speech + form, its
family is lemma + part of speech + form; by rule on the spelling, like the Voynich families (RULE below).
usage: python3 -I scripts/pagerates_family_de.py [--nboot N]"""
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagerates_family as PF
import pagerates_leaf as L
import period_ms as pm

SEP = '\x01'


def form_pages(path, key):
    head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
    out, seen = [], set()
    for p in pages:
        ws = []
        for l in p['lines']:
            for _, ti in l:
                if ti in seen:
                    continue
                seen.add(ti)
                for asc, lem, pos, morph in annos[ti]:
                    a = pm.clean(asc)
                    if re.search(r'[^\W\d_]', a) and lem:
                        ws.append(a + SEP + f'{lem.lower()}|{pos}|{morph}')
        out.append(dict(key=key, toks=ws, name=p['name'], meta={}))
    return out


def by_form(t):
    return t.split(SEP)[1]


def rule(t):
    w = t.split(SEP)[0].replace('ſ', 's').replace('v', 'u').replace('j', 'i').replace('y', 'i')
    w = re.sub(r'(.)\1+', r'\1', w)
    w = re.sub('th|dt', 't', w); w = re.sub('tz|cz', 'z', w)
    return re.sub('ck|c', 'k', w)


def main():
    args = sys.argv[1:]
    n_boot = int(args[args.index('--nboot') + 1]) if '--nboot' in args else 300
    P = []
    for path in pm.POOL:
        P += form_pages(path, os.path.basename(path))
    spell = [dict(p, toks=[t.split(SEP)[0] for t in p['toks']]) for p in P]
    leaf = lambda p: L.leaf_of(p['name'])
    print(f'== 12 рукописей 1400–1450, страниц {len(P)}; проверки на известном ответе (семьи по форме, σ 0,5)')
    PF.analyse(PF.pc.shuffled(P, random.Random(5)), by_form, n_boot, 'перемешано (ожидание: всё 0)')
    PF.analyse(PF.planted(P, by_form, leaf, 'rate'), by_form, n_boot,
               'заложена частота семьи по листу (ожидание: частота > 0, выбор ≈ 0)')
    PF.analyse(PF.planted(P, by_form, leaf, 'choice'), by_form, n_boot,
               'заложен выбор внутри семьи по листу (ожидание: выбор > 0, частота ≈ 0)')
    if '--real' in args:
        print('\n== рукописи')
        for lab, pages, fam in (('семьи по форме', P, by_form), ('семьи правилом по написанию', spell,
                                                                   lambda t: rule(t))):
            res = PF.analyse(pages, fam, n_boot, f'12 рукописей, {lab}')
            for c in ('лист', 'разворот'):
                a = res[('выбор внутри семьи', c, 'тетрадь')][0]; b = res[('частота семьи', c, 'тетрадь')][0]
                print(f'   отношение «выбор / частота», {c}: {a:+.3f} / {b:+.3f} = {a / b if b else float("nan"):.2f}')


if __name__ == '__main__':
    main()
