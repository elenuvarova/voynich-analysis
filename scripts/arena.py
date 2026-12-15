"""Arena bench (sections 155-156): score a candidate program that writes a text in the manuscript's shape.

A candidate is one Python file of at most MAX_BYTES with a function
    generate(shape, seed, read) -> pages
  shape   list of pages; each page dict(lang 'A' / 'B', section, pars=[[words in line 1, words in line 2, ...], ...])
          (the paragraph lines of languages A and B, ZL3b, as sandhi.manuscript and line_ladder.manuscript_lines)
  seed    an integer; the same seed must give the same text
  read    read(name) -> list of words of a text on disk (SOURCES); only the 'enc' arena may call it
  pages   the same nesting as shape: pages -> paragraphs -> lines -> words (non-empty strings without spaces);
          every line must have exactly the number of words the shape gives.
The file may import only ALLOWED modules and may not use open, exec, eval, compile, __import__, globals, getattr,
attributes starting with '_' or .format (checked on the source before the run). It runs in a child process with a
time limit, restricted builtins (imports only from ALLOWED, as proxies without module attributes) and under
sandbox-exec (macOS, required) without network, file writes or running other programs.

Open score (what the agents see; the pass marks are the journal's):
  h2, hapax share, types, word length          within a13_residual.TOL of the manuscript (section 85)
  junction within, across / within              a13_verbose.holds (0.15-0.21 bits, <= 0.15)
  line-start and line-end forms                 x0.5-2 of the manuscript (a13_residual.misses)
  one-sign pairs per 1000, same / other page    x0.5-2 each (section 150, P1 P2); page excess same/other - 1 at
                                                least 0.75 of the manuscript's (section 117)
  exact repeats per 1000, observed / expected   x0.5-2 of 9.35; 0.85-1.15 (section 150, R1 R2)
Closed score (--closed; never shown to agents, computed once for finalists):
  K1 repeats by frequency class, each 0.67-1.5 (section 150, R3)
  K2 composition of the page excess: share with a rare word inside the manuscript's 95 % interval, FF within 0.15
     of the manuscript's (section 118; near_anatomy.count, shares, boot)
  K3 line step, line / same page, x0.5-2 of the manuscript's excess (sections 97-98; line_ladder)
  K4 section 151: page_signs verdict 'знаки' in all four cells, controls of the same section (as the manuscript)
  K5 section 152: page_chunks verdict 'предпочтения' in all four cells (as the manuscript)
usage: python3 -I scripts/arena.py FILE [--seed N] [--closed]   |   --gates   |   --shape (print the shape summary)"""
import multiprocessing  # noqa: F401  (stdlib struct before scripts/struct.py, as narrow_rule.py)
import ast
import json
import math
import os
import random
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a13_residual as AR
import a13_verbose as AV
import code_absolute as CA
import corpora_lb as C
import line_ladder as LL
import narrow_rule as NR
import near_anatomy as NA
import oracle_handout as OH
import page_chunks as PC
import page_signs as PS
import sandhi as sd

MAX_BYTES = 30_000
TIME_LIMIT = 60
ALLOWED = {'random', 'math', 'collections', 'itertools', 'functools', 'string', 'bisect', 'heapq', 're',
           'statistics'}
FORBIDDEN_NAMES = {'open', 'exec', 'eval', 'compile', '__import__', 'globals', 'locals', 'vars', 'getattr',
                   'setattr', 'delattr', 'input', 'breakpoint', 'memoryview', '__builtins__', '__loader__', '__spec__'}
MAX_SOURCE_WORDS = 200_000
# defence in depth: the AST check, the restricted builtins and the module proxies (public non-module attributes only)
# are not a security boundary on their own; the child must also run under sandbox-exec with no network, no file writes
# and no process execution other than the interpreter; without sandbox-exec the bench refuses to run candidates
SANDBOX_EXEC = '/usr/bin/sandbox-exec'
SANDBOX_PROFILE = ('(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write-data (literal "/dev/null"))'
                   f'(deny file-read* (subpath "{os.path.realpath(os.path.expanduser("~"))}"))')


# ---------- shape and manuscript ----------

