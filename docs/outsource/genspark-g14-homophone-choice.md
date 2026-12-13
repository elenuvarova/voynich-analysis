# Исследование источников по выбору омофонов в исторических шифрах и статье Zhang & Sheng (arXiv 2610.34499)

Ниже собраны сведения, которые удалось извлечь из доступных источников по трём заявленным вопросам. Там, где источник не даёт числа, цитаты или конкретного примера — это явно помечено как «не найдено в источнике» или «не проверено». Форумы и блоги помечены как «не рецензировано».

---

## 1. Исторические свидетельства: как выбирали омофоны шифровальщики XV–XVII веков

### 1.1. Инструкции в ключах шифров (Láng, Megyesi, Kopal и др., 2025)

Статья **«Cipher key instructions in early modern Europe: analysis and text edition»** (Cryptologia, 2025) анализирует инструкции, сопровождавшие более 1600 шифровальных ключей из 10 европейских стран [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800).

**Что измерено/описано:** авторы приводят дословные цитаты из инструкций на латыни, английском, французском, немецком и итальянском языках, касающиеся выбора омофонов.

**Главные цитаты:**

- Латинская инструкция (Key ID-443):  
  > «Numeris quos Literæ Alphabeticæ geminos habent, promiscuè utendum esse, ut e.g., a modò per 25, modò per 49 designetur: hoc enim ad significatum numeri occultandum plurimum valet.»  
  — «Числа, которые буквы алфавита имеют по два, следует использовать без разбора, так, чтобы, например, a обозначалось то через 25, то через 49: это весьма способствует сокрытию смысла числа.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800)

- Латинская инструкция (Key ID-700, 707):  
  > «Claves pro singulis literis, ideo linae, ut alternatim usurpentur.»  
  — «Ключи для отдельных букв, следовательно, линии, [предназначены] для попеременного использования.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800)

- Латинская инструкция о гласных:  
  > «Vocales quarum notae alternatim cum superioribus adhibendae.»  
  — «Гласные, знаки которых следует применять попеременно с вышеуказанными.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800)

- Английская инструкция (Key ID-362, 1614–1617):  
  > «The numbers 1. 2. 3. 9. 10. 60. 61. 62. shall be nullities, and are to be placed betweene every word, aswell to distinguish the words as to trouble the discipherer. Every vowell shall have three changes at choyce of the writer as thus.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800)

**Главный вывод из источника:** инструкции предписывали **чередовать (alternatim, promiscue)** омофоны, чтобы затруднить частотный анализ. Однако авторы отмечают:  
> «Recurring suggestions about the varied use of homophones indicate that users were often content to use only one code element of the letters of the alphabet, usually the first, which essentially made the homophonic table monoalphabetic.»  
— то есть на практике писцы часто игнорировали инструкции и использовали только один вариант, обычно первый в списке [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800).

**Чего нет в источнике:** нет данных о том, выбирали ли писцы омофон, похожий на соседний знак, или повторяли уже написанное на странице — такие инструкции в проанализированных ключах не найдены.

---

### 1.2. Папские шифры XVI–XVIII веков (Lasry, Megyesi, Kopal, 2021)

Статья **«Deciphering papal ciphers from the 16th to the 18th Century»** (Cryptologia, 2021) [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2020.1755915).

**Что измерено:** восстановление ключей папских шифров, анализ гомофонных соответствий.

**Главные числа/факты:**
- Гомофоны определялись как набор кодов, отображающихся на один элемент открытого текста (например, буква e могла кодироваться как 02 или 20).
- Алгоритм Automated Homophones Recovery находил пары вроде 26=62, 2=212, 19=76, причём пара 26/62 интерпретировалась как намеренный паттерн («digits in reverse order») для облегчения шифрования [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2020.1755915).
- Homophone Detection tool искал коды, появляющиеся в одинаковом контексте (одни и те же n предшествующих и последующих цифр).

**Цитата:**  
> «In homophonic ciphers, regular elements may be represented by more than one regular code. For example, the letter e may be encoded as either 02 or 20.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2020.1755915)

