"""Section 40. Is the choice of a variant inside a family a rule (predicted by the word's surroundings) or a page habit
(predicted by the page)?

Alternations, each on its own; the "base" of a word neutralises only that alternation: q- (drop initial q), ch/sh
(sh -> ch), k/t (t -> k), e-runs (e+ -> e). Choice = the word inside its base. Bases with 2+ variants and 50+ tokens.
Predictors: page; leaf; last glyph of the previous word in the line ('^' at line start); first glyph of the next word
('$' at line end); place in line (first, last, middle); first line of a paragraph or not.
Measure: conditional mutual information I(choice; predictor | base, stratum) in bits per token, plug-in; null =
predictor values permuted among the tokens of one (stratum, base) group; excess = observed - mean of the null.
Strata: section + language. Comparison: twelve German manuscripts of 1400-1450 (ReF, section 39), choice = the
spelling inside one word form (lemma + POS + form), stratum = manuscript, no paragraph predictor.
Known-answer texts (manuscript lines, the variants redrawn): choice driven by the previous word's last glyph; choice
drifting by leaf. The real texts run only with --real.
Section 41 (--joint): the best context predictor and the page together: I(choice; page | base, stratum, context) and
I(choice; context | base, stratum, page), the predictor permuted inside the (stratum, base, condition) cells.
Section 44 (--qrule): the q- choice against the previous word's last glyph, whether the previous word starts with q,
its last two glyphs and the whole previous word, each given the other; and across the line break (line-initial words,
the last glyph of the previous line of the same paragraph).
usage: python3 -I scripts/choice_context.py [--joint | --qrule] [--real] [--nperm N]"""
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pagecov as pc
import pagerates_leaf as L
import voy

ALT = [('q- или без q', lambda w: re.sub('^q', '', w)), ('ch / sh', lambda w: w.replace('sh', 'ch')),
       ('k / t', lambda w: w.replace('t', 'k')), ('e / ee', lambda w: re.sub('e+', 'e', w))]
PRED = ['страница', 'лист', 'предыдущее слово: последний знак', 'следующее слово: первый знак', 'место в строке',
        'первая строка абзаца']
MIN_GROUP = 50


def voynich_tokens(path='data/pages.json'):
    """-> list of token dicts with word, stratum and predictor values (paragraph lines)."""
    out = []
    last_line = None
    for l in voy.lines(voy.load(path)):
        ws = l['words']
        cross = None
        if last_line is not None and last_line['page'] == l['page'] and not l['par'] and last_line['words'] \
                and pc.glyphs(last_line['words'][-1]):
            cross = pc.glyphs(last_line['words'][-1])[-1]
        last_line = l
        for i, w in enumerate(ws):
            g = pc.glyphs(ws[i - 1]) if i > 0 else []
            prev = g[-1] if g else '^'
            nxt = pc.glyphs(ws[i + 1])[0] if i + 1 < len(ws) and pc.glyphs(ws[i + 1]) else '$'
            pos = 'первое' if i == 0 else ('последнее' if i == len(ws) - 1 else 'середина')
            extra = (('q' if ws[i - 1].startswith('q') else '-') if g else '^', ''.join(g[-2:]) if g else '^',
                     ws[i - 1] if g else '^', cross if i == 0 else None)
            out.append(dict(w=w, s=(l['section'], l['lang']), p=(l['page'], l['page'], prev, nxt, pos, l['par']) + extra))
    for t in out:
        t['p'] = (t['p'][0], L.leaf_of(t['p'][1])) + t['p'][2:]
    return out


Q_PRED = {2: 'последний знак', 6: 'предыдущее на q', 7: 'два последних знака', 8: 'предыдущее слово целиком',
          9: 'последний знак предыдущей строки'}


def refines(alone, ref, joint):
    """Section 44 rule (2): does a finer predictor add anything beyond the coarser one?"""
    return 'добавляет' if joint[1] and joint[0] >= .25 * ref[0] else 'не добавляет'