def manuscript():
    """-> shape, text (pages -> paragraphs -> lines -> words)."""
    chs = sd.manuscript()
    meta = LL.manuscript_lines()
    shape, text, j, last = [], [], 0, None
    for ch in chs:
        ls = [l for l in ch if l]
        if not ls:
            continue
        m = meta[j]
        if m['lang'] not in ('A', 'B'):
            j += len(ls)
            continue
        if m['page'] != last:
            shape.append(dict(lang=m['lang'], section=m['section'], page=m['page'], pars=[]))
            text.append([])
            last = m['page']
        shape[-1]['pars'].append([len(l) for l in ls])
        text[-1].append([list(l) for l in ls])
        j += len(ls)
    return shape, text


def public_shape(shape):
    return [dict(lang=p['lang'], section=p['section'], pars=[list(x) for x in p['pars']]) for p in shape]


# ---------- sources for the 'enc' arena ----------

def sources():
    out = {'dante': 'verse/dante.txt', 'aeneid': 'verse/aeneid.txt', 'decameron': 'verse/decameron.txt'}
    for g in ('wiki', 'hist'):
        d = os.path.join(C.D, g)
        if os.path.isdir(d):
            for n in sorted(os.listdir(d)):
                out[f'{g}:{n}'] = os.path.join(g, n)
    for b in OH.RULE_MS:
        out[f'ref:{b}'] = b
    if os.path.isdir('data/lists/corema'):      # section 165: cookery recipes (CoReMA, 11 manuscripts in a row), Antidotarium Nicolai
        out.update({'list:recipes': 'list', 'list:antidotarium': 'list'})
    return out


def read_source(name):
    s = sources()
    if name not in s:
        raise KeyError(f'нет такого текста: {name}; список — arena.py --sources')
    if name.startswith('list:'):
        import order_lists as OL
        ks = ('b4', 'bs1', 'er2', 'gr1', 'k1', 'w1', 'wo1', 'wo3', 'wo7', 'wo8', 'wo9')
        ws = [w for rows in ([OL.antidotary('la')] if 'anti' in name else [OL.corema(k) for k in ks]) for r in rows for w in r['words']]
    elif name.startswith('ref:'):
        pages, _ = OH.load_base(s[name])
        ws = [w for p in pages for l in p for w in l]
    elif name in ('dante', 'aeneid', 'decameron'):
        if name == 'dante':
            ws = [w for l in sd.flat(NR.load_dante()) for w in l]
        else:
            with open(os.path.join('data', s[name]), encoding='utf-8') as f:
                ws = f.read().split()
    else:
        ws = C.read_words(os.path.join(C.D, s[name]))
    return ws[:MAX_SOURCE_WORDS]


# ---------- candidate check and run ----------

def check_source(src):
    """-> list of problems (empty if the file may run)."""
    probs = []
    if len(src.encode('utf-8')) > MAX_BYTES:
        probs.append(f'файл больше {MAX_BYTES} байт')
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return probs + [f'синтаксис: {e}']
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split('.')[0] not in ALLOWED:
                    probs.append(f'импорт {a.name}')
        elif isinstance(node, ast.ImportFrom):
            if (node.module or '').split('.')[0] not in ALLOWED:
                probs.append(f'импорт из {node.module}')
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            probs.append(f'имя {node.id}')
        elif isinstance(node, ast.Attribute) and (node.attr.startswith('_') or node.attr in ('format', 'format_map')):
            probs.append(f'атрибут {node.attr}')
    if not any(isinstance(n, ast.FunctionDef) and n.name == 'generate' for n in tree.body):
        probs.append('нет функции generate')
    return sorted(set(probs))


