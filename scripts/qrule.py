"""Test 25: What else, besides the last sign of the preceding word, governs the qo-/o- choice
and why does the strength of the -y effect vary across twin words?

Fits L2-regularized logistic regression (hand-written L-BFGS; plus IRLS + Cholesky for exact SEs)
on even pages and evaluates log-loss and accuracy on odd pages (same page split as linerules.py).
Includes a known-answer check on a synthetic text where q is placed strictly by the 0.64 / 0.24 rule.

usage: python3 -I scripts/qrule.py data/pages.json
"""
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voy


LAMBDAS = (30.0, 10.0, 3.0, 1.0, 0.3)


# ---------- math & stats helpers ----------

def sigmoid(z):
    if z >= 0.0:
        e = math.exp(-z)
        return 1.0 / (1.0 + e)
    e = math.exp(z)
    return e / (1.0 + e)


def softplus(z):
    if z > 0.0:
        return z + math.log1p(math.exp(-z))
    return math.log1p(math.exp(z))


def chi2_sf(q, df):
    """Upper tail probability P(chi2_df >= q) via regularized incomplete gamma Q(df/2, q/2)."""
    if q <= 0.0:
        return 1.0
    if df <= 0:
        return 0.0
    a = 0.5 * df
    x = 0.5 * q
    log_pref = a * math.log(x) - x - math.lgamma(a)
    if x < a + 1.0:
        term = 1.0 / a
        total = term
        for k in range(1, 1000):
            term *= x / (a + k)
            total += term
            if abs(term) < 1e-15 * abs(total):
                break
        p = total * math.exp(log_pref)
        return max(0.0, min(1.0, 1.0 - p))
    b = x + 1.0 - a
    c = 1.0 / 1e-30
    d = 1.0 / b if abs(b) > 1e-30 else 1.0 / 1e-30
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < 1e-30:
            d = 1e-30
        c = b + an / c
        if abs(c) < 1e-30:
            c = 1e-30
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return max(0.0, min(1.0, h * math.exp(log_pref)))


def cholesky_solve_diag(H, g):
    """Solve H * delta = g via Cholesky H = L L^T; return (delta, diag(H^-1))."""
    p = len(g)
    L = [[0.0] * p for _ in range(p)]
    for i in range(p):
        Li = L[i]
        Hi = H[i]
        for j in range(i):
            Lj = L[j]
            s = Hi[j] - sum(Li[k] * Lj[k] for k in range(j))
            Li[j] = s / Lj[j]
        diag = Hi[i] - sum(Li[k] * Li[k] for k in range(i))
        if diag <= 1e-15:
            diag = 1e-15
        Li[i] = math.sqrt(diag)

    # forward solve L y = g
    y = [0.0] * p
    for i in range(p):
        Li = L[i]
        y[i] = (g[i] - sum(Li[k] * y[k] for k in range(i))) / Li[i]

    # back solve L^T delta = y
    delta = [0.0] * p
    for i in range(p - 1, -1, -1):
        s = y[i] - sum(L[k][i] * delta[k] for k in range(i + 1, p))
        delta[i] = s / L[i][i]

    # diagonal of H^-1: (H^-1)_jj = ||L^-1 e_j||^2
    inv_diag = [0.0] * p
    for j in range(p):
        v = [0.0] * p
        v[j] = 1.0 / L[j][j]
        s2 = v[j] * v[j]
        for i in range(j + 1, p):
            Li = L[i]
            val = -sum(Li[k] * v[k] for k in range(j, i)) / Li[i]
            v[i] = val
            s2 += val * val
        inv_diag[j] = s2
    return delta, inv_diag


# ---------- sparse logistic regression (L-BFGS & IRLS) ----------

def obj_grad(rows, ys, w, lam):
    """Penalized negative log-likelihood and gradient. w[0] is unregularized intercept."""
    p = len(w)
    grad = [0.0] * p
    loss = 0.0
    for row, y in zip(rows, ys):
        z = 0.0
        for idx, val in row:
            z += w[idx] * val
        loss += softplus(z) - y * z
        diff = sigmoid(z) - y
        for idx, val in row:
            grad[idx] += diff * val
    if lam > 0.0:
        half_lam = 0.5 * lam
        for j in range(1, p):
            wj = w[j]
            loss += half_lam * wj * wj
            grad[j] += lam * wj
    return loss, grad


def fit_lbfgs(rows, ys, p, lam, max_iter=200, tol=1e-4, m=10, init_w=None):
    """L2-regularized logistic regression via L-BFGS (intercept index 0 unregularized)."""
    w = list(init_w) if init_w is not None else [0.0] * p
    loss, grad = obj_grad(rows, ys, w, lam)
    s_hist = []
    y_hist = []
    rho_hist = []

    for _ in range(max_iter):
        g_inf = max(abs(g) for g in grad)
        if g_inf < tol:
            break

        # Two-loop recursion
        q = list(grad)
        k_hist = len(s_hist)
        alphas = [0.0] * k_hist
        for i in range(k_hist - 1, -1, -1):
            si = s_hist[i]
            a = rho_hist[i] * sum(si[j] * q[j] for j in range(p))
            alphas[i] = a
            yi = y_hist[i]
            for j in range(p):
                q[j] -= a * yi[j]

        if k_hist > 0:
            s_last = s_hist[-1]
            y_last = y_hist[-1]
            yy = sum(a * a for a in y_last)
            sy = sum(a * b for a, b in zip(s_last, y_last))
            gamma = sy / yy if yy > 1e-20 else 1.0
        else:
            # Diagonal preconditioner for first step
            gamma = 1.0 / max(1.0, math.sqrt(sum(g * g for g in grad)))

        r = [gamma * qj for qj in q]
        for i in range(k_hist):
            yi = y_hist[i]
            si = s_hist[i]
            b = rho_hist[i] * sum(yi[j] * r[j] for j in range(p))
            c = alphas[i] - b
            for j in range(p):
                r[j] += c * si[j]

        d = [-rj for rj in r]
        dg = sum(dj * gj for dj, gj in zip(d, grad))
        if dg >= 0.0:
            # Fallback to steepest descent if direction is not a descent direction
            d = [-gj for gj in grad]
            dg = -sum(gj * gj for gj in grad)
            s_hist.clear()
            y_hist.clear()
            rho_hist.clear()

        # Armijo backtracking line search
        step = 1.0
        accepted = False
        for _ in range(30):
            w_new = [w[j] + step * d[j] for j in range(p)]
            loss_new, grad_new = obj_grad(rows, ys, w_new, lam)
            if loss_new <= loss + 1e-4 * step * dg:
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break

        s = [w_new[j] - w[j] for j in range(p)]
        yv = [grad_new[j] - grad[j] for j in range(p)]
        sy = sum(sj * yj for sj, yj in zip(s, yv))
        if sy > 1e-12:
            if len(s_hist) == m:
                s_hist.pop(0)
                y_hist.pop(0)
                rho_hist.pop(0)
            s_hist.append(s)
            y_hist.append(yv)
            rho_hist.append(1.0 / sy)

        w, loss, grad = w_new, loss_new, grad_new

    return w


def fit_irls(rows, ys, p, penalties, max_iter=30, tol=1e-7):
    """IRLS (Newton-Raphson) for logistic regression returning (w, inv_diag_of_Fisher)."""
    w = [0.0] * p
    inv_diag = [0.0] * p
    for _ in range(max_iter):
        H = [[0.0] * p for _ in range(p)]
        g = [0.0] * p
        for row, y in zip(rows, ys):
            z = 0.0
            for idx, val in row:
                z += w[idx] * val
            pr = sigmoid(z)
            wt = max(pr * (1.0 - pr), 1e-9)
            diff = y - pr
            for a_i, (idx_a, val_a) in enumerate(row):
                g[idx_a] += diff * val_a
                w_va = wt * val_a
                Ha = H[idx_a]
                for idx_b, val_b in row[a_i:]:
                    Ha[idx_b] += w_va * val_b
        # Symmetrize and add ridge penalties
        for i in range(p):
            Hi = H[i]
            for j in range(i):
                Hi[j] = H[j][i]
            pen = penalties[i]
            Hi[i] += pen
            g[i] -= pen * w[i]

        delta, inv_diag = cholesky_solve_diag(H, g)
        for j in range(p):
            w[j] += delta[j]
        if max(abs(d) for d in delta) < tol:
            break

    # Recompute inv_diag at final w
    H = [[0.0] * p for _ in range(p)]
    for row in rows:
        z = 0.0
        for idx, val in row:
            z += w[idx] * val
        pr = sigmoid(z)
        wt = max(pr * (1.0 - pr), 1e-9)
        for a_i, (idx_a, val_a) in enumerate(row):
            w_va = wt * val_a
            Ha = H[idx_a]
            for idx_b, val_b in row[a_i:]:
                Ha[idx_b] += w_va * val_b
    for i in range(p):
        Hi = H[i]
        for j in range(i):
            Hi[j] = H[j][i]
        Hi[i] += penalties[i]
    _, inv_diag = cholesky_solve_diag(H, [0.0] * p)
    return w, inv_diag