def qrule(tokens, label, n_perm, seed=4401):
    base = lambda t: ALT[0][1](t['w'])
    G = groups(tokens, base)
    rng = random.Random(seed)
    f = lambda v: f'{v[0] * 1000:+6.1f}{"*" if v[1] else " "}'
    print(f'-- {label}; избыток, мбит на слово, * — выше 95 % перестановок')
    out = {}
    for a, b, rule in (((2,), (6,), holds), ((6,), (2,), holds), ((7,), (2,), refines), ((8,), (2,), refines)):
        alone = cell_cmi(tokens, G, a, (), n_perm, rng)
        ref = cell_cmi(tokens, G, a, b, n_perm, rng, shuffle_cond=True)
        jt = cell_cmi(tokens, G, a, b, n_perm, rng)
        v = rule(alone, ref, jt)
        out[(a, b)] = (alone, ref, jt, v)
        print(f'   {Q_PRED[a[0]]:26s} одно {f(alone)}, при перемешанном «{Q_PRED[b[0]]}» {f(ref)}, '
              f'при «{Q_PRED[b[0]]}» {f(jt)} -> {v}')
    # across the line break: line-initial words with a previous line in the same paragraph
    idx = {i for i, t in enumerate(tokens) if t['p'][9] is not None}
    Gx = [[i for i in g if i in idx] for g in G]
    Gx = [g for g in Gx if len(g) >= 2]
    n = sum(map(len, Gx))
    x = cell_cmi(tokens, Gx, (9,), (), n_perm, rng)
    v = ('переходит' if x[1] and x[0] >= .018 else 'не переходит' if not x[1] or x[0] < .009 else 'частично')
    out['cross'] = (x, n, v)
    print(f'   через перенос (первых слов строки {n}): последний знак предыдущей строки {f(x)} -> {v}')
    return out


def german_tokens():
    import pagerates_family_de as D
    import period_ms as pm
    out = []
    for path in pm.POOL:
        head, pages, annos = pm.load(os.path.join(pm.REF, path + '.xml'))
        k = os.path.basename(path)
        seen = set()
        for p in pages:
            for l in p['lines']:
                ws = []
                for _, ti in l:
                    if ti in seen:
                        continue
                    seen.add(ti)
                    for asc, lem, pos, morph in annos[ti]:
                        a = pm.clean(asc)
                        if re.search(r'[^\W\d_]', a) and lem:
                            ws.append((a, f'{lem.lower()}|{pos}|{morph}'))
                for i, (a, f) in enumerate(ws):
                    prev = ws[i - 1][0][-1] if i > 0 else '^'
                    nxt = ws[i + 1][0][0] if i + 1 < len(ws) else '$'
                    pos_ = 'первое' if i == 0 else ('последнее' if i == len(ws) - 1 else 'середина')
                    out.append(dict(w=a, base=f, s=k, p=(p['name'], L.leaf_of(p['name']), prev, nxt, pos_, False)))
    return out


def groups(tokens, base):
    """(stratum, base) -> list of token indices, for bases with 2+ variants and MIN_GROUP+ tokens overall."""
    tot = defaultdict(Counter)
    for t in tokens:
        tot[base(t)][t['w']] += 1
    ok = {b for b, c in tot.items() if len(c) >= 2 and sum(c.values()) >= MIN_GROUP}
    g = defaultdict(list)
    for i, t in enumerate(tokens):
        b = base(t)
        if b in ok:
            g[(t['s'], b)].append(i)
    return [ix for ix in g.values() if len(ix) >= 2]


def H(c):
    n = sum(c.values())
    return -sum(v / n * math.log2(v / n) for v in c.values() if v)


def cmi(xs_groups, ys_groups):
    """sum over groups of n_g I_g / N, plug-in."""
    tot = 0.0; N = 0
    for xs, ys in zip(xs_groups, ys_groups):
        n = len(xs)
        hx = H(Counter(xs))
        by = defaultdict(Counter)
        for x, y in zip(xs, ys):
            by[y][x] += 1
        hxy = sum(sum(c.values()) / n * H(c) for c in by.values())
        tot += n * (hx - hxy); N += n
    return tot / N if N else float('nan')


