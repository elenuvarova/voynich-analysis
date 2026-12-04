# Набор данных CATMuS Medieval (Clérice и др., ICDAR 2024)

## Общие сведения

CATMuS (Consistent Approaches to Transcribing ManuScripts) Medieval — крупный многоязычный датасет для обучения моделей распознавания рукописного текста (HTR) на средневековых рукописях. По данным страницы на Hugging Face, датасет охватывает **более 200 рукописей и инкунабул на 10 языках**, содержит **свыше 160 000 строк текста и 5 млн символов**, датируется VIII–XVI веками [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). В описании модели на Zenodo указано, что CATMuS Medieval — это модель Kraken, обученная на четырёх языках (по убыванию объёма): старо- и среднефранцузский, латынь, испанский (и другие языки Испании), итальянский; транскрипция строго графематическая, сокращения **не раскрываются** [Zenodo](https://zenodo.org/records/12743230).

Языки, представленные в датасете (согласно метаданным Hugging Face): Middle and Old French, Middle Dutch, Catalan, Spanish, Navarese, Italian, Venitian, Old English, Latin [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). Лицензия — CC-BY [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). Куратор — Thibault Clérice, финансирование: BnF Datalab, Biblissima+, DIM PAMIR [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).

Структура данных на Hugging Face: столбцы `text` (строка), `im` (изображение), `language`, `century`, `region`, `script_type`, `shelfmark`, `verse`, `genre`, `project`, `line_type`, `gen_split`. Разбиение на train/val/test через столбец `gen_split` даёт соотношение 90/5/5 по рукописям [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).

## Правила транскрипции CATMuS (дословные цитаты)

Согласно официальным руководствам CATMuS [catmus-guidelines.github.io](https://catmus-guidelines.github.io/):

**Сокращения:**
> "Abbreviations **MUST** be reproduced and **MUST NOT** be expanded in the transcription. Expanding abbreviations at the transcription stage—where automated tools lack contextual and linguistic information **MUST** be avoided, as it risks introducing inconsistencies and degrading model performance. We therefore consider that abbreviation expansion **SHOULD** be treated as a separate normalization task, performed after the transcription stage." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/abbreviations.html)

> "For medieval documents, [MUFI](https://mufi.info/q.php?p=mufi/home) characters MUST be preferred, along with Unicode's public domain characters." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/abbreviations.html)

**ſ/s, u/v, i/j:**
> "Alphabetic signs **MUST** be transcribed using the modern Latin alphabet." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

> "In **medieval documents**, since the use of these signs does not distinguish between vocalic and consonantal uses, ramist letters are purely allographic variations. Therefore, Ramist letters (`u`/`v`, `i`/`j`) **MUST** be transcribed as `i` and `u`, respectively." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

> "In **modern and contemporary documents**, the transcription **MUST** follow modern usage (e.g., `v` for consonantal, `u` for vocalic). In **printed sources**, the transcription **MUST** follow the printer's usage." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

Буква ſ (long s) явно упомянута как буква, которая «tended to disappear»; она не сохраняется в транскрипции CATMuS, поскольку алфавитные знаки должны транскрибироваться с использованием современного латинского алфавита — то есть ſ не отличается от s [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html).

**Заглавные буквы:**
> "Capital letters **MUST** be preserved." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

> "Small caps **MUST** be rendered as uppercase letters." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

> "Lowercase letters **MUST NOT** be normalized to uppercase." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

> "Drop capitals and decorated letters **MUST** be transcribed as uppercase. and MUST be considered as not a part of the same text line as the line they semantically belong to: they should be identified as drop capitals during the image segmentation phase." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/letters_numbers.html)

**Перенос слов на конце строки:**
> "Hyphenation **MUST** be transcribed whenever it appears in the source." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/segmentation.html)

> "A hyphenation symbol **MUST NOT** be added if it is not present in the source." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/segmentation.html)

> "The character "-" [U+002D] **MUST** be used to transcribe the hyphenation symbol, regardless of its form in the source. If the hyphenation symbol is repeated at the beginning of the next line, it **MUST** also be transcribed as "-" [U+002D]." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/segmentation.html)

**Пунктуация:**
> "Punctuation in the source **MUST** be transcribed exactly as it appears in the document and **MUST NOT** be normalized." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/punctuation.html)

> "Because the dot-based punctuation system displays a wide variety of shapes (simple dot, middle dot, punctus elevatus, double dot, colon, semicolon, etc.), and since their use frequently varies across scribes and manuscripts, the following simplification rules MUST be applied:
> - _Single dot_ **MUST** be transcribed as <.> [U+002E], regardless of its height or position.
> - _Double dots_ **MUST** be transcribed as <:> [U+003A]." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/punctuation.html)

> "At the end of a line, all hyphenation marks **MUST** be represented by the sign <-> [U+00AC]." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/punctuation.html) — *Примечание: здесь есть противоречие с разделом о сегментации, где указан U+002D; это расхождение между разделами руководства, требующее уточнения у авторов.*

