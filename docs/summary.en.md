# The Voynich manuscript: a short summary (sections 1–92)

This page sums up the tests in a few pages. The full record, with the rules written down before each run and all the numbers, is in [findings.md](findings.md) (in Russian). Earlier work by others is in [history.md](history.md), and how the pre-run expectations turned out is in [expectations.md](expectations.md). Transcription: ZL (EVA), paragraph text, 34,857 words.

## What the manuscript is not

| Explanation | Why it fails | Sections |
|---|---|---|
| Simple letter substitution (Latin, Russian, Old Czech, Cyrillic in Latin letters) | sign and word distributions do not match | 1–7 |
| Ciphers with a changing alphabet (Alberti, Trithemius, Vigenère, running key, rotor machine), one-time pad | a cipher makes text less predictable: h2 3.7–4.6 bits against 2.11 for the manuscript | 60 |
| The natural languages tested, in the segmentations tested: words, syllables, morphemes (Latin, Italian, Turkish, Finnish) | none of these segmentations gives vocabulary, h2, word length and the junction at once; other languages and segmentations are untested | 19, 25b |
| Anagrams, writing without vowels, abbreviations, Rugg's grille | every tested version fails | 24, 30c |
| Self-copying ("copy a recent word and change one sign") | gives neither the hapaxes, nor the junction, nor the clustering by page | 17, 23 |
| Timm's generator, including with added rules | without rules: no junction and no line edges; with rules: two thirds of the junction, but a poorer vocabulary | 26, 38, 56 |
| The Naibbe cipher (2025) | gives h2, but not the junction, the line edges or the bifolium | 55, 57b |
| Roman numerals, Cheshire's proposal | give one or two properties out of many | 13, 15 |
| A philosophical language after Wilkins | gives words one sign apart, but not the junction or the vocabulary | 66 |
| A text written letter by letter (letter → group of signs), with or without a scribal rule on top | at the manuscript's h2 and word length a word holds at most 14.2 bits, while the ten languages tested cost 15.6–27 bits per word as whole words; letter-by-letter writing only adds bits, and dropping vowels removes them together with the vocabulary | 92 |

"Is not" means that the tested version does not produce the numbers named in advance. A more flexible version of any explanation remains possible.

## Five properties any explanation must produce