def predict_probs(rows, w):
    out = []
    for row in rows:
        z = 0.0
        for idx, val in row:
            z += w[idx] * val
        out.append(sigmoid(z))
    return out


def eval_metrics(probs, ys):
    n = len(ys)
    ll = 0.0
    acc = 0
    for pr, y in zip(probs, ys):
        p_clip = min(max(pr, 1e-15), 1.0 - 1e-15)
        ll -= y * math.log(p_clip) + (1 - y) * math.log(1.0 - p_clip)
        if (pr >= 0.5) == (y == 1):
            acc += 1
    return ll / n, acc / n


# ---------- data extraction ----------

def first_sign(w):
    return w[:2] if w[:2] in ('ch', 'sh') else w[0]


def after_o_sign(b):
    if len(b) <= 1:
        return '<END>'
    return b[1:3] if b[1:3] in ('ch', 'sh') else b[1]


def after_o_pair(b):
    if len(b) <= 1:
        return '<END>'
    return b[1:3] if len(b) >= 3 else b[1:]


def get_twin_bases(ls, min_n=30):
    allw = Counter(w for l in ls for w in l['words'])
    all_twins = sorted(w[1:] for w in allw if w.startswith('qo') and allw[w[1:]] > 0)
    base62 = sorted(
        [b for b in all_twins if allw[b] + allw['q' + b] >= min_n],
        key=lambda b: (-(allw[b] + allw['q' + b]), b),
    )
    return base62, set(all_twins)


def extract_records(ls, base_set, even_pages):
    """Extract ordered occurrence dicts for twin words, tracking page history and paragraph line index."""
    records = []
    cur_page = None
    page_hist = []
    par_line = 0
    sec_word_counts_even = Counter()

    for l in ls:
        pg = l['page']
        sec = l['section'] or 'NONE'
        if pg != cur_page:
            cur_page = pg
            page_hist = []
            par_line = 0
        elif l['par']:
            par_line = 0
        else:
            par_line += 1

        ws = l['words']
        ss = l['seps']
        n_w = len(ws)
        is_even = pg in even_pages
        if is_even:
            sec_word_counts_even[sec] += n_w

        for i, w in enumerate(ws):
            if i > 0 and ss[i] == '?':
                page_hist.append(None)  # preserve distance across unreadable gap

            b = w[1:] if w.startswith('qo') else w
            if b in base_set and not (i > 0 and ss[i] == '?'):
                prev5 = page_hist[-5:]
                recent_form = None
                recent_d = None
                any_q = False
                any_o = False
                q_form = 'q' + b
                for dist, pw in enumerate(reversed(prev5), 1):
                    if pw == q_form:
                        any_q = True
                        if recent_form is None:
                            recent_form = 'q'
                            recent_d = dist
                    elif pw == b:
                        any_o = True
                        if recent_form is None:
                            recent_form = 'o'
                            recent_d = dist

                prev_w = None if i == 0 else ws[i - 1]
                if i + 1 == n_w:
                    next_w = None
                elif ss[i + 1] == '?':
                    next_w = '<GAP>'
                else:
                    next_w = ws[i + 1]

                records.append(dict(
                    y=1 if w.startswith('q') else 0,
                    base=b,
                    word=w,
                    page=pg,
                    is_even=is_even,
                    section=sec,
                    lang=l['lang'] or 'NONE',
                    hand=l['hand'] or 'NONE',
                    quire=l['quire'] or 'NONE',
                    i=i,
                    line_len=n_w,
                    par=l['par'],
                    par_line=par_line,
                    prev_word=prev_w,
                    next_word=next_w,
                    recent_form=recent_form,
                    recent_d=recent_d,
                    any_q=any_q,
                    any_o=any_o,
                ))
            page_hist.append(w)

    return records, sec_word_counts_even


def compute_heterogeneity(records_slice, min_n=20):
    """Exact replica of junction.py's log-OR + Cochran Q calculation across eligible twin bases."""
    ctx = defaultdict(Counter)
    tot = Counter()
    for r in records_slice:
        if r['prev_word'] is None:
            continue
        c = 'y' if r['prev_word'][-1] == 'y' else 'other'
        ctx[(r['base'], c)]['q' if r['y'] == 1 else 'o'] += 1
        tot[r['base']] += 1

    lors = []
    for b in sorted(tot.keys()):
        a = ctx[(b, 'y')]
        o = ctx[(b, 'other')]
        if sum(a.values()) >= min_n and sum(o.values()) >= min_n:
            lor = math.log((a['q'] + 0.5) / (a['o'] + 0.5)) - math.log((o['q'] + 0.5) / (o['o'] + 0.5))
            se = math.sqrt(1.0 / (a['q'] + 0.5) + 1.0 / (a['o'] + 0.5) + 1.0 / (o['q'] + 0.5) + 1.0 / (o['o'] + 0.5))
            lors.append((b, lor, se))

    if not lors:
        return [], 0.0, 0.0, 0, 1.0
    ws = [1.0 / (se * se) for _, _, se in lors]
    m = sum(x * wi for (_, x, _), wi in zip(lors, ws)) / sum(ws)
    Q = sum(wi * (x - m) ** 2 for (_, x, _), wi in zip(lors, ws))
    df = len(lors) - 1
    return lors, math.exp(m), Q, df, chi2_sf(Q, df)


# ---------- feature encoder (train-only statistics, deterministic ordering) ----------

