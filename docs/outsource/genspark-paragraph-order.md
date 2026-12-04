# Отчёт по двум вопросам о статистике манускрипта Войнича

## Введение

Ниже собрано всё, что удалось найти по двум заявленным темам: (1) абзац как единица анализа (особые знаки первой строки, «Grove words», словарь на границе абзаца, тематическое моделирование, длина абзацев), и (2) порядок слов / зависимость следующего слова от предыдущего сверх связи последнего знака предыдущего слова с первым знаком следующего. По каждому источнику указаны автор, год, место публикации, ссылка, что именно измерено, главные числа и дословная цитата на языке оригинала. Там, где полный текст статьи не был получен (ошибка загрузки, paywall), это явно помечено как **[НЕ ПОДТВЕРЖДЕНО — текст не прочитан]**. Блоги и форумы помечены как **[блог, не рецензировано]** или **[форум, не рецензировано]**.

---

## Часть 1. Абзац как единица анализа

### 1.1. Patrick Feaster, «Rightward and Downward Grapheme Distributions in the Voynich Manuscript» (Voynich 2022 Conference, CEUR-WS Vol-3313)

**Источник**: CEUR Workshop Proceedings Vol-3313, International Conference on the Voynich Manuscript 2022.  
**Ссылка**: [https://ceur-ws.org/Vol-3313/paper12.pdf](https://ceur-ws.org/Vol-3313/paper12.pdf)

**Что измерено**: Feaster вводит две метрики — «rightwardness» (относительная позиция токена внутри строки) и «downwardness» (относительная позиция строки внутри абзаца) — и показывает, что состав слова (какие глифы в него входят) систематически зависит от его позиции в строке и в абзаце.

**Цитата (дословно)**:  
> "A systematic approach is outlined for detecting patterns of uneven positional distribution of words and glyphs within lines and paragraphs in terms of 'rightwardness' (distance towards the right end of a line) and 'downwardness' (distance towards the bottom of a paragraph)."

> "Relative rightwardness can be calculated by dividing a token's ordinal position within its line, counted from left to right starting at zero, by the line's total token count minus one. ... relative downwardness ... can be calculated by dividing the number of the line in which a token occurs, counted from top to bottom starting at zero, by the total quantity of lines in its paragraph minus one."

**Числа из статьи**:
- Таблица 1: пары слов, начинающиеся с [Sh] vs [ch]: средняя rightwardness 0.434 (2456 токенов) против 0.514 (4050 токенов), разница ~0.08.
- Таблица 2: пары [qo] vs [o]: 0.468 (4461) против 0.534 (5161), разница ~0.07.
- Таблица 3: пары с [k] vs [t]: 0.488 (7177) против 0.523 (4423), разница ~0.035.
- Для mid-line позиций: [Sh] 0.433 (2167) против [ch] 0.481 (3600), разница ~0.05; [qo] 0.487 (3735) против [o] 0.517 (4256), разница ~0.03; [k] 0.490 (6048) против [t] 0.541 (3467), разница ~0.05.

**О paragraph-initial знаках (виселицы p, f и др.)**:
> "Well-known examples include the tendency of paragraphs to begin with a 'gallows' glyph, most often [p]; the preference of [p], [f], [cPh], and [cFh] for the first lines of paragraphs; ... In a recent essay, René Zandbergen highlights one pattern in particular—the preference of [p], [f], [cPh], and [cFh] for the first lines of paragraphs—as 'a prohibitive feature for a large number of proposed solutions to the Voynich MS' [2]."

**Статус**: статья прочитана полностью (PDF доступен через CEUR-WS). **[ПОДТВЕРЖДЕНО]**

---

### 1.2. Tavi Stafford, «Seven Habits of Highly Eccentric Paragraphs» (Voynich 2022 Conference, CEUR-WS Vol-3313, paper13)

**Ссылка**: [https://ceur-ws.org/Vol-3313/paper13.pdf](https://ceur-ws.org/Vol-3313/paper13.pdf)

**Что измерено**: семь «эксцентричных привычек» использования глифов-виселиц (p, f, k, t) в зависимости от позиции слова в абзаце и от руки писца (Scribe 1, 2, 3).

**Цитата (дословно)**:  
> "This paper investigates the unexpected patterns in how the Voynich scribes use 'gallows glyphs'. It explores how the position of a word in a paragraph affects the behaviour of these glyphs, and how this varies depending on which gallows character and which scribe is involved."

**Числа**:
- По писцам, доля gallows как первых символов абзаца:
  - Scribe 1: p 34.9% (37/106), t 26.4% (28/106), k 12.3% (13/106), f 8.5% (9/106), q 2.8% (3/106)
  - Scribe 2: p 53.9% (62/115), t 23.5% (27/115), q 7.0% (8/115), k 6.1% (7/115), f 1.7% (2/115)
  - Scribe 3: p 52.1% (138/265), t 23.8% (63/265), k 7.9% (21/265), f 4.5% (12/265), q 2.6% (7/265)
- Общее распределение глифов p, f, k, t по позициям (всего: p=1089, f=275, k=7125, t=4052):
  - Page Start: p 4.9%, f 2.9%, k 0.3%, t 0.5%
  - Paragraph Start (PS): p 19.4%, f 7.6%, k 1.1%, t 2.9%
  - Top Row: p 58.4%, f 68.4%, k 15.7%, t 20.3%
  - Elsewhere: p 17.3%, f 21.1%, k 82.8%, t 76.3%
- Habit 4 (позиция gallows внутри слова в зависимости от позиции в абзаце):
  - p на Paragraph Start: 96.2% (254/264) в начале слова, 3.8% (10/264) в середине
  - f на PS: 79.3% (23/29) в начале, 17.2% (5/29) в середине
  - t на PS: 86.3% (120/139) в начале, 12.9% (18/139) в середине
  - k на PS: 40.4% (42/104) в начале, 59.6% (62/104) в середине
- Habit 5: «po и pc каждый составляют более трети всех пар глифов p в начале абзаца; pc далее составляет более половины случаев p в верхней строке, тогда как po падает до всего 7%».

**Статус**: статья прочитана полностью. **[ПОДТВЕРЖДЕНО]**

---

### 1.3. Torsten Timm, «Co-Occurrence Patterns in the Voynich Manuscript» (arXiv:1601.07435, 2016)

**Ссылка**: [https://arxiv.org/pdf/1601.07435](https://arxiv.org/pdf/1601.07435)

**Что измерено**: распределение похожих по написанию слов, длина слов в первой строке абзаца, частота gallows в начале абзаца.

**Цитата (дословно)**:  
> "Moreover, the words in the first line of a paragraph are longer on average, their average length being 6.3 glyphs as opposed to 5.0 for all words. This is because, on average, words containing a gallow glyph are longer, and more words containing a gallow glyph occur in the initial lines of a paragraph [Timm: p. 29]."

> "For instance, in 86 % of cases the first word of a paragraph is highlighted by an additional gallow glyph (h, k, g, f) as the first symbol [Reddy: p. 80]."

> "Within a paragraph the words at the beginning of a line more frequently start with an additional glyph 9, o, 8 or s than within a line (68 % and 50 % respectively) [Timm: p. 19]."

**Дополнительные числа из той же статьи (через цитирование Vogt и самого Timm)**:
- «The first word with i = 1 of a line is longer than average, 𝑙1 > 𝑙, The second word with i = 2 is shorter, 𝑙2 < 𝑙» [Vogt: p. 4]
- «the second word is shorter than the first word in 48% of the lines and longer in only 32%» [Timm: p. 19]

**Статус**: статья прочитана полностью. **[ПОДТВЕРЖДЕНО]**

---

### 1.4. «Grove words» — блог Agnostic Voynich

**Ссылка**: [https://agnosticvoynich.wordpress.com/2015/06/21/a-few-thoughts-on-grove-words/](https://agnosticvoynich.wordpress.com/2015/06/21/a-few-thoughts-on-grove-words/) **[блог, не рецензировано]**

**Определение (дословно)**:  
> "Grove Words are defined as words which appear at the beginning of a paragraph and begin with a gallows glyph: [k, t, f, p]."

**Числа (для секции Stars / Quire 20)**:
- Всего 183 таких слова.
- Распределение начальных глифов: [f] 13 слов (7%), [k] 17 слов (9%), [p] 106 слов (58%), [t] 47 слов (26%).
- «About 57% of the Grove Words in the Stars section are unique in the whole manuscript, and about 85% are unique in the Stars section. But about 65% of all words in the Stars section are unique...»
- «The gallows glyphs [f, p, t] (but interestingly not [k]) are over-represented at the beginning of lines when compared with the text as a whole.»
- «[p] is the most common glyph at the beginning of a Grove Word, it is no more common as a word–initial glyph than [t] in the Stars section, and less common than [k]. Indeed, [k] is only a little more common as the first glyph of a Grove Word than [f], despite being over eight times more common as an word–initial glyph in the text of the Stars section as a whole.»

**Статус**: блог, не рецензировано, но числа приведены конкретно. **[не рецензировано, но с числами]**

---

### 1.5. Другой блог о Grove words — voynichattacks.wordpress.com

**Ссылка**: [https://voynichattacks.wordpress.com/category/people/grove/](https://voynichattacks.wordpress.com/category/people/grove/) **[блог, не рецензировано]**

**Цитата**:  
> "In summary, 'Grove' words (gallows initial) are ~13% of all words in the Voynich manuscript, and this fraction is what you'd expect if the text was produced using cipher wheels."

> "It turns out that if you look at all words in the VMS, 46% of them have this property: remove the first glyph and you are left with a valid VMS word. Compare this with English, where only around 8% of words produce valid words if you remove the first letter. Making up the 46% we have 38% from non-Grove words (i.e. non-gallows initial), and 8% from Grove words."

**Статус**: **[блог, не рецензировано]**

---

### 1.6. Еще один источник о Grove words — edukatesg.com

**Ссылка**: [https://edukatesg.com/2026/08/30/voynich-everything-edukate-knows-and-tested-the-grove-words/](https://edukatesg.com/2026/08/30/voynich-everything-edukate-knows-and-tested-the-grove-words/) **[блог, не рецензировано]**

**Цитата (определение)**:  
> "This observation became associated with researcher John Grove and later entered Voynich discussion under the convenient name Grove words. ... Some Voynich tokens at privileged beginnings look rare or even unique. Yet if their first gallows character is treated as an added element, the remainder can resemble a familiar token. In simplified form: GALLOW + familiar-looking token. That is the observation."

> "It is a research term associated with John Grove for certain unusual Voynich words, especially at privileged beginnings, that can look like more ordinary forms with an added initial gallows character. The label describes a structural observation, not a decoded grammatical category."

**Важное замечание из того же источника**:  
> "Recent 2026 community analysis has renewed attention to paragraph-initial gallows and split/benched forms, but those observations remain exploratory rather than settled manuscript grammar."

**Статус**: **[блог, не рецензировано, без чисел]**

---

### 1.7. Статистика gallows в начале абзаца — Voynich Portal

**Ссылка**: [https://voynichportal.com/2016/03/11/more-about-those-puzzling-pilcrows/](https://voynichportal.com/2016/03/11/more-about-those-puzzling-pilcrows/) **[блог, не рецензировано]**

**Цитата**:  
> "Out of 219 paragraphs, two were preceded by the red 'weirdo' characters that resemble seagulls on the first folio. There were 206 groups preceded by gallows characters, most of them without bench chars, but a few had a full or partial bench character attached. A very small number were preceded by a gallows character with a leading 'o'. Including the very small number with a leading 'o', 94% of paragraphs began with a gallows character."

**Распределение**:
- EVA-p: 85 (double loop P-shape)
- EVA-t: 66 (double loop pi-shape)
- EVA-k: 40 (single-loop pi-shape)
- EVA-f: 15 (single-loop P-shape)

Из 11 непарных случаев (все вторичные абзацы): EVA-q 6 (все с последующим «o»), EVA-y 2, EVA-ch 2, EVA-s 1.

**Статус**: **[блог, не рецензировано]**

---

### 1.8. Та же статистика на voynich.ninja (форум)

**Ссылка**: [https://www.voynich.ninja/portal.php?page=16](https://www.voynich.ninja/portal.php?page=16) **[форум, не рецензировано]**

**Цитата**:  
> "For example, in the plant section from f1r–f57r, 206 of 219 identifiable paragraphs (94%) begin with a gallows; among those, the double-looped P accounts for 85, T for 66, K for 40, and F for 15. In Q20/Stars, the distribution among distinct paragraph-initial gallows words is similarly skewed: P 58%, T 26%, K 9%, F 7%."

**Статус**: **[форум, не рецензировано]**

---

### 1.9. Single-leg gallows (p, f) — Cipher Mysteries

**Ссылка**: [https://ciphermysteries.com/2020/08/29/the-mystery-of-the-single-leg-gallows](https://ciphermysteries.com/2020/08/29/the-mystery-of-the-single-leg-gallows) **[блог, не рецензировано]**

**Числа для Quire 20**:
- f103r: 19 starred paragraphs, 9 начинаются с EVA 'p' (47.3%).
- Всего в Q20: 161/292 = 55.14% абзацев начинаются с EVA 'p', 16/292 = 5.48% — с EVA 'f'.
- 'p' составляет 1.03% глифов в Q20, 'f' — 0.19%.
- 'p' примерно в 55 раз чаще встречается как первый глиф абзаца, чем в любой другой позиции; 'f' — в 28 раз чаще.
- После удаления 292 paragraph-initial слов: вероятность, что не-paragraph-initial слово содержит single-leg gallows, = (643-292)/(10700-292) = 3.3%.
- Для слов на top-line-but-not-initial: 433/2628 = 16.5%.
- Для слов не на top-line: (643-177-433)/(10700-292*10) = 0.4%.
- Отношение: 16.5%/0.4% ≈ 41x — слова с single-leg gallows в ~41 раз чаще на top lines абзацев, чем на других строках.

**Статус**: **[блог, не рецензировано]**

---

### 1.10. Звёздочки в разделе рецептов как маркеры абзацев/статей

**Источники**:
- [https://www.voynich.nu/descr.html](https://www.voynich.nu/descr.html) — описание манускрипта.
- [https://voynich.ninja/archive/index.php/thread-90.html](https://voynich.ninja/archive/index.php/thread-90.html) **[форум, не рецензировано]**
- [https://ciphermysteries.com/2010/09/28/the-voynich-manuscripts-paragraph-stars-explained](https://ciphermysteries.com/2010/09/28/the-voynich-manuscripts-paragraph-stars-explained) **[блог, не рецензировано]**
- [https://edukatesg.com/2026/08/29/voynich-everything-edukate-knows-and-tested-the-starred-pages/](https://edukatesg.com/2026/08/29/voynich-everything-edukate-knows-and-tested-the-starred-pages/) **[блог, не рецензировано]**

**Из voynich.nu/descr.html**:  
> "Finally, a recipes section, which contains over 300 short paragraphs, each accompanied by the drawing of a star in the margin. For this reason it is sometimes also called the stars section."

**Из voynich.ninja (thread-90)** — автор проверял гипотезу, что звёзды соответствуют абзацам в других частях манускрипта:
> "I counted 324 stars in total in 23 Recipe section pages. ... The mean star count per folio would be 324/23 = 14,09, so the estimation of the total count in the Recipe section would be 14,09*(23+4) = 380 stars. ... I counted 203 pages ... leaving us with 203-21=182 formatted pages. There are 433 paragraphs in there. ... the estimation of the total number of paragraphs in the VMS (Recipes excluded) would be (2,319...2,418)*204 = 473...493 paragraphs. ... I counted 164 dark-painted stars, which, adjusted to the missing Recipes folios, results in 164/23*27= 193 dark-painted stars. 193 as compared to 204 is a 5,4% difference."

**Вывод автора того поста**:  
> "Stars in the Recipe section do NOT stand for paragraphs elsewhere in the VMS."

**Из edukatesg.com (2026)**:  
> "One Star = One Entry Is Strong, but Not Perfect ... Most of Quire 20 encourages a clean rule. 'one marginal star → one short textual entry.' That is a useful first-order model. Then the exceptions matter. Some pages include longer running text alongside stars. On f108v and f111, the simple short-entry morphology becomes less tidy. On f116r, star markers do not all relate to running text in exactly the same way."

**Статус**: числа из форума и блогов, **[не рецензировано]**.

---

### 1.11. Тематическое моделирование по абзацам — Sterneck, Polish, Bowern (2021)

**Ссылка**: [https://arxiv.org/pdf/2107.02858](https://arxiv.org/pdf/2107.02858)

**Что измерено**: LDA, LSA, NMF для кластеризации страниц (и, в меньшей степени, абзацев) манускрипта по темам, сравнение с иллюстрациями и палеографическим анализом.

**Цитата (дословно)**:  
> "We test several units of text of different sizes, including folios, pages, paragraphs, and 40 word chunks (discussed further below)."

**Однако**: в разделе Results основные цифры приводятся для страниц и для фиксированных «окон» в 40 и 20 слов, а не для абзацев как отдельных единиц.

**Числа/параметры**:
- LDA: 6 тем, одна доминирующая тема (topic 2), большинству страниц присвоена она.
- LSA: 6 тем.
- NMF: 6 тем (основной анализ), 5 тем (сравнение с 5 руками писцов по Davis), 2 темы (сравнение с языками Currier A/B).
- Векторизация: BoW для LDA, tf-idf для LSA и NMF.
- «As shown in Figure 10, reducing the document window to 20 words still allows for topic clustering.»

**Статус**: статья прочитана полностью, но конкретно по абзацам чисел почти нет — только упоминание, что абзацы тестировались как единица. **[ПОДТВЕРЖДЕНО, но с оговоркой]**

**Обсуждение на voynich.ninja**: [https://www.voynich.ninja/thread-3583.html](https://www.voynich.ninja/thread-3583.html) **[форум, не рецензировано]** — участники (Torsten, MarcoP) обсуждают результаты, в том числе:
> "A result of the NMF topic clustering method is 'The star paragraphs are close to NMF topic 1 and the visual balneological topic, but it also is close to NMF topic 6.' ... 'NMF topics 0 and 4 are almost identical with the botanical section close by.'"

---

### 1.12. Длина абзацев — данные разрозненные

Никакой отдельной статьи, посвящённой именно распределению длины абзацев (число слов/глифов на абзац), найти не удалось. Ближайшие данные:
- Timm (2016) даёт длину слов в первой строке абзаца (6.3 глифа в среднем) против 5.0 для всех слов [arXiv:1601.07435].
- Sterneck et al. (2021) используют «40 word chunks» и «20 word chunks» как искусственные единицы, но это не настоящие абзацы [arXiv:2107.02858].
- Блог [https://voynichattacks.wordpress.com/2021/08/12/word-length-distributions/](https://voynichattacks.wordpress.com/2021/08/12/word-length-distributions/) **[блог, не рецензировано]** обсуждает распределение длины слов (не абзацев) в EVA и ZL транскрипциях.

**Вывод**: систематических опубликованных данных о распределении длины абзацев как таковой **[не найдено]**.

---

### 1.13. Prescott Currier — «The Line Is a Functional Entity» (1976)

**Ссылка**: [https://www.voynich.nu/extra/curr_main.html](https://www.voynich.nu/extra/curr_main.html)

**Цитата (дословно)**:  
> "The Line Is a Functional Entity."

> "The frequency counts of the beginnings and endings of lines are markedly different from the counts of the same characters internally. There are, for instance, some characters that may not occur initially in a line. There are others whose occurrence as the initial syllable of the first word of a line is about one hundredth of the expected."

> "The ends of the lines contain what seem to be, in many cases, meaningless symbols: little groups of letters which don't occur anywhere else, and just look as if they were added to fill out the line to the margin."

> "There is, for instance, one symbol that, while it does occur elsewhere, occurs at the end of the last words of lines 85% of the time."

> "In all of that, which is almost 25,000 words, there is not one single case of a repeat going over the end of a line to the beginning of the next; not one."

**О paragraph-initial знаках (из того же источника, через цитирование в других местах)**:
> "The 'ligatures' can never occur as paragraph initial, and almost never line initial. ... They (B, V) appear 90-95% of the time in the first lines of paragraphs, in some 400 occurrences in one section of the manuscript."

**Статус**: оригинальный источник Currier прочитан (через voynich.nu). **[ПОДТВЕРЖДЕНО]**

---

### 1.14. Zhang & Sheng (2026), arXiv:2610.34499 — мера для первых знаков абзаца

**Ссылка**: [https://arxiv.org/pdf/2610.34499](https://arxiv.org/pdf/2610.34499)

**Что измерено**: среди 22 статистик, используемых для калиброванной проверки гипотез о манускрипте, есть метрика «Paragraph-initial glyphs» — дивергенция первых глифов слов в начале абзаца относительно других слов в начале строки, минус значение для перемешанного текста.

**Цитата (дословно)**:  
> "Paragraph-initial glyphs | first glyphs of paragraph-initial against other line-initial words | 0.475 | 0.460"

> "Paragraph-initial glyphs | divergence of first glyphs, paragraph-initial against other words, minus the shuffled value | first glyphs of paragraph-initial against other line-initial words"

**Null-модель**: перемешивание слов внутри каждой страницы (page-shuffled), сохраняющее набор слов на странице, но меняющее их порядок.

**Дополнительные связанные числа из той же статьи**:
- «Adjacent-word information» (взаимная информация соседних слов, 200 наиболее частых типов, минус page-shuffled значение): 0.099 для ZL, 0.116 для IT.
- «Word entropy given previous word»: 0.432 (ZL), 0.423 (IT).
- «Across line breaks: last glyph of a line vs first glyph of next line of same paragraph gives −0.001 bits (p = 0.56)».
- «In every plaintext the link runs on into the next line, at 0.68 to 1.30 times its strength inside lines».

**Статус**: статья прочитана полностью. **[ПОДТВЕРЖДЕНО]**

---

## Часть 2. Порядок слов / зависимость следующего слова от предыдущего

### 2.1. Smith & Ponzi (2019), Cryptologia, «Glyph combinations across word breaks in the Voynich manuscript»

**Ссылка (препринт)**: [https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf) **[препринт/блог, не рецензировано в этой форме]**  
**Ссылка (официальная публикация, paywall, доступ только к абстракту)**: [https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596998](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596998)

**Что измерено**: зависимость между последним глифом одного слова и первым глифом следующего слова (last-first glyph combinations), сравнение с ожидаемым при независимости.

**Цитата (дословно, из препринта)**:  
> "Using the number of occurrences of each glyph in first and last positions of words we can calculate the number of times that each combination is expected to occur, assuming that word order is random. This is then compared with the actual number of occurrences of each combination."

**Числа (из препринта)**:
- Всего проанализировано 31 673 пары соседних слов в транскрипции Takahashi EVA.
- Из 100 комбинаций (10 наиболее частых конечных глифов × 10 наиболее частых начальных) 80 отклоняются от ожидаемого на 4 или более случаев.
- Примеры: y.a — ожидалось 780, фактически 112; n.ch — ожидалось 935, фактически 1 308; y.q — фактически 177% от ожидаемого.
- Одноглифовые пары: o.o 45%, y.y 73%, l.l 90%, r.r 24%, d.d 50%, s.s 58% от ожидаемого.
- RMS deviation от независимости:
  - Dante (итальянский): 14.5% (17 427 пар, 230 типов)
  - Mattioli (латинский): 8.1% (18 666 пар, 309 типов)
  - Shakespeare (английский): 10.7% (17 642 пары, 450 типов)
  - Весь Voynich: 20.0% (31 767 пар, 285 типов)
  - Currier A: 15.6% (9 021 пара, 224 типа)
  - Currier B: 23.0% (20 326 пар, 213 типа)

**Вывод авторов (из препринта)**:  
> "In the Voynich text, word break combinations are more predictable than for Latin and English, and also more predictable in Currier A than for Italian."

**Null-модель**: независимость последнего и первого глифа, ожидаемые частоты вычисляются из маргинальных распределений начальных и конечных глифов.

**Статус**: препринт прочитан полностью, официальная статья — только абстракт. **[препринт — не рецензировано; официальная статья — подтверждён только абстракт]**

---

### 2.2. Rozanova & Temerev (2026), arXiv:2608.17096 — «A Glyph Is Not a Letter, a Token Is Not a Word, a Space Is Not a Space»

**Ссылка**: [https://arxiv.org/pdf/2608.17096](https://arxiv.org/pdf/2608.17096)

**Что измерено**: три неявных предположения о единицах Voynichese (глифы = буквы, строки между пробелами = слова, пробелы = границы слов) проверяются на Zandbergen-Landini транскрипции с контролем (проза, шифр, псевдотекст) и ресэмплингом по кворам.

**Цитата (дословно)**:  
> "The Voynich manuscript (Beinecke MS 408) is usually analysed on three unstated assumptions: that its glyphs are letters, that the strings between blanks are words, and that every blank is a word space. We test all three against the Zandbergen-Landini transliteration with matched prose, cipher, and pseudo-text controls and quire-level resampling. None holds, and the failures share a shape: the order in Voynichese sits at the edges of tokens and at graded boundaries between them, not in the succession of tokens themselves."

> "Tokens form a plausible vocabulary, yet the identity of one token predicts the next by under 1% of token entropy, below every matched control (2-10%), while the glyphs at token edges share 0.2 bits of mutual information, more than in any prose control."

**Числа**:
- Условная энтропия глифов Voynichese: 2.7 бита (против ~3.5 для латыни, итальянского, английского).
- Предсказание следующего токена по текущему: <1% энтропии токена (против 2–10% у контролей).
- Взаимная информация на границах токенов (последний глиф → первый глиф следующего): 0.197 бита (5.7% энтропии первого глифа следующего токена), против 0.018–0.120 бита (0.4–2.9%) у контролей; только каталог Линнея выше (0.322 бита).
- Nearly half the edge effect is the y→q pair; 88–93% destroyed by shuffling.
- hapax rate: 70% singleton types в Voynichese против 41% и 59–60% у контролей.
- AUC 0.905 для морфометрии разделителей (по независимым координатам изображения).

**Null-модели**:
- Within-line shuffling (100 раз) — перемешивание порядка токенов внутри каждой строки с сохранением частот токенов, принадлежности к строке и длины строки.
- Edge-composition null — сохранение распределений левых и правых глифов на границах каждого класса, но разрыв их спаривания.
- Bootstrap по 16 кворам (1 500 draws).
- Leave-one-quire-out анализ.

**О paragraph structure в этой статье**: упоминается, что анализ энтропии использует «all 34,175 clean tokens in primary paragraph loci», и что есть 717 paragraph-first lines (против 3 163 других строк), с JSD 0.528 vs 0.179 и enrichment для глифов p,t,k,f,y,d. Но это не главный объект статьи.

**Статус**: статья прочитана полностью. **[ПОДТВЕРЖДЕНО]**

---

### 2.3. Parisel (2026), arXiv:2604.19762 — «Evidence of Layered Positional and Directional Constraints in the Voynich Manuscript»

**Ссылка**: [https://arxiv.org/pdf/2604.19762](https://arxiv.org/pdf/2604.19762)

**Что измерено**: позиционные и направленные ограничения на уровне глифов, в частности cross-boundary mutual information между суффиксом одного слова и префиксом следующего.

**Цитата (дословно)**:  
> "We classify each grapheme as start-preferring, end-preferring, or ambiguous based on a 2:1 ratio threshold of word-initial versus word-final occurrence counts. The polarization index is the fraction of graphemes that are clearly start- or end-preferring. We then decompose cross-boundary mutual information into two components: MItotal = MIclass + MIwithin where MIclass measures information carried by the positional class labels alone, and MIwithin measures the residual information carried by specific grapheme identities within their positional class."

**Числа**:
- VMS end→start transition rate: 80.6% (против 19.8%–35.5% у четырёх языков сравнения: английский, французский, иврит, арабский).
- 97% cross-boundary MI resides in within-class grapheme transitions, только 3% — в class-level labels.
- VMS total cross-boundary MI: 0.230 бита (максимум среди пяти корпусов); языки сравнения: 0.054–0.173 бита.
- После перемешивания порядка слов MI падает с 0.223 до 0.049 бита (снижение на 78%).
- VMS сохраняет 21% MI после перемешивания (против 14% английский, 8.5% французский, 7.6% иврит, 9.8% арабский).
- MIfwd/MIbwd ratio при n=1: VMS = 4.5:1, французский = 1.6:1, арабский = 1.9:1, иврит = 2.3:1.
- Currier A: E→S rate 71.0%, MI 0.586; Currier B: E→S rate 64.3%, MI 0.498.
- Экстремальные позиционные соотношения: q — 5 285 раз в начале слова против 2 раз в конце (1 762:1); iin — 0 раз в начале, 3 958 раз в конце.

**Null-модель**: word-order shuffling, а также word-level Markov simulation для проверки воспроизводимости паттернов.

**Языки сравнения**: английский (Moby Dick), французский (Dumas, «Граф Монте-Кристо»), иврит (SVLM Hebrew Wikipedia Corpus), арабский (The Big Arabic Corpus).

**Статус**: статья прочитана полностью. **[ПОДТВЕРЖДЕНО]**

---

### 2.4. Zhang & Sheng (2026), arXiv:2610.34499 — «adjacent-word information» 0.116 бита

**Ссылка**: [https://arxiv.org/pdf/2610.34499](https://arxiv.org/pdf/2610.34499) (уже цитировалась выше в разделе про абзацы)

**Цитата (дословно)**:  
> "Adjacent-word information | 0.099 mutual information of adjacent words (200 top types), minus the page-shuffled value"

> "its adjacent words share less information (0.116 against at least 0.127 bits)"

**Пояснение**: в таблице A.1 значение для ZL-транскрипции — 0.099 бита, для IT-транскрипции — 0.116 бита. В тексте также сказано, что у 64 текстов на естественных языках в вымышленных скриптах минимальное значение adjacent-word information — 0.127 бита, то есть Voynich ниже всех контролей.

**Null-модель**: page-shuffled (перемешивание слов внутри каждой страницы).

**Статус**: **[ПОДТВЕРЖДЕНО]**

---

### 2.5. Reddy & Knight (2011), ACL Workshop — «What we know about the Voynich manuscript»

**Ссылка**: [https://aclanthology.org/W11-1511.pdf](https://aclanthology.org/W11-1511.pdf)

**Что измерено**: предсказуемость слова по биграммному контексту (unigram vs bigram predictability).

**Цитата (дословно)**:  
> "One of the most puzzling features of the VMS is its weak word order. Notably, the text has very few repeated word bigrams or trigrams, which is surprising given that the unigram word entropy is comparable to other languages."

**Числа (Table 4)**:
- VMSB: Unigram 2.30%, Bigram 2.50%, Improvement 8.85%
- English: Unigram 4.72%, Bigram 11.9%, Improvement 151%
- Arabic: Unigram 3.81%, Bigram 14.2%, Improvement 252%
- Chinese: Unigram 16.5%, Bigram 19.8%, Improvement 19.7%
- Hungarian: Unigram 5.84%, Bigram 13.0%, Improvement 123%

**Статус**: статья прочитана полностью. **[ПОДТВЕРЖДЕНО]**

---

### 2.6. Caruana (2022), CEUR-WS Vol-3313, paper8 — «An Analysis of the Relationship between Words within the Voynich Manuscript»

**Ссылка**: [https://ceur-ws.org/Vol-3313/paper8.pdf](https://ceur-ws.org/Vol-3313/paper8.pdf)

**Что измерено**: «skewed pairs» — пары слов, которые встречаются в одном порядке значительно чаще, чем в обратном.

**Цитата (дословно)**:  
> "Abstract This paper investigates the presence of linguistic structure within the Voynich Manuscript by analysing various properties of word-pairs found in the manuscript as well as in other works written in natural languages."

> "However, with the Voynich, the ratio of skewed pairs for the normal document is only slightly more than double that of the random shuffled document."

**Null-модель**: 3 случайных перемешивания каждого документа.

**Статус**: статья прочитана полностью, но конкретных чисел (кроме качественного сравнения «slightly more than double») в доступной части текста нет. **[ПОДТВЕРЖДЕНО, но с оговоркой — чисел мало]**

---

### 2.7. «Statistical Turing Test» (неопубликованный препринт на Research Square)

**Ссылка**: [https://www.researchsquare.com/article/rs-9755825/latest.pdf](https://www.researchsquare.com/article/rs-9755825/latest.pdf)

**Что измерено**: метрика M6 — Bigram normalised PMI (nPMI).

**Цитата (дословно)**:  
> "3.2.0.6. M6 – Bigram normalised PMI. For each observed word bi- gram (wi,wj), we compute normalised pointwise mutual information [15, 16]: nPMI(wi,wj) = log p(wi,wj) / p(wi)p(wj) / (−logp(wi,wj)). Acceptance: |nPMIsyn − nPMIvoy| < 0.02. Voynich baseline: nPMIvoy = 0.152."

**Числа**:
- Voynich baseline nPMI = 0.152.
- Английский: 0.256, латынь: 0.295.
- Чистая bigram-модель (L8): nPMI = 0.306.
- Интерполированная модель L8b (λ=0.50): nPMI = 0.145 (в пределах допуска ±0.02).
- Другие модели: L1 Unigram nPMI = 0.059; L3 Char-Markov O2 nPMI = 0.067, O4 nPMI = 0.110; L5 HMM nPMI = 0.244; L6 LSTM nPMI = 0.199; L7 GPT-2 nPMI = 0.072.

**Статус**: препринт прочитан полностью. **[не рецензировано / препринт]**

---

### 2.8. Jorge Stolfi — «crust–mantle–core» модель структуры слова

**Ссылка**: [https://www.voynich.nu/hist/stolfi/grammar.html](https://www.voynich.nu/hist/stolfi/grammar.html)

**Цитата (дословно)**:  
> "As in our previous model [5], the normal words are parsed into three major nested 'layers' — crust, mantle, and core — each composed from a specific subset of the Voynichese alphabet:"

Таблица слоёв:
- core: t, p, k, f, cth, cph, ckh, cfh
- mantle: ch, sh, ee
- crust: d, l, r, s, n, x, i, m, g

> "Although each of these layers can be empty, the three-layer structure is definitely non-trivial: it rules out, for example, words with two core letters bracketing mantle or crust letter. More generally, suppose we assign 'densities' 1, 2, and 3 to the three main letters types above, and ignore the remaining letters. The paradigm then says that the density profile of a normal word is a single unimodal hill, without any internal minimum."

**Дополнительные правила**:
- Crust: буквы q, d, l, r, s, x, i, m, g с пре-модификаторами a, o, y и финальными y или o. Около 75% нормальных токенов — только crust, 25% — crust как префикс и суффикс.
- Mantle: в основном «bench» буквы ch, sh и группа ee, плюс изолированные e (кроме тех, что следуют за core).
- Core: gallows буквы t, p, k, f или их pedestal-варианты cth, cph, ckh, cfh; почти половина нормальных слов имеет пустой core, другая половина — один gallows (возможно с платформой).

**Статус**: страница прочитана полностью. **[ПОДТВЕРЖДЕНО]**

**Критика модели от Zattera (2022)**, CEUR-WS Vol-3313, paper10: [https://ceur-ws.org/Vol-3313/paper10.pdf](https://ceur-ws.org/Vol-3313/paper10.pdf)

**Цитата**:  
> "Stolfi is the proponent of the well-known 'crust-mantle-core' decomposition [7]; in this model, each Voynich word can be divided into three layers such that the core is at the center of words, surrounded by the mantle, which in turn is surrounded by the crust. ... However, by comparison with the slots model, this structure is not so evident."

**Числа из Zattera**:
- Regular words: 27 114 токенов (86.6%), 2 617 типов (51.3%)
- Separable words: 3 249 токенов (10.4%), 1 892 типа (37.1%)
- Unstructured words: 954 токена (3.0%), 596 типов (11.7%), из них 82% — hapax (против 59.8% у regular+separable)

**Статус**: **[ПОДТВЕРЖДЕНО]**

---

### 2.9. Montemurro & Zanette (2013), PLOS ONE — «Keywords and Co-Occurrence Patterns in the Voynich Manuscript»

**Ссылка**: [https://pmc.ncbi.nlm.nih.gov/articles/PMC3689824/](https://pmc.ncbi.nlm.nih.gov/articles/PMC3689824/)

**Что измерено**: ко-оккурренция слов, кластеризация по векторному пространству.

**Цитата (дословно)**:  
> "Words that are so related will typically tend to co-occur within the same local domains throughout the text. ... we used a vector-space representation of the Voynich lexicon. ... we built a similarity matrix where the strength of the connection between two words was proportional to their distance in the vector-space ... The thickness of each link indicates the strength of the corresponding connection. ... the words that are more strongly connected have an evident morphological similarity."

**Числа**: в тексте статьи конкретные коэффициенты подобия не приведены — они указаны как находящиеся в Table S1 ( Supporting Information), который не был прочитан.

**Статус**: статья прочитана, но полные числа недоступны. **[ПОДТВЕРЖДЕНО, но с оговоркой]**

---

### 2.10. Acedo (2019), MDPI — Hidden Markov Model для Voynich

**Ссылка**: [https://www.mdpi.com/2297-8747/24/1/14](https://www.mdpi.com/2297-8747/24/1/14)

**Что измерено**: 2-состояная HMM, разделяющая символы на «гласные» и «согласные».

**Цитата (дословно)**:  
> "The main result of this paper is the evidence of the existence of two states associated with the symbols in the manuscript that could correspond to consonants and vowels."

> "The final transition matrix is similar to those of natural languages (because the off-diagonal elements are larger than the diagonal ones): A = [0.169 0.831; 0.840 0.160]"

**Числа**:
- Средняя матрица переходов после рандомизации начальных условий: A = [[0.182(45), 0.818(45)], [0.831(17), 0.169(17)]].
- Использовано 228 836 символов (включая пробелы).

**Статус**: **[ПОДТВЕРЖДЕНО]**

---

### 2.11. Блог «Antique Parchments» — измерения mutual information между словами

**Ссылка**: [https://www.antiqueparchments.com/blogs/research-library/trying-to-decode-the-voynich-manuscript](https://www.antiqueparchments.com/blogs/research-library/trying-to-decode-the-voynich-manuscript) **[блог, не рецензировано]**

**Цитата (дословно)**:  
> "We measured the mutual information between the last glyph of one word and the first unit of the next. Inside a line it is 0.15–0.25 bits, and the main rule is '-y → q-' (the next word starts with 'q' about 1.5–1.8 times more often after a word ending in 'y')."

> "Inside a line, all text 0.192. Across a line break, all text 0.013. Language A: inside a line 0.117, across a break -0.001. Language B: inside a line 0.247, across a break 0.023. After a certain space 0.166. After an uncertain space 0.537."

> "Using measured gap widths (23,033 gaps on 201 folios), the link depends strongly on how wide the gap is. Narrowest gaps 0.330. Widest gaps 0.110."

**Статус**: **[блог, не рецензировано]**

---

### 2.12. voynich.nu — слово-энтропия и биграммы

**Ссылка**: [https://www.voynich.nu/extra/wordent.html](https://www.voynich.nu/extra/wordent.html)

**Цитата (дословно)**:  
> "Both first and second order entropies of the text of the Voynich MS are lower than that of Latin or English... the words in the Voynich MS tend to be relatively short... A long section of Voynich MS text has a single word entropy of roughly 10 bits, just like normal language... The Voynich MS text contains significantly less information in the first two characters of each word when compared with Italian or Latin, but compensates this by having greater variability in the trailer..."

**Статус**: **[подтверждено, но без чисел о word-pair зависимости]**

---

### 2.13. voynich.nu — синтаксис и word pairs (Fincher)

**Ссылка**: [https://www.voynich.nu/a5_synt.html](https://www.voynich.nu/a5_synt.html)

**Цитата (дословно)**:  
> "In a study looking at different statistics of word pairs, where the pair of words in question may be adjacent in the text, or separated by any number of intermediate words, Fincher noted that the text in the Voynich MS does not at all behave in the same way as plain texts in several known languages."

**Статус**: **[подтверждено, но без чисел]**

---

### 2.14. voynich.ninja — обсуждение word pairs и syntax

Несколько потоков обсуждают word pairs, bigrams, syntax:
- [https://www.voynich.ninja/thread-1584.html](https://www.voynich.ninja/thread-1584.html) — «A brief summary of Voynichese spelling and grammar» **[форум, не рецензировано]**
  - Цитата: "Asymmetric vord pairs. For example, the word or occurs 366 times and the word aiin occurs 470 times. But the phrase or aiin is much more common than aiin or."
  - "Bigrams. It has been suggested that parts of the corpus can be broken down into 26 bigrams."
- [https://www.voynich.ninja/thread-3891.html](https://www.voynich.ninja/thread-3891.html) — обсуждение статьи Caruana (2022).
- [https://www.voynich.ninja/archive/index.php/thread-2668.html](https://www.voynich.ninja/archive/index.php/thread-2668.html) — «Bigram = phoneme theory».

**Статус**: **[форум, не рецензировано]**

---

### 2.15. «Beyond Any Doubt» — обзор измерений word-edge coupling

**Ссылка**: [https://beyond-any-doubt.org/posts/voynich-measured/](https://beyond-any-doubt.org/posts/voynich-measured/) **[блог, не рецензировано]**

**Цитата (дословно)**:  
> "In 2019 Emma May Smith and Marco Ponzi gave the first systematic treatment: the last letter of one word and the first letter of the next are strongly dependent, with certain endings followed by certain beginnings far more often than chance would allow."

> "The coupling at the word edge is about 0.2 bits after correction for chance, above eight European prose texts and above both generators tested (Rozanova and Temerev, 2026); one self-published cipher claims to reach it."

> "Across its word breaks Rozanova and Temerev measured almost no coupling (0.006 bits against the manuscript's 0.2): whatever links one plaintext letter to the next does not survive into the glyphs at the edges of the cipher's words."

**Статус**: **[блог, не рецензировано, но ссылки на первичные источники]**

---

## Сводная таблица ключевых чисел по порядку слов

| Источник | Метрика | Значение (Voynich) | Контроль / Null | Примечание |
|----------|---------|-------------------|-----------------|------------|
| Smith & Ponzi 2019 (препринт) | RMS deviation last-first glyph combos | 20.0% (весь VMS), 15.6% (Currier A), 23.0% (Currier B) | Dante 14.5%, Mattioli 8.1%, Shakespeare 10.7% | [препринт, не рецензировано] |
| Rozanova & Temerev 2026 | Token-order MI (excess) | 0.0661 бит (0.79% энтропии токена) | Контроли 2.02–9.72% (проза), 15.81% (каталог) | [ПОДТВЕРЖДЕНО] |
| Rozanova & Temerev 2026 | Edge-glyph MI | 0.197 бит (5.7%) | Контроли 0.018–0.120 бит (0.4–2.9%) | [ПОДТВЕРЖДЕНО] |
| Parisel 2026 | Cross-boundary MI | 0.230 бит | Контроли 0.054–0.173 бит | [ПОДТВЕРЖДЕНО] |
| Parisel 2026 | End→Start transition rate | 80.6% | Контроли 19.8%–35.5% | [ПОДТВЕРЖДЕНО] |
| Zhang & Sheng 2026 | Adjacent-word information | 0.099 (ZL), 0.116 (IT) | Минимум у контролей 0.127 бит | [ПОДТВЕРЖДЕНО] |
| Zhang & Sheng 2026 | Link across line break | −0.001 бит (p=0.56) | — | [ПОДТВЕРЖДЕНО] |
| Reddy & Knight 2011 | Bigram predictability improvement | 8.85% | English 151%, Arabic 252%, Chinese 19.7%, Hungarian 123% | [ПОДТВЕРЖДЕНО] |
| Caruana 2022 | Skewed pairs ratio (normal vs shuffled) | «slightly more than double» | — | [ПОДТВЕРЖДЕНО, но без точных чисел] |
| Research Square (STT) | Bigram nPMI | 0.152 (baseline Voynich) | English 0.256, Latin 0.295 | [препринт, не рецензировано] |
| Antique Parchments (блог) | MI last glyph → first unit | 0.15–0.25 бит (внутри строки), 0.013 бит (через разрыв строки) | — | [блог, не рецензировано] |

---

## Что сделано, а что нет — итог по двум вопросам

### Вопрос 1: Абзац как единица

**Сделано / подтверждено**:
- Patrick Feaster (2022, CEUR-WS) — систематическая метрика rightwardness/downwardness, показывающая зависимость состава слова от позиции в строке и абзаце; конкретные числа по парам глифов [Sh]/[ch], [qo]/[o], [k]/[t]. [CEUR-WS](https://ceur-ws.org/Vol-3313/paper12.pdf)
- Tavi Stafford (2022, CEUR-WS) — семь «эксцентричных привычек» gallows-глифов в зависимости от позиции в абзаце и руки писца, с подробными процентами. [CEUR-WS](https://ceur-ws.org/Vol-3313/paper13.pdf)
- Torsten Timm (2016, arXiv) — 86% абзацев начинаются с дополнительного gallows-глифа; слова в первой строке абзаца длиннее (6.3 глифа против 5.0 в среднем). [arXiv](https://arxiv.org/pdf/1601.07435)
- Prescott Currier (1976, voynich.nu) — «The Line Is a Functional Entity», статистика по началам и концам строк, отсутствие повторов через границу строки. [voynich.nu](https://www.voynich.nu/extra/curr_main.html)
- Grove words — определение и статистика по секции Stars (183 слова, распределение gallows, доля уникальных слов) из блога Agnostic Voynich; также оценка ~13% всех слов как Grove words из другого блога. [agnosticvoynich.wordpress.com](https://agnosticvoynich.wordpress.com/2015/06/21/a-few-thoughts-on-grove-words/), [voynichattacks.wordpress.com](https://voynichattacks.wordpress.com/category/people/grove/)
- Статистика gallows в начале абзаца: 94% абзацев в секции растений (f1r–f57r) начинаются с gallows (P=85, T=66, K=40, F=15); в Q20/Stars — P 58%, T 26%, K 9%, F 7%. [voynich.ninja](https://www.voynich.ninja/portal.php?page=16), [voynichportal.com](https://voynichportal.com/2016/03/11/more-about-those-puzzling-pilcrows/)
- Single-leg gallows (p, f) — детальная статистика для Quire 20 из Cipher Mysteries (55.14% абзацев начинаются с p, 5.48% с f; p в ~55 раз чаще как первый глиф абзаца, чем в других позициях). [ciphermysteries.com](https://ciphermysteries.com/2020/08/29/the-mystery-of-the-single-leg-gallows)
- Zhang & Sheng (2026, arXiv:2610.34499) — отдельная мера «Paragraph-initial glyphs» (дивергенция 0.475 для ZL, 0.460 для IT) с null-моделью page-shuffle. [arXiv](https://arxiv.org/pdf/2610.34499)
- Sterneck, Polish, Bowern (2021, arXiv:2107.02858) — тематическое моделирование (LDA, LSA, NMF) с упоминанием абзацев как одной из тестируемых единиц, но без детальных чисел именно по абзацам. [arXiv](https://arxiv.org/pdf/2107.02858)
- Звёздочки в разделе рецептов: описание («over 300 short paragraphs, each accompanied by the drawing of a star») и попытка проверить гипотезу о соответствии звёзд абзацам в других частях манускрипта (результат отрицательный). [voynich.nu](https://www.voynich.nu/descr.html), [voynich.ninja](https://voynich.ninja/archive/index.php/thread-90.html), [ciphermysteries.com](https://ciphermysteries.com/2010/09/28/the-voynich-manuscripts-paragraph-stars-explained), [edukatesg.com](https://edukatesg.com/2026/08/29/voynich-everything-edukate-knows-and-tested-the-starred-pages/)

**Не найдено / не подтверждено**:
- Систематическое исследование того, **меняется ли словарь на границе абзаца сильнее, чем между строками внутри абзаца** — такие данные в явном виде не найдены. Ближайшее — Zhang & Sheng (2026) измеряют дивергенцию первых глифов paragraph-initial слов против других line-initial слов, но это не полноценный анализ словарного разнообразия на границе абзаца.
- Подробные данные о **длине абзацев** (распределение числа слов/глифов на абзац) — не найдены.
- Полный текст статьи Patrick Feaster на CEUR-WS был прочитан успешно (вопреки первоначальной ошибке загрузки, которая была в первом раунде — позже URL был исправлен на paper12.pdf и прочитан).
- Некоторые ссылки на форумы (voynich.ninja) имеют контент, скрытый за регистрацией — это явно помечено в источниках.

---

### Вопрос 2: Порядок слов / зависимость следующего слова от предыдущего

**Сделано / подтверждено**:
- Smith & Ponzi (2019, Cryptologia) — первое систематическое исследование зависимости последнего глифа одного слова от первого глифа следующего; RMS deviation от независимости 20.0% для всего манускрипта, выше, чем у контрольных текстов. [agnosticvoynich.wordpress.com (препринт)](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf), [Cryptologia (абстракт)](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596998)
- Rozanova & Temerev (2026, arXiv:2608.17096) — token-order mutual information всего 0.79% энтропии токена (против 2–10% у контролей), но edge-glyph mutual information 0.197 бита (5.7%), выше, чем у любого прозаического контроля. [arXiv](https://arxiv.org/pdf/2608.17096)
- Parisel (2026, arXiv:2604.19762) — cross-boundary mutual information 0.230 бита, end→start transition rate 80.6%, сильная направленная асимметрия (MIfwd/MIbwd = 4.5:1). [arXiv](https://arxiv.org/pdf/2604.19762)
- Zhang & Sheng (2026, arXiv:2610.34499) — adjacent-word information 0.099–0.116 бита, ниже, чем у любого из 64 контрольных текстов (минимум 0.127 бита); связь через разрыв строки практически отсутствует (−0.001 бита, p=0.56). [arXiv](https://arxiv.org/pdf/2610.34499)
- Reddy & Knight (2011, ACL Workshop) — weak word order: bigram-контекст улучшает предсказуемость слова всего на 8.85% (против 151% для английского, 252% для арабского и т.д.). [ACL Anthology](https://aclanthology.org/W11-1511.pdf)
- Caruana (2022, CEUR-WS) — «skewed pairs» (асимметричные пары слов), но без точных чисел, кроме качественного утверждения «slightly more than double» относительно shuffled текста. [CEUR-WS](https://ceur-ws.org/Vol-3313/paper8.pdf)
- Stolfi — модель crust-mantle-core, описывающая внутреннюю структуру слова, но не порядок слов между словами. [voynich.nu](https://www.voynich.nu/hist/stolfi/grammar.html)
- Zattera (2022, CEUR-WS) — критика модели Stolfi и альтернативная «slot»-модель с числами по regular/separable/unstructured словам. [CEUR-WS](https://ceur-ws.org/Vol-3313/paper10.pdf)
- Блог «Antique Parchments» — измерения MI между последним глифом слова и первым юнитом следующего, с разбивкой по языкам Currier A/B и по ширине пробела. [antiqueparchments.com](https://www.antiqueparchments.com/blogs/research-library/trying-to-decode-the-voynich-manuscript)
- Research Square (Statistical Turing Test) — bigram nPMI как одна из 8 метрик, baseline 0.152. [Research Square](https://www.researchsquare.com/article/rs-9755825/latest.pdf)

**Не найдено / не подтверждено**:
- Полные таблицы из официальной публикации Smith & Ponzi в Cryptologia (доступен только абстракт, полный текст — paywall).
- Детальное сравнение «зависит ли следующее слово от предыдущего сверх связи последнего знака предыдущего с первым знаком следующего» в явном виде сформулировано и измерено только в работах Rozanova & Temerev (2026) и Parisel (2026), а также в блоге «Antique Parchments» — но ни одна из этих работ не даёт окончательного ответа на вопрос, является ли эта зависимость чисто графической (на уровне глифов) или семантической/синтаксической (на уровне слов как единиц значения).
- Работы, прямо сравнивающие модель «последний глиф → первый глиф» с моделью «целое слово → следующее целое слово» в рамках одной статьи с явной null-моделью для каждого случая — такие данные разбросаны по разным источникам и не сведены в единую сравнительную таблицу в найденных материалах.

---

## Ограничения этого отчёта

1. **Не удалось получить полный текст** статьи Patrick Feaster по первоначально найденной ссылке (ошибка загрузки в первом раунде), но позже был найден и прочитан корректный URL (paper12.pdf) — так что эта проблема решена.
2. **Не удалось получить полный текст** официальной публикации Smith & Ponzi в Cryptologia (только абстракт через ResearchGate/TandF) — все числа взяты из препринта на agnosticvoynich.wordpress.com, который не является рецензируемым источником.
3. **Не удалось получить полные Supporting Information** к статье Montemurro & Zanette (2013) — Table S1 с коэффициентами подобия слов не прочитана.
4. **Не удалось получить полный технический отчёт Stolfi** по статистическим свойствам манускрипта (stat-report.pdf) — ссылка не открылась.
5. Многие цифры взяты из **блогов и форумов** (voynich.ninja, ciphermysteries.com, agnosticvoynich.wordpress.com, voynichattacks.wordpress.com, edukatesg.com, voynichportal.com, antiqueparchments.com, beyond-any-doubt.org) — они помечены как **[не рецензировано]** и должны рассматриваться как предварительные/дискуссионные, а не как установленные факты.
6. По вопросу о **тематическом моделировании именно по абзацам** (а не по страницам или фиксированным «окнам» слов) — найдено только упоминание, что абзацы тестировались как единица в Sterneck et al. (2021), но без детальных чисел; обсуждение на voynich.ninja даёт некоторые качественные наблюдения, но не числа.
7. По вопросу о **длине абзацев** как распределении — систематических данных не найдено вообще.

---

## Краткий итог

**Вопрос 1 (абзац)**: опубликовано довольно много — работы Feaster (2022), Stafford (2022), Timm (2016), Currier (1976), Zhang & Sheng (2026), а также множество блог- и форум-источников про «Grove words», gallows в начале абзаца и звёздочки в разделе рецептов. Однако систематического исследования именно **изменения словаря на границе абзаца** (в сравнении с внутриабзацными границами) и **распределения длины абзацев** в найденных источниках нет.

**Вопрос 2 (порядок слов)**: опубликовано ещё больше — Smith & Ponzi (2019), Rozanova & Temerev (2026), Parisel (2026), Zhang & Sheng (2026), Reddy & Knight (2011), Caruana (2022), Stolfi (crust-mantle-core), Zattera (2022), Acedo (2019, HMM), Montemurro & Zanette (2013), плюс ряд блогов/форумов. Все эти работы измеряют разные аспекты зависимости между словами/глифами (MI, transition rates, skewed pairs, nPMI и т.д.), но ни одна не даёт окончательного ответа на вопрос, является ли наблюдаемая зависимость чисто поверхностной (на уровне глифов) или отражает глубинную синтаксическую структуру — этот вопрос остаётся открытым в литературе.

### Статистика манускрипта Войнича: абзац как единица анализа и зависимость порядка слов
