"""Section 45. Does a junction rule of a real language stop at the line? The masculine singular article in Dante
(il / lo / 'l / el after the previous word: 'l or il after a vowel, lo after a consonant or a pause).

Verse lines of Inferno and Purgatorio (data/verse/dante.txt); canto headers, rubrics and interwiki lines dropped.
Choice = the article form; predictor = class (vowel / consonant) of the last letter of the previous word in the verse ('^' at verse start); across the
line = last letter of the last word of the previous verse of the same canto. Stratum = cantica. Measure as section 44
(choice_context.cell_cmi): in-verse excess E over all articles, cross-line excess over verse-initial articles;
crosses if >= E/4 and above 95 % of permutations, does not if < E/8 or not above 95 %.
Known-answer texts: the article redrawn with weights depending on the previous word's last letter, inside the verse
only, or across the line too. The real text runs only with --real.
Fixed after the known-answer check, before the run on the real text: Italian verses end in a vowel, so the class
of the previous verse's ending carries no information; the test is instead whether the line break changes the choice
when the previous word ends the same way (reset), for Dante and for the manuscript's q-.
usage: python3 -I scripts/dante_junction.py [--real] [--nperm N] [dante.txt]"""
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choice_context as CC

ART = {'il', 'lo', '’l', "'l", 'el'}
VOW = set('aeiouàèéìòóù')


def last_char(tok):
    t = re.sub(r'[^\w’\']+$', '', tok.lower())
    return t[-1] if t else '?'


def vc(c):
    """Predictor class (fixed before the run on the real text, after the known-answer check): vowel or consonant."""
    return 'гласная' if c in VOW or c == '’' else 'согласная'


def pause_after(tok):
    return bool(re.search(r'[,;:.!?"»)—–-]$', tok))


def verses(path):
    """-> list of (cantica, canto, [tokens])."""
    out, cantica, canto = [], None, None
    for l in open(path, encoding='utf-8'):
        l = l.rstrip('\n')
        m = re.match(r'==Divina Commedia/(\w+)/(.+)==', l)
        if m:
            cantica, canto = m.group(1), m.group(2); continue
        if not l.strip() or canto is None or re.match(r'^[a-z]{2,3}:', l) or len(l) > 75:
            continue
        out.append((cantica, canto, l.split()))
    return out


def tokens(path='data/verse/dante.txt'):
    out = []
    prev_verse = None
    for cantica, canto, ws in verses(path):
        cross = vc(last_char(prev_verse[2][-1])) if prev_verse and prev_verse[1] == canto and prev_verse[2] else None
        cross_pause = pause_after(prev_verse[2][-1]) if cross else None
        prev_verse = (cantica, canto, ws)
        for i, w in enumerate(ws):
            a = re.sub(r'^[^\w’\']+', '', w.lower())
            a = re.sub(r'[^\w’\']+$', '', a).replace("'", '’')
            if a not in {x.replace("'", '’') for x in ART}:
                continue
            prev = vc(last_char(ws[i - 1])) if i > 0 else '^'
            pz = pause_after(ws[i - 1]) if i > 0 else True
            out.append(dict(w=a, s=cantica, p=(canto, canto, prev, '?', 'первое' if i == 0 else 'другое', False,
                                               '^', '^', '^', cross if i == 0 else None), pause=pz,
                            cross_pause=cross_pause if i == 0 else None))
    return out


