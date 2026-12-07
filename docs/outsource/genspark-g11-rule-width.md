# Ответ на три вопроса о связи «конец слова → начало слова»

Ниже собраны результаты поиска по трём направлениям, которые вы запросили. К сожалению, полный текст ряда источников (особенно статьи Smith & Ponzi 2019 в Cryptologia и некоторых статей по средневековой палеографии) не удалось получить — в таких случаях я указываю это явно и помечаю соответствующие утверждения как **[DATA NOT AVAILABLE]** или «не проверено». Там, где текст статьи доступен (arXiv-препринты 2026 года, Springer, CEUR-WS, voynich.ninja), я привожу конкретные цифры и цитаты.

---

## 1. Статистические методы подсчёта «значимых клеток» в разреженных таблицах сопряжённости

### 1.1 Конфигурационный частотный анализ (Configural Frequency Analysis, CFA)

**Источник:** [Wikipedia](https://en.wikipedia.org/wiki/Configural_frequency_analysis); [von Eye, 2002/2003 — книга, не доступна полностью](https://www.taylorfrancis.com/books/mono/10.4324/9781410606570/configural-frequency-analysis-alexander-von-eye); [Schrepp, 2006](https://pubmed.ncbi.nlm.nih.gov/16709279/); [Gutiérrez-Peña, 2012](https://www.psychologie-aktuell.com/fileadmin/download/ptam/3-2012_20120925/05_Gutierrez-Pena.pdf).

**Идея метода:** CFA, введённый Gustav A. Lienert в 1969 году, ищет в таблице сопряжённости конфигурации (клетки или комбинации категорий), частота которых значимо отличается от ожидаемой по некоторой базовой модели (обычно модели независимости). Такие конфигурации называются **типами** (встречаются чаще ожидаемого) и **анти-типами** (встречаются реже) [Wikipedia](https://en.wikipedia.org/wiki/Configural_frequency_analysis).

**Слабые места:**
- Зависимость от выбора базовой модели (base model) — разные базовые модели дают разные наборы типов/анти-типов [Wikipedia](https://en.wikipedia.org/wiki/Configural_frequency_analysis).
- Проблема множественного тестирования: при большом числе клеток требуется коррекция уровня значимости (Bonferroni и др.) [Wikipedia](https://en.wikipedia.org/wiki/Configural_frequency_analysis).
- В работе Schrepp (2006) проводится симуляционное исследование способности CFA обнаруживать типы/анти-типы, но детали о работе с крайне разреженными таблицами в доступном фрагменте не раскрыты [PubMed](https://pubmed.ncbi.nlm.nih.gov/16709279/).
- **Применение к границам слов:** в найденных источниках не обнаружено примеров применения CFA именно к парам «конец слова — начало слова» в естественных языках. **[DATA NOT AVAILABLE — поиск не дал таких примеров]**.

### 1.2 Лог-линейные модели с отбором взаимодействий (log-linear models with interaction selection)

**Источники:** [Vinciotti & Wit, 2026, Statistics and Computing](https://link.springer.com/article/10.1007/s11222-026-10959-w); [Friedlander, 2016, arXiv](https://arxiv.org/pdf/1611.07505); [Conde Llinares, 2011, диссертация](https://researchrepository.ul.ie/entities/publication/1886d041-fb56-4564-8a0c-1f11a3898da9); [Vermunt, 2005](https://research.tilburguniversity.edu/files/636945/esbs2005c.pdf).

**Идея метода:** Лог-линейная модель задаёт логарифм ожидаемой частоты клетки как линейную комбинацию эффектов (главные эффекты, взаимодействия). Отбор модели (какие взаимодействия включать) делается по информационным критериям — BIC или AIC [Vinciotti & Wit, 2026](https://link.springer.com/article/10.1007/s11222-026-10959-w).

**Слабые места (по Vinciotti & Wit, 2026):**
- При очень больших и разреженных таблицах оценка максимального правдоподобия (MLE) может не существовать.
- Численная нестабильность: вероятности клеток становятся близки к нулю, что создаёт проблемы точности при вычислении likelihood.
- При малом числе наблюдений в подтаблицах оценка некоторых эффектов становится плохой; это ухудшается с ростом размерности таблицы, но может быть исправлено регуляризацией (ridge) [Springer](https://link.springer.com/article/10.1007/s11222-026-10959-w).
- Для огромных таблиц предлагается использовать subsampling нулевых клеток (zero-deflated Poisson likelihood) или degenerate logistic regression — оба подхода имеют небольшую потерю эффективности по сравнению с полным likelihood [Springer](https://link.springer.com/article/10.1007/s11222-026-10959-w).

**Применение к границам слов:** в найденных источниках не обнаружено примеров применения лог-линейного отбора клеток именно к парам «конец—начало» слова в естественных языках. **[DATA NOT AVAILABLE]**.

### 1.3 Поиск клеток-выбросов через «минимальные паттерны» (minimal patterns)

**Источники:** [Kuhnt, Rapallo, Rehage, 2014, Statistics and Computing](https://link.springer.com/article/10.1007/s11222-013-9382-8); [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622); [Sripriya & Srinivasan, 2020/2018](http://www.bomsr.com/8.3.2020/1-13%20T.%20P.%20Sripriya.pdf); [Jeriomova, 2021](https://epublications.vu.lt/object/elaba:81590312/).

**Идея метода:** Выбросы определяются как клетки с необычной частотой относительно лог-линейной пуассоновской модели независимости. Строятся «минимальные паттерны» — подмножества клеток, покрывающие более половины данных и имеющие невырожденную матрицу плана; по ним оцениваются параметры модели, и клетки, сильно отклоняющиеся от предсказания, помечаются как выбросы. Предложены алгоритмы OMP и OMPC [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622).

**Слабые места (прямо stated в статье):**
- «In particular, the behavior of our algorithms for large sparse tables, or for tables with zero cell counts, still needs to be explored» — поведение на больших разреженных таблицах и таблицах с нулевыми клетками **не исследовано** [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622).
- Обнаружение затруднено, когда несколько выбросов находятся в одной строке или столбце, а также когда доля выбросов среди клеток велика [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622).
- Может существовать несколько минимальных паттернов, дающих разные наборы выбросов — требуется предметное суждение [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622).

**Проверка на симулированных данных:** да, в статье есть симуляционное исследование с таблицами 3×3, 4×4, 10×10 и внедрёнными выбросами; методы сравниваются по доле правильно идентифицированных выбросов и «нормальных» клеток [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622).

**Применение к границам слов:** не найдено примеров применения этого метода к сандхи/liaison в естественных языках. **[DATA NOT AVAILABLE]**.

### 1.4 Разреженные модели со штрафом (penalized/sparse log-linear models)

**Источники:** [Dahinden et al., 2007, BMC Bioinformatics](https://link.springer.com/article/10.1186/1471-2105-8-476); [Friedlander, 2016, arXiv](https://arxiv.org/pdf/1611.07505); [Vinciotti & Wit, 2026](https://link.springer.com/article/10.1007/s11222-026-10959-w).

**Идея:** Использование L1- или ridge-штрафа в лог-линейной модели для отбора взаимодействий в условиях разреженности.

**Слабые места:** не раскрыты в деталях в доступных фрагментах, кроме общих замечаний о численной стабильности и потере эффективности при subsampling [Springer](https://link.springer.com/article/10.1007/s11222-026-10959-w).

### 1.5 Применение к сандхи/liaison в естественных языках

Найденные работы по liaison/сандхи:

- **[Liaisons in French: a corpus-based study](https://www.researchgate.net/publication/250566551_Liaisons_in_French_a_corpus-based_study_using_morpho-syntactic_information)** — 90 000 контекстов liaison, ~45% реализовано; 20 правил liaison проанализированы количественно. Но это не анализ таблицы «конец×начало» в смысле подсчёта значимых клеток, а скорее частотная реализация известных правил.
- **[Durand, 2008, Journal of French Language Studies](https://www.cambridge.org/core/journals/journal-of-french-language-studies/article/french-liaison-in-the-light-of-corpus-data/D6BAC2ACC169C597BBB7A5E02C8FC91C)** — показывает, что для некоторых предлогов частота liaison крайне низка (après 0/126, avant 2/9).
- **[/r/-sandhi studies** (Pavlík 2016, Mompean 2022) — статистическое моделирование реализации /r/-сандхи, но не в формате таблицы сопряжённости с подсчётом «сколько клеток отклоняется».
- **Sanskrit sandhi** — упоминается в контексте NLP, но без статистики по клеткам таблицы [arXiv:2010.12940](https://arxiv.org/html/2010.12940v1).

**Вывод по вопросу 1:** ни в одном из найденных источников не обнаружено прямого применения перечисленных методов (CFA, log-linear с BIC, minimal patterns, penalized models) именно к задаче подсчёта *количества* значимых пар «конец слова — начало слова» в естественном языке с получением числа таких пар как основного результата. Ближайшие работы — по французскому liaison — считают долю реализованных liaison, а не число «типов» в таблице сопряжённости.

---

## 2. Рукопись Войнича: кто считал значимые сочетания через пробел

### 2.1 Smith & Ponzi (2019)

**Источник:** [Cryptologia 43(6), 2019](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596998); [препринт на agnosticvoynich.wordpress.com](https://agnosticvoynich.wordpress.com/wp-content/uploads/2019/06/glyph-combinations-across-word-breaks-in-the-voynich-manuscript-preprint.pdf); [ResearchGate](https://www.researchgate.net/publication/333581329_Glyph_combinations_across_word_breaks_in_the_Voynich_manuscript).

**Что измерено:** зависимость между последним глифом одного слова и первым глифом следующего.

**Главные числа (из доступных фрагментов):**
- Упоминается, что комбинация **[y.q]** значительно чаще ожидаемого, а **[n.q]** — значительно реже [CEUR-WS, Feaster 2022](https://ceur-ws.org/Vol-3313/paper12.pdf).
- Полный текст статьи с таблицей частот и точным числом значимых клеток **не доступен** через crawler (ResearchGate требует запроса полного текста, Tandfonline — платный доступ). **[DATA NOT AVAILABLE — точное число значимых пар/клеток не найдено в доступных фрагментах]**.

**Цитата:** «The last and first glyphs of adjacent words show some dependency, and certain glyph combinations are more or less likely to occur» [ResearchGate](https://www.researchgate.net/publication/333581329_Glyph_combinations_across_word_breaks_in_the_Voynich_manuscript).

### 2.2 Rozanova & Temerev (2026)

**Источник:** [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).

**Что измерено:** нормализованный индекс «интернальности» (internality index) на основе PMI-подобной меры для пар глифов на границах токенов.

**Главные числа:**
- Взаимная информация между краевыми глифами: **0.197 бит** (5.7% от энтропии первого глифа следующего токена), что больше, чем в любом контрольном тексте (0.018–0.120 бит) [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).
- Почти половина этой связи приходится на одну пару: **y → q** (вклад 0.097 бит); также значимы **r/s → a** и избегание **y перед ch/sh** [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).
- По диалектам Currier: A — 0.137 бит, B — 0.248 бит [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).
- Эффект разрушается на 88–93% при перемешивании внутри строки [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).

**Число значимых пар:** прямого подсчёта «сколько клеток таблицы отклоняется» в статье нет; упоминается, что **40 пар глифов**, встречающихся не менее 5 раз при обоих типах разделителей, показывают более широкий физический зазор при «certain»-разделителе [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).

**Цитата:** «Nearly half of it is a single pair, y followed by q, with r or s followed by a and the avoidance of y before ch or sh supplying most of the remainder» [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).

### 2.3 Parisel (2026)

**Источник:** [arXiv:2604.19762](https://arxiv.org/pdf/2604.19762).

**Что измерено:** conditional entropy и mutual information для переходов «конец n графем → начало n графем».

**Главные числа:**
- Доля end→start переходов в VMS: **80.6%**, что значительно выше, чем в 4 языках сравнения (19.8%–35.5%) [arXiv:2604.19762](https://arxiv.org/pdf/2604.19762).
- Mutual information на границе слов: **0.230 бит** (сравнение: 0.054–0.173 бит в языках сравнения) [arXiv:2604.19762](https://arxiv.org/pdf/2604.19762).
- Графемы с позиционным соотношением >100:1: **iin** (3958:1, только в конце), **q** (1762:1, только в начале), **in** (541:1), **ir** (473:1), **ch** (327:1) [arXiv:2604.19762](https://arxiv.org/pdf/2604.19762).

**Цитата:** «The VMS cross-boundary end→start transition rate of 80.6% is substantially higher than any of the four comparison languages (19.8%–35.5%)» [arXiv:2604.19762](https://arxiv.org/pdf/2604.19762).

### 2.4 Zhang & Sheng (2026)

**Источник:** [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).

**Что измерено:** шесть мер связи (mutual information в битах), включая связь через пробел и через перенос строки.

**Главные числа:**
- Link across the space в рукописи: **0.204 бит** (в 29 открытых текстах — 0.034–0.144 бит) [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).
- После удаления неопределённых пробелов (ZLj): **0.170 бит** [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).
- Связь через перенос строки: **−0.001 бит** (p = 0.56), тогда как в открытых текстах она продолжается на следующую строку с силой 0.68–1.30 от внутристроковой [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).
- Корреляция PMI внутри слов и через пробелы для пар, встречающихся ≥5 раз: **0.49** в ZL против −0.09–0.33 в открытых текстах [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).

**Цитата:** «The link ends at the line break. The last glyph of a line and the first glyph of the next line of the same paragraph share no more than position gives (−0.001 bits, p = 0.56)» [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).

### 2.5 Caniatti / voynichizer (2026)

**Источник:** [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Что измерено:** два правила типа liaison.

**Главные числа:**
- Правило 1: перед gallows слово начинается с **qo-** после слов на -y, -o, -d (59–64% случаев) и с **o-** после -n, -r, -s, -m (qo- только 23–27%) [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).
- Правило 2: слово оканчивается на **-r** перед словами на a- (85%) и на **-l** перед k-, t-, d-, l-, s-, q- (63–86%) [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Цитата:** «They have the shape of rules such as English a/an or French liaison; they say nothing about the sounds behind them, and they are compatible with a phonetically written language» [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Примечание:** это не рецензируемая публикация, а препринт/блог-исследование — помечаю как **не рецензировано**.

### 2.6 Voynich.ninja — тема «Liaisons»

**Источник:** [voynich.ninja thread-6265](https://www.voynich.ninja/archive/index.php/thread-6265-3.html).

**Что измерено:** обсуждение статистики начала строк и liaison-подобных эффектов.

**Главные числа (из обсуждения):**
- qo в начале строки: 48% от o-слов в целом, но варьирует по секциям: Balneo 76%, Herbal A 42%, Stars 31% [voynich.ninja](https://www.voynich.ninja/archive/index.php/thread-6265-3.html).
- y/o/qo перед gallows в начале строки: 75% (44% для y отдельно), что меньше, чем внутри строки (83% после o/y/l; 94% после n/r/d/s/m) [voynich.ninja](https://www.voynich.ninja/archive/index.php/thread-6265-3.html).
- da и sa в начале строки: 96% и 94% соответственно [voynich.ninja](https://www.voynich.ninja/archive/index.php/thread-6265-3.html).

**Примечание:** это форумное обсуждение, **не рецензировано**, и в ходе обсуждения участник признаёт, что его первоначальные оценки (99%) были ошибочны после пересчёта.

### 2.7 Другие работы

- **Feaster (2022), CEUR-WS** — обсуждает word-break combinations Smith & Ponzi, но не даёт собственного подсчёта числа значимых клеток [CEUR-WS](https://ceur-ws.org/Vol-3313/paper12.pdf).
- **Stafford (2022), CEUR-WS** — «Seven Habits of Highly Eccentric Paragraphs», упоминает Smith & Ponzi в библиографии, но фокус на позиционных эффектах внутри параграфов, не на подсчёте клеток таблицы сопряжённости [CEUR-WS](https://ceur-ws.org/Vol-3313/paper13.pdf).
- **Lloyd Stellar (2026)** — измеряет excess mutual information между словами на разных лагах, но не даёт числа значимых пар «конец—начало»; ограничивает словарь 300 наиболее частотными типами для контроля смещения [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).

---

## 3. Практики письма и шифрования до 1500 года с зависимостью формы знака от соседнего слова

### 3.1 Итальянские рукописи: удвоение согласной после предлога

**Источники:** [languagemiscellany.com](https://languagemiscellany.com/2026/03/syntactic-doubling-of-italian-consonants/); [funetics.com](https://www.funetics.com/topic/B0?ht-comment-id=27489279); [chadcygan.commons.gc.cuny.edu](https://chadcygan.commons.gc.cuny.edu/2012/03/14/italian-diction-phrasal-doubling/); [belcantobootcamp.com](https://belcantobootcamp.com/vaccai-summer-2020/saturday-phrasal-doubling-and-assimilation/).

**Что найдено:** описание явления «syntactic doubling» (raddoppiamento sintattico) в итальянском — удвоение начальной согласной после определённых слов (предлогов, союзов). Примеры: *già fatto*, *ho parlato*.

**Ограничения:** ни один из источников не даёт оцифрованного корпуса с подсчётом частоты этого явления в средневековых итальянских рукописях, и не подтверждает конкретно примеры *a llui*, *da mme* в рукописях до 1500 года. **[DATA NOT AVAILABLE — подтверждение именно этих форм в датированных рукописях не найдено]**.

### 3.2 Греческие рукописи: подвижное ν (movable nu)

**Источники:** [Wikipedia](https://en.wikipedia.org/wiki/Movable_nu); [Dickinson College Commentaries](https://dcc.dickinson.edu/grammar/age/ellision-and-movable-nu); [Textkit forum](https://www.textkit.com/t/movable/16869); [academia.edu — «Movable nu in Archaic Greek Epigraphic Prose»](https://www.academia.edu/5983395/Movable_nu_in_Archaic_Greek_Epigraphic_Prose).

**Что найдено:** подвижное ν — это необязательная конечная -ν, добавляемая к некоторым формам в древнегреческом, обычно перед словом, начинающимся с гласной, чтобы избежать hiatus.

**Ограничения:** не найдено статистического исследования частоты использования подвижного ν в оцифрованном корпусе греческих рукописей с разбивкой по контекстам. Упоминается, что в некоторых изданиях Нового Завета подвижное ν присутствует всегда или варьирует, но без чисел [Logos Community forum](https://community.logos.com/forums/topic/199245-searching-for-presenceabsence-of-movable-nu-in-greek-nt/). **[DATA NOT AVAILABLE — статистика по корпусу не найдена]**.

### 3.3 Средневековые латинские сокращения (scribal abbreviations)

**Источники:** [Wikipedia — Scribal abbreviation](https://en.wikipedia.org/wiki/Scribal_abbreviation); [Library of Congress guide](https://guides.loc.gov/manuscript-facsimiles/deciphering-scribal-abbreviations); [Pettersson et al., «Quantifying Medieval Scribal Habits» (West Norse manuscripts)](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf); [Cappelli's Dizionario — упомянут, но не доступен](https://www.facebook.com/fb-answers/medieval-latin-scribal-abbreviations/).

**Что найдено:**
- Сокращения делятся на suspension (усечение конца слова), contraction (усечение середины), superscript letters, special signs [Pettersson et al.](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).
- В исследовании Pettersson et al. (West Norse manuscripts, 1200–1425 гг.) изучается частота сокращений, но **не зависимость формы сокращения от следующего слова** — исследуются частотные и хронологические паттерны, а не контекстно-зависимые варианты [Pettersson et al.](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).
- Упоминается, что один и тот же знак сокращения может использоваться для разных целей (лексической и графемно-фонетической), но без привязки к следующему слову [Pettersson et al.](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).

**Ограничения:** не найдено примера, где форма сокращения в конце слова систематически зависит от первой буквы следующего слова в латинских рукописях до 1500 года. **[DATA NOT AVAILABLE]**.

### 3.4 Шифры XIV–XV вв.: null-символы и позиционно-зависимые знаки

**Источники:** [Láng et al., Cryptologia 2025](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2024.2396800); [ciphermysteries.com — Fifteenth century cryptography](https://ciphermysteries.com/2016/07/06/fifteenth-century-cryptography); [voynich.ninja — «Most Common Use of Nulls in 15th Century Cipher Text»](https://www.voynich.ninja/archive/index.php/thread-3381.html).

**Что найдено:**
- **Key ID-2373 (1450–1496)**, австрийская национальная библиотека: инструкция «Quidquid erit inter istud signum O et istud o nihil importabit» — всё между знаками O и o является null [Tandfonline](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2024.2396800).
- Инструкции по размещению null-символов: «placed betweene every word, aswell to distinguish the words as to trouble the discipherer» (Key ID-362); размещение определённых букв как null в конце каждого слова для обозначения границы слова (Key ID-415) [Tandfonline](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2024.2396800).
- Полиалфавитный номенклатурный шифр (Key ID-1601, немецкий, датируется более поздним периодом, не XIV–XV вв.) с позиционно-зависимыми таблицами: значение цифры зависит от TABLE_ID и COLUMN_ID, которые сдвигаются между таблицами [Tandfonline](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2024.2396800).
- На voynich.ninja утверждается, что EVA «y» может быть null-символом, но это форумное утверждение, не подкреплённое источником [voynich.ninja](https://www.voynich.ninja/archive/index.php/thread-3381.html) — **не рецензировано**.

**Ограничения:** из найденных источников только Key ID-2373 датирован непосредственно 1450–1496 гг.; большинство примеров с null-символами и позиционно-зависимыми таблицами относятся к XVI–XVIII вв. **[DATA NOT AVAILABLE — мало примеров именно XIV–XV вв. с оцифрованным текстом]**.

### 3.5 Позиционные варианты букв в других скриптах

**Источник:** [Lindemann & Bowern, arXiv:2010.14697](https://arxiv.org/pdf/2010.14697).

**Что найдено:** упоминается, что многие символы Voynichese встречаются только в начале или конце слова, что напоминает позиционные варианты букв в арабском, иврите и греческом письме [arXiv:2010.14697](https://arxiv.org/pdf/2010.14697).

**Цитата:** «Many Voynichese characters are only found at the beginning or end of a word, which resembles the positional variants of letters in the Arabic script» [arXiv:2010.14697](https://arxiv.org/pdf/2010.14697).

**Ограничения:** это сравнение, а не исследование исторических скриптов с оцифрованным текстом и подсчётом форм.

---

## Сводные таблицы

### Таблица 1. Статистические методы для подсчёта значимых клеток в разреженных таблицах сопряжённости

| Метод | Источник | Слабые места | Применялся к границе слов? |
|-------|----------|--------------|---------------------------|
| Конфигурационный частотный анализ (CFA) | [Wikipedia](https://en.wikipedia.org/wiki/Configural_frequency_analysis); [Schrepp, 2006](https://pubmed.ncbi.nlm.nih.gov/16709279/) | Зависимость от базовой модели; проблема множественного тестирования; неясна работа с крайне разреженными таблицами | **[DATA NOT AVAILABLE]** — примеров не найдено |
| Лог-линейные модели с отбором по BIC/AIC | [Vinciotti & Wit, 2026](https://link.springer.com/article/10.1007/s11222-026-10959-w); [Friedlander, 2016](https://arxiv.org/pdf/1611.07505) | MLE может не существовать в разреженных таблицах; численная нестабильность; потеря эффективности при subsampling | **[DATA NOT AVAILABLE]** — примеров не найдено |
| Выбросы через минимальные паттерны | [Kuhnt et al., 2014](https://link.springer.com/article/10.1007/s11222-013-9382-8); [arXiv:1207.2622](https://arxiv.org/pdf/1207.2622) | Поведение на больших разреженных таблицах и таблицах с нулевыми клетками не исследовано; трудности при нескольких выбросах в одной строке/столбце | **[DATA NOT AVAILABLE]** — примеров не найдено |
| Разреженные модели со штрафом (penalized log-linear) | [Dahinden et al., 2007](https://link.springer.com/article/10.1186/1471-2105-8-476); [Vinciotti & Wit, 2026](https://link.springer.com/article/10.1007/s11222-026-10959-w) | Общие проблемы численной стабильности в высокоразмерных разреженных таблицах | **[DATA NOT AVAILABLE]** — примеров не найдено |
| Анализ liaison в естественных языках (французский) | [de Mareüil et al.](https://www.researchgate.net/publication/250566551_Liaisons_in_French_a_corpus-based_study_using_morpho-syntactic_information); [Durand, 2008](https://www.cambridge.org/core/journals/journal-of-french-language-studies/article/french-liaison-in-the-light-of-corpus-data/D6BAC2ACC169C597BBB7A5E02C8FC91C) | Считает долю реализованных liaison, а не число «типов» в таблице сопряжённости | Да, но не в формате подсчёта клеток таблицы |

### Таблица 2. Работы о рукописи Войнича: что посчитано и число сочетаний

| Работа | Что посчитано | Число сочетаний / ключевые цифры |
|--------|---------------|----------------------------------|
| Smith & Ponzi, 2019, Cryptologia | Зависимость последнего глифа слова от первого глифа следующего | **[DATA NOT AVAILABLE]** — точное число значимых пар не найдено в доступных фрагментах; упоминаются пары [y.q] (чаще) и [n.q] (реже) [CEUR-WS](https://ceur-ws.org/Vol-3313/paper12.pdf) |
| Rozanova & Temerev, 2026, arXiv:2608.17096 | Mutual information между краевыми глифами | 0.197 бит общей связи; ~50% от пары y→q (0.097 бит); также r/s→a и избегание y перед ch/sh; 40 пар глифов с ≥5 вхождениями при обоих типах разделителей [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096) |
| Parisel, 2026, arXiv:2604.19762 | Conditional entropy и MI для end→start переходов | 80.6% end→start переходов; MI = 0.230 бит; графемы с позиционным соотношением >100:1: iin (3958:1), q (1762:1), in (541:1), ir (473:1), ch (327:1) [arXiv:2604.19762](https://arxiv.org/pdf/2604.19762) |
| Zhang & Sheng, 2026, arXiv:2610.34499 | Шесть мер связи (MI в битах) | Link across space: 0.204 бит (рукопись) против 0.034–0.144 бит (открытые тексты); связь через перенос строки: −0.001 бит [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499) |
| Caniatti, 2026, voynichizer.com (не рецензировано) | Два liaison-подобных правила | Правило 1: qo- после -y/-o/-d (59–64%), o- после -n/-r/-s/-m (qo- 23–27%); Правило 2: -r перед a- (85%), -l перед k/t/d/l/s/q- (63–86%) [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf) |
| Voynich.ninja (форум, не рецензировано) | Статистика начала строк и liaison-эффектов | qo в начале строки: 48% в целом, 76% (Balneo), 42% (Herbal A), 31% (Stars); y/o/qo перед gallows: 75% в начале строки, 83–94% внутри строки [voynich.ninja](https://www.voynich.ninja/archive/index.php/thread-6265-3.html) |
| Lloyd Stellar, 2026 | Excess mutual information между словами на разных лагах | Ограничение словаря до 300 типов; 61.1% токенов сохранено в VMS [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf) |

### Таблица 3. Практики письма и шифрования до 1500 года

| Практика | Где и когда | Сколько форм задевает | Есть ли оцифрованный текст |
|----------|-------------|------------------------|---------------------------|
| Итальянское syntactic doubling (raddoppiamento) | Итальянские рукописи, период не уточнён в источниках | Не указано точно; примеры: già fatto, ho parlato | **[DATA NOT AVAILABLE]** — оцифрованный корпус с подсчётом не найден |
| Греческое подвижное ν | Древнегреческие и византийские рукописи | Не указано точно; добавляется перед гласной | **[DATA NOT AVAILABLE]** — статистика по корпусу не найдена |
| Латинские scribal abbreviations (suspension, contraction) | Средневековые латинские и вестнорские рукописи (1200–1425) | Не зависит от следующего слова в изученных данных | Да, корпус Menota/Emroon, ~350k исландских и ~720k норвежских слов [Pettersson et al.](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf), но без анализа зависимости от следующего слова |
| Null-символы в шифрах | Key ID-2373, 1450–1496 (Австрия); Key ID-362, Key ID-415 (даты не уточнены) | Не указано точно; null размещается между словами или в конце слова | Частично — инструкции приведены в [Láng et al., 2025](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2024.2396800), но оцифрованный зашифрованный текст не приведён |
| Полиалфавитный номенклатурный шифр | Key ID-1601, немецкий, более поздний период (не XIV–XV вв.) | Зависит от TABLE_ID и COLUMN_ID (10×10 таблиц) | Да, инструкция приведена в [Láng et al., 2025](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2024.2396800) |
| Позиционные варианты в арабском/иврите/греческом | Не датировано в найденном источнике | Не указано точно | **[DATA NOT AVAILABLE]** — только упоминание в [Lindemann & Bowern, 2020](https://arxiv.org/pdf/2010.14697) |

---

## Ограничения поиска и не найденная информация

1. **Полный текст Smith & Ponzi (2019) в Cryptologia** не удалось получить — доступны только аннотация и упоминания в других работах. Точное число значимых клеток/пар в их таблице сопряжённости **[DATA NOT AVAILABLE]**.

2. **Применение CFA, лог-линейных моделей с BIC, minimal patterns к границам слов в естественных языках** — ни одного примера не найдено. Это либо действительно не исследовано, либо не попало в результаты поиска.

3. **Конкретные примеры a llui, da mme в тосканских/южноитальянских рукописях до 1500 года** с оцифрованным текстом — не найдены. Найденные источники говорят об итальянском syntactic doubling в целом, без привязки к конкретным рукописям.

4. **Статистика по подвижному ν в греческих рукописях** — найдены только общие описания явления, без количественных данных по корпусу.

5. **Шифры XIV–XV вв. с оцифрованным текстом** — найден только один конкретный пример (Key ID-2373, 1450–1496) с инструкцией о null-символах; большинство других примеров относятся к более позднему периоду.

6. **Тема «Liaisons» на voynich.ninja** — это форумное обсуждение, не рецензируемый источник; данные в нём противоречивы и корректируются в ходе дискуссии.

Если нужно, могу углубить поиск по конкретным подвопросам (например, отдельно по CFA в лингвистике, или по шифрам с null-символами в конкретных архивах), но для этого потребуются дополнительные поисковые запросы, которые я не могу сделать в этом ответе из-за ограничения на число вызовов инструментов.