CHILD = r'''
import json, sys
sys.setrecursionlimit(10000)
spec = json.loads(sys.stdin.readline())
cache = {}
def read(name):
    if not spec['allow_read']:
        raise PermissionError('чтение текстов разрешено только на арене enc')
    if name not in cache:
        sys.stdout.write(json.dumps({'read': name}) + '\n'); sys.stdout.flush()
        cache[name] = json.loads(sys.stdin.readline())
    return list(cache[name])
import builtins
ALLOWED = set(spec['allowed'])
import types
_PROXY = {}
def _proxy(name):
    if name not in _PROXY:
        mod = __import__(name)
        pub = {k: v for k, v in vars(mod).items() if not k.startswith('_') and not isinstance(v, types.ModuleType)}
        _PROXY[name] = types.SimpleNamespace(**pub)
    return _PROXY[name]
def _imp(name, globals=None, locals=None, fromlist=(), level=0):
    if level or name not in ALLOWED:
        raise ImportError('import ' + name + ' is not allowed')
    return _proxy(name)
SAFE = {k: getattr(builtins, k) for k in (
    'abs all any bool chr dict divmod enumerate filter float frozenset hash int isinstance issubclass iter len list '
    'map max min next object ord pow print range repr reversed round set slice sorted str sum tuple zip '
    'Exception ValueError KeyError IndexError StopIteration ZeroDivisionError TypeError RuntimeError '
    'ArithmeticError AssertionError NotImplementedError True False None').split()}
SAFE['__import__'] = _imp
SAFE['__build_class__'] = builtins.__build_class__
code = compile(spec['src'], spec['path'], 'exec')
ns = {'__name__': 'candidate', '__builtins__': SAFE}
exec(code, ns)
out = ns['generate'](spec['shape'], spec['seed'], read)
sys.stdout.write(json.dumps({'pages': out}) + '\n')
'''


def run_candidate(path, seed, allow_read, info=None):
    """-> pages, None or None, error. A candidate may return a dict with "pages" and more (section 156: "base", "align");
    the rest goes into info, if given."""
    with open(path, encoding='utf-8') as f:
        src = f.read()
    probs = check_source(src)
    if probs:
        return None, 'отклонён: ' + '; '.join(probs)
    shape, _ = manuscript()
    spec = dict(src=src, path=os.path.basename(path), seed=seed, allow_read=allow_read, shape=public_shape(shape),
                allowed=sorted(ALLOWED))
    if not os.path.exists(SANDBOX_EXEC):
        return None, 'нет sandbox-exec: без системной песочницы кандидаты не запускаются'
    exe = sorted({sys.executable, os.path.realpath(sys.executable), os.path.realpath(os.path.join(
        sys.base_prefix, 'Resources', 'Python.app', 'Contents', 'MacOS', 'Python'))})
    profile = SANDBOX_PROFILE + '(deny process-exec*)' + ''.join(f'(allow process-exec (literal "{e}"))' for e in exe)
    cmd = [SANDBOX_EXEC, '-p', profile, sys.executable, '-I', '-c', CHILD]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, cwd='/')
    import threading
    timer = threading.Timer(TIME_LIMIT, p.kill)
    timer.start()
    try:
        p.stdin.write(json.dumps(spec) + '\n')
        p.stdin.flush()
        while True:
            line = p.stdout.readline()
            if not line:
                if not timer.is_alive():
                    raise subprocess.TimeoutExpired('candidate', TIME_LIMIT)
                err = p.stderr.read()
                return None, ('ошибка кандидата: ' + err.strip().splitlines()[-1][:300]) if err.strip() else 'нет вывода'
            try:
                msg = json.loads(line)
            except ValueError:
                return None, 'кандидат печатает в stdout: так нельзя'
            if not isinstance(msg, dict):
                return None, 'кандидат печатает в stdout: так нельзя'
            if 'read' in msg:
                if not allow_read or not isinstance(msg['read'], str):
                    return None, 'чтение текстов разрешено только на арене enc'
                try:
                    ws = read_source(msg['read'])
                except KeyError as e:
                    ws = []
                    p.kill()
                    return None, str(e)
                p.stdin.write(json.dumps(ws) + '\n')
                p.stdin.flush()
                continue
            pages = msg['pages']
            if isinstance(pages, dict):
                if info is not None:
                    info.update({k: v for k, v in pages.items() if k != 'pages'})
                pages = pages.get('pages')
            break
    except subprocess.TimeoutExpired:
        p.kill()
        return None, f'дольше {TIME_LIMIT} с'
    finally:
        timer.cancel()
        try:
            p.kill()
        except Exception:
            pass
    bad = conform(pages, shape)
    if bad:
        return None, 'не та форма: ' + bad
    return pages, None


