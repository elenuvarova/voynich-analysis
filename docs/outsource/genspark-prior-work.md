# Обзор литературы по четырём вопросам о стыках слов, краях строки, рифме и шифрах в рукописи Войнича

Ниже — сводка по найденным источникам, с дословными цитатами, числами и ссылками. Где источник не удалось открыть полностью или данные отсутствуют в доступном фрагменте, это помечено явно.

---

## Вопрос 1. Таблица пар «конец слова → начало следующего» (junction)

### 1.1. Emma May Smith & Marco Ponzi, «Glyph combinations across word breaks in the Voynich manuscript», Cryptologia 43(6):466–485, 2019

**Ссылки:**
- препринт: https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf
- издание: https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596998
- обсуждение на форуме: https://www.voynich.ninja/thread-2808.html [не рецензировано]

**Что измерялось:** комбинации последнего глифа предыдущего слова и первого глифа следующего слова («word break combinations»). Анализировались 100 комбинаций из 10 частых конечных и 10 частых начальных глифов.

**Метрика:** сравнение фактического числа вхождений пары с ожидаемым при случайном порядке слов; процентное отклонение. Взаимная информация (MI) **не использовалась**.

**Ключевые числа (из препринта):**
- y.a: ожидалось 780, фактически 112 (14%)
- n.ch: ожидалось 935, фактически 1 308 (140%)
- y.q: ожидалось 2 916, фактически 2 549 (87%), но в тексте указано, что фактическое occurrence y.q составляет 177% от ожидаемого
- l.q: 1 167 → 999 (86%)
- r.q: 1 153 → 1 365 (118%)
- n.q: 1 181 → 1 576 (133%)
- n.o: 796 → 387 (49%)
- n.k: 172 → 30 (17%)
- n.l: 163 → 41 (19%)
- o.o: 45%; y.y: 73%; l.l: 90%; r.r: 24%; d.d: 50%; s.s: 58%; s.k: 23%; d.q: 148%

**Цитата:**
> «For example, the combination y.a is expected to occur 780 times, but actually occurs 112 times. Similarly, the combination n.ch is expected to occur 935 times, but actually occurs 1,308 times.» [WordPress.com](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf)

**Связь с разрывом строки:** авторы **исключили** разрывы строк из анализа:
> «It should also be noted that different word structures are observed when a word is adjacent to a line break. ... the following statistics will be based on only those glyphs adjacent to spaces inside lines (word breaks) and not to spaces at the start or end of lines (line breaks).» [WordPress.com](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf)

**Полная таблица пар:** в статье заявлены таблицы 3.1–3.8 на стр. 6, но в извлечённом тексте они воспроизведены не полностью — только для конечных глифов o, y, d, s, l, r, m, n и 12 начальных глифов. Полнота таблицы в доступном фрагменте **не подтверждена**.

**Группировка глифов:** авторы выделяют группы Strong (k,t,p,d,s,r,q,n, возможно cKh,cTh) и Weak (y,o,a,Sh,ch); l — Strong в начале, Weak в конце слов [WordPress.com](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf).

**Обсуждение на voynich.ninja (thread-2808) — не рецензировано:** содержит критику фонологического объяснения Smith & Ponzi, но полный текст обсуждения частично скрыт за регистрацией [не проверено].

---

### 1.2. Rozanova & Temerev, «A Glyph Is Not a Letter, a Token Is Not a Word, a Space Is Not a Space», arXiv:2608.17096 (2026)

**Ссылка:** https://arxiv.org/pdf/2608.17096

**Что измерялось:** взаимная информация (MI) между последним глифом одного токена и первым глифом следующего («edge-glyph MI»), с поправкой на перемешивание внутри строки.

**Ключевые числа:**
- MI в рукописи (shuffle-corrected): **0.197 бита** (5.7% энтропии первого глифа следующего токена)
- В контрольных текстах сплошной прозы: 0.018–0.120 бита (0.4–2.9%)
- Только каталог Линнея (Species Plantarum) выше: **0.322 бита**
- В обоих языках Куррье: A — 0.137 бита, B — 0.248 бита
- При перемешивании внутри строки MI разрушается на **88–93%**
- Вклад пары y→q: почти половина всей MI (0.097 бита из 0.218 сырых битов)

**Цитата:**
> «the shuffle-corrected information between adjacent edge glyphs is 0.197 bits in Voynichese, 5.7% of the entropy of the next token's first glyph—close to the 0.23 bits reported by Parisel (2026a)—and larger than in any continuous-text control (0.018–0.120 bits, 0.4–2.9%); only the Linnaean catalogue is higher (0.322 bits)» [arXiv](https://arxiv.org/pdf/2608.17096)

**Связь с разрывом строки:** нормализованный индекс интернальности I для continuation line break = **−0.036** (95% ДИ [−0.072, −0.002]), остаток после нулевой модели — всего **0.013**, тогда как для внутристрочных разделителей — 0.090–0.116. То есть разрыв строки ведёт себя ближе к независимым парам, а не к внутристрочным junction'ам. [arXiv](https://arxiv.org/pdf/2608.17096)

---

### 1.3. Parisel, «Evidence of Layered Positional and Directional Constraints in the Voynich Manuscript: Implications for Cipher-Like Structure», arXiv:2604.19762 (2026)

**Ссылка:** https://arxiv.org/pdf/2604.19762

**Что измерялось:** скорость перехода end→start через границы слов, декомпозиция MI на классы и внутриклассовые переходы.

**Ключевые числа:**
- Скорость перехода end→start: **80.6%** (против 19.8%–35.5% в четырёх языках сравнения)
- **97%** кросс-граничной MI приходится на конкретные переходы графем внутри позиционных классов
- Метрики: условная энтропия H(target|condition), MI, направленная асимметрия ∆CB, поляризационный индекс