def analyse(tokens, base, label, n_perm, preds=PRED, seed=4001):
    G = groups(tokens, base)
    xs = [[tokens[i]['w'] for i in g] for g in G]
    N = sum(map(len, G))
    hx = sum(len(x) * H(Counter(x)) for x in xs) / N if N else float('nan')
    rng = random.Random(seed)
    print(f'-- {label}: групп {len(G)}, слов {N}, H(выбор | основа) {hx:.3f} бит')
    out = {}
    for k, name in enumerate(preds):
        if name is None:
            continue
        ys = [[tokens[i]['p'][k] for i in g] for g in G]
        obs = cmi(xs, ys)
        null = []
        for _ in range(n_perm):
            yp = []
            for y in ys:
                y = y[:]; rng.shuffle(y); yp.append(y)
            null.append(cmi(xs, yp))
        m = sum(null) / len(null); hi = sorted(null)[int(.95 * len(null))]
        ex = obs - m
        out[name] = (ex, obs > hi)
        print(f'   {name:36s} I {obs * 1000:7.1f} мбит, ноль {m * 1000:6.1f} (95 % {hi * 1000:6.1f}), '
              f'избыток {ex * 1000:+6.1f} мбит ({ex / hx * 100 if hx else 0:4.1f} % от H){" *" if obs > hi else ""}')
    ctx = {k: v for k, v in out.items() if k not in ('страница', 'лист')}
    best = max(ctx, key=lambda k: ctx[k][0])
    page = max(out['страница'][0], out['лист'][0])
    verdict = ('правило' if ctx[best][1] and ctx[best][0] >= 2 * max(page, 0) else
               'привычка по страницам' if page >= ctx[best][0] else 'неопределённо')
    print(f'   лучший предсказатель окружения: {best}; по правилу: {verdict}')
    return out


def cell_cmi(tokens, G, pred, cond, n_perm, rng, shuffle_cond=False):
    """I(choice; pred | group, cond), pred and cond = tuples of predictor indices; null = pred permuted inside the
    (group, cond) cells. shuffle_cond: the condition values permuted inside the group first, so the cells keep their
    sizes but carry no information (the loss of power from small cells alone).
    -> (excess, observed above 95 % of the null)."""
    xs, ys = [], []
    for g in G:
        cv = [tuple(tokens[i]['p'][k] for k in cond) for i in g]
        if shuffle_cond:
            rng.shuffle(cv)
        cells = defaultdict(list)
        for i, c in zip(g, cv):
            cells[c].append(i)
        for c in cells.values():
            if len(c) >= 2:
                xs.append([tokens[i]['w'] for i in c]); ys.append([tuple(tokens[i]['p'][k] for k in pred) for i in c])
    obs = cmi(xs, ys)
    null = []
    for _ in range(n_perm):
        yp = []
        for y in ys:
            y = y[:]; rng.shuffle(y); yp.append(y)
        null.append(cmi(xs, yp))
    return obs - sum(null) / len(null), obs > sorted(null)[int(.95 * len(null))]


def holds(alone, ref, joint):
    """Section 41 rule: does a predictor hold once the other one is accounted for? ref = the excess with the other
    predictor's values shuffled (same cell sizes, no information): the yardstick for the loss of power."""
    if alone[0] <= 0 or not alone[1]:
        return 'нечего объяснять'
    if joint[0] >= .5 * ref[0] and joint[1]:
        return 'держится'
    if joint[0] < .25 * ref[0] or not joint[1]:
        return 'объяснён вторым'
    return 'частично'


JOINT_CTX = {'q- или без q': (2,), 'ch / sh': (3,), 'k / t': (2,), 'e / ee': (2, 3)}


def joint(tokens, base, label, ctx, n_perm, seed=4101):
    G = groups(tokens, base)
    rng = random.Random(seed)
    page = (0,)
    r = {k: cell_cmi(tokens, G, *k, n_perm, rng) for k in ((ctx, ()), (ctx, page), (page, ()), (page, ctx))}
    for a, b in ((ctx, page), (page, ctx)):
        r[(a, b, 'ref')] = cell_cmi(tokens, G, a, b, n_perm, rng, shuffle_cond=True)
    f = lambda v: f'{v[0] * 1000:+6.1f}{"*" if v[1] else " "}'
    cn = '+'.join(PRED[k].split(':')[0] for k in ctx)
    print(f'-- {label} (окружение: {cn}); избыток, мбит на слово, * — выше 95 % перестановок')
    for a, b, na, nb in ((ctx, page, 'окружение', 'странице'), (page, ctx, 'страница ', 'окружении')):
        print(f'   {na}: одно {f(r[(a, ())])}, при перемешанном условии {f(r[(a, b, "ref")])}, '
              f'при {nb} {f(r[(a, b)])} -> {holds(r[(a, ())], r[(a, b, "ref")], r[(a, b)])}')
    return r