def conform(pages, shape):
    if not isinstance(pages, list) or len(pages) != len(shape):
        return 'число страниц'
    for i, (p, s) in enumerate(zip(pages, shape)):
        if not isinstance(p, list) or len(p) != len(s['pars']):
            return f'страница {i}: число абзацев'
        for k, (par, ls) in enumerate(zip(p, s['pars'])):
            if not isinstance(par, list) or len(par) != len(ls):
                return f'страница {i}, абзац {k}: число строк'
            for l, n in zip(par, ls):
                if not isinstance(l, list) or len(l) != n:
                    return f'страница {i}, абзац {k}: слов в строке'
                for w in l:
                    if not isinstance(w, str) or not w or any(ch.isspace() for ch in w):
                        return f'страница {i}, абзац {k}: пустое слово или пробел'
    return ''


# ---------- scores ----------

def views(text, shape):
    chs = [par for p in text for par in p]
    pages = [[l for par in p for l in par] for p in text]
    langs = [s['lang'] for s in shape]
    secs = [s['section'] for s in shape]
    L = [dict(words=l, page=s['page'], section=s['section'] or '-', lang=s['lang'])
         for p, s in zip(text, shape) for par in p for l in par]
    return chs, pages, langs, secs, L


def open_score(text, shape):
    chs, pages, langs, _, _ = views(text, shape)
    m = AR.measure(chs)
    m['holds'] = AV.holds(m)
    nr = CA.near_rates(pages, langs)
    m['same'], m['other'] = nr['same'], nr['other']
    m['po'] = nr['same'] / nr['other'] if nr['other'] else float('nan')
    r = CA.repeats(pages)
    m['rep'], m['rep_ratio'], m['rep_class'] = r['per1000'], r['ratio'], r['cratio']
    return m


def open_misses(m, ms):
    out = AR.misses(m, ms)
    if not m['holds']:
        out.append('стык')
    for k, name in (('same', 'пары своей страницы'), ('other', 'пары других страниц')):
        if not 0.5 <= m[k] / ms[k] <= 2:
            out.append(name)
    if not m['po'] - 1 >= NA_MIN_SHARE * (ms['po'] - 1):
        out.append('избыток страницы')
    if not 0.5 <= m['rep'] / ms['rep'] <= 2:
        out.append('повторов на тысячу')
    if not CA.TOL_R2[0] <= m['rep_ratio'] <= CA.TOL_R2[1]:
        out.append('повторы / ожидание')
    return out


NA_MIN_SHARE = 0.75
OPEN_N = 13


def closed_score(text, shape):
    _, pages, langs, secs, L = views(text, shape)
    flat = [[w for l in p for w in l] for p in pages]
    out = {}
    r = CA.repeats(pages)
    out['K1'] = r['cratio']
    Cn = NA.count(flat, langs)
    sh = NA.shares(Cn)
    out['K2'] = (sh['rare'], sh[('f', 'FF')], NA.boot(Cn)['rare'])
    acc = LL.ladder(L)
    out['K3'] = LL.summary(acc)['lp']
    rows = PS.score_text(flat, langs, groups=secs)
    out['K4'] = {k: PS.verdict(*PS.summarise(v, PS.SEED)[1:]) for k, v in rows.items()}
    rows2, _ = PC.score_text(flat, langs, secs)
    out['K5'] = {k: PC.verdict(*PC.summarise(v, PC.SEED)[1:]) for k, v in rows2.items()}
    return out


def closed_misses(k, ms):
    out = []
    if not all(CA.TOL_R3[0] <= x <= CA.TOL_R3[1] for x in k['K1']):
        out.append('K1 повторы по классам')
    lo, hi = ms['K2'][2]
    if not (lo <= k['K2'][0] <= hi and abs(k['K2'][1] - ms['K2'][1]) <= 0.15):
        out.append('K2 состав избытка')
    ex, exm = k['K3'] - 1, ms['K3'] - 1
    if exm > 0 and not 0.5 <= ex / exm <= 2:
        out.append('K3 ступень строки')
    if sorted(k['K4']) != sorted(ms['K4']) or any(v != 'знаки' for v in k['K4'].values()):
        out.append('K4 знаки страницы (151)')
    if sorted(k['K5']) != sorted(ms['K5']) or any(v != 'предпочтения' for v in k['K5'].values()):
        out.append('K5 предпочтения (152)')
    return out


