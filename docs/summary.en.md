# The Voynich manuscript: a short summary (sections 1–66)

This page sums up 66 tests in a few pages. The full record, with the rules written down before each run and all the numbers, is in [findings.md](findings.md) (in Russian). Earlier work by others is in [history.md](history.md), and how the pre-run expectations turned out is in [expectations.md](expectations.md). Transcription: ZL (EVA), paragraph text, 34,857 words.

## What the manuscript is not

| Explanation | Why it fails | Sections |
|---|---|---|
| Simple letter substitution (Latin, Russian, Old Czech, Cyrillic in Latin letters) | sign and word distributions do not match | 1–7 |
| Ciphers with a changing alphabet (Alberti, Trithemius, Vigenère, running key, rotor machine), one-time pad | a cipher makes text less predictable: h2 3.7–4.6 bits against 2.11 for the manuscript | 60 |
| A natural language cut any way: words, syllables, morphemes (Latin, Italian, Turkish, Finnish) | no cut gives vocabulary, h2, word length and the junction at once | 19, 25b |
| Anagrams, writing without vowels, abbreviations, Rugg's grille | every tested version fails | 24, 30c |
| Self-copying ("copy a recent word and change one sign") | gives neither the hapaxes, nor the junction, nor the clustering by page | 17, 23 |
| Timm's generator, including with added rules | without rules: no junction and no line edges; with rules: two thirds of the junction, but a poorer vocabulary | 26, 38, 56 |
| The Naibbe cipher (2025) | gives h2, but not the junction, the line edges or the bifolium | 55, 57b |
| Roman numerals, Cheshire's proposal | give one or two properties out of many | 13, 15 |
| A philosophical language after Wilkins | gives words one sign apart, but not the junction or the vocabulary | 66 |

"Is not" means that the tested version does not produce the numbers named in advance. A more flexible version of any explanation remains possible.

## Five properties any explanation must produce

The weights come from the unified score of section 63: how much each property improves the prediction of the next word (decibans per word, 95 % interval over pages). Together they add +1.17 dB per word.

1. **The junction between words**: 51 % of the weight (+0.60 dB). A word's ending sets the start of the next word (`-y` → `qo-`, `-o` → gallows). 80 % of the link sits in 15 end → start pairs (57e, 64). The link breaks at the end of a line, as in verse (44–45, 64).
2. **The page's vocabulary**: 21 % (+0.25). The frequency of families of similar words swings from page to page more than in prose (28, 30b).
3. **The bifolium**: 14 % (+0.16; +0.12 beyond the control). The two halves of one sheet of parchment share vocabulary, the present opening does not (32g, 33–36). Plant drawings do not explain it (34–35).
4. **Line edges**: 8 % (+0.10). Both edges are marked: the start by `y-`/`d-` and an extra sign before `ch`/`sh`, the end by `-m`. None of 118 manuscripts of the period (German, Latin, Italian, French) marks both edges (46, 49, 53, 58b).
5. **Editing a recent word**: 5 % (+0.06). Neighbours that differ in one sign are more frequent than in languages, mostly in language A (28–29).

Beyond these five, almost nothing is left between words: +0.11 dB per word, 8–11 times less than in Latin, Italian and German (65).

## The junction: what is special about it

The manuscript's junction (0.18 bits) is 4–5 times stronger than in Latin and German prose. Its strength, though, is not exceptional. Languages that write the link between neighbouring words reach it or exceed it: Sanskrit with sandhi 0.79 bits, Welsh and Irish 0.14–0.15 (64). What is exceptional is its shape. In the manuscript the link is concentrated in 15 pairs; in every language tested it is spread over 29–91 pairs. A sound rule of a language touches many pairs; the manuscript has a short table.

## What seems new here

The lists of earlier work are in history.md. They come with a caveat: the forums were not read in full, so "nobody has done this" cannot be claimed. We found no work that tested the following:
- a vocabulary link across the bifolium, the same on both sides of the opened sheet, within one hand and one language, not explained by the drawings (33–36);
- that the frequency of whole word families changes, not the spelling within a family, unlike German scribes of 1400–1450 (36, 39);
- the line-start and line-end forms as forms of the edge only, and the marking of both edges, found in none of 118 manuscripts of the period (46, 49, 53, 58b);
- rhyme at line ends: there is none (50);
- a unified score of all properties in decibans, with weights (63);
- a comparison of the junction with languages where it is written: as strong as theirs, but not with as many pairs (64);
- what remains beyond all named properties (65), and a philosophical language tested on the same measures (66).

The table of combinations across a space has been known since 2019 (Smith and Ponzi), and the junction breaking at the line since 2026 (Zhang and Sheng); here both are repeated and extended (57c).

## Open questions

- What mechanism gives a junction of 15 pairs together with a rich vocabulary? No generator, cipher or language has yet given both (57a, 58a, 64).
- Why are both edges of the line marked? No verse, prose or list of the period works this way (49, 53, 58b).
- What holds the vocabulary to the bifolium, if not the drawings: one writing session, one source, one subject (32–36)?
- What does the predictor of section 65 know about the first word of a line and the first line of a paragraph that the unified score does not?

## How to reproduce

All scripts use only the Python standard library. Run them as `python3 -I scripts/<name>.py --real`; the known-answer test is `--selftest`. Randomness is seeded, so two runs give identical output. Third-party texts are downloaded by `scripts/fetch_*.sh` and are not in the repository. The command list is in the [README](../README.md). The main numbers of the first parts (section 25a), of sections 33–48 (59b), 49–56 (57d) and 64–66 (`recheck/recheck_64_66.py`) were recomputed by independent code that imports nothing from `scripts/`.
