# The Voynich manuscript: a short summary (sections 1–74)

This page sums up 74 tests in a few pages. The full record, with the rules written down before each run and all the numbers, is in [findings.md](findings.md) (in Russian). Earlier work by others is in [history.md](history.md), and how the pre-run expectations turned out is in [expectations.md](expectations.md). Transcription: ZL (EVA), paragraph text, 34,857 words.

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

The weights come from the unified score of section 63: how much each property improves the prediction of the next word (decibans per word, 95 % interval over pages). Together they add +1.17 dB per word. These are the weights of our model: they hardly depend on the order of the steps, but an independent simplified model (section 68) gives the junction 66–74 % and the line edges nothing. The ranking (the junction first, the page's vocabulary second) holds in both.

1. **The junction between words**: 51 % of the weight (+0.60 dB). A word's ending sets the start of the next word (`-y` → `qo-`, `-o` → gallows). The link is concentrated in pairs with frequent endings: according to Rozanova & Temerev (2026), nearly half of it is the single pair `y` → `q`. The link breaks at the end of a line, as in verse (44–45, 64).
2. **The page's vocabulary**: 21 % (+0.25). The frequency of families of similar words swings from page to page more than in prose (28, 30b).
3. **The bifolium**: 14 % (+0.16; +0.12 beyond the control). The two halves of one sheet of parchment share vocabulary, the present opening does not (32g, 33–36); Layfield and Davis (2026) and Dominik (2026) showed this before us. Pairs on the same side of the sheet are linked no more strongly than pairs on different sides (33). The link holds within one hand and one language, and plant drawings do not explain it (34–35).
4. **Line edges**: 8 % (+0.10). Both edges are marked: the start by `y-`/`d-` and an extra sign before `ch`/`sh`, the end by `-m`. None of 118 manuscripts of the period (German, Latin, Italian, French) marks both edges (46, 49, 53, 58b).
5. **Editing a recent word**: 5 % (+0.06). Neighbours that differ in one sign are more frequent than in languages, mostly in language A (28–29).

Beyond these five, almost nothing is left between words: +0.11 dB per word, 8–11 times less than in Latin, Italian and German (65).

## The junction: what we know about it

The manuscript's junction (0.18 bits) is 4–5 times stronger than in Latin and German prose. Its strength, though, is not exceptional. Languages that write the link between neighbouring words reach it or exceed it: Sanskrit with sandhi 0.79 bits, Welsh and Irish 0.14–0.15 (64). As in the manuscript, in all four verse traditions tested (Sanskrit, the pointed Torah, Welsh verse, Dante) the junction breaks at the end of the verse line, and in prose cut into arbitrary lines it does not (64).

This section used to say that the manuscript's junction differs in shape: 80 % of the link sits in 15 end → start pairs, against 29–91 in the languages, so the manuscript has a short table where a language's sound rule touches many pairs. **That did not hold up** (73). The number 15 is correct (two independent recomputations repeated it, 68 and 70), but the measure does not count the pairs of a rule: it shows a planted 29-pair rule as 13, and a text with no junction at all as 46. It mixes the strength of the junction, the frequencies of word endings and the width of the rule. A measure that recovers the size of planted rules (74) gives a different picture. The manuscript's junction rule touches 38–44 end → start cells; the five languages that write the junction touch 58–113, and texts without such marks (Caesar, Dante, German prose, Sanskrit and the Torah without the marks) 37–55. In strength the manuscript's junction is like that of languages that write it; in width it is like ordinary word order. No text tested combines the two. By the pre-registered rule "the manuscript's rule is narrower" passed at the very edge (44 against a threshold of 45), and there is no independent recomputation yet.

## What is confirmed, what is added, where we disagree

Earlier work was searched twice, most recently on 6 December 2026 (section 67, reports G9 and A11; the lists are in history.md). Only sources whose quotes were checked against the text itself are named below. On the voynich.ninja forum the replies were read in the five main threads, not in all; the full texts in *Cryptologia* and the Zenodo archives were not read, so "nobody has done this" cannot be claimed.

**Confirms published work:**
- the bifolium is linked more strongly than the opening: Layfield and Davis (*Digital Medievalist* 19, 2026, LSA), Dominik (Zenodo, 2026: the partner page comes first in 33 of 54 queries); quires 13 and 20 were written sheet by sheet: `dashstofsk` (voynich.ninja, 2026);
- both line edges have their own forms in the manuscript itself: Currier (1976), Timm (2014), `tavie` (voynich.ninja, 2024: for all three scribes `y`, `d`, `s` at the line start, `-m` at the line end);
- the junction is strong, and its main pair is `y` → `q`: Smith and Ponzi (2019), Parisel (2026: 0.181 bits in A, 0.165 in B), Rozanova and Temerev (2026: nearly half of the junction is the single pair `y` → `q`);
- the junction breaks at the end of a line: Zhang and Sheng (2026);
- all models can be measured on one scale, the prediction of held-out pages in bits per word (Schwartz, 2026).

**Found in no earlier work:**
- the bifolium link within one hand and one language, in herbal A, not explained by the drawings (34–35); Davis writes on the forum that she found no such link in the herbal section;
- the frequency of word families changes, not the spelling within a family, unlike German scribes of 1400–1450 (36, 39);
- both edges at once are marked in none of 118 manuscripts of the period, 34 of them German (48–49, 53, 58b); the edges taken one at a time were also compared with 50 CATMuS books on artwaste.land (2026);
- there is no rhyme at line ends (50);
- a ladder of the five properties with weights, and the +0.11 dB left above it (63, 65);
- the junction breaking in four verse traditions but not in prose cut into lines (64); the width of the junction rule: 38–44 cells in the manuscript, as in texts without written junction marks, against 58–113 in languages with them (74; passed at the edge of the rule, not yet independently recomputed);
- a philosophical language on the same measures (66).

**Disagreements:**
- `dashstofsk` (voynich.ninja, thread 6308, 17 November 2026): in language B the inner side of the sheet is linked more strongly than the outer side (5–6 pairs per quire, no significance test; weaker in language A, by his account). Our test (69) points the same way: in language B +0.18 [−0.01…+0.28], but under the pre-registered rule it does not count: with 16 pairs an effect of this size is not detected even when planted; in language A there is no answer.
- Schwartz (2026): the words at line edges are distinct words, not ordinary words with a sign added; we read the initial `y`-/`d`- as an addition (46).
- Davis (thread 5131, 2025): no bifolium link in the herbal section; we find one within herbal A (34), though with a different measure.
- A report on academia.edu (Babel Intelligent, November 2026) states that the two halves of a bifolium are no more similar than other pages (p = 0.60), but this is a single line with no method described, on one transcription; it disagrees with our sections 33–34 and with Layfield & Davis, and cannot be checked (section 67b).
- The same report: the form `o[tk]…al` in 12.7 % of zodiac nymph labels and in no star label (p = 4·10⁻⁵). Our code did not reproduce this on two transcriptions: 4.8–5.0 % against 1.3 %, p = 0.13–0.14 (71). What did hold is that the form is more common in zodiac labels than in running text (5 % against 1 %).

## Open questions

- What mechanism gives the manuscript's junction together with a rich vocabulary? No generator, cipher or language has yet given both (57a, 58a, 64).
- Why is the manuscript's junction as strong as in languages that write it, but as narrow as word order without such marks (74)? What kind of system gives that combination?
- Why are both edges of the line marked? No verse, prose or list of the period works this way (49, 53, 58b).
- What holds the vocabulary to the bifolium, if not the drawings: one writing session, one source, one subject (32–36)? And is the inner side of the sheet linked more strongly than the outer side? In language B it looks so, but there are too few pairs (69).
- What does the predictor of section 65 know about the first word of a line and the first line of a paragraph that the unified score does not?

## How to reproduce

All scripts use only the Python standard library. Run them as `python3 -I scripts/<name>.py --real`; the known-answer test is `--selftest`. Randomness is seeded, so two runs give identical output. Third-party texts are downloaded by `scripts/fetch_*.sh` and are not in the repository. The command list is in the [README](../README.md). The main numbers of the first parts (section 25a), of sections 33–48 (59b), 49–56 (57d), 63–65 (`recheck/recheck_63_65.py`, section 68), 64–66 (`recheck/recheck_64_66.py`) and the 52 Sanskrit pairs (`recheck/recheck_64_sanskrit.py`, section 70) were recomputed by independent code that imports nothing from `scripts/`.