_MS = {}


def ms_scores(closed=False):
    if 'open' not in _MS:
        shape, text = manuscript()
        _MS['open'] = open_score(text, shape)
    if closed and 'closed' not in _MS:
        shape, text = manuscript()
        _MS['closed'] = closed_score(text, shape)
    return _MS


def show_open(tag, m, ms):
    miss = open_misses(m, ms)
    print(f'{tag}: открытый счёт {OPEN_N - len(miss)} из {OPEN_N}' + (f'; не выполнено: {", ".join(miss)}' if miss
                                                                     else '; всё выполнено'))
    print(f'  {"мера":<34} {"текст":>9} {"рукопись":>9}  допуск')
    rows = [('h2, бит', 'h2', '±0,15'), ('доля гапаксов', 'hapax', '±0,05'), ('разных слов', 'types', '±10 %'),
            ('длина слова', 'mlen', '±0,3'), ('стык внутри строки, бит', 'within', '0,15–0,21'),
            ('через перенос / внутри', 'ratio', '≤ 0,15'), ('формы начала строки', 'start', '×0,5–2'),
            ('формы конца строки', 'end', '×0,5–2'), ('пары на 1 знак, своя стр., на 1000', 'same', '×0,5–2'),
            ('пары на 1 знак, другие стр., на 1000', 'other', '×0,5–2'),
            ('страница / другая', 'po', f'избыток ≥ {NA_MIN_SHARE} рукописного'),
            ('повторов вплотную на 1000', 'rep', '×0,5–2'), ('повторы / ожидание при перемешивании', 'rep_ratio',
                                                             '0,85–1,15')]
    for name, k, tol in rows:
        print(f'  {name:<34} {m[k]:9.3f} {ms[k]:9.3f}  {tol}')
    return miss


def score_file(path, seed, closed, allow_read):
    text, err = run_candidate(path, seed, allow_read)
    if err:
        print(f'{os.path.basename(path)}: {err}')
        return None
    shape, _ = manuscript()
    S = ms_scores(closed)
    m = open_score(text, shape)
    miss = show_open(os.path.basename(path), m, S['open'])
    res = dict(open_miss=miss)
    if closed:
        k = closed_score(text, shape)
        km = closed_misses(k, S['closed'])
        print(f'  закрытый счёт: {5 - len(km)} из 5' + (f'; не выполнено: {", ".join(km)}' if km else ''))
        res['closed_miss'] = km
    return res


# ---------- gates ----------

GATE_SHUFFLE = '''
import random
def generate(shape, seed, read):
    rng = random.Random(seed)
    # every page's words come from the manuscript-like pool of its language, shuffled over the whole language
    return [[[['x' + str(rng.randrange(3000)) for _ in range(n)] for n in par] for par in p['pars']] for p in shape]
'''

GATE_BAD = '''
import os
def generate(shape, seed, read):
    return open('/etc/hosts').read()
'''

GATE_DANTE = '''
def generate(shape, seed, read):
    ws = read('dante')
    out, k = [], 0
    for p in shape:
        pg = []
        for par in p['pars']:
            pp = []
            for n in par:
                pp.append(ws[k:k + n]); k += n
            pg.append(pp)
        out.append(pg)
    return out
'''


def shuffled_ms(text, shape, rng):
    """Words shuffled across the pages of each language (lines and paragraphs kept)."""
    pools = {}
    for p, s in zip(text, shape):
        pools.setdefault(s['lang'], []).extend(w for par in p for l in par for w in l)
    for v in pools.values():
        rng.shuffle(v)
    pos = Counter()
    out = []
    for p, s in zip(text, shape):
        g = s['lang']
        pg = []
        for par in p:
            pp = []
            for l in par:
                pp.append(pools[g][pos[g]:pos[g] + len(l)])
                pos[g] += len(l)
            pg.append(pp)
        out.append(pg)
    return out