**Графематическая vs графетическая транскрипция:**
> "To define our approach, we follow the definitions of graphemic transcription provided by Peter Robinson and Elisabeth Solopova — a transcription method that preserves the sequence of letters and abbreviations while reducing each form to its representation within an alphabetic system. [...] we rejected the idea of producing fully imitative transcriptions that capture every variation in the shape of alphabetic letters (e.g., different forms of a, d, e, r, s, etc.), as it would be impossible to establish general transcription guidelines for all medieval documents from the 10th to the 15th centuries. Pushing imitation too far would risk making transcription both impractical and unusable. For this reason, we chose to adopt the principles of graphemic transcription." [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/generalites.html)

**Таблица символов CATMuS** (выборочные примеры) [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/character_table.html):
- Abbreviation (Strikes): đ (U+0111), ħ (U+0127), ł (U+0142), ꝑ (U+A751), ꝓ (U+A753), ꝙ (U+A759), ꝵ (U+A775), ẜ (U+1E9C)
- Abbreviation: ⁊ (U+204A, Tironian sign ET), & (U+0026), ꝭ (U+A76D, -is), ꝯ (U+A76F, con), ≈ (U+2248, esse), ÷ (U+00F7, est/id est),  (U+F1AC, -que/-bus/-m/-et)
- Combining Abbreviation: ̃ (U+0303, COMBINING TILDE), ̾ (U+033E, COMBINING VERTICAL TILDE), ͣ (U+0363, COMBINING LATIN SMALL LETTER A), ͤ (U+0364, COMBINING LATIN SMALL LETTER E), ͥ (U+0365, COMBINING LATIN SMALL LETTER I), ͫ (U+036B, COMBINING LATIN SMALL LETTER M), ͦ (U+0366, COMBINING LATIN SMALL LETTER O), ͬ (U+036C, COMBINING LATIN SMALL LETTER R), ͭ (U+036D, COMBINING LATIN SMALL LETTER T), ͯ (U+036F, COMBINING LATIN SMALL LETTER X), ᷒ (U+1DD2, MODIFIER US ABOVE, -us/-os)
- Superscript Abbreviation: ꝰ (U+A770, MODIFIER LETTER US)
- Punctuation: ¶ (U+00B6), - (U+002D), ∕ (U+2215), : (U+003A)

## Метаданные и порядок строк

В датасете CATMuS/medieval-segmentation (подмножество CATMuS Medieval для layout-анализа) каждое изображение аннотировано полями: `file_name`, `shelfmark`, `century`, `project`, `width`, `height`, `objects` (с id, bbox, polygons, category, type, parent) [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval-segmentation). Это позволяет отслеживать принадлежность строк к рукописи и их относительный порядок на странице через структуру объектов SegmOnto. Однако в самом датасете CATMuS/medieval (текстовом) явного поля для порядка строк внутри страницы не обнаружено в просмотренных данных — только `gen_split`, `shelfmark`, `verse`, `line_type` [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). Это требует дополнительной проверки у авторов датасета — **не проверено**, сохраняется ли явный порядок строк в рамках страницы в текстовом датасете.

## Примеры строк из CATMuS/medieval [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval):

1. `q̃ y paresçio. ffecha ⁊ signada por man de domĩgo ffeĩrs escrͥuan publico de Burgos del rregistrͦ de pͦ m̃z escͥuan. ffizierõ abenẽçia en esta maña q̃los dich̃s Sanch̃ ꝑez ⁊`
2. `Toledo. Ioh̃n gãnz rraçionero dela Egl̃ia de Burgos. Aĩ Yuãns uezino de Burgos dela collaçiõ de sãt :icho las pͦ ꝑoz de ssassimõ pusq̃l sanchez`
3. `bio qͣũdo esta casa arrendo o la ualia en q̃ ffue ap̃çiada el alffaia. Et qͣñto del pã q̃ ffrey pͦ guiralt rreçibiͦo p̃stado qͣndo la casa arrendo. ⁊ el pã q̃ mĩguo q̃ nõ dio dela`

---

# Другие наборы построчных транскрипций рукописей 1300–1500

## Каталог HTR-United