class FeatureEncoder:
    def __init__(self, train_recs, sec_word_counts_even):
        # All dictionaries built strictly from train_recs (even pages), sorted deterministically
        self.base_cnt = Counter(r['base'] for r in train_recs)
        self.sec_base_cnt = Counter((r['section'], r['base']) for r in train_recs)
        self.sec_words = sec_word_counts_even

        # Continuous stats for standardization on train
        self.stats = {}
        raw_vals = defaultdict(list)
        for r in train_recs:
            f_tot, f_sec, r_sec = self._raw_freq_vals(r)
            raw_vals['f_tot'].append(f_tot)
            raw_vals['f_sec'].append(f_sec)
            raw_vals['r_sec'].append(r_sec)
            raw_vals['par_line'].append(math.log1p(r['par_line']))
            raw_vals['len_b'].append(float(len(r['base'])))
        mean_len = sum(raw_vals['len_b']) / len(raw_vals['len_b'])
        raw_vals['len_b_sq'] = [(x - mean_len) ** 2 for x in raw_vals['len_b']]
        self.mean_len = mean_len
        for k, vals in raw_vals.items():
            mu = sum(vals) / len(vals)
            var = sum((v - mu) ** 2 for v in vals) / len(vals)
            sd = math.sqrt(var) if var > 1e-12 else 1.0
            self.stats[k] = (mu, sd)

        # Categorical vocabularies from train_recs
        self.sections = sorted({r['section'] for r in train_recs})
        self.langs = sorted({r['lang'] for r in train_recs})
        self.hands = sorted({r['hand'] for r in train_recs})
        self.quires = sorted({r['quire'] for r in train_recs})

        prev2_cnt = Counter(
            r['prev_word'][-2:] for r in train_recs if r['prev_word'] is not None
        )
        self.prev2_vocab = sorted(k for k, v in prev2_cnt.items() if v >= 10)
        self.prev2_set = set(self.prev2_vocab)

        prevw_cnt = Counter(r['prev_word'] for r in train_recs if r['prev_word'] is not None)
        self.prevw_vocab = sorted(k for k, v in prevw_cnt.items() if v >= 10)
        self.prevw_set = set(self.prevw_vocab)

        pair_cnt = Counter((r['prev_word'], r['base']) for r in train_recs if r['prev_word'] is not None)
        self.pair_vocab = sorted(k for k, v in pair_cnt.items() if v >= 5)
        self.pair_set = set(self.pair_vocab)

        next1_cnt = Counter(self._next1(r) for r in train_recs)
        self.next1_vocab = sorted(k for k, v in next1_cnt.items() if v >= 10)
        self.next1_set = set(self.next1_vocab)

        nextw_cnt = Counter(r['next_word'] for r in train_recs if r['next_word'] not in (None, '<GAP>'))
        self.nextw_vocab = sorted(k for k, v in nextw_cnt.items() if v >= 10)
        self.nextw_set = set(self.nextw_vocab)

        ao1_cnt = Counter(after_o_sign(r['base']) for r in train_recs)
        self.ao1_vocab = sorted(k for k, v in ao1_cnt.items() if v >= 10)
        self.ao1_set = set(self.ao1_vocab)

        ao2_cnt = Counter(after_o_pair(r['base']) for r in train_recs)
        self.ao2_vocab = sorted(k for k, v in ao2_cnt.items() if v >= 15)
        self.ao2_set = set(self.ao2_vocab)

        bend_cnt = Counter(r['base'][-2:] for r in train_recs)
        self.bend_vocab = sorted(k for k, v in bend_cnt.items() if v >= 15)
        self.bend_set = set(self.bend_vocab)

        self.bases_vocab = sorted({r['base'] for r in train_recs})

    def _raw_freq_vals(self, r):
        b = r['base']
        sec = r['section']
        f_tot = math.log1p(self.base_cnt[b])
        f_sec = math.log1p(self.sec_base_cnt[(sec, b)])
        r_sec = math.log((self.sec_base_cnt[(sec, b)] + 1.0) / (self.sec_words[sec] + 100.0))
        return f_tot, f_sec, r_sec

    def _std(self, key, val):
        mu, sd = self.stats[key]
        return (val - mu) / sd

    @staticmethod
    def _next1(r):
        nw = r['next_word']
        if nw is None:
            return '<EOS>'
        if nw == '<GAP>':
            return '<GAP>'
        return first_sign(nw)

    def _prev2_cat(self, r):
        pw = r['prev_word']
        if pw is None:
            return '<BOS>'
        suf = pw[-2:]
        if suf in self.prev2_set:
            return suf
        return '<OTHER_Y>' if pw[-1] == 'y' else '<OTHER_NON_Y>'

    def _prevw_cat(self, r):
        pw = r['prev_word']
        if pw is None:
            return '<BOS>'
        if pw in self.prevw_set:
            return pw
        return '<RARE_Y>' if pw[-1] == 'y' else '<RARE_NON_Y>'

    def feat_dict(self, r, groups):
        """Return deterministic dict {feature_name: value} for requested feature groups (excluding intercept)."""
        d = {}
        pw = r['prev_word']
        is_y = pw is not None and pw[-1] == 'y'
        is_bos = pw is None

        if 'base' in groups:
            if is_y:
                d['base:after_y'] = 1.0
            if is_bos:
                d['base:line_start'] = 1.0

        if '1_freq' in groups:
            f_tot, f_sec, r_sec = self._raw_freq_vals(r)
            d['1:f_tot'] = self._std('f_tot', f_tot)
            d['1:f_sec'] = self._std('f_sec', f_sec)
            d['1:r_sec'] = self._std('r_sec', r_sec)

        if '2_meta' in groups or '2a_sec' in groups:
            d['2a:sec=' + (r['section'] if r['section'] in self.sections else 'OTHER')] = 1.0
        if '2_meta' in groups or '2b_lang' in groups:
            d['2b:lang=' + (r['lang'] if r['lang'] in self.langs else 'OTHER')] = 1.0
        if '2_meta' in groups or '2c_hand' in groups:
            d['2c:hand=' + (r['hand'] if r['hand'] in self.hands else 'OTHER')] = 1.0
        if '2_meta' in groups or '2d_quire' in groups:
            d['2d:quire=' + (r['quire'] if r['quire'] in self.quires else 'OTHER')] = 1.0

        if '3_pos' in groups or '3a_linepos' in groups:
            if r['i'] == 1 and r['line_len'] >= 3:
                d['3a:second'] = 1.0
            if r['i'] > 0 and r['i'] == r['line_len'] - 1:
                d['3a:last'] = 1.0
            if r['i'] == 0 and r['par']:
                d['3a:par_start'] = 1.0
        if '3_pos' in groups or '3b_parline' in groups:
            pl = r['par_line']
            if pl == 0:
                d['3b:pl=0'] = 1.0
            elif pl == 1:
                d['3b:pl=1'] = 1.0
            elif pl == 2:
                d['3b:pl=2'] = 1.0
            d['3b:pl_log'] = self._std('par_line', math.log1p(pl))

        if '4_prev2' in groups:
            d['4:p2=' + self._prev2_cat(r)] = 1.0

        if '5_prevw' in groups or '5b_pairs' in groups:
            d['5:pw=' + self._prevw_cat(r)] = 1.0
        if '5b_pairs' in groups and pw is not None:
            key = (pw, r['base'])
            if key in self.pair_set:
                d['5b:pair=' + pw + '|' + r['base']] = 1.0

        if '6_nextw' in groups or '6a_next1' in groups:
            n1 = self._next1(r)
            d['6a:n1=' + (n1 if n1 in self.next1_set else 'OTHER')] = 1.0
        if '6_nextw' in groups or '6b_nextw' in groups:
            nw = r['next_word']
            if nw is None:
                cat = '<EOS>'
            elif nw == '<GAP>':
                cat = '<GAP>'
            elif nw in self.nextw_set:
                cat = nw
            else:
                cat = '<RARE>'
            d['6b:nw=' + cat] = 1.0

        if '7_morph' in groups or '7a_ao' in groups:
            ao1 = after_o_sign(r['base'])
            ao2 = after_o_pair(r['base'])
            d['7a:ao1=' + (ao1 if ao1 in self.ao1_set else 'OTHER')] = 1.0
            d['7a:ao2=' + (ao2 if ao2 in self.ao2_set else 'OTHER')] = 1.0
        if '7_morph' in groups or '7b_len' in groups:
            lb = float(len(r['base']))
            d['7b:len'] = self._std('len_b', lb)
            d['7b:len_sq'] = self._std('len_b_sq', (lb - self.mean_len) ** 2)
            if len(r['base']) <= 2:
                d['7b:short2'] = 1.0
        if '7c_bend' in groups:
            be = r['base'][-2:]
            d['7c:bend=' + (be if be in self.bend_set else 'OTHER')] = 1.0

        if '8_inertia' in groups:
            if r['recent_form'] == 'q':
                d['8:rec_q'] = 1.0
            elif r['recent_form'] == 'o':
                d['8:rec_o'] = 1.0
            if r['any_q']:
                d['8:any_q'] = 1.0
            if r['any_o']:
                d['8:any_o'] = 1.0
        if '8_split' in groups:
            if r['recent_d'] == 1:
                d['8s:d1_' + r['recent_form']] = 1.0
            elif r['recent_d'] is not None:
                d['8s:d25_' + r['recent_form']] = 1.0

        if 'word_id' in groups:
            d['wid:' + r['base']] = 1.0

        if 'ix_ol' in groups and is_y and r['base'].startswith('ol'):
            d['ix:y*ol'] = 1.0
        if 'ix_ao' in groups and is_y:
            ao1 = after_o_sign(r['base'])
            d['ix:y*ao1=' + (ao1 if ao1 in self.ao1_set else 'OTHER')] = 1.0
        if 'ix_len' in groups and is_y:
            d['ix:y*len'] = self._std('len_b', float(len(r['base'])))
        if 'ix_freq' in groups and is_y:
            f_tot, _, _ = self._raw_freq_vals(r)
            d['ix:y*freq'] = self._std('f_tot', f_tot)
        if 'ix_lang' in groups and is_y:
            d['ix:y*lang=' + (r['lang'] if r['lang'] in self.langs else 'OTHER')] = 1.0
        if 'ix_sec' in groups and is_y:
            d['ix:y*sec=' + (r['section'] if r['section'] in self.sections else 'OTHER')] = 1.0
        if 'ix_wid' in groups and is_y:
            d['ix:y*wid=' + r['base']] = 1.0

        return d

    def build_matrix(self, recs, groups):
        """Build sparse feature rows (index 0 = intercept 1.0) and feature name list."""
        raw = [self.feat_dict(r, groups) for r in recs]
        names = sorted({k for fd in raw for k in fd})
        idx_map = {name: i + 1 for i, name in enumerate(names)}
        rows = []
        for fd in raw:
            row = [(0, 1.0)]
            for k in sorted(fd):
                row.append((idx_map[k], fd[k]))
            rows.append(row)
        return rows, ['<INTERCEPT>'] + names