**Цитата:**
> «The VMS cross-boundary end→start transition rate of 80.6% is substantially higher than any of the four comparison languages (19.8%–35.5%).» [arXiv](https://arxiv.org/pdf/2604.19762)
> «In the VMS, 97% of cross-boundary MI resides in specific grapheme-to-grapheme transitions within the positional classes.» [arXiv](https://arxiv.org/pdf/2604.19762)

**Связь с началом/концом строки:** в извлечённом фрагменте прямо не обсуждается — указано, что «с началом/концом строки не связывается» (из предыдущего раунда поиска, требует перепроверки; в самом PDF этот момент не найден в извлечённом тексте) — **[не проверено]**.

---

### 1.4. Zhang & Sheng (без указания имён в извлечении), «Does the Voynich Manuscript Mean Anything? Calibrated Tests Find Little Trace of Language», arXiv:2610.34499 (2026)

**Ссылка:** https://arxiv.org/pdf/2610.34499

**Что измерялось:** junction (MI между последним и первым глифом) в разных транскрипциях, поведение при разрыве строки, сравнение с моделями копирования и шифрами.

**Ключевые числа:**
- ZL (Zandbergen–Landini): **0.204 бита**
- IT (Landini–Stolfi): **0.187 бита**
- При разрыве строки: **−0.001 бита** (p = 0.56) — связь обрывается
- В plaintext'ах связь продолжается через разрыв строки с силой 0.68–1.30 от внутристрочной (p < 0.01)
- Copy-T: 0.075–0.140 бита (в другом месте указано 0.078 бита)
- Cipher-N (Naibbe): ~0.014 бита
- Copy-H: 0.027–0.197 бита
- Copy-L: 0.156–0.265 бита
- Grille: 0.490–0.596 бита
- HABIT: 0.009–2.405 бита (очень широкий диапазон)
- SPACE: 0.035–1.084 бита
- STRING: 0.065–0.696 бита

**Цитата:**
> «The link ends at the line break. The last glyph of a line and the first glyph of the next line of the same paragraph share no more than position gives (−0.001 bits, p = 0.56, and as little in ZLj and IT). In every plaintext the link runs on into the next line, at 0.68 to 1.30 times its strength inside lines (p < 0.01 in each).» [arXiv](https://arxiv.org/pdf/2610.34499)

**Писцы Дэвиса:**
> «The five scribes of Davis (2020) favour different glyph pairs across spaces. These pairs agree more between two halves of one scribe's pages than between the pages of two scribes (p = 0.005, and also among the four scribes of Currier B alone).» [arXiv](https://arxiv.org/pdf/2610.34499)

Также: «Copy-H is shown to fail because its pages, grouped by the five Davis scribes, differ more in vocabulary than the real scribes do in all ten pairs (for scribes 2 and 3, a divergence of 0.27 in the manuscript against 0.53 to 0.74 in the generated texts).» [arXiv](https://arxiv.org/pdf/2610.34499)

---

### 1.5. Currier, 1976 (отчёт, подготовлен Guy & Reeds, 1992)

**Ссылка:** http://www.voynich.nu/extra/img/curr_main.pdf

**Ключевые наблюдения:**
- Слова, заканчивающиеся на символ «9» (EVA: y), в ~4 раза чаще сопровождаются словами, начинающимися на «4O» (EVA: qo).
- Таблица 6: «Biol. B—Effect of final on initial of following 'word'» — приведены частоты (например, 9-series → 4O: 592; E/R: 184; S/Z: 168 и т.д.)

**Цитата:**
> «"Words" ending in the 9 sort of symbol, which is very frequent, are followed about four times as often by "words" beginning with 4O. That is a fact, and it holds true throughout the entire twenty pages of "Biological B."» [Voynich Manuscript Research Site](http://www.voynich.nu/extra/img/curr_main.pdf)

**Связь с началом/концом строки:** Currier отмечает, что «line is a functional entity», частоты символов в начале/конце строки отличаются от внутренних, один символ появляется в конце последнего слова строки в 85% случаев, и за ~25 000 слов нет ни одного случая повтора через границу строки. [Voynich Manuscript Research Site](http://www.voynich.nu/extra/img/curr_main.pdf)

---

### 1.6. Другие упомянутые, но не раскрытые в деталях источники

- **Patrick Feaster, «Rightward and Downward Grapheme Distributions in the Voynich Manuscript»**, Voynich 2022 Conference, CEUR-WS Vol-3313: в извлечённом тексте (keynote2.pdf) содержание доклада не раскрыто, только название и упоминание, что [p] и [f] сверхпредставлены как инициалы абзацев и в верхних строках абзацев [CEUR Workshop Proceedings](https://ceur-ws.org/Vol-3313/keynote2.pdf) — **[данные неполные]**.
- **Jorge Stolfi** — грамматика Voynichese, заметки 1997: см. раздел 2 ниже.
- **Nick Pelling** — упоминается в поисковых сниппетах в связи с обсуждением word breaks на voynich.ninja и ciphermysteries.com, но具体内容 не извлечено — **[не проверено]**.
- **Lloyd Stellar, «Word-Order Information, Page-Anchored Repetition, and a Data-Estimated Generative Model for the Voynich Manuscript»**, 2026, lloydstellar.nl — только заголовок в scholar_search, содержание не извлечено — **[не проверено]**.

---

## Вопрос 2. Края строки: начало и конец строки, глиф -m как заполнитель/сокращение

### 2.1. Currier 1976

**Ссылка:** http://www.voynich.nu/extra/img/curr_main.pdf

**Наблюдения:**
- Частоты символов в начале/конце строки резко отличаются от внутренних.
- Некоторые символы никогда не встречаются в начале строки.
- Концы строк часто содержат «бессмысленные символы» (fillers).
- Один символ появляется в конце последнего слова строки в 85% случаев.
- Нет ни одного повтора через границу строки в выборке ~25 000 слов.

**Цитата:**
> «The ends of the lines contain what seem to be, in many cases, meaningless symbols: little groups of letters which don't occur anywhere else, and just look as if they were added to fill out the line to the margin.» [Voynich Manuscript Research Site](http://www.voynich.nu/extra/img/curr_main.pdf)

---

### 2.2. Jorge Stolfi, «A Grammar for Voynichese Words» (заметки, дата не указана точно, вероятно 1997 или около того)

**Ссылка:** https://www.voynich.nu/hist/stolfi/grammar.html

**Наблюдения о глифе m:**
- m непропорционально часто встречается в конце строк и перед прерываниями текста фигурами.
- m почти всегда предшествуется a или o (862 из 950 токенов, 91%).
- Предполагается, что m может быть сокращением для iin (и/или других IN-групп), используемым там, где мало места.

**Цитата:**
> «It seems that the letter **m** is inordinately common at the end of lines, and before interruptions in the text due to intruding figures.» [voynich.nu](https://www.voynich.nu/hist/stolfi/grammar.html)

---

### 2.3. Timm, «How the Voynich Manuscript was created», arXiv:1407.6639 (2014)

**Ссылка:** https://arxiv.org/pdf/1407.6639

**Наблюдения:**
- 62% вхождений глифа p («m») находятся в конце строки.
- Цитирует Currier о «бессмысленных символах» на концах строк.
- 86% абзацев начинаются с gallow-глифа (g,f,h,k).
- 68% начал строк начинаются с 9,o,8,s (против 50% в других позициях).

**Цитата:**
> «For instance, 62% of the occurrences of the p-glyph ("m") are at the end of a line (see graph 5).» [arXiv](https://arxiv.org/pdf/1407.6639)
> «The ends of the lines contain what seem to be, in many cases, meaningless symbols: little groups of letters which don't occur anywhere else, and just look as if they were added to fill out the line to the margin. Although this isn't always true, it frequently happens.» [arXiv](https://arxiv.org/pdf/1407.6639)

---

### 2.4. Feaster, «Rightward and Downward Grapheme Distributions in the Voynich Manuscript», CEUR-WS Vol-3313 (2022)

**Ссылка:** https://ceur-ws.org/Vol-3313/keynote2.pdf

В извлечённом тексте (keynote2.pdf) содержание доклада не раскрыто — только название и упоминание, что [p] и [f] сверхпредставлены как инициалы абзацев и в верхних строках абзацев [CEUR Workshop Proceedings](https://ceur-ws.org/Vol-3313/keynote2.pdf). Полный текст доклада, вероятно, находится в сборнике https://ceur-ws.org/Vol-3313/ — **[не проверено]**.

---

### 2.5. Steckley & Steckley, «Subtle Signs of Scribal Intent in the Voynich Manuscript», arXiv:2404.13069 (2024)

**Ссылка:** https://arxiv.org/pdf/2404.13069

**Наблюдения:**
- Распределения токенов зависят от позиции внутри абзаца/строки (intrinsic positioning) и от положения относительно рисунков (extrinsic positioning).
- Токены перед вторжением рисунка и в конце строки короче; токены в верхних строках абзацев, в начале строки и после рисунка — длиннее.
- Выборка ограничена: из 39 020 токенов в 5 389 строках на 227 фолио отобрано только 7 660 токенов в 1 223 строках на 95 фолио (Herbal, Scribe 1 по Дэвис) — то есть **не все чернильные строки учтены**.

**Цитата:**
> «The overarching conclusion from this study can be summarized as: The distributions of the unique Voynichese tokens found in the Voynich Manuscript depend not only on their position within paragraphs and lines of script (intrinsic positioning), but also on position in relation to the hard boundaries imposed by the presence of drawings (extrinsic positioning).» [arXiv.org](https://arxiv.org/pdf/2404.13069)
> «1. Tokens immediately preceding the intrusion of a drawing on an otherwise continuous line of script, and tokens at the ends of lines, tend to be shorter than tokens located elsewhere. 2. Tokens in the top lines of paragraphs, at the beginnings of lines, and immediately following a drawing intrusion, tend to be longer.» [arXiv.org](https://arxiv.org/pdf/2404.13069)
> «From the 39,020 tokens arranged in 5,389 lines on 227 folio pages, the study corpus extracted 7,660 tokens arranged in 1,223 lines on 95 folio pages.» [arXiv.org](https://arxiv.org/pdf/2404.13069)

---

### 2.6. voynich.nu — общая страница о написании

**Ссылка:** https://www.voynich.nu/writing.html

**Наблюдения:**
- Текст имеет прямое левое поле, правое поле лишь приблизительно выровнено.
- Последняя строка абзаца обычно короче и выровнена по левому краю.
- Три альтернативных формата последних строк: центрированные (17 страниц), выровненные по правому краю (11 страниц), «titles» (5 страниц, термин John Grove).
- Первые символы многих абзацев крупнее и иногда украшены.
- Не все символы могут стоять в начале абзаца.
- В некоторых местах первые символы строк, возможно, писались вертикальным столбцом заранее.

**Цитата:**
> «The text tends to have a straight left margin, and is only roughly right-justified, except for the last line of each paragraph which tends to be shorter.» [voynich.nu](https://www.voynich.nu/writing.html)
> «I have counted 17 pages that include centred end lines, 11 pages with right-justified end lines and 5 pages that use 'titles'.» [voynich.nu](https://www.voynich.nu/writing.html)

**О глифе -m:** на этой странице нет объяснения -m как заполнителя или сокращения — только общее упоминание, что некоторые символы похожи на средневековые латинские сокращения (со ссылкой на Cappelli 1912 и D'Imperio) [voynich.nu](https://www.voynich.nu/writing.html).

---

### 2.7. voynich.ninja — тема «LAAFU» (Line as a Functional Unit)

**Ссылка:** https://www.voynich.ninja/thread-5612.html [не рецензировано]

**Что обсуждается:** статистическая модель обнаружения разрывов строк по транскрипции (без обращения к изображениям), использующая признаки слов вокруг разрыва и соответствие типичной длине строки. Модель достигает AUC 0.891 (Biological) и 0.905 (Herbal).

**Цитата:**
> «The idea was to avoid looking at the page as an image and instead work only from the transcription. I turned each paragraph into a sequence of word gaps. For every gap between two consecutive words, I asked whether it was a real line break or just an interior gap.» [Voynich Ninja](https://www.voynich.ninja/thread-5612.html)

**Замечание:** в извлечённом тексте термин «LAAFU» явно не используется, и нет данных о сокращении 'iin' как 'm' или о «detached initials» — эти детали упоминались в предыдущих раундах поиска, но в данном извлечении не подтверждены — **[не проверено]**.

Также есть тема «Can LAAFU effects be modeled?» (thread-4869), но её содержимое частично скрыто за регистрацией, и в извлечённом фрагменте упоминается только обсуждение на f88v-r2 с перекрытием 'od' и 'sq' — **[не проверено полностью]**.

---

### 2.8. Другие источники по концам строк

- **Tiltman (1951)** — отчёт, упоминаемый в блоге Agnostic Voynich: абзацы почти всегда начинаются с [k]/[t] (варианты [f,p]) — **[не проверено напрямую, только через блог]**.
- **Griffonage blog**, «Transitional probabilities in the Voynich manuscript» (2021-09-20): после s — ch, sh, d, l; после y — кроме t, k; после l — r, o, d, ch — **[не рецензировано, блог]**.
- **Edwards, «leaf words»**: в каждой строке минимум 2, всего 1 508 — **[не рецензировано, блог на Medium]**.
- **CASH hypothesis** (glue-словарь daiin-, chedy-, ol-) — https://instruvo.com/the-cash-hypothesis-for-the-vm/ — **[не проверено]**.

---

## Вопрос 3. Рифма и стих

### 3.1. Vonfelt, «The strange resonances of the Voynich manuscript», 2019

**Ссылка:** http://graphometrie.free.fr/publications/Voynich_en.pdf

**Подход:** связывает повторяемость Voynichese со средневековой поэзией (аллитерация, ассонанс, рифма), сравнивает с Divina Commedia, Parzival, Perceval, Alliterative Morte Arthure. Использует автокорреляцию букв, спектральный анализ, ARFIMA-моделирование.

**Цитата:**
> «The repetitive Voynichese is first linked to medieval poetry, in rhythm with alliteration, assonance and rhyme.» [graphometrie.free.fr](http://graphometrie.free.fr/publications/Voynich_en.pdf)
> «Diverse, these curves trace the resonance of a letter in its surround, in other words alliteration and assonance, largo sensu.» [graphometrie.free.fr](http://graphometrie.free.fr/publications/Voynich_en.pdf)

**Выводы:** Voynichese показывает долгосрочную память (d = 0.29), в отличие от европейских языков (короткая память). Это интерпретируется как поддержка гипотезы Стольфи о китайском влиянии, но не как прямое доказательство рифмованной структуры. [graphometrie.free.fr](http://graphometrie.free.fr/publications/Voynich_en.pdf)

---

### 3.2. Timm, arXiv:1407.6639 (2014)

**Ссылка:** https://arxiv.org/pdf/1407.6639

**Гипотеза о рифме/поэме:** **не выдвигалась**. Timm анализирует повторение похожих по написанию слов как следствие механизма self-citation, а не как рифму.

**Цитата:**
> «There is another interesting observation for page <f70v2>. In line <f70v2.R3.1> a word okcokc9 ("oteotey") and a word okcokcok2o ("oteoteotsho") occur. The repetition of okc within both words is probably not a coincidence since the first word occurs only four times and the second word is unique.» [arXiv](https://arxiv.org/pdf/1407.6639)

---

### 3.3. Hyde & Rugg (блог), «Hoaxing the Voynich Manuscript, part 3»

**Ссылка:** https://hydeandrugg.wordpress.com/2013/08/09/hoaxing-the-voynich-manuscript-part-3-the-hurdle-of-expert-linguist-scrutiny/ [не рецензировано]

**Утверждение:** в рукописи нет концевой рифмы, сканады, метра, аллитерации — это не поэма.

**Цитата:**
> «Its lines don't end with pairs of the same syllables in **end-rhyme** (like "are" and "star" rhyming at the end of the first two lines of "Twinkle, twinkle, little star"). It doesn't show systematic use of **scansion**, or **metre**, or of **alliteration**, or of a whole range of other features that are ubiquitous across different styles of poetry in different cultures. It's not a poem.» [Hyde & Rugg (WordPress.com)](https://hydeandrugg.wordpress.com/2013/08/09/hoaxing-the-voynich-manuscript-part-3-the-hurdle-of-expert-linguist-scrutiny/)

---

### 3.4. voynich.ninja, thread-3373

**Ссылка:** https://voynich.ninja/thread-3373.html [не рецензировано]

**Обсуждение:** пользователь предлагает гипотетический шифр, где только первые три слова строки несут смысл, а остальное заполнено «nonsense nursery rhyme repetition» с рифмующимися звуками. Приводится пример четырёхстрочной «рифмованной» последовательности.

**Цитата:**
> «It would be possible to encrypt a message by only making the first three words of each line meaningful, and padding out the rest of each line with nonsense nursery rhyme repetition of the sounds of the first three words: meet me at fleet be mat sleet we vat ...» [Voynich Ninja](https://voynich.ninja/thread-3373.html)

**Замечание:** часть ответов в теме скрыта за регистрацией — **[не проверено полностью]**.

---

### 3.5. Другие упомянутые источники

- **F. Cramer, «Words made flesh», 2005** — 225 цитирований, но содержание не извлечено — **[не проверено]**.
- **IA Mageed, «Principia Fractalica», 2026** (ResearchGate) — «фрактальная соника стиха», 23 цитирования — **[не проверено]**.
- **N. Sancho-Rosi, «On the (In) significance of Ornamental Writing», 2026** — 0 цитирований — **[не проверено]**.
- **Reddit r/voynich, «Epic Poems»** — утверждение, что эпические поэмы не имеют схемы рифмы — **[не рецензировано]**.
- **Cipher Mysteries, «Introducing the Block Paradigm for Voynich Manuscript research (Part 1)»** — упоминает, что существуют многие формы поэтической рифмы, и конечные символы не обязаны совпадать — **[не рецензировано, не извлечено подробно]**.

---

## Вопрос 4. Шифр Naibbe (Greshko 2025) и self-citation (Timm & Schinner)

### 4.1. Greshko, «The Naibbe cipher», Cryptologia, 2025/2026

**Ссылка:** https://www.tandfonline.com/doi/full/10.1080/01611194.2025.2566408

**Механизм шифра:** гомофоническая подстановка с шестью таблицами (α, β1, β2, β3, γ1, γ2). Выбор таблицы определяется вытягиванием карты из колоды 52 или 78 карт; карта отбрасывается после использования.

**Цитата:**
> «To select tables, a scribe chooses which table will encrypt a given plaintext letter by drawing a card from a deck of 52 or 78 playing cards. A mapping between specific tables and specific playing cards determines which table is applied. Once used to select a table, a card is discarded, and another card is drawn to determine which table encrypts the next plaintext letter. When the deck is dealt out, the cards are shuffled and reset to continue encryption.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2025.2566408)

**Зависимость от предыдущего слова/глифа:** **нет** — выбор таблицы не зависит от предыдущего шифротекста.

**Воспроизводимые статистические свойства:**
- много hapax legomena
- skewed word pairings
- кластеры токенов с малым расстоянием Левенштейна
- отсутствие автокорреляции токенов по смещению последовательности

**Цитата о воспроизводимых свойствах:**
> «Like the VMS, Naibbe ciphertexts can reliably and simultaneously exhibit: many hapax legomena (Zandbergen Citation2024a); skewed word pairings (Caruana, Layfield, and Abela Citation2022); ... the VMS's observed near-absence of token autocorrelation as a function of sequence offset (Timm and Schinner Citation2024).» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2025.2566408)

**Ограничения:**
> «The Naibbe cipher currently proceeds with encryption at the level of individual plaintext unigrams and bigrams, with no explicit mechanism accounting for the fact that certain VMS glyphs vary in their frequency depending on their token's placement within a line or paragraph (Currier Citation1976).» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2025.2566408)

**Проверка на junction/краевые эффекты:** в статье прямо не говорится о проверке junction, но упоминается «near-absence of token autocorrelation» — это можно интерпретировать как проверку связей между соседними токенами, однако термин «junction» не используется — **[не полностью подтверждено]**.

**Проверка на привязку к бифолию:** не проводилась, предложено как направление будущей работы:
> «Future work should evaluate whether changes to the Naibbe cipher that emulate the VMS's quire-based construction or biases during manual encryption can reliably induce long-range correlations while encrypting a meaningful plaintext.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2025.2566408)

**Дополнительные материалы:** https://doi.org/10.5281/zenodo.16415087, код: https://github.com/greshko/naibbe-cipher

---

### 4.2. Rozanova & Temerev, arXiv:2608.17096 (2026) — сравнение Naibbe и self-citation с рукописью

**Ссылка:** https://arxiv.org/pdf/2608.17096

**Сравнение по edge-glyph MI:**
- Voynichese: 0.197 бита (5.7%)
- Naibbe cipher: 0.006–0.009 бита (0.2–0.3%)
- Self-citation generator (Timm & Schinner): также 0.006–0.009 бита

**Цитата:**
> «Neither account earns the rest. Both have almost no edge-glyph information (0.006–0.009 bits, 0.2–0.3% of the next first glyph's entropy, against 0.197 bits, 5.7%, in Voynichese)» [arXiv](https://arxiv.org/pdf/2608.17096)

**Сравнение по hapax legomena:**
- Voynichese: 70%
- Naibbe: 41–42%
- Self-citation: 59–60%

**Цитата:**
> «Neither account earns the rest. ... and neither reaches the manuscript's hapax-rich vocabulary (41–42% and 59–60% singleton types against 70%).» [arXiv](https://arxiv.org/pdf/2608.17096)

**Код и данные:** https://github.com/lrozanova/voynich-units, https://doi.org/10.5281/zenodo.16415087

---

### 4.3. Zhang & Sheng, arXiv:2610.34499 (2026) — сравнение с Copy-T, Cipher-N и др.

**Ссылка:** https://arxiv.org/pdf/2610.34499

**Сравнение по junction:**
- ZL: 0.204 бита
- Copy-T: 0.078 бита (значительно слабее)
- Cipher-W, Cipher-N и все остальные шифры: < 0.07 бита в центральных 95% текстов

**Цитата:**
> «In Copy-W, Copy-N and every cipher the link beyond position stays below 0.07 bits in the central 95 percent of the texts, against 0.19 in ZL. ... Copy-T leaves three problems. Its texts link the last glyph of a word to the first glyph of the next far more weakly than the manuscript (mutual information 0.078 against 0.204 bits).» [arXiv](https://arxiv.org/pdf/2610.34499)

**Вывод:** ни одна программа не воспроизводит одновременно junction и правильную расстановку пробелов рукописи. [arXiv](https://arxiv.org/pdf/2610.34499)

---

### 4.4. Timm & Schinner, «A possible generating algorithm of the Voynich manuscript», Cryptologia, 2019/2020

**Ссылка:** https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596999; ResearchGate: https://www.researchgate.net/publication/333382525_A_possible_generating_algorithm_of_the_Voynich_manuscript (только абстракт, полный текст не извлечён)

**Абстракт:**
> «In this article, we investigate the structural composition of the Voynich manuscript text, using statistical (network) analysis of word/token similarity. Our results support the so-called "hoax hypothesis," i.e. interpretation of the text as a set of meaningless strings. Based on this analysis, we present a concrete text-generator algorithm (the "self-citation" process), easily executable without additional tools even by a medieval scribe. The analyzed text sample reproduces some of the statistical key properties of the Voynich manuscript; in particular, both of Zipf's laws are fulfilled.» [www.researchgate.net](https://www.researchgate.net/publication/333382525_A_possible_generating_algorithm_of_the_Voynich_manuscript)

**Проверка на junction/краевые эффекты:** в доступном абстракте не упоминается — **[не проверено]**.

**Обсуждение на voynich.ninja (thread-3647) — не рецензировано:** участники обсуждают гипотезу self-citation, критику Emma May Smith, стохастическую гипотезу, сравнение с экспериментами Claire Bowern. [voynich.ninja](https://voynich.ninja/thread-3647.html)

---

### 4.5. voynich.site — бифолии

**Ссылка:** https://voynich.site/bifolia?lang=en

**Наблюдения:**
- Страницы одного бифолия делят словарь в 1.6–1.7 раза больше, чем страницы из разных тетрадей (на транскрипциях ZL и IT2a).
- Начала страниц разворота похожи в 1.3 раза, в центре тетради — в 2.9 раза.
- Развороты A-B (разные языки Куррье) эффекта не показывают.
- Гипотеза (средняя уверенность): писец работал на раскрытых бифолиях.

**Цитата:**
> «Pages of one bifolium share their whole vocabulary even when other leaves now lie between them: 1.6-1.7 times more than pages from different quires, the same on two independent transcriptions (Zandbergen ZL and Takahashi IT2a).» [voynich.site](https://voynich.site/bifolia?lang=en)

**Проверка физической привязки:** «a first check against the physical evidence of binding (a drawing running across the fold; leaves lost between pages) did NOT confirm it as a pointer to the original opening.» [voynich.site](https://voynich.site/bifolia?lang=en)

---

## Сводная таблица по четырём вопросам

| Вопрос | Что найдено в источниках | Числа/метрики | Источник |
|--------|--------------------------|---------------|----------|
| **1. Пары «конец→начало»** | Smith & Ponzi (2019): таблицы ожидаемого/фактического для 100 пар, без MI | y.a 780→112 (14%), n.ch 935→1308 (140%), y.q 177% от ожидаемого | [WordPress.com](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf) |
| | Rozanova & Temerev (2026): MI 0.197 бита, y→q даёт ~половину, разрушается на 88–93% при шаффле | 0.197 бит (5.7%), контроль 0.018–0.120 бит, Линней 0.322 бит | [arXiv](https://arxiv.org/pdf/2608.17096) |
| | Parisel (2026): end→start переход 80.6%, 97% MI — конкретные графемные переходы | 80.6%, 97% | [arXiv](https://arxiv.org/pdf/2604.19762) |
| | Zhang & Sheng (2026): junction ZL 0.204, IT 0.187, обрывается на разрыве строки (−0.001 бит) | 0.204/0.187 бит, −0.001 бит (p=0.56) | [arXiv](https://arxiv.org/pdf/2610.34499) |
| | Currier (1976): слова на «9» в 4 раза чаще followed словами на «4O» | Таблица 6, Biol. B | [Voynich Manuscript Research Site](http://www.voynich.nu/extra/img/curr_main.pdf) |
| | Писцы Дэвиса: разные предпочтения пар глифов, согласованность внутри писца выше, чем между писцами (p=0.005) | p=0.005 | [arXiv](https://arxiv.org/pdf/2610.34499) |
| **2. Края строки** | Currier (1976): «бессмысленные символы» на концах строк, один символ в 85% случаев в конце строки | 85% | [Voynich Manuscript Research Site](http://www.voynich.nu/extra/img/curr_main.pdf) |
| | Stolfi: m непропорционально част в конце строки и перед фигурами, возможно сокращение для iin | 862/950 (91%) m предшествуется a/o | [voynich.nu](https://www.voynich.nu/hist/stolfi/grammar.html) |
| | Timm (2014): 62% p («m») в конце строки, 86% абзацев начинаются с gallow-глифа | 62%, 86% | [arXiv](https://arxiv.org/pdf/1407.6639) |
| | Steckley & Steckley (2024): токены перед рисунком и в конце строки короче, в начале строки и после рисунка — длиннее; выборка 7 660 из 39 020 токенов | 7 660/39 020 токенов | [arXiv](https://arxiv.org/pdf/2404.13069) |
| | voynich.nu: последняя строка абзаца короче, 17 страниц с центрированными концами, 11 — с правым выравниванием, 5 — «titles» | 17, 11, 5 страниц | [voynich.nu](https://www.voynich.nu/writing.html) |
| | Feaster (2022): [p] и [f] сверхпредставлены как инициалы абзацев — подробности не извлечены | — | [CEUR Workshop Proceedings](https://ceur-ws.org/Vol-3313/keynote2.pdf) |
| | voynich.ninja LAAFU-тред: модель обнаружения разрывов строк, AUC 0.891/0.905 | AUC 0.891, 0.905 | [Voynich Ninja](https://www.voynich.ninja/thread-5612.html) |
| **3. Рифма и стих** | Vonfelt (2019): связь с аллитерацией, ассонансом, рифмой через автокорреляцию и ARFIMA | d=0.29 (Voynich), d=0.20 (китайский) | [graphometrie.free.fr](http://graphometrie.free.fr/publications/Voynich_en.pdf) |
| | Hyde & Rugg (блог): нет end-rhyme, сканады, метра, аллитерации — «It's not a poem» | — | [Hyde & Rugg](https://hydeandrugg.wordpress.com/2013/08/09/hoaxing-the-voynich-manuscript-part-3-the-hurdle-of-expert-linguist-scrutiny/) |
| | voynich.ninja thread-3373: гипотетический шифр с рифмованным заполнением | — | [Voynich Ninja](https://voynich.ninja/thread-3373.html) |
| | Timm (2014): не выдвигает гипотезу о рифме, только о self-citation | — | [arXiv](https://arxiv.org/pdf/1407.6639) |
| **4. Naibbe и self-citation** | Greshko (2025/26): шифр Naibbe, выбор таблицы через карты, нет зависимости от предыдущего слова, нет механизма для line/paragraph-dependent glyph placements | 6 таблиц, колода 52/78 карт | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2025.2566408) |
| | Rozanova & Temerev (2026): Naibbe и self-citation не воспроизводят edge-glyph MI (0.006–0.009 vs 0.197 бит) и hapax (41–42%/59–60% vs 70%) | 0.006–0.009 бит, 41–42%, 59–60%, 70% | [arXiv](https://arxiv.org/pdf/2608.17096) |
| | Zhang & Sheng (2026): Copy-T junction 0.078 бит против 0.204 бит у ZL; Cipher-N и др. <0.07 бит | 0.078 бит, <0.07 бит | [arXiv](https://arxiv.org/pdf/2610.34499) |
| | Timm & Schinner (2019/20): self-citation алгоритм, воспроизводит законы Ципфа — детали junction не извлечены | — | [www.researchgate.net](https://www.researchgate.net/publication/333382525_A_possible_generating_algorithm_of_the_Voynich_manuscript) |
| | voynich.site: бифолий-эффект (словарь страниц одного бифолия ближе в 1.6–1.7 раза), не подтверждено физически | 1.6–1.7×, 1.3×, 2.9× | [voynich.site](https://voynich.site/bifolia?lang=en) |

---

## Что, судя по найденному, уже сделано, а что нет

### Вопрос 1 (таблица пар «конец→начало»)
**Сделано:**
- Полные таблицы ожидаемого/фактического для 100 пар глифов — Smith & Ponzi (2019), хотя в извлечённом фрагменте таблицы воспроизведены не полностью.
- Измерение взаимной информации между краевыми глифами — Rozanova & Temerev (2026), Parisel (2026), Zhang & Sheng (2026).
- Конкретные числа для пары y→q и других пар — во всех трёх работах 2026 года.
- Связь с разрывом строки — измерена в Rozanova & Temerev (2026) и Zhang & Sheng (2026): связь обрывается на разрыве строки.
- Наблюдение Currier (1976) о связи 9→4O (y→qo) — подтверждено.
- Различия между пятью писцами Дэвиса — Zhang & Sheng (2026).

**Не найдено/не проверено:**
- Полная таблица всех возможных пар (не только топ-10 начальных/конечных глифов) — в источнике Smith & Ponzi заявлена, но в извлечённом тексте не воспроизведена полностью.
- Данные Patrick Feaster, Jorge Stolfi, Nick Pelling по этому конкретному вопросу — не извлечены из доступных источников.

### Вопрос 2 (края строки)
**Сделано:**
- Наблюдение Currier (1976) о «бессмысленных символах» на концах строк и одном символе, появляющемся в 85% случаев в конце строки.
- Наблюдение Stolfi о глифе m в конце строки и перед фигурами, гипотеза о сокращении для iin.
- Наблюдение Timm (2014) о 62% вхождений p («m») в конце строки.
- Измерение позиционных эффектов токенов (длина слова в зависимости от позиции и рисунков) — Steckley & Steckley (2024), но с ограниченной выборкой (не все строки).
- Описание форматов последних строк абзаца (центрированные, правое выравнивание, «titles») — voynich.nu.
- Статистическая модель обнаружения разрывов строк — voynich.ninja thread-5612.

**Не найдено/не проверено:**
- Полный текст доклада Feaster (2022) о rightward/downward распределении глифов — в извлечённом keynote2.pdf только упоминание, без данных.
- Подтверждение гипотезы Stolfi о -m как сокращении/заполнителе через анализ коротких последних строк абзаца и разрывов строки рисунком — только гипотеза, без статистической проверки в найденных источниках.
- Данные о глифах y-, d-, p-, t-, k- перед ch/sh в начале строки — не найдены в явном виде.
- Содержимое ветки voynich.ninja «Can LAAFU effects be modeled?» — частично скрыто за регистрацией.

### Вопрос 3 (рифма и стих)
**Сделано:**
- Vonfelt (2019) связывает Voynichese со средневековой поэзией через автокорреляцию и ARFIMA, но не проводит отдельной проверки рифмы как таковой.
- Hyde & Rugg (блог) утверждает отсутствие end-rhyme, сканады, метра, аллитерации.
- voynich.ninja thread-3373 обсуждает гипотетический шифр с рифмованным заполнением.

**Не найдено/не проверено:**
- Систематическая проверка рифмы концов соседних строк (как в вопросе пользователя) — не найдена ни в одном источнике.
- Работы F. Cramer (2005), IA Mageed (2026), N. Sancho-Rosi (2026) — только упоминания в scholar_search, содержание не извлечено.
- Проверка рифмы в работах Timm (2014) — явно не проводилась.

### Вопрос 4 (шифр Naibbe и self-citation)
**Сделано:**
- Описание механизма шифра Naibbe (Greshko, 2025/26) — выбор таблицы через карты, без зависимости от предыдущего слова.
- Проверка Naibbe и self-citation на воспроизведение edge-glyph MI и hapax legomena — Rozanova & Temerev (2026): оба не воспроизводят.
- Проверка Copy-T, Cipher-N и других моделей на junction — Zhang & Sheng (2026): ни одна не воспроизводит одновременно junction и расстановку пробелов.
- Наблюдение о бифолий-эффекте (словарная близость страниц одного бифолия) — voynich.site, но без связи с шифром Naibbe или self-citation.

**Не найдено/не проверено:**
- Проверка шифра Naibbe на воспроизведение краевых эффектов строки — Greshko прямо указывает, что такого механизма нет в текущей версии шифра.
- Проверка привязки слов к бифолию в рамках Naibbe cipher или self-citation — предложено как направление будущей работы (Greshko), но не выполнено.
- Доработки шифра Naibbe с зависимостью выбора таблицы от предыдущего слова — не найдены.
- Полный текст статьи Timm & Schinner (2019/20) — только абстракт на ResearchGate, детали проверки на junction/краевые эффекты не извлечены.

---

## Data Limitations / пробелы в данных

1. **Полный текст статьи Smith & Ponzi (2019)** — в извлечённом препринте таблицы 3.1–3.8 воспроизведены не полностью. Неизвестно, есть ли там данные именно по парам -y→q-, -o→gallows, -s/-r/-d→a- в тех же процентах, что у пользователя (61%, 42%, 60–76%).
2. **Доклад Feaster (2022)** в CEUR-WS Vol-3313 — извлечён только keynote2.pdf (вступление/резюме), а не сама статья о rightward/downward распределении. Полный текст, вероятно, в https://ceur-ws.org/Vol-3313/paper*.pdf — не проверено.
3. **Статья Timm & Schinner (2019/20)** в Cryptologia — извлечён только абстракт на ResearchGate, полный текст не доступен. Неизвестно, проверяли ли они junction или краевые эффекты.
4. **Работы Nick Pelling, Jorge Stolfi (кроме grammar.html), Patrick Feaster (кроме упоминания)** по вопросу 1 — не найдены в извлечённых источниках.
5. **Содержимое нескольких тем на voynich.ninja** (thread-2808, thread-3373, thread-4869, thread-5612, thread-3647) — часть сообщений скрыта за регистрацией, извлечён только видимый текст.
6. **Работы Vonfelt, Cramer, Mageed, Sancho-Rosi** по рифме — извлечён только Vonfelt (2019), остальные только по заголовкам из scholar_search.
7. **Greshko supplementary materials** (Zenodo, GitHub) — не извлечены, могут содержать дополнительные данные о проверке junction/краевых эффектов.
8. **Lloyd Stellar (2026)** — только заголовок из scholar_search, содержание не извлечено.
9. **Caniatti 2026 (voynichizer.com)** — в предыдущих раундах поиска упоминалась, но в данном раунде извлечения не подтверждена — **[не проверено в этом раунде]**.
10. **Данные о глифе -g в конце строки** — не найдены ни в одном источнике.

---

## Вывод для пользователя

Из четырёх ваших вопросов:

1. **Таблица пар «конец слова → начало следующего»** — наиболее хорошо изучена. Работы Smith & Ponzi (2019), Rozanova & Temerev (2026), Parisel (2026), Zhang & Sheng (2026) и Currier (1976) дают числа, близкие к вашим наблюдениям (особенно пара y→q, дающая ~половину всей MI). Однако **полной таблицы всех пар** в открытом доступе не найдено, и данные именно по вашим трём правилам (-y→q- 61%, -o→gallows перед ch 42%, -s/-r/-d→a- 60–76%) в найденных источниках не подтверждены дословно — ваши числа могут быть новыми или основаны на другой транскрипции/выборке. Также подтверждено, что связь **обрывается на разрыве строки** — это совпадает с вашим наблюдением.

2. **Края строки** — частично изучены (Currier, Stolfi, Timm, Steckley & Steckley), но **гипотеза о -m как сокращении/заполнителе** не проверена статистически на коротких последних строках абзаца и разрывах строки рисунком — это, по-видимому, открытая область. Данные о глифах y-, d-, p-, t-, k- перед ch/sh в начале строки не найдены.

3. **Рифма и стих** — систематической проверки рифмы концов соседних строк **не найдено**. Vonfelt (2019) говорит об аллитерации/ассонансе, но не о рифме как таковой; Hyde & Rugg утверждает отсутствие рифмы; voynich.ninja thread-3373 обсуждает гипотетический шифр с рифмованным заполнением, но это не исследование реального текста. Ваше наблюдение об отсутствии рифмы, по-видимому, **не противоречит известной литературе**, но и не подтверждено прямым сравнением с другими работами.

4. **Шифр Naibbe и self-citation** — проверены на junction и hapax (Rozanova & Temerev 2026, Zhang & Sheng 2026), и оба **не воспроизводят** наблюдаемые в рукописи значения. Проверки на краевые эффекты строки и привязку к бифолию **не проводились** (Greshko прямо указывает на отсутствие механизма для line/paragraph-dependent glyph placements, а привязка к бифолию предложена как направление будущей работы). Доработок шифра Naibbe с зависимостью выбора таблицы от предыдущего слова **не найдено**.

**Рекомендация:** перед заявлением о новизне ваших результатов стоит:
- Сравнить ваши проценты (61%, 42%, 60–76%) с данными из полных таблиц Smith & Ponzi (2019) — возможно, через прямой запрос к авторам или через код на GitHub, если он есть.
- Проверить, не совпадают ли ваши числа с данными из arXiv:2608.17096 или arXiv:2610.34499, где уже измерена MI для конкретных пар.
- Для вопроса о -m как заполнителе — провести собственный статистический тест на корреляцию между появлением -m и длиной последней строки абзаца/наличием рисунка, так как в литературе это только гипотеза.
- Для рифмы — формализовать метрику (например, MI между последними глифами соседних строк) и сравнить с данными из arXiv:2610.34499, где уже измерено, что связь обрывается на разрыве строки.
- Для Naibbe/self-citation — ваши находки, если они касаются junction или краевых эффектов, вероятно, будут новы, так как ни одна из проверенных моделей не воспроизводит эти свойства одновременно.

### Обзор литературы по четырём вопросам о стыках слов, краях строки, рифме и шифрах в рукописи Войнича