def reset(tokens_, base, label, n_perm, seed=4501):
    """Does the line break change the choice when the previous word ends the same way? Words inside the line
    (ending = previous word's ending) and line-initial words with a previous line (ending = last word of that line);
    I(choice; across the break | base, stratum, ending), the flag permuted inside the cells. Excess above 95 % of the
    permutations and >= 10 mbit: the rule stops at the line; < 5 mbit or not above 95 %: it does not; else undetermined
    (thresholds set from the known-answer runs over several seeds, before the run on the real texts)."""
    T2 = []
    for t in tokens_:
        if t['p'][4] == 'первое':
            if t['p'][9] is None:
                continue
            T2.append(dict(t, p=('перенос', t['p'][9])))
        else:
            T2.append(dict(t, p=('строка', t['p'][2])))
    G = CC.groups(T2, base)
    rng = random.Random(seed)
    x = CC.cell_cmi(T2, G, (0,), (1,), n_perm, rng)
    n_x = sum(1 for g in G for i in g if T2[i]['p'][0] == 'перенос')
    v = ('обрывается' if x[1] and x[0] >= .010 else 'не обрывается' if not x[1] or x[0] < .005 else 'неопределённо')
    print(f'-- {label}: слов {sum(map(len, G))}, после переноса {n_x}; '
          f'избыток «перенос» при том же конце {x[0] * 1000:+.1f} мбит{"*" if x[1] else ""} -> {v}')
    return x, v


def describe(tokens_):
    cls = lambda c: c
    rows = defaultdict(Counter)
    for t in tokens_:
        if t['p'][4] == 'первое':
            if t['p'][9] is None:
                continue
            k = f'начало стиха, предыдущий стих на {cls(t["p"][9])}' + (' (со знаком)' if t['cross_pause'] else '')
        else:
            k = f'внутри стиха после {"знака препинания" if t["pause"] else cls(t["p"][2])}'
        rows[k][t['w']] += 1
    print('   доли форм:')
    for k in sorted(rows):
        c = rows[k]; n = sum(c.values())
        print(f'   {k:55s} n {n:4d}  ' + '  '.join(f'{w} {c[w] / n:4.0%}' for w in ('lo', 'il', '’l', 'el')))


def planted(tokens_, cross, sd=1.0, seed=17):
    rng = random.Random(seed)
    forms = sorted({t['w'] for t in tokens_})
    cnt = Counter(t['w'] for t in tokens_)
    beta = {}
    out = []
    for t in tokens_:
        key = t['p'][9] if cross and t['p'][9] is not None else t['p'][2]
        wts = []
        for v in forms:
            if (v, key) not in beta:
                beta[(v, key)] = rng.gauss(0, sd)
            wts.append(cnt[v] * 2.718281828 ** beta[(v, key)])
        out.append(dict(t, w=rng.choices(forms, weights=wts)[0]))
    return out


def main():
    args = sys.argv[1:]
    n_perm = int(args[args.index('--nperm') + 1]) if '--nperm' in args else 200
    files = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] != '--nperm')]
    T = tokens(files[0] if files else 'data/verse/dante.txt')
    print('== проверки на известном ответе (артикль переписан заново)')
    art = lambda t: 'ART'
    print(f'   стихов, кончающихся на гласную: {sum(1 for _, _, ws in verses("data/verse/dante.txt") if ws and vc(last_char(ws[-1])) == "гласная")} '
          f'из {len(verses("data/verse/dante.txt"))}')
    for cross, lab in ((False, 'только внутри стиха (ожидание: обрывается)'), (True, 'и через перенос (ожидание: не обрывается)')):
        for sd in (1.0, 0.5):
            reset(planted(T, cross, sd), art, f'выбор от конца предыдущего слова {lab}, σ {sd}', n_perm)
    V = CC.voynich_tokens()
    qb = lambda t: CC.ALT[0][1](t['w'])
    for mode, lab in (('rule', 'только внутри строки (ожидание: обрывается)'), ('cross', 'и через перенос (ожидание: не обрывается)')):
        for sd in (1.0, 0.5):
            reset(CC.planted(V, qb, mode, sd=sd), qb, f'рукопись, q- от конца предыдущего слова {lab}, σ {sd}', n_perm)
    if '--real' in args:
        print('\n== Данте, «Ад» и «Чистилище»')
        reset(T, art, 'артикль il / lo / ’l / el', n_perm)
        describe(T)
        print('\n== рукопись Войнича')
        reset(V, qb, 'q- или без q', n_perm)


if __name__ == '__main__':
    main()