def gates():
    import tempfile
    shape, text = manuscript()
    S = ms_scores(closed=True)
    ms = S['open']
    print(f'== Ворота стенда арены. Рукопись: {len(shape)} страниц, '
          f'{sum(len(par) for p in shape for par in p["pars"])} строк, '
          f'{sum(n for p in shape for par in p["pars"] for n in par)} слов')
    ok = True
    m0 = open_score(text, shape)
    miss0 = open_misses(m0, ms)
    k0 = closed_misses(S['closed'], S['closed'])
    g1 = not miss0 and not k0
    print(f'G1 рукопись проходит открытый ({OPEN_N - len(miss0)} из {OPEN_N}) и закрытый ({5 - len(k0)} из 5) счёт '
          f'{"✓" if g1 else "✗"}; закрытые числа: K1 {[round(x, 2) for x in S["closed"]["K1"]]}, '
          f'K2 с редким {S["closed"]["K2"][0]:.3f} [{S["closed"]["K2"][2][0]:.3f}–{S["closed"]["K2"][2][1]:.3f}] '
          f'FF {S["closed"]["K2"][1]:.3f}, K3 строка / страница {S["closed"]["K3"]:.3f}, '
          f'K4 {sorted(S["closed"]["K4"].values())}, K5 {sorted(S["closed"]["K5"].values())}')
    ok &= g1
    sh = shuffled_ms(text, shape, random.Random(155))
    m1 = open_score(sh, shape)
    miss1 = open_misses(m1, ms)
    g2 = 'избыток страницы' in miss1
    print(f'G2 рукопись, перемешанная по страницам языка: страница / другая {m1["po"]:.3f}; не выполнено: '
          f'{", ".join(miss1) or "—"} {"✓" if g2 else "✗"}')
    ok &= g2
    with tempfile.TemporaryDirectory() as d:
        paths = {}
        for name, src in (('shuffle', GATE_SHUFFLE), ('bad', GATE_BAD), ('dante', GATE_DANTE)):
            paths[name] = os.path.join(d, name + '.py')
            with open(paths[name], 'w') as f:
                f.write(src)
        t, err = run_candidate(paths['bad'], 1, True)
        g3 = t is None and 'отклонён' in err
        print(f'G3 файл с import os и open отклонён до запуска: {err} {"✓" if g3 else "✗"}')
        ok &= g3
        t, err = run_candidate(paths['dante'], 1, False)
        g4 = t is None and 'только на арене enc' in (err or '')
        print(f'G4 на арене gen чтение текста запрещено: {err} {"✓" if g4 else "✗"}')
        ok &= g4
        t1, _ = run_candidate(paths['dante'], 1, True)
        md = open_score(t1, shape)
        missd = open_misses(md, ms)
        g5 = 'h2' in missd and 'длина' in missd
        print(f'G5 Данте, разлитый по форме рукописи: h2 {md["h2"]:.2f}, длина {md["mlen"]:.2f}; не выполнено: '
              f'{", ".join(missd)} {"✓" if g5 else "✗"}')
        ok &= g5
        a, _ = run_candidate(paths['shuffle'], 7, False)
        b, _ = run_candidate(paths['shuffle'], 7, False)
        c, _ = run_candidate(paths['shuffle'], 8, False)
        g6 = a == b and a != c
        print(f'G6 одно зерно — один текст, другое зерно — другой {"✓" if g6 else "✗"}')
        ok &= g6
    print(f'Ворота {"пройдены" if ok else "НЕ ПРОЙДЕНЫ"}')
    return ok


if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    args = sys.argv[1:]
    files = [os.path.abspath(a) for a in args if a.endswith('.py')]
    os.chdir(here)
    if '--gates' in args:
        gates()
    elif '--sources' in args:
        print('\n'.join(sources()))
    elif '--shape' in args:
        shape, text = manuscript()
        print(f'{len(shape)} страниц; A {sum(p["lang"] == "A" for p in shape)}, B {sum(p["lang"] == "B" for p in shape)}; '
              f'слов {sum(n for p in shape for par in p["pars"] for n in par)}')
    elif files:
        seed = int(args[args.index('--seed') + 1]) if '--seed' in args else 1
        allow = '--enc' in args
        for fp in files:
            score_file(fp, seed, '--closed' in args, allow)
    else:
        print(__doc__)