The weights come from the unified score of section 63: how much each property improves the prediction of the next word (decibans per word, 95 % interval over pages). Together they add +1.17 dB per word. These are the weights of our model: they hardly depend on the order of the steps, but an independent simplified model (section 68) gives the junction 66–74 % and the line edges nothing. The ranking (the junction first, the page's vocabulary second) holds in both.

1. **The junction between words**: 51 % of the weight (+0.60 dB). A word's ending sets the start of the next word (`-y` → `qo-`, `-o` → gallows). The link is concentrated in pairs with frequent endings: according to Rozanova & Temerev (2026), nearly half of it is the single pair `y` → `q`. The link breaks at the end of a line, as in most verse (44–45, 64, 83).
2. **The page's vocabulary**: 21 % (+0.25). The frequency of families of similar words swings from page to page more than in prose (28, 30b).
3. **The bifolium**: 14 % (+0.16; +0.12 beyond the control). The two halves of one sheet of parchment share vocabulary, the present opening does not (32g, 33–36); Layfield and Davis (2026) and Dominik (2026) showed this before us. Pairs on the same side of the sheet are linked no more strongly than pairs on different sides (33). The link holds within one hand and one language, and plant drawings do not explain it (34–35).
4. **Line edges**: 8 % (+0.10). Both edges are marked: the start by `y-`/`d-` and an extra sign before `ch`/`sh`, the end by `-m`. None of 118 manuscripts of the period (German, Latin, Italian, French) marks both edges (46, 49, 53, 58b).
5. **Editing a recent word**: 5 % (+0.06). Neighbours that differ in one sign are more frequent than in languages, mostly in language A (28–29).

Beyond these five, the predictors we used find almost nothing more between words: +0.11 dB per word, 8–11 times less than in Latin, Italian and German (65). That is a limit of these predictors, not proof that nothing else is there.

## The junction: what we know about it

The manuscript's junction (0.18 bits) is 4–5 times stronger than in Latin and German prose. Independent code working from the raw files has repeated this number twice: 0.1811 (68) and 0.181 (79). Its strength, though, is not exceptional. Languages that write the link between neighbouring words reach it or exceed it: Sanskrit with sandhi 0.79 bits, the Quran with assimilation marked 0.42, the Iliad 0.32, Scottish Gaelic, Welsh and Irish 0.14–0.23, the Torah 0.14 (64, 83). Where the same text exists without the junction marks, it is the writing that raises the junction: the Quran goes from 0.19 to 0.42, and the Celtic texts lose 0.05–0.10 when the mutations are undone (83). The exception is Pali verse, at 0.02 bits. As in the manuscript, in five of six verse traditions tested (Sanskrit, the pointed Torah, Welsh verse, Dante, the Iliad) the junction breaks at the end of the verse line, and in the Quran at the end of the ayah; in prose cut into arbitrary lines it does not. Pali verse does not break it (ratio 0.43), but its junction is almost zero (64, 83).

This section used to say that the manuscript's junction differs in shape: 80 % of the link sits in 15 end → start pairs, against 29–91 in the languages, so the manuscript has a short table where a language's sound rule touches many pairs. **That did not hold up** (73). The number 15 is correct (two independent recomputations repeated it, 68 and 70), but the measure does not count the pairs of a rule: it shows a planted 29-pair rule as 13, and a text with no junction at all as 46. It mixes the strength of the junction, the frequencies of word endings and the width of the rule. A second measure (74) counted special end → start cells by BIC and recovered the size of the first planted rules: 38–44 in the manuscript, 58–113 in languages that write the junction. It did not hold up either. With intervals the manuscript does not differ from Welsh verse (76). On rules that create special forms of a word's end or start it is off by a factor of 0 to 6 (78). On an independent set of planted rules it does not recover rule size, not even as a lower bound: a 100-cell rule gives K from 38 to 138 depending on its strength (80). **We could not measure how many pairs the junction rule touches**, and this summary makes no claim about its width.

## What is confirmed, what is added, where we disagree

Earlier work was searched twice, most recently on 6 December 2026 (section 67, reports G9 and A11; the lists are in history.md). Only sources whose quotes were checked against the text itself are named below. On the voynich.ninja forum the replies were read in the five main threads, not in all; the full texts in *Cryptologia* and the Zenodo archives were not read, so "nobody has done this" cannot be claimed.

**Confirms published work:**
- the bifolium is linked more strongly than the opening: Layfield and Davis (*Digital Medievalist* 19, 2026, LSA), Dominik (Zenodo, 2026: the partner page comes first in 33 of 54 queries); quires 13 and 20 were written sheet by sheet: `dashstofsk` (voynich.ninja, 2026);
- both line edges have their own forms in the manuscript itself: Currier (1976), Timm (2014), `tavie` (voynich.ninja, 2024: for all three scribes `y`, `d`, `s` at the line start, `-m` at the line end);
- the junction is strong, and its main pair is `y` → `q`: Smith and Ponzi (2019), Parisel (2026; his "0.181 bits in A, 0.165 in B" does not come out of his own code and data: the junction net of shuffling is 0.07–0.10 bits in A and 0.17–0.24 in B, section 90), Rozanova and Temerev (2026: nearly half of the junction is the single pair `y` → `q`);
- the junction breaks at the end of a line: Zhang and Sheng (2026);
- in the bathing section and the star recipes words in `qo-` and in `ch-`/`sh-` alternate in runs: runs of four or more are 2.5–2.9 times more common than after shuffling, weaker in the herbal: academia.edu report 180128705 (2026; our section 81);
- all models can be measured on one scale, the prediction of held-out pages in bits per word (Schwartz, 2026).

**Found in no earlier work:**
- the bifolium link within one hand and one language, in herbal A, not explained by the drawings (34–35); Davis writes on the forum that she found no such link in the herbal section;
- the frequency of word families changes, not the spelling within a family, unlike German scribes of 1400–1450 (36, 39);
- both edges at once are marked in none of 118 manuscripts of the period, 34 of them German (48–49, 53, 58b); the edges taken one at a time were also compared with 50 CATMuS books on artwaste.land (2026);
- there is no rhyme at line ends (50);
- a ladder of the five properties with weights, and the +0.11 dB left above it (63, 65);
- the junction breaking in five of six verse traditions and at the Quranic ayah, but not in prose cut into lines (64, 83);
- a philosophical language on the same measures (66);
- a test of pharma labels against pharma–herbal plant pairs that others matched from the drawings: none of 23 labels occurs on the herbal page with its plant (0 against 0.66 expected), and 15 of the 23 do not occur in herbal text at all (89).

**Disagreements:**
- `dashstofsk` (voynich.ninja, thread 6308, 17 November 2026): in language B the inner side of the sheet is linked more strongly than the outer side (5–6 pairs per quire, no significance test; weaker in language A, by his account). Our test (69) points the same way: in language B +0.18 [−0.01…+0.28], but under the pre-registered rule it does not count: with 16 pairs an effect of this size is not detected even when planted; in language A there is no answer. An independent recheck with a different bootstrap (over leaves, without strata) gives +0.25 [+0.04…+0.50], above zero (79).
- Schwartz (2026): the words at line edges are distinct words, not ordinary words with a sign added; we read the initial `y`-/`d`- as an addition (46).
- Davis (thread 5131, 2025): no bifolium link in the herbal section; we find one within herbal A (34), though with a different measure.
- A report on academia.edu (Babel Intelligent, November 2026) states that the two halves of a bifolium are no more similar than other pages (p = 0.60), but this is a single line with no method described, on one transcription; it disagrees with our sections 33–34 and with Layfield & Davis, and cannot be checked (section 67b).
- Parisel (2026): no generator gives all four of his signatures at once. Of our texts 11 of 44 do (Timm's full table, the section 21 generator, Naibbe choosing by the previous word) once the third signature is repaired: as published it does not see word order. The shuffled manuscript and random strings pass it, and language A, measured the way his generators were, fails its own threshold (90).
- The same report: the form `o[tk]…al` in 12.7 % of zodiac nymph labels and in no star label (p = 4·10⁻⁵). Our code did not reproduce this on two transcriptions: 4.8–5.0 % against 1.3 %, p = 0.13–0.14 (71). What did hold is that the form is more common in zodiac labels than in running text (5 % against 1 %).
- The same report: a word's class (`qo-` or `ch-`/`sh-`) also depends on the word two places back (about 0.004 bits). We find an excess of the same size, but it disappears once triples with identical or similar neighbours are removed (81). The alternating runs remain, and the junction does not explain them: against a null that keeps every cell of the junction table there are 1.7–1.8 times as many runs, on both transcriptions (84). Whether this belongs to the sections, as the authors say, or to language B, our data do not decide.

## Open questions

- What mechanism gives the manuscript's junction together with a rich vocabulary? No generator, cipher or language has yet given both (57a, 58a, 64). Parisel's four signatures do not narrow this: 11 of our texts give all four, none gives the manuscript's vocabulary (90). The question now has a number: at the manuscript's h2 and word length a word holds at most 14.2 bits, while the rich vocabulary of a living language costs 15.6–27 bits per word (92).
- How many end → start pairs does the manuscript's junction rule touch, and is it narrower than in languages that write the junction? Two measures in a row failed on planted rules (73, 78, 80), and so did a corrected one: it counts rules that occupy part of the table correctly, but not a rule that touches almost every row, which is the manuscript's case (82).
- Where do the alternating runs of `qo-` and `ch-`/`sh-` in the bathing and star sections come from? The junction does not explain them (84). Whether they come from lines dominated by one class or from word order within the line is open: the null that keeps line composition did not converge.
- Why are both edges of the line marked? No verse, prose or list of the period works this way (49, 53, 58b).
- What holds the vocabulary to the bifolium, if not the drawings: one writing session, one source, one subject (32–36)? And is the inner side of the sheet linked more strongly than the outer side? In language B it looks so, but there are too few pairs (69). The Layfield & Davis sheet order of quire 20 holds on the 29 frequent words their fit never saw: it is the best of 720 by our measure too, with the same five junctions. In quire 13 it does not hold (rank 0.82). Under the rule written for both quires together the order is not confirmed; quire 20 needs a test of its own (91).
- What does the predictor of section 65 know about the first word of a line? Half of the residual between words (+0.09 dB per word after three new ladder steps) sits on the first word of the line, and it is not the first sign, not the line-start form and not the first line of a paragraph: the first line of a paragraph shows nothing special between words under any marking, including one taken from the page layout alone (86).
- A short scribal rule on top of verse (A13, without the K measure) gives the junction, its break at the line and the manuscript's vocabulary size, but not an h2 one bit lower, words 0.8 signs longer, or line-start forms (85). Letter-by-letter writing on top of it will not fix this: it only adds bits per word, and Dante already has 3.3 more than the manuscript. The rule's junction does survive the table in either order of layers (92). A writing unit larger than the letter is needed: a syllable, a morpheme or a word.
- What triggers the line rules? Across a drawing in the middle of a line the junction almost vanishes (19 % of its strength, near the line break at 12 %), while the edge forms appear only partly (start 44 %, end 21 % of the way to the line edge); by the pre-registered rule the junction is undecided and the forms partial (87).
- Is the edge sign added to an ordinary word, or are edge words a lexicon of their own? A model of the exact spelling on new stems does not tell: it also calls a lexicon with the same spelling a transformation (88). Frequencies do tell. A form's frequency at the line start follows its stem's frequency mid-line (z = +4.46), and a lexicon with the same spelling shows no such link. So it is not a lexicon of its own. But the second word of the line shows the same link (88b). It is a property of the whole vocabulary (`okedy` / `qokedy`), not a special edge rule. Frequencies cannot separate "a rule at the edge" from "choosing ready-made family members at the edge".
- What are the labels? A label occurs neither on its own page (14, 62) nor on the herbal page with the same plant (89); pharma labels and herbal text are written in nearly separate words. The test would have seen a label on its page in at least 5 of 23 pairs; fewer it cannot exclude. Six of the nine most reliable pairs (f101, f102r) have no label.

## How to reproduce

All scripts use only the Python standard library. Run them as `python3 -I scripts/<name>.py --real`; the known-answer test is `--selftest`. Randomness is seeded, so two runs give identical output. Third-party texts are downloaded by `scripts/fetch_*.sh` and are not in the repository. The command list is in the [README](../README.md). The main numbers of the first parts (section 25a), of sections 33–48 (59b), 49–56 (57d), 63–65 (`recheck/recheck_63_65.py`, section 68), 64–66 (`recheck/recheck_64_66.py`) the 52 Sanskrit pairs (`recheck/recheck_64_sanskrit.py`, section 70) and sections 60–62, 69, 71, 73–74 (`recheck/recheck_60_74.py`, section 79) were recomputed by independent code that imports nothing from `scripts/`.