**Чего нет в источнике:** нет данных о том, выбирали ли писцы омофон, похожий на уже написанный на странице, или о локальных повторах в процессе шифрования. Также не найдена информация о доле ошибок писца при шифровании в этой статье (упоминаются лишь «historical enciphering errors or (modern) transcription errors» без количественной оценки).

---

### 1.3. Письма Марии Стюарт (Lasry, Biermann, Tomokiyo, 2023)

Статья **«Deciphering Mary Stuart's lost letters from 1578-1584»** (Cryptologia, 2023) [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677).

**Что измерено:** расшифровка 55+ зашифрованных писем Марии Стюарт, восстановление гомофонного шифра с номенклатурой.

**Главные числа/факты:**
- Шифр был гомофонным с номенклатурой: для большинства букв алфавита было **два гомофона**, для остальных — один [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677).
- Найдены систематические ошибки шифрования, объяснённые одновременным использованием нескольких таблиц шифра для разных получателей.

**Цитата об ошибках:**  
> «We stumbled upon numerous obscure passages, which were either unintelligible or contained a large number of spelling errors. Upon closer examination, we identified recurrent patterns of enciphering errors unlikely to be just the sporadic errors expected when enciphering long letters.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677)

**Конкретный пример ошибки:**  
> «OFFPSEZ instead of the expected OFFENSEZ (offended), likely due to the fact that the symbol for the letter p, [symbol], is similar to the symbol for EN, [symbol], but without the dot.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677)

**О выборе гомофонов:**  
> «While we were able to observe some variety in handwriting styles and choices of specific homophones during encryption, we could not establish who actually enciphered Mary's letters.» — то есть явного паттерна выбора гомофонов установить не удалось [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677).

**Чего нет в источнике:** нет данных о процентном распределении использования гомофонов (равномерно ли они использовались) — источник лишь констатирует структуру шифра (2 гомофона для большинства букв, 1 для остальных), но не частоту их применения.

---

### 1.4. Copiale Cipher (Knight, Megyesi, Schaefer, 2011)