# ---------- cross-validation, bootstrap, evaluation ----------

def select_lambda_and_eval(enc, train_recs, test_recs, groups, even_order, rng_boot, fixed_lam=None):
    train_rows, feat_names = enc.build_matrix(train_recs, groups)
    test_rows = []
    idx_map = {name: i for i, name in enumerate(feat_names)}
    for r in test_recs:
        fd = enc.feat_dict(r, groups)
        row = [(0, 1.0)]
        for k in sorted(fd):
            if k in idx_map:
                row.append((idx_map[k], fd[k]))
        test_rows.append(row)

    y_tr = [r['y'] for r in train_recs]
    y_te = [r['y'] for r in test_recs]
    p = len(feat_names)

    if fixed_lam is not None:
        best_lam = fixed_lam
    elif p <= 3:
        # Very low-dim baseline: tiny regularization or CV over small grid
        best_lam = 0.1
    else:
        fold_of_page = {pg: idx % 5 for idx, pg in enumerate(even_order)}
        folds = [fold_of_page[r['page']] for r in train_recs]
        best_lam = LAMBDAS[0]
        best_cv_ll = float('inf')
        # Pre-split fold indices
        fold_data = []
        for f in range(5):
            tr_r = [row for row, fl in zip(train_rows, folds) if fl != f]
            tr_y = [y for y, fl in zip(y_tr, folds) if fl != f]
            va_r = [row for row, fl in zip(train_rows, folds) if fl == f]
            va_y = [y for y, fl in zip(y_tr, folds) if fl == f]
            fold_data.append((tr_r, tr_y, va_r, va_y))

        prev_ws = [None] * 5
        for lam in LAMBDAS:
            tot_ll = 0.0
            tot_n = 0
            for f in range(5):
                tr_r, tr_y, va_r, va_y = fold_data[f]
                if p <= 110:
                    w_f, _ = fit_irls(tr_r, tr_y, p, [0.0] + [lam] * (p - 1), tol=1e-5)
                else:
                    w_f = fit_lbfgs(tr_r, tr_y, p, lam, tol=1e-2, init_w=prev_ws[f])
                prev_ws[f] = w_f
                ll_f, _ = eval_metrics(predict_probs(va_r, w_f), va_y)
                tot_ll += ll_f * len(va_y)
                tot_n += len(va_y)
            cv_ll = tot_ll / tot_n
            if cv_ll < best_cv_ll:
                best_cv_ll = cv_ll
                best_lam = lam

    if p <= 110:
        w, _ = fit_irls(train_rows, y_tr, p, [0.0] + [best_lam] * (p - 1), tol=1e-6)
    else:
        w = fit_lbfgs(train_rows, y_tr, p, best_lam, tol=1e-4)
    probs = predict_probs(test_rows, w)
    ll, acc = eval_metrics(probs, y_te)
    return dict(
        p=p,
        lam=best_lam,
        ll=ll,
        acc=acc,
        probs=probs,
        w=w,
        names=feat_names,
    )


def bootstrap_delta_ci(probs_model, probs_base, recs_test, seed=100, reps=500):
    """95% CI of (ll_base - ll_model) by resampling odd pages with replacement."""
    by_page = defaultdict(list)
    for pm, pb, r in zip(probs_model, probs_base, recs_test):
        pm_c = min(max(pm, 1e-15), 1.0 - 1e-15)
        pb_c = min(max(pb, 1e-15), 1.0 - 1e-15)
        y = r['y']
        llm = -(y * math.log(pm_c) + (1 - y) * math.log(1.0 - pm_c))
        llb = -(y * math.log(pb_c) + (1 - y) * math.log(1.0 - pb_c))
        by_page[r['page']].append(llb - llm)

    pg_keys = sorted(by_page.keys())
    pg_sums = [sum(by_page[k]) for k in pg_keys]
    pg_ns = [len(by_page[k]) for k in pg_keys]
    m = len(pg_keys)
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        ds = 0.0
        dn = 0
        for _ in range(m):
            idx = rng.randrange(m)
            ds += pg_sums[idx]
            dn += pg_ns[idx]
        vals.append(ds / dn)
    vals.sort()
    return vals[int(0.025 * reps)], vals[int(0.975 * reps)]


# ---------- covariate-adjusted Q & meta-regression ----------

def covariate_adjusted_Q(records, words36, enc, cov_groups, cov_lam=1.0):
    """Fit joint IRLS model with per-word alpha_b and per-word after_y beta_b + covariates F.
    Computes exact shift-invariant Wald contrast test H0: beta_1 = ... = beta_k using the
    full k x k Fisher inverse block C Sigma_beta C^T (avoids collinearity inflation of SEs)."""
    w36_idx = {b: i for i, b in enumerate(words36)}
    sub = [r for r in records if r['prev_word'] is not None and r['base'] in w36_idx]
    k = len(words36)

    cov_names = []
    cov_fds = []
    if cov_groups:
        cov_fds = [enc.feat_dict(r, cov_groups) for r in sub]
        cov_names = sorted({name for fd in cov_fds for name in fd})
    cov_map = {name: 2 * k + i for i, name in enumerate(cov_names)}

    p = 2 * k + len(cov_names)
    rows = []
    ys = []
    for idx_r, r in enumerate(sub):
        wi = w36_idx[r['base']]
        row = [(wi, 1.0)]
        if r['prev_word'][-1] == 'y':
            row.append((k + wi, 1.0))
        if cov_names:
            fd = cov_fds[idx_r]
            for cname in sorted(fd):
                row.append((cov_map[cname], fd[cname]))
        rows.append(row)
        ys.append(r['y'])

    penalties = [1e-4] * (2 * k) + [cov_lam] * len(cov_names)
    w, inv_diag = fit_irls(rows, ys, p, penalties, tol=1e-6)

    # Exact Fisher matrix H at final w and its Cholesky factor L
    H = [[0.0] * p for _ in range(p)]
    for row in rows:
        z = 0.0
        for idx, val in row:
            z += w[idx] * val
        pr = sigmoid(z)
        wt = max(pr * (1.0 - pr), 1e-9)
        for a_i, (idx_a, val_a) in enumerate(row):
            w_va = wt * val_a
            Ha = H[idx_a]
            for idx_b, val_b in row[a_i:]:
                Ha[idx_b] += w_va * val_b
    for i in range(p):
        Hi = H[i]
        for j in range(i):
            Hi[j] = H[j][i]
        Hi[i] += penalties[i]

    Lmat = [[0.0] * p for _ in range(p)]
    for i in range(p):
        Li = Lmat[i]
        Hi = H[i]
        for j in range(i):
            Lj = Lmat[j]
            Li[j] = (Hi[j] - sum(Li[m] * Lj[m] for m in range(j))) / Lj[j]
        diag = Hi[i] - sum(Li[m] * Li[m] for m in range(i))
        Li[i] = math.sqrt(max(1e-15, diag))

    # Extract exact k x k covariance block Sigma_beta = (L^-T L^-1)[k:2k, k:2k]
    V = [[0.0] * p for _ in range(k)]
    for c in range(k):
        j = k + c
        Vc = V[c]
        Vc[j] = 1.0 / Lmat[j][j]
        for i in range(j + 1, p):
            Li = Lmat[i]
            Vc[i] = -sum(Li[m] * Vc[m] for m in range(j, i)) / Li[i]
    Sig = [[0.0] * k for _ in range(k)]
    for a in range(k):
        Va = V[a]
        for b in range(a, k):
            Vb = V[b]
            s = sum(Va[m] * Vb[m] for m in range(k + b, p))
            Sig[a][b] = s
            Sig[b][a] = s

    # Contrast C: delta_i = beta_{i+1} - beta_0 (k-1 contrasts, shift-invariant)
    d = [w[k + i + 1] - w[k] for i in range(k - 1)]
    CsigC = [
        [Sig[i + 1][j + 1] - Sig[i + 1][0] - Sig[0][j + 1] + Sig[0][0] for j in range(k - 1)]
        for i in range(k - 1)
    ]
    inv_d, _ = cholesky_solve_diag(CsigC, d)
    Q_wald = sum(di * idi for di, idi in zip(d, inv_d))

    wts = [1.0 / inv_diag[k + i] for i in range(k)]
    m = sum(w[k + i] * wi for i, wi in enumerate(wts)) / sum(wts)
    df = k - 1
    return math.exp(m), Q_wald, df, chi2_sf(Q_wald, df)