HTR-United — каталог датасетов для обучения моделей распознавания текста, стандартизирующий описание датасетов через схему YAML/JSON [htr-united.github.io](https://htr-united.github.io/). Форматы данных: ALTO XML, PAGE XML, пары TXT+изображения [htr-united.github.io](https://htr-united.github.io/). Лицензии варьируются: CC-BY 4.0, CC-BY-NC-SA 4.0, CC-BY-SA 4.0, Apache-2.0, Etalab OL 2.0 [htr-united.github.io](https://htr-united.github.io/catalog.html).

Из каталога HTR-United, относящиеся к периоду 1300–1500 (или пересекающиеся с ним):

| Название | Период | Язык(и) | Объём | Лицензия | Формат | Источник |
|----------|--------|---------|-------|----------|--------|----------|
| Dataset for late medieval Castilian text recognition | 1300–1500 | Spanish | 28,000 строк, 10+ рук | CC-BY-SA 4.0 | eScriptorium + Kraken | [HTR-United](https://htr-united.github.io/catalog.html) |
| HTRomance, Medieval Spain | 1100–1499 | Latin | 4,504 строки, 160,772 символа, 86 файлов | CC-BY 4.0 | eScriptorium + Kraken | [HTR-United](https://htr-united.github.io/catalog.html) |
| CREMMA Medii Aevi | 1100–1599 | Latin | 7,274 строки (20 рукописей) | CC0 | ALTO XML | [GitHub](https://github.com/htr-united/cremma-medieval-lat) |
| Cremma Medieval | 1100–1499 | Old French | 22,662 строки (15 рукописей) | — | — | [GitHub](https://github.com/HTR-United/cremma-medieval) |
| HTRomance, Medieval Italian | 1100–1499 | Italian | 2,823 строки (61 страница) | CC-BY 4.0 | ALTO XML | [HTRomance](https://htromance-project.github.io/medieval-italian/) |
| iForal-Dataset | 1217–1491 | Portuguese | 67 документов | — | PAGE XML | [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11856379/) |
| Medieval Anglicana Legal Texts | 1200–1400 | English | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Liber | 1300–1400 | — | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| ANR e-NDP Ground Truth | 1326–1504 | — | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| DecameronFR | 1430–1455 | — | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Padeřov-Bible-handwriting-ground-truth | 1432–1435 | Old Czech | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Klosterneuburg, Stiftsbibl., Cod. 48 | 1440–1449 | — | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Diplomatic HTR ground truth dataset for an Early New High German transcription model (15th century), Version 2 | 1480–1485 | German | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Antoine Verard extracts | 1489–1503 | — | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Jeu de données OCR - Incunables sévillans 1494-1500 | 1494–1500 | — | — | — | — | [HTR-United](https://htr-united.github.io/catalog.html) |
| Dataset and evaluation for HTR models for Latin and French Medieval Documentary Manuscripts | 12th–15th c. | Latin, French | 1855 страниц, 120k строк | — | — | [Zenodo](https://zenodo.org/records/7401833) |
| HOME-Alcar: Aligned and Annotated Cartularies | 12th–14th c. | — | 17 рукописей (картулярии) | — | — | [Zenodo](https://zenodo.org/record/5600884) |
| Faithful Transcriptions Data Set | — | German, Dutch, Latin | 181 страница, 8,952 строки, 12 рукописей | — | TEI/XML | [Zenodo](https://zenodo.org/records/5582483) |

## CREMMA Medii Aevi (латинские литературные рукописи)

Датасет CREMMA Medii Aevi — эталонная транскрипция для HTR средневековой латыни XI–XVI веков, 20 рукописей, 7,274 строки [GitHub](https://github.com/htr-united/cremma-medieval-lat). Транскрипция графематическая [GitHub](https://github.com/htr-united/cremma-medieval-lat).

Правила транскрипции (из datapaper.tex) [GitHub](https://github.com/HTR-United/CREMMA-Medieval-LAT/blob/main/datapaper.tex):

> "In general, complex medieval punctuation has been simplified as much as possible, with single sign punctuation being reduced to «.» and commas will be rendered as «,». Double sign punctuation (mainly punctus elevatus and punctus interrogativus) are consistently reduced to «:». The hyphenation for words that continue to the next line has been marked with a unique «-" (U+002D) sign, following Pinche's guidelines."

> "Abbreviations are NOT resolved; they are kept as in the manuscript."

> "Graphemic transcription is privileged over graphetic: reduce character variants to standardized alphabetical representation."

> "No normalization of u/v or i/j."

> "No accentuated vowels like in Old French."

> "Ligatures reduced to original alphabetical components: st ligature (U+FB05) resolved as -st-, ff ligature (U+FB00) as -ff-. For quia, 'qr' is used instead of MUFI U+E8B3."

Лицензия: CC0 [Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97). Формат: XML (ALTO), JPEG [Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

## CREMMA Medieval (старофранцузские рукописи)

Датасет CREMMA Medieval — 15 старофранцузских рукописей XIII–XV веков, 22,662 строки [GitHub](https://github.com/HTR-United/cremma-medieval). Транскрипция графематическая, все сокращения сохраняются, u/v и i/j не различаются [GitHub](https://github.com/HTR-United/cremma-medieval).

> "We chose a graphemic transcription method, following D. Stutzmann definitions … all the abbreviations are kept, and u/v or i/j are not distinguished. The spaces in the dataset are not homogeneously represented, sometimes transcriptions reproduce the manuscript spacing while others use lexical spaces." [GitHub](https://github.com/HTR-United/cremma-medieval)

## HTRomance Medieval Italian

Датасет HTRomance Medieval Italian — 61 страница, 2,823 строки (DefaultLine), 103 DropCapitalLine, 3 InterlinearLine, 27 HeadingLine [HTRomance](https://htromance-project.github.io/medieval-italian/). Формат: ALTO XML (два файла на изображение: .chocomufin.xml — нормализованный, и специфичный для репозитория) [HTRomance](https://htromance-project.github.io/medieval-italian/). Лицензия: CC-BY 4.0 [GitHub](https://github.com/HTRogene/italian).

> "Data follow the Segmonto guidelines." [HTRomance](https://htromance-project.github.io/medieval-italian/)

Репозиторий на GitHub (HTRogene/italian) содержит таблицу рукописей с шифрами, веком, жанром, числом строк и символов [GitHub](https://github.com/HTRogene/italian):
- Rouen, Bibliothèque Municipale, Ms. Leber 1158 — 15 век, 250 строк, 12,068 символов, Treatises
- Firenze, BNCF, Palatino 343 — 15 век, 402 строки, 10,950 символов, Narratives
- Paris, BnF, it. 1019 — 15 век, 260 строк, 7,706 символов, Poetry
- и др.

## HTRomance Medieval Spain (middle-ages-in-spain)

Датасет HTRomance Medieval Spain — 86 страниц, 4,287 DefaultLine, 101 HeadingLine, 116 DropCapitalLine [GitHub Pages](https://htromance-project.github.io/middle-ages-in-spain/). Язык — латынь (рукописи из Испании) [GitHub Pages](https://htromance-project.github.io/middle-ages-in-spain/). Формат: ALTO XML, два XML-файла на изображение (.chocomufin.xml и специфичный) [GitHub Pages](https://htromance-project.github.io/middle-ages-in-spain/). Лицензия: CC-BY 4.0 [Zenodo](https://zenodo.org/records/8289328).

## Dataset for late medieval Castilian text recognition (Levenson)

Датасет на основе рукописей Regimiento de los Príncipes, более 300 страниц, 28,000 строк [HTR-United](https://htr-united.github.io/catalog.html). Лицензия: CC-BY-SA 4.0 [HTR-United](https://htr-united.github.io/catalog.html).

Правила транскрипции (из статьи в JDMDH) [JDMDH](https://jdmdh.episciences.org/12264/pdf):

> "Ligatures are not taken into account."

> "Capital letters. I make a distinction between capitals and small letters."

> "d allographs:. Straight "d" and insular "ꝺ" were distinguished."

> "i allographs:. I make a distinction between i and j used for the short i "i" and the descending i "j". The ascending and descending J's have been noted as "J" and were distinguished from the descending "j"s."

> "s allographs:. "ſ" and the round "s" were distinguished."

> "Abbreviations When it is posible, the subscribed dot – used essentially in manuscript A – (figure 7), and the tilde, which appears only in the printed edition, were distinguished."

> "Punctuation I distinguished between the comma ",", the solidus "/", the full stop ".", the middot "·", the colon (used extensively by the incunabulum) ":", the vertical line "|" which is used in manuscript G as a semantic and syntactic pause and as an indication of direct speech."

> "Spaces There is only one class of spaces in the dataset. Word segmentation is not normalized, meaning that when a modern space is missing in the source, it is not added in the transcription."

## iForal-Dataset (португальские королевские хартии)

Датасет iForal-Dataset — 67 португальских исторических документов (королевские хартии), XIII–XV века, формат PAGE XML [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11856379/).

> "A new dataset, entitled iForal-Dataset, has been developed to facilitate the training and testing of HTR engines, and which includes metadata such as text regions, the position of the lines, and the respective transcription saved in the PAGE XML format. To create the metadata, the eScriptorium framework was used. The proposed dataset consists of 67 Portuguese historical documents, each containing between 1 and 12 pages and their respective transcriptions." [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11856379/)

> "These historical documents differ in their origin cities, dates (between the 13th and 15th centuries), and languages." [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11856379/)

Точные примеры строк транскрипции в статье не приведены — только визуальные примеры в Figure 7 и Figure 8, описанные как «commendable level of transcription» и «flawed transcription» соответственно [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11856379/).

## Nuremberg Letterbooks (немецкие письма, начало XV века)

Датасет Nuremberg Letterbooks — 4 книги, 1,711 размеченных страниц, 10 писцов, начало XV века [arXiv](https://arxiv.org/abs/2411.07138). Три типа транскрипций: basic, diplomatic, regularized; для diplomatic и regularized есть версии с раскрытыми и нераскрытыми сокращениями [arXiv](https://arxiv.org/abs/2411.07138).

> "The basic transcription is primarily intended for automatic text recognition and often serves as the default in other datasets. The diplomatic and regularized transcriptions cater to the needs of scholars in German Studies and historians, respectively. Additionally, the dataset includes information on expanded abbreviations, as well as metadata such as writer ID and the starting and ending points of letters." [arXiv](https://arxiv.org/abs/2411.07138)

Пример строки транскрипции (из статьи): `ehe/Dar*Ro*/da Ir<del>ew</del>dem elbn*vn - mBurg*` [arXiv](https://arxiv.org/pdf/2411.07138). Данные доступны на Zenodo [Zenodo](https://zenodo.org/records/13881575). Лицензия не указана в просмотренных источниках — **не проверено**.

## Faithful Transcriptions Data Set (TEI/XML)

Датасет Faithful Transcriptions — 181 страница, 8,952 строки из 12 рукописей на немецком, голландском и латыни [Zenodo](https://zenodo.org/records/5582483). Скрипты: Textura, Textualis, Gothic Cursiva, Bastarda [Zenodo](https://zenodo.org/records/5582483). Формат: TEI/XML-encoded транскрипции, html [lab.sbb.berlin](https://lab.sbb.berlin/datensets-transkribathon/?lang=en).

Список рукописей с деталями [lab.sbb.berlin](https://lab.sbb.berlin/datensets-transkribathon/?lang=en):
- Berlin, SBB-PK, Ms. germ. fol. 516 — History Bible, ca. 1457-1460, Bastarda, Middle High German (West Central German), 36 страниц, 2,252 строки
- Berlin, SBB-PK, Ms. germ. fol. 1108 — History Bible, 1472, Bastarda, Middle High German (Bavarian), 21 страница, 1,544 строки
- Berlin, SBB-PK, Hdschr. 25 — Book of hours, вторая половина XV века, Textualis, Latin, 17 страниц, 234 строки
- Leipzig, UB, Ms 687 — Sermons, первая четверть XV века, Gothic Cursiva, Middle High German (East Central German), 5 страниц, 382 строки
- и др.

Лицензия не указана на странице Zenodo — **не проверено**.

## CoMMA (Corpus of Multilingual Medieval Archives)

CoMMA — корпус из 32,763+ оцифрованных рукописей на средневековой латыни и старофранцузском, VIII–XVI века [comma.inria.fr](https://comma.inria.fr/).

> "A browsable collection of 32,763+ manuscript digitizations in medieval Latin and Old French. Texts preserve original abbreviations, spellings, and layout features — useful for research, but not a substitute for human transcription." [comma.inria.fr](https://comma.inria.fr/)

> "Unlike most existing corpora, the CoMMA corpus retains abbreviation signs, preserving the diversity of manuscript practices." [ACL Anthology](https://aclanthology.org/2026.lrec-1.560.pdf) — *эта цитата из препринта, не проверена полностью, так как полный текст статьи не был загружен.*

Лицензия: CC-BY 4.0 [Hugging Face](https://huggingface.co/comma-project). Формат данных не указан явно в просмотренных источниках — **не проверено**.

## Italian Paleography (Newberry Library)

Italian Paleography — 102 итальянских документа и рукописи, 1300–1700 [mdr-maa.org](https://mdr-maa.org/region/italy/). Инструменты: T-Pen для транскрипции, транскрипции и эссе для каждого элемента, справочник итальянских вернакулярных скриптов, глоссарий, список сокращений и символов [mdr-maa.org](https://mdr-maa.org/region/italy/).

Правила транскрипции [italian.newberry.t-pen.org](https://italian.newberry.t-pen.org/standards):

> "line breaks are maintained, as per original documents;"

> "spaces and separation of words are modernized;"

> "difference between _u_ and _v_ is updated according to the modern use;"

> "_i_, _j_ and _y_ are uniformed to _i_;"

> "upper case introduced according to modern use (for example at beginning of new sentences, for proper names);"

> "diacritical marks are added according to modern use (apostrophes, accents etc.);"

> "no additional punctuation;"

> "abbreviations are expanded, with abbreviated letters in round parenthesis () for example: no(n) = _n_ abbreviated;"

> "footnotes (a, b etc.) are used to explain specific portions of a text and non-conventional editorial/transcriptional decisions;"

> "question marks signal unknown/unsure parts of the text;"

> "square brackets [] signal missing parts of the text."

Лицензия: Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International License [italian.newberry.t-pen.org](https://italian.newberry.t-pen.org/abbreviations).

## LAM Dataset (Ludovico Antonio Muratori)

LAM Dataset — 25,823 строки из итальянских древних рукописей, редактированных одним автором в течение 60 лет [Kaggle](https://www.kaggle.com/datasets/vpippi/lam-dataset), [AImageLab](https://aimagelab.ing.unimore.it/go/lam). Два варианта разбиения: basic и date-based (по десятилетиям жизни автора) [AImageLab](https://aimagelab.ing.unimore.it/go/lam).

Формат данных (из описания на сайте):

```json
{
    "decade_id": ,
    "img": ".jpg",
    "nameset": "",
    "text": "",
    "width": ,
    "height": 
}
```

[AImageLab](https://aimagelab.ing.unimore.it/go/lam). Лицензия не указана явно в просмотренных источниках — **не проверено**, требуется уточнение по статье Cascianelli et al. 2022.

## Датасет для средневековых нотариальных документов (BSC Dataverse)

Датасет из 100 оцифрованных нотариальных актов на пергаменте, XIII–XV века, 3,369 строк, как минимум 80 различных почерков [Dataverse BSC](https://dataverse.bsc.es/dataset.xhtml?persistentId=perma:BSC/0VB0MC). Язык: преимущественно средневековая латынь с фрагментами на средневековом каталанском [Dataverse BSC](https://dataverse.bsc.es/dataset.xhtml?persistentId=perma:BSC/0VB0MC). Формат: 100 изображений (JPEG) с транскрипциями в формате PageXML, плюс CSV-файл с метаданными [Dataverse BSC](https://dataverse.bsc.es/dataset.xhtml?persistentId=perma:BSC/0VB0MC). Лицензия не указана — **не проверено**.

## CoReMA (Cooking Recipes of the Middle Ages)

CoReMA — коллекция средневековых кулинарных рецептов на немецком языке, более 50 рукописей [gams.uni-graz.at](https://gams.uni-graz.at/context:corema). Формат транскрипций: hyperdiplomatic transcription [gams.uni-graz.at](https://gams.uni-graz.at/context:corema). Период и детали лицензирования не указаны в просмотренной странице — **не проверено**.

## Prague Bible 1488 (чешский)

Датасет на основе Prague Bible (1488, Vienna, Österreichische Nationalbibliothek, shelfmark Ink 13.C.5), старо-чешский язык, бастьарда, конец XV века [Zenodo](https://zenodo.org/records/14524858), [GitHub](https://github.com/HTR-School-Vienna/2024--medieval-czech).

> "The transcription rules were based on semi-diplomatic transcription rules set by Pero OCR and Směrnice pro vydávání starších českých textů by Jiří Daňhelka." [Zenodo](https://zenodo.org/records/14524858)

> "Biblical abbreviations are according to the usage of the Old Czech dictionary." [Zenodo](https://zenodo.org/records/14524858)

Лицензия: Creative Commons 4 для транскрипций, изображения от Austrian National Library также под Creative Commons 4 [Zenodo](https://zenodo.org/records/14524858).

## Датасет и оценка для латинских и французских документальных рукописей (University of Luxembourg / École nationale des chartes)

Датасет содержит преимущественно хартии и реестры позднесредневекового периода (XII–XV вв.), 1,855 страниц, 120k строк текста, почти 1M токенов [Zenodo](https://zenodo.org/records/7401833). Использует три корпуса: Alcar-HOME database, e-NDP corpus, Himanis project [Zenodo](https://zenodo.org/records/7401833). Лицензия не указана — **не проверено**.

## HOME-Alcar (картулярии)

HOME-Alcar (Aligned and Annotated Cartularies) — 17 средневековых рукописей-картуляриев, XII–XIV века, включает цифровые изображения, научные издания, координаты на уровне строки, аннотации именованных сущностей [Zenodo](https://zenodo.org/record/5600884). Лицензия не указана — **не проверено**.

## Датасеты Transkribus

Каталог датасетов Transkribus содержит множество датасетов для средневековых рукописей, включая [Transkribus](https://www.transkribus.org/datasets/browse):
- French Charter Script 14th-15th century_HIMANIS — French/Latin, 1,364 GT страниц, статус "View only"
- UCL–University of Toronto #7 — Latin, 330 GT страниц, "View only"
- Bastarda_1460-1463_ENHG_v2 — 316 GT страниц, "View only"
- Hanserezesse 15th Century v.2.0 — Low German, 184 GT страниц, "View only"
- Fourteenth Century Dutch Charters — Dutch Middle (ca.1050-1350), 143 GT страниц, "View only"
- Medieval Protocolbook 's-Hertogenbosch — Latin/Dutch, 95 GT страниц, "View only"
- EVMsaurus minimus — Old English (ca.450-1100), 94 GT страниц, "View only"
- 15th Century Spanish Gothic Hybrid Script (model B) — Castilian, 91 GT страниц, "View only"
- Late 13th Century Old Icelandic AM 519 a 4to - Diplomatic — Icelandic/Norse, 65 GT страниц, "View only"
- German Bastarda XV. century — German, 60 GT страниц, статус "Reusable"
- Beneventana 1.7 — Latin, 55 GT страниц, "Reusable"
- Livre_Rouge 13th-15th century LaMOP — French, 54 GT страниц, "View only"
- Slovenian 18th century manuscript — Latin/Slovenian, 43 GT страниц, "View only"
- 14th Century Spanish Gothic Hybrid (model A) — Castilian, 38 GT страниц, "View only"
- 15th Century Spanish Gothic Hybrid Script (model A) — Castilian, 37 GT страниц, "View only"
- Cyrillic handwriting_14th-17th_C — Belarusian/Ukrainian, 33 GT страниц, "Reusable"
- 15th Century Spanish Gothic Hybrid Script (model C) — Castilian, 24 GT страниц, "View only"

Форматы данных и точные лицензии не указаны на странице каталога — только статусы "View only" и "Reusable" [Transkribus](https://www.transkribus.org/datasets/browse).

## eScriptorium

eScriptorium — open-source платформа для автоматической транскрипции рукописей, печатных работ и надписей [eurojewishstudies.org](https://www.eurojewishstudies.org/digital-forum-showcase-reports/escriptorium/). Единственный явно упомянутый датасет, созданный с помощью eScriptorium — данные проекта DiJest (Sinai Rusinek) для обучения моделей распознавания еврейского печатного текста [eurojewishstudies.org](https://www.eurojewishstudies.org/digital-forum-showcase-reports/escriptorium/). Форматы данных и лицензирование не указаны — **не проверено**.

## Curious Cures (медицинские рецепты, Кембридж)

Проект Curious Cures оцифровал 190 средневековых медицинских рукописей, более 7,000 страниц рецептов доступны бесплатно в Cambridge Digital Library [stories.libraries.cam.ac.uk](https://stories.libraries.cam.ac.uk/curious-cures-completed/). Некоторые рецепты транскрибированы и переведены впервые [stories.libraries.cam.ac.uk](https://stories.libraries.cam.ac.uk/curious-cures-completed/). Формат транскрипций и лицензия не указаны в просмотренной странице — **не проверено**.

## Digital Scriptorium

Digital Scriptorium — консорциум североамериканских институтов, каталог Linked Open Data, более 30,000 записей от 48 институтов [digital-scriptorium.org](https://digital-scriptorium.org/), [search.digital-scriptorium.org](https://search.digital-scriptorium.org/). Форматы транскрипций и лицензии не указаны — **не проверено**.

## Manuscripta.cz (Чехия)

Manuscripta.cz — руководство по средневековым рукописям в Чехии, охватывает кодексы до начала XVI века [manuscripta.cz](https://manuscripta.cz/). Детали о транскрипциях не указаны — **не проверено**.

## 31 рукопись из Чешской национальной библиотеки

31 средневековая рукопись, в основном XV века (старейшая — вторая половина XII века, MS XXIII.D.134, комментарий Амвросия Медиоланского на Псалом 118), включает медицинские, религиозные, юридические тексты на латыни, чешском, немецком, средне-нидерландском [medievalists.net](https://www.medievalists.net/2026/08/medieval-manuscripts-czech-online/). Транскрипции не упомянуты — **не проверено**, доступны ли они.

## Catalan Document Gallery (BYU)

Catalan Document Gallery — коллекция документов на каталанском, фильтры по типу записи (крещения, браки, расследования, захоронения) и веку (XVI–XX вв.) [script.byu.edu](https://script.byu.edu/catalan-handwriting/documents/document-gallery). Период 1300–1500 не представлен явно (начинается с XVI века) — **не подходит для запроса пользователя**.

---

# Сводная таблица найденных датасетов с построчной транскрипцией (1300–1500)

| Название | Язык(и) | Период | Объём (строки/страницы) | Формат | Лицензия | Сокращения | ſ/s, u/v, i/j | Заглавные | Перенос | Источник |
|----------|---------|--------|-------------------------|--------|----------|------------|---------------|-----------|---------|----------|
| CATMuS Medieval | 10 языков (Old/Middle French, Latin, Spanish, Italian, etc.) | 8th–16th c. | >160,000 строк, 200+ рукописей | parquet (Hugging Face) | CC-BY | Не раскрываются, MUFI-символы | ſ→s, u/v→u, i/j→i (для средневековых) | Сохраняются | "-" (U+002D) | [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval), [catmus-guidelines.github.io](https://catmus-guidelines.github.io/) |
| CREMMA Medii Aevi | Latin | 11th–16th c. | 7,274 строки, 20 рукописей | ALTO XML | CC0 | Не раскрываются | Нет нормализации u/v, i/j | — | "-" (U+002D) | [GitHub](https://github.com/htr-united/cremma-medieval-lat), [Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97) |
| CREMMA Medieval | Old French | 13th–15th c. | 22,662 строки, 15 рукописей | — | — | Сохраняются | u/v, i/j не различаются | — | — | [GitHub](https://github.com/HTR-United/cremma-medieval) |
| HTRomance Medieval Italian | Italian | 14th–16th c. | 2,823 строки, 61 страница | ALTO XML | CC-BY 4.0 | — | — | — | — | [HTRomance](https://htromance-project.github.io/medieval-italian/) |
| HTRomance Medieval Spain | Latin | 1100–1499 | 4,504 строки, 86 страниц | ALTO XML | CC-BY 4.0 | — | — | — | — | [GitHub Pages](https://htromance-project.github.io/middle-ages-in-spain/) |
| Dataset for late medieval Castilian text recognition | Spanish | 1300–1500 | 28,000 строк, 300+ страниц | ALTO XML | CC-BY-SA 4.0 | Различаются (subscribed dot, tilde) | ſ/s различаются, i/j различаются | Различаются | — | [JDMDH](https://jdmdh.episciences.org/12264/pdf), [HTR-United](https://htr-united.github.io/catalog.html) |
| iForal-Dataset | Portuguese | 13th–15th c. | 67 документов | PAGE XML | — | — | — | — | — | [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11856379/) |
| Nuremberg Letterbooks | German | early 15th c. | 1,711 страниц, 4 книги | — (Zenodo) | — | Есть версии с раскрытыми и нераскрытыми | — | — | — | [arXiv](https://arxiv.org/abs/2411.07138), [Zenodo](https://zenodo.org/records/13881575) |
| Faithful Transcriptions Data Set | German, Dutch, Latin | 14th–15th c. | 8,952 строки, 181 страница, 12 рукописей | TEI/XML | — | — | — | — | — | [Zenodo](https://zenodo.org/records/5582483), [lab.sbb.berlin](https://lab.sbb.berlin/datensets-transkribathon/?lang=en) |
| Italian Paleography | Italian | 1300–1700 | 102 документа | — (веб-интерфейс T-Pen) | CC-BY-NC-ND 4.0 | Раскрываются (в круглых скобках) | u/v по современному использованию, i/j/y→i | По современному использованию | Сохраняются | [italian.newberry.t-pen.org](https://italian.newberry.t-pen.org/standards) |
| LAM Dataset | Italian | — | 25,823 строки | JSON + изображения | — | — | — | — | — | [Kaggle](https://www.kaggle.com/datasets/vpippi/lam-dataset), [AImageLab](https://aimagelab.ing.unimore.it/go/lam) |
| Medieval Notarial Charters (BSC) | Medieval Latin, Catalan | 13th–15th c. | 3,369 строк, 100 рукописей | PageXML + CSV | — | — | — | — | — | [Dataverse BSC](https://dataverse.bsc.es/dataset.xhtml?persistentId=perma:BSC/0VB0MC) |
| CoMMA | Latin, Old French, Italian | 800–1600 | 32,763+ рукописи | — (веб-интерфейс) | CC-BY 4.0 | Сохраняются | — | — | — | [comma.inria.fr](https://comma.inria.fr/), [Hugging Face](https://huggingface.co/comma-project) |
| Prague Bible 1488 | Old Czech | 1488 | — (несколько глав) | — | CC 4 | По словарю старо-чешского | — | — | — | [Zenodo](https://zenodo.org/records/14524858) |
| HOME-Alcar | Latin | 12th–14th c. | 17 рукописей | — | — | — | — | — | — | [Zenodo](https://zenodo.org/record/5600884) |
| Dataset and evaluation for HTR models for Latin and French Medieval Documentary Manuscripts | Latin, French | 12th–15th c. | 120k строк, 1,855 страниц | — | — | — | — | — | — | [Zenodo](https://zenodo.org/records/7401833) |
| Transkribus: German Bastarda XV. century | German | 15th c. | 60 GT страниц | — | Reusable | — | — | — | — | [Transkribus](https://www.transkribus.org/datasets/browse) |
| Transkribus: Beneventana 1.7 | Latin | — | 55 GT страниц | — | Reusable | — | — | — | — | [Transkribus](https://www.transkribus.org/datasets/browse) |
| Transkribus: Cyrillic handwriting_14th-17th_C | Belarusian, Ukrainian | 14th–17th c. | 33 GT страниц | — | Reusable | — | — | — | — | [Transkribus](https://www.transkribus.org/datasets/browse) |

**Примечание:** Во многих случаях лицензия, формат файлов и детали о сокращениях/заглавных/переносе не были найдены в просмотренных источниках — это помечено как «не проверено». Для полного ответа требуется дополнительный поиск по конкретным репозиториям (Zenodo, GitHub, Dataverse).

---

# Топ-5 датасетов для проверки «чем отмечены начало и конец строки»

1. **CATMuS Medieval** — наиболее полный многоязычный датасет с явными правилами маркировки переноса (U+002D) и структурой метаданных по строкам (shelfmark, line_type, gen_split), что позволяет отслеживать начало/конец строки и их связь с рукописью [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval), [catmus-guidelines.github.io](https://catmus-guidelines.github.io/html/guidelines/en/segmentation.html).

2. **CREMMA Medii Aevi** — графематическая транскрипция с явным правилом маркировки переноса дефисом (U+002D) и подробной документацией по сокращениям и диакритикам, что полезно для анализа пограничных знаков строки [GitHub](https://github.com/HTR-United/CREMMA-Medieval-LAT/blob/main/datapaper.tex).

3. **Nuremberg Letterbooks** — уникален наличием трёх типов транскрипции (basic, diplomatic, regularized) с версиями с раскрытыми и нераскрытыми сокращениями, что позволяет сравнить, как разные подходы маркируют границы слов и строк [arXiv](https://arxiv.org/abs/2411.07138).

4. **Dataset for late medieval Castilian text recognition (Levenson)** — детально документированные правила различения аллографов (включая ſ/s, i/j) и пунктуации, что напрямую релевантно вопросу о формах букв на границах строк [JDMDH](https://jdmdh.episciences.org/12264/pdf).

5. **Faithful Transcriptions Data Set** — TEI/XML-кодирование позволяет анализировать структурную разметку строк в рамках стандарта TEI, что даёт другой угол зрения на проблему по сравнению с графематическими транскрипциями [Zenodo](https://zenodo.org/records/5582483).

---

# Ограничения и непроверенные данные

1. **Лицензии многих датасетов не найдены** — для iForal-Dataset, LAM Dataset, HOME-Alcar, Faithful Transcriptions, Transkribus-датасетов, CoReMA, Curious Cures, Digital Scriptorium лицензия не была подтверждена в просмотренных источниках.

2. **Форматы файлов** для многих датасетов (CoMMA, Transkribus, HOME-Alcar, Dataset and evaluation for HTR models for Latin and French Medieval Documentary Manuscripts) не были подтверждены — только упоминания без деталей.

3. **Порядок строк в CATMuS Medieval** — не найдено явного подтверждения, что в текстовом датасете (не segmentation) сохраняется порядок строк внутри страницы; это требует уточнения у авторов.

4. **Примеры строк** для многих датасетов (iForal, LAM, HOME-Alcar, CoReMA, Transkribus) не были найдены в текстовом виде — только описания или изображения.

5. **Противоречие в руководствах CATMuS** — в разделе о сегментации указан символ переноса U+002D, а в разделе о пунктуации — U+00AC; это расхождение требует уточнения.

6. **Некоторые ссылки не открылись** (Anubis-защита на hal.science, enc.hal.science, iris.cnr.it) — содержимое этих страниц не было прочитано, поэтому информация из них не включена в отчёт.

7. **Каталонский датасет (Catalan Document Gallery)** не подходит под критерий 1300–1500, так как начинается с XVI века.

8. **Manuscripta.cz и 31 чешская рукопись** — не найдено информации о наличии построчных транскрипций, только оцифрованные изображения.

9. **Italian Paleography** охватывает период до 1700 года, то есть выходит за рамки запрошенного 1300–1500, но включает интересующий период.

10. **CoMMA** — утверждение о сохранении сокращений взято из препринта на ACL Anthology, полный текст статьи не был прочитан, поэтому это помечено как требующее дополнительной проверки.

### Датасеты для распознавания средневековых рукописей (1300–1500): CATMuS Medieval и другие