Статья **«The Copiale Cipher»** (Proceedings of BUCC 2011) [ACL Anthology](https://aclanthology.org/W11-1202.pdf).

**Что измерено:** расшифровка 105-страничного гомофонного шифра XVIII века.

**Главные числа/факты:**
- Распределение символов шифра «far from flat», самый частый символ ^ встречался 412 раз [ACL Anthology](https://aclanthology.org/W11-1202.pdf).
- Автоматическая кластеризация показала, что группы символов (например, все буквы с циркумфлексом A, E, I, O, U) ведут себя схожим образом в контексте, что позволило отобразить их все на одну букву открытого текста (E).

**Цитата:**  
> «While a well-executed homophonic cipher will employ a flat letter frequency distribution, to confound analysis, we guessed that the Copiale cipher is not optimized in this regard.» [ACL Anthology](https://aclanthology.org/W11-1202.pdf)

**Связь с выбором гомофонов:** в более поздней работе Caniatti (2026, см. раздел 3 ниже) отмечается, что копиист Copiale демонстрирует **отрицательное согласие** между соседними словами (agreement −0.18, до −0.48 для u), что интерпретируется как ротация гомофонов — то есть после использования одного символа для буквы копиист склонен использовать другой в следующем слове [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

---

### 1.5. Другие источники

- **Cipher Museum** — обзор гомофонной подстановки как «ответа криптографов Ренессанса на частотный анализ», с примером распределения символов (E → 12, 37, 44, 71, 83 и т.д.), но без данных о реальном выборе писцами [ciphermuseum.com](https://ciphermuseum.com/ciphers/homophonic.html).
- **Probabilistic World** — описание номенклатуры Марии Стюарт: 23 буквы, по 4 гомофонных заместителя на букву, 31 null-символ, но без данных о паттернах выбора [Probabilistic World](https://www.probabilisticworld.com/birth-evolution-cryptographic-codes/).
- **Héder, Antal** — найдена ссылка на статью «Wrong Design of Cipher Keys» (HistoCrypt 2022), но содержание не было загружено, поэтому данные о распределении гомофонов в работах Héder/Antal **не проверено** [hcportal.eu](https://hcportal.eu/pdf/HistoCrypt_2022_KeyDesign.pdf).
- **Tudor cipher** — в источниках не найдено конкретных данных о распределении гомофонов в тюдоровских шифрах.

---

## 2. Номенклатуры и гомофонные таблицы с визуально похожими символами

### 2.1. Использование диакритик в номенклатурах (Megyesi et al., 2022/2024)

Статья **«Keys with nomenclatures in the early modern Europe»** (Cryptologia, 2022/2024) [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2113185).

**Главные числа:**
- Диакритики использовались в **40% номенклатур XV века** для различения кодов [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2113185).
- Диакритики встречались чаще всего с графическими знаками (G), затем с буквами алфавита (A), реже с цифрами (D).
- В XV веке ≈93% таблиц были простой подстановкой; к XVIII веку ≈23% таблиц содержали гомофоны и ≈17% — полифоны [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2113185).

**Цитата:**  
> «Instead of introducing new symbols, diacritics could be used to distinguish between codes (see Figure 21). Diacritics appear in 40% of the nomenclatures from the 15th century to separate codes, but their usage became less frequent over time as digits became more popular for encoding.» [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2113185)

**Чего нет в источнике:** конкретных примеров пар гомофонов, различающихся только точкой или штрихом (например, «символ с точкой» vs «символ без точки»). Источник описывает общую практику, но не приводит конкретных пар символов из ключей.

---

### 2.2. Пример из писем Марии Стюарт

В статье Lasry, Biermann, Tomokiyo (2023) приведён пример, где символ для буквы **p** похож на символ для слога **EN**, но без точки, что привело к ошибке шифрования (OFFPSEZ вместо OFFENSEZ) [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677). Это можно рассматривать как пример визуально похожих гомофонов/кодов, хотя формально это не гомофоны одного знака, а разные коды (буква vs слог), которые писец перепутал из-за визуального сходства.

---

### 2.3. Папские шифры

В статье Lasry, Megyesi, Kopal (2021) упоминается, что в некоторых шифрах нули могли объяснять кажущиеся гомофоны (например, 2 = 82 = 28, если 8 — нуль), но это не пример намеренного создания визуально похожих гомофонов [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2020.1755915).

---

### 2.4. Итого по вопросу 2

Найдено **одно подтверждённое свидетельство** использования визуально похожих символов (точка как различитель в шифре Марии Стюарт) и **статистические данные** о частоте использования диакритик в номенклатурах (40% в XV веке). Конкретных примеров таблиц, где гомофоны одного знака намеренно делались похожими (варианты одного знака со штрихом/точкой), в доступных источниках **не найдено** — только общая информация о диакритиках как способе расширения алфавита кодов.

---

## 3. Отклики на Zhang & Sheng arXiv 2610.34499 и связанные работы 2024–2026

### 3.1. Сама статья Zhang & Sheng (2026)

**«Does the Voynich Manuscript Mean Anything? Calibrated Tests Find Little Trace of Language»**, arXiv:2610.34499v2, 4 ноября 2026 [arXiv](https://arxiv.org/pdf/2610.34499).

**Определение copy bias:**  
> «With a probability we call the copy bias, he picks a homophone that equals, or lies one glyph away from, a word he looks at. He looks where the copying programs copy from, namely the word after the source of his last choice, a word of the previous page, the word above and earlier words of the page.» [arXiv](https://arxiv.org/html/2610.34499v1)

**Главные статистические результаты:**
- Word-pair replication: манускрипт достигает 0.071 (ZL) и 0.053 (IT), что ниже всех 28 естественных текстов (диапазон 0.139–0.411) [arXiv](https://arxiv.org/html/2610.34499v1).
- Для пар слов на расстоянии ≥2 слов: ZL достигает 0.028 против 0.055–0.325 у естественных текстов.
- При использовании 150 или 600 наиболее частых типов: ZL достигает 0.069 и 0.070, естественные тексты — не менее 0.138.
- Overdispersion в строках: ZL = 0.731 против 0.895–2.133 у естественных текстов.
- Репликация на уровне страниц: ZL = 0.021–0.024, близко к наименьшему значению среди естественных текстов (0.021).
- Дивергенция между Currier A и B по парам глифов: 0.093 бит; модель Copy-T предсказывает около трети этого значения (0.028–0.032), однключевые шифры — 0.003–0.005.
- Модель Cipher-M2 (двухключевой номенклатурный шифр) проходит проверку на 15 withheld статистиках в пределах 1.6 стандартных отклонений, p-values 0.17 и 0.41.

**Сравнение с историческими практиками:** авторы ссылаются на Naibbe cipher (Greshko, 2025) и номенклатуры как на исторически правдоподобные механизмы [arXiv](https://arxiv.org/html/2610.34499v1).

---

### 3.2. Naibbe cipher (Greshko, 2025)

Статья **«The Naibbe cipher: a substitution cipher that encrypts Latin and Italian as Voynich Manuscript-like ciphertext»** (Cryptologia, 2025) [Taylor & Francis Online](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408).

**Что измерено:** способность шифра воспроизводить статистические свойства Voynich Manuscript.

**Главные числа:**
- Character entropy: 3.86 ± 0.01 (EVA), conditional character entropy: 2.00 ± 0.01 — совпадает со значениями для Voynich B по данным Zandbergen (2024b), Bowern и Lindemann (2021) [Taylor & Francis Online](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408).
- Распределение длин токенов и типов слов — квази-биномиальное, с центром на 5–6 глифах.
- Частотное распределение типов слов следует закону Ципфа и воспроизводит распределение Voynich B; частота наиболее частого типа слов — 2.3 ± 0.1% (Voynich B: 2.1%).

**Механизм выбора гомофонов:** выбор таблицы (из 6) осуществляется путём вытягивания карты из колоды в 52 или 78 карт; после использования карта отбрасывается, колода перетасовывается [Taylor & Francis Online](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408).

**Связь с copy bias:** автор отмечает, что корреляции могут возникать из-за «non-stochastic bursts of table use, word repetition, and line-by-line reuse of ciphertext word types», а также из-за структуры кворумов манускрипта, если шифрование велось по бифолио, а не в финальном порядке повествования. Однако сам шифр **не включает явный механизм copy bias** в своём ядре [Taylor & Francis Online](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408).

---

### 3.3. Работа Lloyd Stellar (2026)

**«Word-Order Information, Page-Anchored Repetition, and a Data-Estimated Generative Model for the Voynich Manuscript»** [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).

**Главные числа:**
- В диапазоне лагов 16 ≤ d ≤ 30: внутри фолио частота почти-идентичных повторений — 34.1 на 1000 пар токенов, между фолио — 25.1 на 1000, отношение ρ = 1.412 (z = 6.4 против нулевой модели) [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).
- На границах параграфов внутри одного фолио: 36.7 против 28.5 на 1000, ρ = 1.29.
- На коротких лагах (1 ≤ d ≤ 5): внутри фолио 40.3, между фолио 16.3 — фактор 2.5.
- Модель B+ воспроизводит 9 из 14 целевых статистик, включая параметр pcopy = 0.50 (вероятность копирования слова с текущего фолио).

**Связь с вопросом пользователя:** в этой работе **не найдено** упоминания коэффициента 1.32 — ближайший показатель ρ = 1.412 (folio boundary) и ρ = 1.29 (paragraph boundary) [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).

---

### 3.4. Работа Torsten Timm (2026)

**«The challenge of analyzing a dynamic text: why the Voynich manuscript resists conventional interpretation»** (Cryptologia, 2026) [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2026.2693462).

Аргументирует, что текст Voynich Manuscript демонстрирует непрерывное развитие (dynamic text), а не статическую систему, и ссылается на «self-citation hypothesis» (копирование и модификация ранее написанных слов) как на объяснение наблюдаемых свойств. Упоминает работу Gaskell and Bowern (2022) о том, что self-citation — интуитивная человеческая стратегия для создания бессмысленного текста длиной более 100 слов. **Конкретных чисел или статистик в доступном фрагменте (абстракте) нет** — только общая аргументация [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2026.2693462).

---

### 3.5. Работа Nicolas Turenne (2026)

**«A generative grammar underlying the Voynich manuscript, the pastiche hypothesis»** (arXiv:2609.20835) [arXiv](https://arxiv.org/pdf/2609.20835).

**Главные числа:**
- 423 различных глифа, 157,300 вхождений, 47 глифов (>10 вхождений) составляют 99.62% всех вхождений.
- 8,383 различных слова, из них 5,886 — hapax legomena (70.2% словаря).
- Наблюдались последовательности из 8 слов с одинаковым начальным глифом; вероятность такого события в естественном языке оценивается как ~1.245×10⁻¹⁰ (равномерная модель) или ~1.50×10⁻⁸ (реалистичная модель на французских данных) [arXiv](https://arxiv.org/pdf/2609.20835).

**Связь с copy bias:** термин «copy bias» не используется, но описывается идея структурированной имитации (pastiche) с повторяющимися паттернами.

---

### 3.6. Работа Davide Caniatti (2026)

**«Hiding a message in a Voynich-like book»** (voynichizer.com, v2, октябрь 2026) [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Главные числа/факты:**
- Копиист Copiale демонстрирует **отрицательное согласие** между соседними словами (agreement −0.18, до −0.48 для u), что интерпретируется как ротация гомофонов: «having used one symbol for a letter, the copyist tends to use another in the next word» [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).
- Voynich Manuscript, напротив, демонстрирует **положительное согласие** (+0.132 между соседними словами по мерам k/t, sh/ch, -ey/-dy) — то есть гомофонная ротация типа Copiale **не поддерживается** для Voynich.
- Копирование со строки выше: слово имеет идентичное или почти идентичное слово в двух строках выше чаще, чем предсказывает словарный состав параграфа (z = 17.4), более чем в два раза чаще, чем в генераторе Timm и Schinner (2020) [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).
- Копирование происходит почти исключительно со строки непосредственно выше (в естественных языках рецидивия распространяется на 3–4 строки); два соседних скопированных слова происходят от двух соседних слов выше, обычно в том же порядке.
- Скопированное слово принимает форму qo-/o- или -l/-r, которая согласуется с его новым соседом, чаще, чем форма его источника (эффект +0.49 против +0.16).
- Копирование прекращается на границах параграфа и страницы.

**Статистические тесты:** проведено 716 экспериментов; 23 теста прошли поправку Холма, 15 — поправку Бонферрони. Классификатор, обученный отличать страницы книг с сообщением от страниц без сообщения, даёт AUC 0.506 (практически случайное угадывание), что говорит о том, что стеганографически скрытое сообщение в Voynich-подобном тексте статистически неотличимо от текста без сообщения [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

---

### 3.7. Работа Parisel (2026)

**«A Quantitative Confirmation of the Currier Language Distinction»** (arXiv:2604.25979) [arXiv](https://arxiv.org/pdf/2604.25979).

**Главные числа:**
- Подтверждение различия Currier A/B с точностью 89.2% на отложенных фолио (Beta-Binomial mixture model, BIC-optimal k=2).
- Обнаружен булев переключатель на уровне фолио (σf ∈ {0,1}), управляющий гласной после ch/sh: в cho-доминантных фолио P(cho|prev=cho) = 0.749 против P(cho|prev=che) = 0.585 (разница +0.165, Z=+5.60, n=1205 переходов); в che-доминантных фолио соответствующие значения 0.287 и 0.169 (разница +0.117, Z=+4.54, n=1892) [arXiv](https://arxiv.org/pdf/2604.25979).

**Связь с copy bias:** термин не используется, но описывается локальная зависимость между соседними словами, которую авторы интерпретируют как возможное следствие «local template clustering», а не последовательного генеративного механизма [arXiv](https://arxiv.org/pdf/2604.25979).

---

### 3.8. Обсуждения на voynich.ninja

На форуме voynich.ninja найдена общая страница раздела «Theories & Solutions», но **конкретной ветки обсуждения статьи Zhang & Sheng 2610.34499 не найдено** в доступных результатах поиска [Voynich Ninja](https://www.voynich.ninja/forum-58.html). Также найдена ветка обсуждения работы Timm & Schinner (2020) о «self-citation», где один из участников отмечает, что метод «doesn't provide useful support for the 'autocopying' theory» [Voynich Ninja](https://voynich.ninja/printthread.php?tid=2790&page=2). Это **не рецензированный источник** (форум).

---

### 3.9. Блог Cipher Mysteries

Пост 2016 года «Voynich statistics, and why Voynichese is not flat...» упоминает, что почти все слова Voynich находятся на малом «расстоянии редактирования» от трёх базовых слов: dain, ol, chedy, но не приводит конкретных чисел или статистик [Cipher Mysteries](https://ciphermysteries.com/2016/01/21/voynich-statistics-and-why-voynichese-is-not-flat/). Это **не рецензированный источник** (блог).

---

## Сводные таблицы

### Таблица 1. Работа — шифр/корпус — как выбирались омофоны — главные числа

| Работа | Шифр / корпус | Как выбирались омофоны | Главные числа / факты | Источник |
|--------|---------------|------------------------|----------------------|----------|
| Láng, Megyesi, Kopal et al. (2025) | >1600 шифровальных ключей, Европа, XV–XVIII вв. | Инструкции предписывали чередование (alternatim, promiscue); на практике часто использовался только первый вариант | 40% ключей с диакритиками в XV в.; к XVIII в. ≈23% таблиц содержали гомофоны | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2024.2396800) |
| Lasry, Megyesi, Kopal (2021) | Папские шифры XVI–XVIII вв. | Гомофоны определялись по контексту (одинаковое окружение); пары вроде 26/62 (обратный порядок цифр) | Homophone Detection tool находил пары 26=62, 2=212, 19=76 | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2020.1755915) |
| Lasry, Biermann, Tomokiyo (2023) | Шифр Марии Стюарт (1578–1584) | 2 гомофона для большинства букв, 1 для остальных; паттерн выбора не установлен | 55+ писем, ~50 000 слов; систематические ошибки из-за использования нескольких таблиц | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677) |
| Knight, Megyesi, Schaefer (2011) | Copiale Cipher (XVIII в.) | Не оптимизированное распределение гомофонов (не flat) | Самый частый символ ^ — 412 вхождений; кластеризация по контексту | [ACL Anthology](https://aclanthology.org/W11-1202.pdf) |
| Caniatti (2026) | Copiale copyist (сравнение с Voynich) | Ротация гомофонов (отрицательное согласие между соседними словами) | Agreement −0.18 (до −0.48 для u) у Copiale; +0.132 у Voynich | [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf) |
| Greshko (2025) | Naibbe cipher | Выбор таблицы через колоду карт (52 или 78 карт) | Character entropy 3.86±0.01 (EVA), conditional entropy 2.00±0.01 | [Taylor & Francis Online](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408) |
| Zhang & Sheng (2026) | Voynich Manuscript (модель Copy-T) | Copy bias: выбор гомофона, равного или на 1 глиф отличающегося от слова, на которое смотрит писец | Word-pair replication: 0.071 (ZL), 0.053 (IT); дивергенция Currier A/B: 0.093 бит | [arXiv](https://arxiv.org/pdf/2610.34499) |
| Lloyd Stellar (2026) | Voynich Manuscript (ZL3b) | Page-bounded copying с вероятностью pcopy=0.50 | ρ=1.412 (folio boundary, лаг 16–30); ρ=1.29 (paragraph boundary) | [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf) |
| Parisel (2026) | Voynich Manuscript (Currier A/B) | Булев переключатель на уровне фолио, влияющий на выбор ch/sh-гласной | P(cho\|prev=cho)=0.749 vs P(cho\|prev=che)=0.585 в cho-доминантных фолио | [arXiv](https://arxiv.org/pdf/2604.25979) |

---

### Таблица 2. Ключ — время и место — похожие омофоны да/нет — пример — источник

| Ключ / шифр | Время и место | Похожие омофоны (да/нет) | Пример | Источник |
|-------------|---------------|--------------------------|--------|----------|
| Шифр Марии Стюарт (Castelnau) | 1578–1584, Франция/Англия | Да (визуальное сходство, приведшее к ошибке) | Символ для p похож на символ для EN без точки → ошибка OFFPSEZ вместо OFFENSEZ | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2160677) |
| Номенклатуры XV–XVIII вв. (Megyesi et al.) | Европа, XV–XVIII вв. | Да (диакритики как способ создания вариантов) | Диакритики в 40% номенклатур XV в., чаще с графическими знаками | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2022.2113185) |
| Папские шифры (Lasry et al.) | Ватикан, XVI–XVIII вв. | Частично (обратный порядок цифр как паттерн) | 26 и 62 как гомофоны (цифры в обратном порядке) | [Taylor & Francis Online](https://www.tandfonline.com/doi/full/10.1080/01611194.2020.1755915) |
| Copiale Cipher | XVIII в., Германия | Нет данных о намеренном создании похожих гомофонов | — | [ACL Anthology](https://aclanthology.org/W11-1202.pdf) |
| Naibbe cipher (Greshko) | 2025, современный эксперимент | Нет (гомофоны выбираются случайно через карты) | 6 таблиц, выбор через колоду карт | [Taylor & Francis Online](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408) |

---

### Таблица 3. Отклик на Zhang & Sheng — где — что говорит

| Работа / источник | Где опубликовано | Что говорит относительно copy bias / сходства слов на странице |
|-------------------|------------------|---------------------------------------------------------------|
| Caniatti (2026) | voynichizer.com (препринт) | Копиист Copiale показывает отрицательное согласие (ротация гомофонов), Voynich — положительное; копирование происходит преимущественно со строки выше (z=17.4) |
| Lloyd Stellar (2026) | lloydstellar.nl (препринт) | Page-anchored repetition с ρ=1.412 на границах фолио; модель B+ с pcopy=0.50 воспроизводит 9 из 14 статистик |
| Timm (2026) | Cryptologia | Аргументирует «dynamic text» и self-citation hypothesis как объяснение свойств Voynich |
| Turenne (2026) | arXiv:2609.20835 | «Pastiche hypothesis» — текст как структурированная имитация; наблюдаются редкие повторения начальных глифов (8 слов подряд) |
| Parisel (2026) | arXiv:2604.25979 | Подтверждение Currier A/B через булев переключатель на уровне фолио; локальная зависимость между соседними словами |
| Greshko (2025) | Cryptologia | Naibbe cipher воспроизводит многие статистики Voynich, но не включает явный copy bias; предполагает, что корреляции могут возникать из-за структуры кворумов |
| Voynich Ninja (форум) | voynich.ninja | Обсуждение работы Timm & Schinner (2020) о self-citation, критика «autocopying theory» — **не рецензировано** |
| Cipher Mysteries (блог) | ciphermysteries.com | Упоминание, что слова Voynich близки к dain, ol, chedy по edit distance — **не рецензировано**, без чисел |

---

## Ограничения и ненайденная информация

1. **Коэффициент 1.32**, упомянутый в запросе пользователя, **не найден** ни в одном из просмотренных источников. Ближайшие найденные значения — ρ=1.412 и ρ=1.29 в работе Lloyd Stellar (2026) [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).

2. **Доля ошибок писца при шифровании** в исторических шифрах (кроме примера с Марией Стюарт) — данные не найдены.

3. **Конкретные примеры таблиц с визуально похожими гомофонами** (точка/штрих как различитель) — найдена только общая статистика о диакритиках (40% номенклатур XV в.), но не конкретные пары символов.

4. **Распределение выбора гомофонов в Tudor cipher, испанских шифрах, шифрах Antal/Héder** — данные не найдены в доступных источниках.

5. **Обсуждения на voynich.ninja конкретно статьи Zhang & Sheng 2610.34499** — не найдены (найден только общий раздел форума).

6. **Процент равномерности использования гомофонов в шифре Марии Стюарт** — источник не даёт количественных данных, только структуру шифра (2 гомофона для большинства букв).

7. Некоторые ссылки на PDF-файлы (например, uu.diva-portal.org, academia.edu) не были успешно загружены/прочитаны, поэтому их содержание не подтверждено.