def wls_meta_regression(lors, records, feat_names, x_builder):
    """Weighted least squares of 36 log-ORs on word-level properties; returns Q_resid, df, p, coeffs, se."""
    k = len(lors)
    X = [x_builder(b) for b, _, _ in lors]
    y = [lor for _, lor, _ in lors]
    w = [1.0 / (se * se) for _, _, se in lors]
    p = len(feat_names)

    XtWX = [[0.0] * p for _ in range(p)]
    XtWy = [0.0] * p
    for xi, yi, wi in zip(X, y, w):
        for a in range(p):
            XtWy[a] += wi * xi[a] * yi
            for b in range(p):
                XtWX[a][b] += wi * xi[a] * xi[b]
    for a in range(p):
        XtWX[a][a] += 1e-8

    beta, inv_diag = cholesky_solve_diag(XtWX, XtWy)
    Q_res = 0.0
    for xi, yi, wi in zip(X, y, w):
        pred = sum(beta[a] * xi[a] for a in range(p))
        Q_res += wi * (yi - pred) ** 2
    df = k - p
    ses = [math.sqrt(d) for d in inv_diag]
    return Q_res, df, chi2_sf(Q_res, df), beta, ses


# ---------- synthetic known-answer generator ----------

def make_synthetic(ls, all_twin_bases, seed):
    """Strip q from all qo-/o- twin words and re-place q with P=0.64 after -y or line start, else P=0.24."""
    rng = random.Random(seed)
    out = []
    for l in ls:
        ws = l['words']
        ss = l['seps']
        new_ws = []
        for i, w in enumerate(ws):
            b = w[1:] if w.startswith('qo') else w
            if b in all_twin_bases:
                if i == 0:
                    prob = 0.64
                elif ss[i] != '?' and new_ws[-1][-1] == 'y':
                    prob = 0.64
                else:
                    prob = 0.24
                new_ws.append(('q' + b) if rng.random() < prob else b)
            else:
                new_ws.append(w)
        out.append(dict(l, words=new_ws))
    return out


# ---------- main analysis ----------

