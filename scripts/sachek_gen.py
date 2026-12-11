"""Section 112, step 1. Text from the SachekDenis/voynich-fingerprint generator (commit a6d7558, MIT).

This is the only script of the project that runs the author's code. It reads nothing of ours. The repository sits
in data/sachek/repo (not in git). Its data/IT2a-n.txt is a copy of our data/IT2a-n.txt (the author's code fits all
parameters from that file every time: train = paragraphs on even-numbered leaves, body text only).
The model is built exactly as freeze_and_verify.build(CONFIG). Parameters come from frozen/FROZEN_CONFIG.json, and
nothing is written into the repository. ArtGenerator.document() is then called with the frozen parameters passed
explicitly (the defaults of document() are not the frozen ones), the author's seeds 7, 21, 44, and
N_PARAS paragraphs. That is more than enough for 34,857 words; section 112 cuts at 34,857.
The second set has the same model and seeds but p_pair = 0, so the generator never takes the word that really
followed the previous word in the training text. It is for description only and is not part of the rule.
Output: data/sachek/gen_s{seed}.txt and gen_nopair_s{seed}.txt. Each file has a line '#p' before every paragraph,
then one generator line per row with words separated by spaces. The SHA256 of each file is printed.
usage: python3 -I scripts/sachek_gen.py"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, 'data', 'sachek', 'repo')
OUT = os.path.join(ROOT, 'data', 'sachek')
SEEDS = (7, 21, 44)
N_PARAS = 1000

sys.path.append(os.path.join(REPO, 'analysis'))  # at the end: the standard library comes first


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main():
    import freeze_and_verify as FV
    cfg = json.load(open(os.path.join(REPO, 'frozen', 'FROZEN_CONFIG.json'), encoding='utf-8'))
    assert {k: v for k, v in cfg.items() if k != 'split'} == {k: v for k, v in FV.CONFIG.items() if k != 'split'}
    print(f'IT2a в репозитории автора: {sha(os.path.join(REPO, "data", "IT2a-n.txt"))}')
    print(f'IT2a проекта:              {sha(os.path.join(ROOT, "data", "IT2a-n.txt"))}')
    g, _, real2 = FV.build(cfg)
    print(f'модель построена: доля виселицы в начале строки {g.line_gallows_p:.4f}; '
          f'отложенный текст {real2["paras"]} абзацев, {real2["lines"]} строк')
    for tag, p_pair in (('gen', cfg['p_pair']), ('gen_nopair', 0.0)):
        for s in SEEDS:
            doc = g.document(n_paragraphs=N_PARAS, seed=s, p_copy=cfg['p_copy'], recency_alpha=cfg['recency_alpha'],
                             recency_window=cfg['recency_window'], buffer_size=cfg['buffer_size'],
                             cross_onset=cfg['cross_onset'], use_onset=cfg['use_onset'],
                             gallows_scale=cfg['gallows_scale'], p_repeat=cfg['p_repeat'], p_pair=p_pair,
                             copy_decay=cfg['copy_decay'], line_fit=cfg['line_fit'])
            path = os.path.join(OUT, f'{tag}_s{s}.txt')
            with open(path, 'w', encoding='utf-8') as f:
                for para in doc:
                    f.write('#p\n')
                    for ln in para:
                        f.write(' '.join(ln) + '\n')
            n_w = sum(len(ln) for p in doc for ln in p)
            n_l = sum(len(p) for p in doc)
            print(f'{os.path.basename(path):22s} p_pair {p_pair:.2f}: абзацев {len(doc)}, строк {n_l}, слов {n_w}; '
                  f'SHA256 {sha(path)}')


if __name__ == '__main__':
    main()