def planted(tokens, base, mode, sd=1.0, seed=17):
    """Redraw every word of an eligible group among the group's variants with weights c_v exp(b[v, key]),
    key = previous word's last glyph ('rule') or leaf ('drift')."""
    rng = random.Random(seed)
    var = defaultdict(Counter)
    for t in tokens:
        var[base(t)][t['w']] += 1
    ok = {b: sorted(c) for b, c in var.items() if len(c) >= 2 and sum(c.values()) >= MIN_GROUP}
    beta = {}
    out = []
    for t in tokens:
        b = base(t)
        if b not in ok:
            out.append(t); continue
        key = {'rule': t['p'][2], 'prevq': t['p'][6],
               'cross': t['p'][9] if len(t['p']) > 9 and t['p'][9] is not None else t['p'][2]}.get(mode, (t['s'], t['p'][1]))
        wts = []
        for v in ok[b]:
            if (v, key) not in beta:
                beta[(v, key)] = rng.gauss(0, sd)
            wts.append(var[b][v] * math.exp(beta[(v, key)]))
        out.append(dict(t, w=rng.choices(ok[b], weights=wts)[0]))
    return out


def main():
    args = sys.argv[1:]
    n_perm = int(args[args.index('--nperm') + 1]) if '--nperm' in args else 200
    V = voynich_tokens()
    if '--qrule' in args:
        print('== проверки на известном ответе (текст рукописи, выбор q- переписан заново)')
        base = lambda t: ALT[0][1](t['w'])
        for mode, lab in (('rule', 'выбор задан последним знаком предыдущего слова'),
                          ('prevq', 'выбор задан тем, начинается ли предыдущее слово с q'),
                          ('cross', 'выбор задан последним знаком предыдущего слова, и через перенос строки')):
            for sd in (1.0, 0.5):
                qrule(planted(V, base, mode, sd=sd), f'{lab}, σ {sd}', n_perm // 4)
        if '--real' in args:
            print('\n== рукопись Войнича')
            qrule(V, 'q- или без q', n_perm)
        return
    if '--joint' in args:
        print('== проверки на известном ответе (текст рукописи, варианты переписаны заново)')
        for name, f in ALT[:2]:
            base = lambda t, f=f: f(t['w'])
            for mode, ctx, lab in (('rule', (2,), 'выбор задан последним знаком предыдущего слова'),
                                   ('drift', (2,), 'выбор плывёт по листам'),
                                   ('drift', (3,), 'выбор плывёт по листам, предсказатель — следующее слово')):
                for sd in (1.0, 0.5):
                    joint(planted(V, base, mode, sd=sd), base, f'{name}: {lab}, σ {sd}', ctx, n_perm // 4)
        if '--real' in args:
            print('\n== рукопись Войнича')
            for name, f in ALT:
                joint(V, lambda t, f=f: f(t['w']), name, JOINT_CTX[name], n_perm)
            print('\n== 12 немецких рукописей 1400–1450: написание внутри формы слова')
            joint(german_tokens(), lambda t: t['base'], 'написание внутри формы', (3,), n_perm)
        return
    print('== проверки на известном ответе (текст рукописи, варианты переписаны заново)')
    for name, f in ALT[:2]:
        base = lambda t, f=f: f(t['w'])
        for mode, lab in (('rule', 'выбор задан последним знаком предыдущего слова'), ('drift', 'выбор плывёт по листам')):
            for sd in (1.0, 0.5):
                analyse(planted(V, base, mode, sd=sd), base, f'{name}: {lab}, σ {sd}', n_perm // 4)
    if '--real' in args:
        print('\n== рукопись Войнича')
        for name, f in ALT:
            analyse(V, lambda t, f=f: f(t['w']), name, n_perm)
        print('\n== 12 немецких рукописей 1400–1450: написание внутри формы слова')
        analyse(german_tokens(), lambda t: t['base'], 'написание внутри формы', n_perm, preds=PRED[:5] + [None])


if __name__ == '__main__':
    main()