def run_suite(L, even_pages, even_order, base62, title, is_synthetic=False):
    bset = set(base62)
    recs, sec_wc_even = extract_records(L, bset, even_pages)
    train_recs = [r for r in recs if r['is_even']]
    test_recs = [r for r in recs if not r['is_even']]
    enc = FeatureEncoder(train_recs, sec_wc_even)
    rng_boot = random.Random(100)

    print(f"=== {title} ===")
    print(f"  наблюдений: всего {len(recs)}, обучение (чётные, {len(even_pages)} стр.) {len(train_recs)}, "
          f"проверка (нечётные) {len(test_recs)}")

    # Theoretical minimum log-loss for synthetic (0.64 / 0.24)
    if is_synthetic:
        ll_opt = 0.0
        for r in test_recs:
            pt = 0.64 if (r['prev_word'] is None or r['prev_word'][-1] == 'y') else 0.24
            ll_opt -= r['y'] * math.log(pt) + (1 - r['y']) * math.log(1.0 - pt)
        ll_opt /= len(test_recs)
        print(f"  теоретический минимум log-loss на нечётных (правило 0,64/0,24): {ll_opt:.4f}")

    base_res = select_lambda_and_eval(enc, train_recs, test_recs, {'base'}, even_order, rng_boot)

    models = [
        ('только базовая (-y / нач. строки / др.)', {'base'}),
        ('+ 1. частота слова (общая и в разделе)', {'base', '1_freq'}),
        ('+ 2. раздел, язык A/B, писец, тетрадь', {'base', '2_meta'}),
        ('+ 3. место в строке и строка в абзаце', {'base', '3_pos'}),
        ('+ 4. два знака слева (-dy, -ey, ...)', {'base', '4_prev2'}),
        ('+ 5. само предыдущее слово', {'base', '5_prevw'}),
        ('+ 6. следующее слово и его 1-й знак', {'base', '6_nextw'}),
        ('+ 7. строение слова (после o-, длина)', {'base', '7_morph'}),
        ('+ 8. инерция (в пред. 5 словах)', {'base', '8_inertia'}),
        ('все 8 кандидатов вместе', {'base', '1_freq', '2_meta', '3_pos', '4_prev2', '5_prevw', '6_nextw', '7_morph', '8_inertia'}),
        ('базовая + свободный коэфф. слова (62)', {'base', 'word_id'}),
        ('все 8 кандидатов + свободный коэфф. слова', {'base', '1_freq', '2_meta', '3_pos', '4_prev2', '5_prevw', '6_nextw', '7_morph', '8_inertia', 'word_id'}),
    ]

    print(f"  {'Модель':46s}{'призн.':>7s}{'lam':>7s}{'log-loss':>10s}{'Δll':>9s}{'95% ДИ Δll':>19s}{'точн.':>8s}{'Δточн.':>8s}")
    results = {}
    for label, groups in models:
        res = select_lambda_and_eval(enc, train_recs, test_recs, groups, even_order, rng_boot)
        results[label] = res
        dll = base_res['ll'] - res['ll']
        dacc = res['acc'] - base_res['acc']
        if label == models[0][0]:
            ci_str = f"{'—':>19s}"
        else:
            lo, hi = bootstrap_delta_ci(res['probs'], base_res['probs'], test_recs, seed=100, reps=500)
            ci_str = f"[{lo:+.4f}; {hi:+.4f}]"
        print(f"  {label:46s}{res['p']:7d}{res['lam']:7.1f}{res['ll']:10.4f}{dll:+9.4f}{ci_str:>19s}{res['acc']:8.1%}{dacc:+8.1%}")

    lors, mean_or, Q, df, pval = compute_heterogeneity(recs)
    print(f"  Разнородность по {len(lors)} словам: среднее OR ×{mean_or:.2f}, Q = {Q:.2f} при {df} ст. св. (p = {pval:.4g})")
    return recs, enc, train_recs, test_recs, base_res, results, lors, mean_or, Q, df, pval


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 -I scripts/qrule.py data/pages.json")
    P = voy.load(sys.argv[1])
    L = voy.lines(P)
    pages = sorted({l['page'] for l in L}, key=[l['page'] for l in L].index)
    even_order = [p for i, p in enumerate(pages) if i % 2 == 0]
    even_pages = set(even_order)

    base62, all_twin_bases = get_twin_bases(L, min_n=30)
    print(f"Всего пар двойников (min_n=1): {len(all_twin_bases)}; пар с частотой >=30: {len(base62)}")

    # 1. Main regression suite on real manuscript
    recs, enc, train_recs, test_recs, base_res, main_res, lors, mean_or, Q0, df0, p0 = run_suite(
        L, even_pages, even_order, base62, "1. Основная логистическая регрессия (чётные → нечётные)", is_synthetic=False
    )

    # 1b. Fixed lambda=1.0 stability check & sub-feature breakdown
    print("\n=== 2. Разбор подпризнаков и устойчивость при фиксированном lambda = 1.0 ===")
    sub_models = [
        ('базовая (lam=1)', {'base'}, 1.0),
        ('2a. только раздел', {'base', '2a_sec'}, None),
        ('2b. только язык A/B', {'base', '2b_lang'}, None),
        ('2c. только писец', {'base', '2c_hand'}, None),
        ('2d. только тетрадь', {'base', '2d_quire'}, None),
        ('3a. только место в строке', {'base', '3a_linepos'}, None),
        ('3b. только номер строки в абзаце', {'base', '3b_parline'}, None),
        ('4 (без base) только 2 знака слева', {'4_prev2'}, None),
        ('5b. пред. слово + частые пары (>=5)', {'base', '5b_pairs'}, None),
        ('6a. только 1-й знак след. слова', {'base', '6a_next1'}, None),
        ('6b. только след. слово целиком', {'base', '6b_nextw'}, None),
        ('7a. только что идёт после o-', {'base', '7a_ao'}, None),
        ('7b. только длина основы', {'base', '7b_len'}, None),
        ('7c. концовка основы (-2 знака)', {'base', '7c_bend'}, None),
        ('7 + 2 (строение слова + метаданные)', {'base', '7_morph', '2_meta'}, None),
        ('7 + word_id (что добавляют слова к 7)', {'base', '7_morph', 'word_id'}, None),
        ('8_split (раздельно d=1 и d=2..5)', {'base', '8_split'}, None),
        ('все 8 кандидатов (lam=1.0 фикс.)', {'base', '1_freq', '2_meta', '3_pos', '4_prev2', '5_prevw', '6_nextw', '7_morph', '8_inertia'}, 1.0),
    ]
    print(f"  {'Модель':44s}{'призн.':>7s}{'lam':>7s}{'log-loss':>10s}{'Δll':>9s}{'95% ДИ Δll':>19s}{'точн.':>8s}")
    for label, groups, flam in sub_models:
        res = select_lambda_and_eval(enc, train_recs, test_recs, groups, even_order, None, fixed_lam=flam)
        dll = base_res['ll'] - res['ll']
        lo, hi = bootstrap_delta_ci(res['probs'], base_res['probs'], test_recs, seed=100, reps=500)
        print(f"  {label:44s}{res['p']:7d}{res['lam']:7.1f}{res['ll']:10.4f}{dll:+9.4f} [{lo:+.4f}; {hi:+.4f}]{res['acc']:8.1%}")

    # 3. Top-20 word pairs breakdown (candidate 5)
    print("\n=== 3. Вклад 20 самых частых пар слов (предыдущее слово + двойник) ===")
    inner_recs = [r for r in recs if r['prev_word'] is not None]
    pair_cnt = Counter((r['prev_word'], r['base']) for r in inner_recs)
    pair_q = Counter((r['prev_word'], r['base']) for r in inner_recs if r['y'] == 1)
    top20_pairs = [k for k, _ in pair_cnt.most_common(20)]
    top20_set = set(top20_pairs)

    n_in = len(inner_recs)
    n_y = sum(1 for r in inner_recs if r['prev_word'][-1] == 'y')
    q_y = sum(1 for r in inner_recs if r['prev_word'][-1] == 'y' and r['y'] == 1)
    n_o = n_in - n_y
    q_o = sum(1 for r in inner_recs if r['prev_word'][-1] != 'y' and r['y'] == 1)
    p_y = q_y / n_y
    p_o = q_o / n_o
    excess_q = n_y * (p_y - p_o)

    top20_n = sum(pair_cnt[k] for k in top20_pairs)
    top20_y_n = sum(pair_cnt[k] for k in top20_pairs if k[0][-1] == 'y')
    top20_y_q = sum(pair_q[k] for k in top20_pairs if k[0][-1] == 'y')
    top20_excess = top20_y_q - top20_y_n * p_o
    print(f"  Строчно-внутренних токенов: {n_in} (после -y: {n_y}, P(q)={p_y:.1%}; после др.: {n_o}, P(q)={p_o:.1%})")
    print(f"  Избыток q после -y сверх уровня 'другое': {excess_q:.1f} случаев ({q_y} вместо {n_y * p_o:.1f})")
    print(f"  В топ-20 пар (prev_word, base): {top20_n} токенов ({top20_n / n_in:.1%} всех, {top20_y_n / n_y:.1%} после -y), "
          f"несут {top20_excess:.1f} избытка ({top20_excess / excess_q:.1%} эффекта -y)")
    print("  Топ-20 пар (prev_word, base):")
    for idx_p, (pw, b) in enumerate(top20_pairs, 1):
        c_p = pair_cnt[(pw, b)]
        q_p = pair_q[(pw, b)]
        print(f"    {idx_p:2d}. {pw:10s} + (q){b:9s}: n={c_p:3d}, q={q_p:2d} ({q_p / c_p:.0%})")

    # Also check (prev_word, exact_word) top-20 and without top-5 -y prev_words
    exact_pair_cnt = Counter((r['prev_word'], r['word']) for r in inner_recs)
    top20_exact_set = {k for k, _ in exact_pair_cnt.most_common(20)}
    top5_prev_y = {k for k, _ in Counter(r['prev_word'] for r in inner_recs if r['prev_word'][-1] == 'y').most_common(5)}
    print(f"  Топ-5 предыдущих слов на -y: {', '.join(sorted(top5_prev_y))}")

    for label_f, filt in [
        ('все данные', inner_recs),
        ('без топ-20 пар (prev_word, base)', [r for r in inner_recs if (r['prev_word'], r['base']) not in top20_set]),
        ('без топ-20 пар (prev_word, word)', [r for r in inner_recs if (r['prev_word'], r['word']) not in top20_exact_set]),
        ('без топ-5 пред. слов на -y', [r for r in inner_recs if r['prev_word'] not in top5_prev_y]),
    ]:
        ny_f = sum(1 for r in filt if r['prev_word'][-1] == 'y')
        qy_f = sum(1 for r in filt if r['prev_word'][-1] == 'y' and r['y'] == 1)
        no_f = len(filt) - ny_f
        qo_f = sum(1 for r in filt if r['prev_word'][-1] != 'y' and r['y'] == 1)
        ls_f, or_f, q_f, df_f, pv_f = compute_heterogeneity(filt)
        print(f"  {label_f:35s}: после -y {qy_f / ny_f:.1%} ({ny_f}), после др. {qo_f / no_f:.1%} ({no_f}); "
              f"OR ×{or_f:.2f}, Q={q_f:.2f} (df={df_f}, p={pv_f:.4g})")

    # 4. Descriptive breakdowns of key candidates
    print("\n=== 4. Описательные сводки по кандидатам ===")
    print("  а) По знаку после o- (кандидат 7):")
    ao_groups = defaultdict(list)
    for r in recs:
        ao = after_o_sign(r['base'])
        grp = ao if ao in ('k', 't', 'l', 'd', 'p', 'r') else 'прочее'
        ao_groups[grp].append(r)
    for grp in ['k', 't', 'l', 'd', 'p', 'r', 'прочее']:
        rs = ao_groups[grp]
        if not rs:
            continue
        ry = [r for r in rs if r['prev_word'] is not None and r['prev_word'][-1] == 'y']
        ro = [r for r in rs if r['prev_word'] is not None and r['prev_word'][-1] != 'y']
        rs_s = [r for r in rs if r['prev_word'] is None]
        py = sum(r['y'] for r in ry) / len(ry)
        po = sum(r['y'] for r in ro) / len(ro)
        ps = sum(r['y'] for r in rs_s) / len(rs_s) if rs_s else float('nan')
        or_v = ((sum(r['y'] for r in ry) + 0.5) / (len(ry) - sum(r['y'] for r in ry) + 0.5)) / (
            (sum(r['y'] for r in ro) + 0.5) / (len(ro) - sum(r['y'] for r in ro) + 0.5)
        )
        print(f"    qo-{grp:7s} (n={len(rs):4d}): всего {sum(r['y'] for r in rs)/len(rs):5.1%}, "
              f"после -y {py:5.1%} ({len(ry):4d}), начало стр. {ps:5.1%} ({len(rs_s):3d}), "
              f"после др. {po:5.1%} ({len(ro):4d}), OR ×{or_v:.2f}")

    print("  б) По длине основы (без q):")
    for lbl_len, cond in [('1-2 знака', lambda b: len(b) <= 2), ('3-4 знака', lambda b: 3 <= len(b) <= 4),
                          ('5 знаков', lambda b: len(b) == 5), ('6+ знаков', lambda b: len(b) >= 6)]:
        rs = [r for r in recs if cond(r['base'])]
        ry = [r for r in rs if r['prev_word'] is not None and r['prev_word'][-1] == 'y']
        ro = [r for r in rs if r['prev_word'] is not None and r['prev_word'][-1] != 'y']
        print(f"    {lbl_len:10s} (n={len(rs):4d}): всего {sum(r['y'] for r in rs)/len(rs):5.1%}, "
              f"после -y {sum(r['y'] for r in ry)/len(ry):5.1%} ({len(ry):4d}), "
              f"после др. {sum(r['y'] for r in ro)/len(ro):5.1%} ({len(ro):4d})")

    print("  в) По языку, разделу и писцу (кандидат 2):")
    for key, title_k, order in [
        ('lang', 'язык', ['A', 'B', 'NONE']),
        ('section', 'раздел', sorted({r['section'] for r in recs})),
        ('hand', 'писец', sorted({r['hand'] for r in recs})),
    ]:
        parts = []
        for val in order:
            rs = [r for r in recs if r[key] == val]
            if len(rs) < 30:
                continue
            ry = [r for r in rs if r['prev_word'] is not None and r['prev_word'][-1] == 'y']
            ro = [r for r in rs if r['prev_word'] is not None and r['prev_word'][-1] != 'y']
            nm = voy.SECTIONS.get(val, val) if key == 'section' else val
            py_s = f"{sum(r['y'] for r in ry)/len(ry):.0%}" if ry else "—"
            po_s = f"{sum(r['y'] for r in ro)/len(ro):.0%}" if ro else "—"
            parts.append(f"{nm} {sum(r['y'] for r in rs)/len(rs):.1%} (n={len(rs)}; -y:{py_s}, др:{po_s})")
        print(f"    {title_k:7s}: " + "; ".join(parts))

    print("  г) По двум последним знакам слева (кандидат 4; частые >= 50):")
    p2_groups = defaultdict(list)
    for r in inner_recs:
        p2_groups[r['prev_word'][-2:]].append(r)
    y_p2 = [(k, v) for k, v in p2_groups.items() if k[-1] == 'y' and len(v) >= 50]
    o_p2 = [(k, v) for k, v in p2_groups.items() if k[-1] != 'y' and len(v) >= 50]
    print("    на -y: " + ", ".join(
        f"-{k} {sum(r['y'] for r in v)/len(v):.1%} ({len(v)})"
        for k, v in sorted(y_p2, key=lambda kv: -len(kv[1]))
    ))
    print("    прочие: " + ", ".join(
        f"-{k} {sum(r['y'] for r in v)/len(v):.1%} ({len(v)})"
        for k, v in sorted(o_p2, key=lambda kv: -len(kv[1]))[:10]
    ))

    print("  д) По позиции в строке и строке абзаца (кандидат 3):")
    pos_bins = [
        ('1-е (не абзац)', [r for r in recs if r['i'] == 0 and not r['par']]),
        ('1-е (абзац)', [r for r in recs if r['i'] == 0 and r['par']]),
        ('2-е в строке', [r for r in recs if r['i'] == 1 and r['line_len'] >= 3]),
        ('внутреннее (>=3)', [r for r in recs if 2 <= r['i'] < r['line_len'] - 1]),
        ('последнее', [r for r in recs if r['i'] > 0 and r['i'] == r['line_len'] - 1]),
    ]
    print("    позиция: " + "; ".join(f"{nm} {sum(r['y'] for r in rs)/len(rs):.1%} ({len(rs)})" for nm, rs in pos_bins))
    pl_bins = [
        ('стр. 0 (нач. абз.)', [r for r in recs if r['par_line'] == 0]),
        ('стр. 1', [r for r in recs if r['par_line'] == 1]),
        ('стр. 2–3', [r for r in recs if 2 <= r['par_line'] <= 3]),
        ('стр. 4+', [r for r in recs if r['par_line'] >= 4]),
    ]
    print("    строка абзаца: " + "; ".join(f"{nm} {sum(r['y'] for r in rs)/len(rs):.1%} ({len(rs)})" for nm, rs in pl_bins))

    print("  е) Инерция того же двойника в предыдущих 5 словах (кандидат 8):")
    for ctx_lbl, cond_ctx in [('после -y', lambda r: r['prev_word'] is not None and r['prev_word'][-1] == 'y'),
                              ('после др.', lambda r: r['prev_word'] is not None and r['prev_word'][-1] != 'y')]:
        sub_c = [r for r in recs if cond_ctx(r)]
        parts = []
        for in_lbl, cond_in in [
            ('нет в 5', lambda r: r['recent_form'] is None),
            ('d=1 было q', lambda r: r['recent_d'] == 1 and r['recent_form'] == 'q'),
            ('d=1 было o', lambda r: r['recent_d'] == 1 and r['recent_form'] == 'o'),
            ('d=2..5 было q', lambda r: r['recent_d'] is not None and r['recent_d'] >= 2 and r['recent_form'] == 'q'),
            ('d=2..5 было o', lambda r: r['recent_d'] is not None and r['recent_d'] >= 2 and r['recent_form'] == 'o'),
        ]:
            rs_i = [r for r in sub_c if cond_in(r)]
            parts.append(f"{in_lbl}: {sum(r['y'] for r in rs_i)/len(rs_i):.1%} ({len(rs_i)})")
        print(f"    {ctx_lbl}: " + "; ".join(parts))

    # 5. Heterogeneity Q and per-word free coefficients
    print("\n=== 5. Свободные коэффициенты слов и разложение разнородности Q (36 слов) ===")
    # 5a. Word intercept spread before and after adding features
    for name_w, res_w in [
        ('base + word_id', main_res['базовая + свободный коэфф. слова (62)']),
        ('all + word_id', main_res['все 8 кандидатов + свободный коэфф. слова']),
    ]:
        wids = [val for nm, val in zip(res_w['names'], res_w['w']) if nm.startswith('wid:')]
        sd_w = math.sqrt(sum(x * x for x in wids) / len(wids))
        print(f"  Разброс (SD) свободных коэффициентов 62 слов в '{name_w}': {sd_w:.3f}")

    # 5b. Covariate-adjusted Q across 36 words via IRLS (exact shift-invariant Wald test)
    words36 = [b for b, _, _ in lors]
    print("\n  а) Ковариат-скорректированная разнородность силы эффекта -y (IRLS, точный инвариантный тест Вальда, 36 слов, df=35):")
    print(f"  {'Контекстные ковариаты':46s}{'ср. OR':>8s}{'Q_Wald':>9s}{'p':>10s}")
    shift_covs = {'4_prev2', '5_prevw', 'ix_lang', 'ix_sec'}
    for cov_lbl, cov_grp in [
        ('без ковариат (чистая разнородность)', set()),
        ('+ язык A/B', {'2b_lang'}),
        ('+ раздел', {'2a_sec'}),
        ('+ писец', {'2c_hand'}),
        ('+ вся метаинформация (2)', {'2_meta'}),
        ('+ язык A/B и (y * язык)', {'2b_lang', 'ix_lang'}),
        ('+ раздел и (y * раздел)', {'2a_sec', 'ix_sec'}),
        ('+ позиция в строке и абзаце (3)', {'3_pos'}),
        ('+ два знака слева (4)', {'4_prev2'}),
        ('+ само предыдущее слово (5)', {'5_prevw'}),
        ('+ следующее слово и 1-й знак (6)', {'6_nextw'}),
        ('+ инерция (8)', {'8_inertia'}),
        ('+ весь контекст (2+3+4+5+6+8)', {'2_meta', '3_pos', '4_prev2', '5_prevw', '6_nextw', '8_inertia'}),
        ('+ весь контекст + (y * раздел)', {'2_meta', '3_pos', '4_prev2', '5_prevw', '6_nextw', '8_inertia', 'ix_sec'}),
    ]:
        or_c, q_c, df_c, pv_c = covariate_adjusted_Q(recs, words36, enc, cov_grp, cov_lam=1.0)
        or_str = f"{'—':>8s}" if (cov_grp & shift_covs) else f"×{or_c:6.2f}"
        print(f"  {cov_lbl:46s}{or_str:>8s}{q_c:9.2f}{pv_c:10.4g}")

    # 5c. Removing qol / qol- from Cochran Q
    print("\n  б) Роль группы qol- в разнородности Q:")
    for drop_lbl, cond_keep in [
        ('все 36 слов', lambda b: True),
        ('без qol (35 слов)', lambda b: b != 'ol'),
        ('без всех qol- (ol, oly, olchedy; 33 слова)', lambda b: not b.startswith('ol')),
    ]:
        sub_l = [(b, x, se) for b, x, se in lors if cond_keep(b)]
        ws_l = [1.0 / (se * se) for _, _, se in sub_l]
        m_l = sum(x * wi for (_, x, _), wi in zip(sub_l, ws_l)) / sum(ws_l)
        Q_l = sum(wi * (x - m_l) ** 2 for (_, x, _), wi in zip(sub_l, ws_l))
        df_l = len(sub_l) - 1
        print(f"    {drop_lbl:45s}: OR ×{math.exp(m_l):.2f}, Q={Q_l:.2f}, df={df_l}, p={chi2_sf(Q_l, df_l):.4g}")

    # 5d. Weighted OLS meta-regression of the 36 log-ORs on word properties (candidates 1 & 7)
    word_share_B = {}
    word_share_balneo = {}
    word_freq = Counter()
    word_lang_cnt = defaultdict(Counter)
    word_sec_cnt = defaultdict(Counter)
    for r in recs:
        word_freq[r['base']] += 1
        word_lang_cnt[r['base']][r['lang']] += 1
        word_sec_cnt[r['base']][r['section']] += 1
    for b in words36:
        ab = word_lang_cnt[b]['A'] + word_lang_cnt[b]['B']
        word_share_B[b] = word_lang_cnt[b]['B'] / ab if ab else 0.5
        word_share_balneo[b] = word_sec_cnt[b]['B'] / word_freq[b]

    print(f"\n  в) Мета-регрессия силы эффекта (-y log-OR по 36 словам, исходная Q = {Q0:.2f}, df = {df0}):")
    meta_specs = [
        ('только is_ol (начинается на ol-)', ['const', 'is_ol'],
         lambda b: [1.0, 1.0 if b.startswith('ol') else 0.0]),
        ('только знак после o- (l / t / др. против k)', ['const', 'ao=l', 'ao=t', 'ao=other'],
         lambda b: [1.0, 1.0 if after_o_sign(b) == 'l' else 0.0, 1.0 if after_o_sign(b) == 't' else 0.0,
                    1.0 if after_o_sign(b) not in ('k', 'l', 't') else 0.0]),
        ('только длина основы len(b)', ['const', 'len'],
         lambda b: [1.0, float(len(b))]),
        ('только log(частота слова)', ['const', 'log_freq'],
         lambda b: [1.0, math.log(word_freq[b])]),
        ('только доля слова в языке B', ['const', 'share_B'],
         lambda b: [1.0, word_share_B[b]]),
        ('только доля слова в купальнях (раздел B)', ['const', 'share_balneo'],
         lambda b: [1.0, word_share_balneo[b]]),
        ('is_ol + доля в купальнях (раздел B)', ['const', 'is_ol', 'share_balneo'],
         lambda b: [1.0, 1.0 if b.startswith('ol') else 0.0, word_share_balneo[b]]),
        ('только концовка -y основы', ['const', 'ends_y'],
         lambda b: [1.0, 1.0 if b[-1] == 'y' else 0.0]),
        ('is_ol + len(b)', ['const', 'is_ol', 'len'],
         lambda b: [1.0, 1.0 if b.startswith('ol') else 0.0, float(len(b))]),
        ('знак после o- + len + log_freq + share_B + ends_y',
         ['const', 'ao=l', 'ao=t', 'ao=other', 'len', 'log_freq', 'share_B', 'ends_y'],
         lambda b: [1.0, 1.0 if after_o_sign(b) == 'l' else 0.0, 1.0 if after_o_sign(b) == 't' else 0.0,
                    1.0 if after_o_sign(b) not in ('k', 'l', 't') else 0.0,
                    float(len(b)), math.log(word_freq[b]), word_share_B[b], 1.0 if b[-1] == 'y' else 0.0]),
    ]
    for m_lbl, f_nms, xb in meta_specs:
        qr, dfr, pvr, beta, ses = wls_meta_regression(lors, recs, f_nms, xb)
        expl = (Q0 - qr) / Q0
        coef_s = ", ".join(f"{n}={v:+.2f}±{s:.2f}" for n, v, s in zip(f_nms[1:], beta[1:], ses[1:]))
        print(f"    {m_lbl:50s}: Q_ост={qr:5.2f} (df={dfr:2d}, p={pvr:.4g}), снято {expl:5.1%} | {coef_s}")

    # 5e. Out-of-sample check of interaction terms on odd pages
    print("\n  г) Вневыборочная проверка взаимодействий на нечётных страницах (прирост к опорной модели):")
    bw_res = main_res['базовая + свободный коэфф. слова (62)']
    all_only_res = main_res['все 8 кандидатов вместе']
    aw_res = main_res['все 8 кандидатов + свободный коэфф. слова']
    all_grp = {'base', '1_freq', '2_meta', '3_pos', '4_prev2', '5_prevw', '6_nextw', '7_morph', '8_inertia'}
    ix_tests = [
        ('base + word_id + (y * is_ol)', {'base', 'word_id', 'ix_ol'}, bw_res, bw_res['lam']),
        ('base + word_id + (y * after_o)', {'base', 'word_id', 'ix_ao'}, bw_res, bw_res['lam']),
        ('base + word_id + (y * len)', {'base', 'word_id', 'ix_len'}, bw_res, bw_res['lam']),
        ('base + word_id + (y * freq)', {'base', 'word_id', 'ix_freq'}, bw_res, bw_res['lam']),
        ('base + word_id + (y * lang)', {'base', 'word_id', 'ix_lang'}, bw_res, bw_res['lam']),
        ('base + word_id + (y * section)', {'base', 'word_id', 'ix_sec'}, bw_res, bw_res['lam']),
        ('base + word_id + (y * word_id)', {'base', 'word_id', 'ix_wid'}, bw_res, bw_res['lam']),
        ('all + (y * section)  [к all]', all_grp | {'ix_sec'}, all_only_res, all_only_res['lam']),
        ('all + word_id + (y * section)', all_grp | {'word_id', 'ix_sec'}, aw_res, aw_res['lam']),
        ('all + word_id + (y * is_ol + y * lang)', all_grp | {'word_id', 'ix_ol', 'ix_lang'}, aw_res, aw_res['lam']),
        ('all + word_id + (y * word_id)', all_grp | {'word_id', 'ix_wid'}, aw_res, aw_res['lam']),
    ]
    for lbl_ix, grp_ix, ref_res, ref_lam in ix_tests:
        res_ix = select_lambda_and_eval(enc, train_recs, test_recs, grp_ix, even_order, None, fixed_lam=ref_lam)
        dll = ref_res['ll'] - res_ix['ll']
        lo, hi = bootstrap_delta_ci(res_ix['probs'], ref_res['probs'], test_recs, seed=100, reps=500)
        print(f"    {lbl_ix:44s}: ll={res_ix['ll']:.4f}, Δll={dll:+.4f} [{lo:+.4f}; {hi:+.4f}] (lam={res_ix['lam']:.1f})")

    # 6. Known-answer check on synthetic manuscript (0.64 / 0.24)
    print("\n=== 6. Проверка на известном ответе (синтетика: 0,64 после -y и в начале строки, 0,24 иначе) ===")
    L_syn = make_synthetic(L, all_twin_bases, seed=42)
    _, _, _, _, _, syn_res, _, _, _, _, _ = run_suite(L_syn, even_pages, even_order, base62, "Синтетика (зерно 42)", is_synthetic=True)

    # Brief check of second seed=43 (reuse lambda from seed 42)
    L_syn2 = make_synthetic(L, all_twin_bases, seed=43)
    recs2, sec_wc2 = extract_records(L_syn2, set(base62), even_pages)
    tr2 = [r for r in recs2 if r['is_even']]
    te2 = [r for r in recs2 if not r['is_even']]
    enc2 = FeatureEncoder(tr2, sec_wc2)
    b2 = select_lambda_and_eval(enc2, tr2, te2, {'base'}, even_order, None, fixed_lam=0.1)
    all2 = select_lambda_and_eval(
        enc2, tr2, te2, all_grp, even_order, None,
        fixed_lam=syn_res['все 8 кандидатов вместе']['lam'],
    )
    lo2, hi2 = bootstrap_delta_ci(all2['probs'], b2['probs'], te2, seed=100, reps=500)
    _, or2, q2, df2, pv2 = compute_heterogeneity(recs2)
    print(f"  Второе зерно (43): base ll={b2['ll']:.4f}, all ll={all2['ll']:.4f} "
          f"(Δll={b2['ll'] - all2['ll']:+.4f} [{lo2:+.4f}; {hi2:+.4f}]); OR ×{or2:.2f}, Q={q2:.2f} (df={df2}, p={pv2:.4g})")


if __name__ == '__main__':
    main()
