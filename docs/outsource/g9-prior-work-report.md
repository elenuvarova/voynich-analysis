# G9. Отчёт: кто уже сделал то же, что пять утверждений о новизне (проверка 6 дек 2026)

Метод: WebSearch + WebFetch. Каждая запись ниже открыта мной; что не удалось открыть, помечено «не открыто». Цитаты: «[дословно]» = текст прочитан в полученном тексте страницы/PDF (PDF я сам прогнал через pdftotext); «[через пересказ]» = цитата дана инструментом WebFetch (малая модель), я её байт-в-байт не сверял. Репозиторий не менялся.

## Главное
1. Пункт 1 (бифолий) НЕ новый: Layfield & Davis 2026 (Digital Medievalist 19) сравнили сходство текста в парах страниц «confoliate / facing / conjoint» и в бифолиях, с контролем на средневековых текстах (Aberdeen Bestiary, Speculum Humanae Salvationis) и дошли до гипотезы «синглионов». Это самое важное пересечение; его надо цитировать и отличаться от него. Непроверенные части вашего пункта (то же на обеих сторонах листа, держится внутри руки и языка A/B, не объясняется рисунками, меняются семьи слов, сравнение с немецкими писцами) у них не найдены.
2. Пункт 2: найден один материал, который сравнивает края строки Войнича с 50 средневековыми книгами из CATMuS (artwaste.land, анонимный, не рецензирован). Он пересекается с вашим сравнением 84 рукописей CATMuS; ReF (немецкие) и «оба края сразу» там не видно.
3. Пункт 3: единой меры «дБ на слово» с разложением вклада не найдено. Есть близкие: cross-boundary MI (Parisel 2026, 0,230 бита против 0,054–0,173), token-to-token предсказуемость (Rozanova & Temerev 2026, <1 % против 2–10 %), энтропия следующей буквы против 50 книг (artwaste.land).
4. Пункт 4: сандхи и кельтские мутации с количественным сравнением не найдены. Найдено: Parisel 2026 (80,6 % переходов «класс конца → класс начала», не то же, что ваши «15 пар → 80 %»); упоминание сандхи в комментарии Laibow-Koser (блог); GitHub-PR про сандхи (не открыт, 404).
5. Пункт 5: количественной проверки гипотезы Фридмана по схеме Уилкинса не найдено. Найден только косвенный: arXiv 1611.09122 (сравнение с Эсперанто/Волапюком) и Lindemann & Bowern (311 языков, включая конлайнги).

## Работы по пунктам

### Пункт 1: бифолий и тетради

**A. Layfield, Colin; Davis, Lisa Fagin. «Singulion Structure and the Voynich Manuscript». Digital Medievalist 19 (2026). DOI 10.4000/16k0a, https://journals.openedition.org/digitalmedievalist/2331** (рецензируемый журнал; открыто через WebFetch, прямой curl дал только заглушку 5 КБ).
- Измерено: LSA (TF-IDF, k=75, косинус) на кусках текста; сравнение пар страниц confoliate / facing / conjoint и бифолиев; контроль Aberdeen Bestiary (4 607 терминов, 876 документов), Speculum (3 697 / 809), Войнич (2 161 / 606).
- Числа (по WebFetch): Aberdeen confoliate/facing/conjoint 0,428/0,398/0,207; Speculum 0,398/0,398/0,277; Войнич 0,383/0,298/0,433; confoliate против conjoint p = 0,168; «центральный conjoint выше» лишь в 3 из 9 тетрадей; пересортировка по facing подняла среднее в разделе balneological с 0,461 до 0,517 и в stars с 0,438 до 0,526; из 52 бифолиев все кроме двух (57|66, 85|86) написаны одним писцом.
- Цитаты [дословно по ответу WebFetch на запрос «копируй посимвольно»]: «strong evidence that the Voynich manuscript is not meant to be bound in quires at all (as is the norm) but, instead,» «was originally a collection of individual bifolia meant to be read in sequence (called "singulions").» «it is the _facing_ score that tends to be the lowest of the three» «all four pages of each of the fifty-two extant bifolia were written by a single scribe».
- Пункт 1: совпадает по основному (бифолий связан сильнее, чем разворот). Частоты слов по семьям, A/B, рисунки: не анализируются (WebFetch: «word frequency appears only in the stop-word heuristic»).

**B. Torsten Timm (Voynich Ninja, 12 июля 2026), «The Singulion and the Sequence: A Methodological Review of Layfield and Davis 2026». https://www.voynich.ninja/archive/index.php/thread-5911.html** (не рецензировано; ссылки скрыты для гостей).
- Цитата [через пересказ]: «an elevated textual similarity within physical bifolia, is real and independently confirmed». Приведены числа conjoint против facing по тетрадям: Q1 0,399 / 0,246; Q3 0,394 / 0,268; Q6 0,448 / 0,166; Q7 0,336 / 0,138; Q2 по Layfield & Davis: confoliate 0,273, facing 0,301, conjoint 0,206 (обратный знак). Ссылка на Timm 2014: «37:5 ratio for words occurring seven or eight times, across consecutive sheets».
- Ответы Davis и др. видны только частично; страница 2 темы не открыта.

**C. Тема «New article by Layfield & Davis», Voynich Ninja, стр. 3 из 5. https://www.voynich.ninja/archive/index.php/thread-5896-3.html** (не рецензировано). Torsten [дословно]: «the bifolium-level production pattern — the scribe writing sheet by sheet, with inside facing pages most similar». nablator [дословно, обрезано]: «This pattern of abundance of m on consecutive pages but NOT on facing pages contradicts Torsten's». Вывод: на форуме уже обсуждают пространственный паттерн внутри бифолия (в том числе знак «m»), т.е. пересечение с вашей «одинаково на обеих сторонах листа».

**D. Тема «Bifolio as a functional unit?», Voynich Ninja, 13–15 дек 2025. https://www.voynich.ninja/printthread.php?tid=5131** (не рецензировано). Гостям виден только первый пост, Bernd [дословно]: «has it ever been tested if there are textual similarities within a bifolio (4 pages on the same vellum sheet)?» Все ответы (tavie, LisaFaginDavis, dashstofsk, nablator, Aga Tentakulus, kckluge) скрыты («Register or login to view the content»). Что именно они сообщили, неизвестно.

**E. Zandbergen, René, voynich.nu/extra/rz_lang.html, 2024 (не рецензировано).** [дословно по WebFetch] «all four (or more) pages in a bifolio tend to be classified the same, still largely holds, but there are plenty of exceptions.» Это пересечение с «держится внутри A/B»: A/B-метка в основном общая для бифолия, но не как частоты слов.

**F. Parisel, Christophe. «A Quantitative Confirmation of the Currier Language Distinction». arXiv 2604.25979 (28 апр 2026).** 185 фолио (108 A, 77 B). [дословно] «since Currier’s original assignment correlates with quire boundaries.» Бифолии не анализируются (WebFetch: «The page does not mention bifolios»). Переходы внутри одной тетради с сменой языка дают скачок соотношения на 58 % больше (p = 6,89e-5).

**G. Sterneck, Polish, Bowern. «Topic Modeling in the Voynich Manuscript». arXiv 2107.02858 (2021)** (прочитано через pdftotext). Темы совпадают с «писец + предмет»; номера тетрадей (1–18) использованы как категории; бифолии отдельно не анализируются.

**H. Davis, Lisa Fagin 2020, Manuscript Studies** (у вас уже есть). **Stolfi, Note 052/053** (https://www.ic.unicamp.br/~stolfi/voynich/work/Notes/053/Note-053.txt): сама страница не открылась (HTTP 403); сведения только из сводки поиска (порядок страниц по частотам слов, пометка «TO BE REDONE WITH NEW TRANSCRIPTION»): не открыто.

**I. Академия-отчёт, https://www.academia.edu/180128705** (самоописанный «exploratory report», не рецензирован, автор не установлен; открыть не удалось, HTTP 403). По сводке поиска: «conjugate leaves (two halves of the same bifolium) are not more similar (ZL3b, p = 0.60...)». Противоречит пункту 1 и A. Только из сводки, не открыто.

### Пункт 2: края строки и средневековые рукописи

**J. Anonymous, «Is the Voynich Manuscript a Real Language? Its Statistics Against 50 Medieval Books». https://artwaste.land/strata/is-the-voynich-manuscript-a-language/** (дата записи 26 сентября 2026; автор не указан; не рецензирован, заявлено «pre-registered» и «outside audit of sources»). ZL 3b против 50 книг CATMuS Medieval (латынь, французский, кастильский, средненидерландский, итальянский; 42 рукописи + 8 ранних печатных; ≈800 000 слов). По WebFetch: на конце строки «only verse and one Castilian scribe's line-final s» достигают значения Войнича; на начале строки только печатное оглавление; значения: конец строки 0,089, начало 0,149; энтропия следующей буквы второго порядка 2,03–2,36 бита против 3,06–3,72; повтор соседних слов ≈1,5× случайного против ≤0,37 у всех 50. Цитаты [через пересказ]: «The failures taught more than the successes: both of them are texts whose lines or neighbours are not running sentences.» «Nobody can read the Voynich manuscript. Anyone can measure it.»
- Совпадает с пунктами 2 и частично 3. Не совпадает: нет немецких рукописей ReF, нет формулировки «оба края отмечены одновременно».

**K. Feaster, Patrick. «Rightward and Downward Grapheme Distributions in the Voynich Manuscript». CEUR-WS Vol-3313 paper12 (2022)** (у вас Feaster 2022 уже есть). Прочитано: [дословно] «the preference of [m] and [g] for the ends of lines»; сравнение со стихами: «In Virgil’s Aeneid, for example, if we compare homologous word pair sets ending [es] and [ibus], the [es] set has a midline average rightwardness score of 0.399 with 343 tokens, while the [ibus] set scores 0.708 with 390 tokens». То есть одна латинская контрольная вещь (Вергилий), не корпус рукописей эпохи. Там же прямая связь с пунктом 4: [дословно] «Positional factors of precisely this kind do in fact appear to underlie the anomalous frequency counts of the word-break combinations [y.q] and [n.q].»

**L. Stafford, Tavi. «Seven Habits of Highly Eccentric Paragraphs». CEUR-WS Vol-3313 paper13 (2022).** Прочитано по pdftotext: позиция слова в абзаце/строке и «gallows», различия между писцами; сравнения с другими рукописями нет.

**M. Currier, Prescott, 1976; Vogt, Elmar 2012, «The Line as a Functional Unit in the Voynich Manuscript: Some Statistical Observations».** Currier цитирован у Feaster: [дословно] «that the line is a functional entity…and that the occurrence of certain symbols is governed by the position of a ‘word’ in a line». Vogt 2012: только упоминание в библиографии (по поиску); сам текст не открыт.

**N. Voynich Ninja thread 5021, 4869 (LAAFU и алгоритм переноса строк; Stolfi: «trivial line-breaking algorithm»)** известны мне только из сводки поиска; темы не открыты. Тема 5718, стр. 4 открыта: все ответы скрыты («Register or login to view the content»).

### Пункт 3: единая мера предсказуемости

**O. Parisel, Christophe. «Evidence of Layered Positional and Directional Constraints in the Voynich Manuscript». arXiv 2604.19762 v2 (17 июня 2026)** (у вас Parisel 2026, но этот пункт пересекается с 3 и 4). Прочитано по pdftotext. Абстракт [дословно]: «97% of cross-boundary MI resides in specific within-class grapheme transitions rather than in class-level labels» и «an 80.6% end-class→start-class transition rate, both quantitatively distinct from the comparison languages». Числа: взаимная информация через границу слова 0,230 бита (Войнич) против 0,054–0,173 (английский, французский, иврит, арабский); после перемешивания слов остаётся 21 % против 14 % у английского. Мера «через границу», но в битах, не дБ/слово; нет разложения по свойствам.

**P. Rozanova, Liudmila; Temerev, Alexander. «A Glyph Is Not a Letter, a Token Is Not a Word, a Space Is Not a Space». arXiv 2608.17096 v1 (17 авг 2026)** (в вашем списке). Прочитано по pdftotext. [дословно] «the identity of one token predicts the next by under 1% of token entropy, below every matched control (2–10%), while the glyphs at token edges share 0.2 bits of mutual information, more than in any prose control.» Условная энтропия 2,7 бита против ≈3,5 для латыни, итальянского, английского. Корпус: 3 880 строк на 206 страницах, 50 бифолиев, 16 тетрадей; бутстрэп по тетрадям. Это самое близкое к пункту 3 (предсказуемость от слова к слову против языков), но по мере другой и без латыни/немецкого на уровне строк рукописей.

**Q. Lindemann, Luke; Bowern, Claire. «Character Entropy in Modern and Historical Texts». arXiv 2010.14697** (у вас Bowern & Lindemann 2021). Корпус из 311 языков; условная энтропия символа ниже, чем у всех сравниваемых текстов (по сводке поиска; не перечитывал).

**R. Caruana, Layfield, Abela (CEUR Vol-3313, paper 6/8: «Enciphered after all?...», 2022/23)**, и **Voynich.nu «From bigram entropy to word entropy»** (Zandbergen, http://www.voynich.nu/extra/wordent.html): известны из сводки поиска; не открыты.

**S. GitHub SachekDenis/voynich-fingerprint** («44 statistics, held-out», h2 ≈1,85–1,89 против ≈3,19 у латыни и итальянского по сводке): не рецензирован, не открыт.

### Пункт 4: сандхи / кельтские мутации / стык слов

**T. Smith & Ponzi 2019** (у вас есть; Cryptologia). В обсуждении у Feaster: [дословно] «They find that frequency counts of actual word-break combinations differ significantly from the counts that would be expected...»; примеры: [y.q] чаще, [n.q] реже ожидаемого.

**U. Блог agnosticvoynich.wordpress.com, «New Article: Glyph combinations across word breaks in the Voynich manuscript» (4 июня 2019).** https://agnosticvoynich.wordpress.com/2019/06/04/new-article-glyph-combinations-across-word-breaks-in-the-voynich-manuscript/ (не рецензировано). Страница не открыта; по сводке поиска: комментарий Laibow-Koser о сандхи («there's little tradition of writing out sandhi in European languages as is typically done in Sanskrit»): цитата только из сводки, не проверено.

**V. GitHub «SoylentAquamarine/voynich-collective», PR #63 «Historical plausibility review for the coupling mechanism: sandhi».** Появляется в поиске, но страница вернула 404 (и через API): не открыто. Не рецензировано; тем более не количественное сравнение.

**W. Кельтские гипотезы на Voynich Ninja (темы 4961, 4965, 4859, 3095) и «Voynich Reconsidered: Welsh as precursor» (Robert H. Edwards, Medium/Goodreads).** Только сводки поиска: любительские сопоставления слов, вывод «Middle Welsh ... probably not a precursor» и отдельный отзыв «nothing ... suggested any hint of similarity to Welsh mutation»; страницы не открыты. Количественного сравнения силы связи через пробел с мутациями (0,14–0,15 бита) или сандхи (0,79) не найдено.

**X. Parisel, arXiv 2604.19762 (см. O)**: 80,6 % переходов «класс конца → класс начала». У вас: 80 % связи несут 15 пар. Разные меры; на сравнение с сандхи не вынесено (в тексте слов «sandhi», «Welsh», «Sanskrit» нет: grep по полному тексту дал 0 совпадений).

### Пункт 5: гипотеза Фридмана

**Y. arXiv 1611.09122 «Statistical Properties of European Languages and Voynich Manuscript Analysis»** (по сводке поиска: Эсперанто близко к EVA, вывод «constructed-language option should be excluded at this stage»; не открыто, только сводка).
**Z. Layfield et al., LT4HALA 2020 (ACL Anthology 2020.lt4hala-1.11)**: «synthetic language like Esperanto» упоминается как гипотеза; прямой проверки по сводке нет; не открыто.
**AA. Форум Voynich Ninja тема 4226** (сводка: цитата Фридмана о Уилкинсе и Далгарно, «Friedman found those systems much too systematic»; вторичная цитата, страница не открыта).
Количественной проверки гипотезы Фридмана с генерацией текста по схеме Уилкинса (как ваш раздел 66) не найдено.

### Прочее, замеченное по дороге
- Zhang & Sheng, arXiv 2610.34499 v2 (4 ноября 2026), в вашем списке. По абстракту (WebFetch): [через пересказ] «the same word pairs keep sharing a line, at about half the strength of the weakest comparison text»; 28 текстов на 16 языках; «Among the ciphers tested, only a two-key nomenclator survives, and only for Arabic and Hebrew». Бифолии, средневековые контроли: не упоминаются на странице абстракта.
- Turenne, Nicolas. arXiv 2609.20835 (28 июля 2026), «The Pastiche Hypothesis: Evidence from LLMs»: к пяти пунктам прямого отношения нет.

## Итоговая таблица

| Пункт | Статус | Кем / где |
|---|---|---|
| 1. Бифолий связнее разворота | Частично сделано (основной факт). Не найдены: «на обеих сторонах», «внутри руки и A/B», «не рисунки», «семьи слов», немецкие писцы | Layfield & Davis 2026 (Digital Medievalist 19); подтверждение Timm 2026 (форум); Timm 2014 (не открыт); Zandbergen 2024 (A/B по бифолиям, качественно); противоречие: академия-отчёт p = 0,60 (не открыт) |
| 2. Оба края строки отмечены; 118 рукописей | Частично: сравнение краёв строки с 50 рукописями/книгами CATMuS сделано анонимно, не рецензировано. Не найдено: ReF, «оба края сразу» | artwaste.land 2026; Feaster 2022 (Вергилий); Currier 1976 |
| 3. Единая мера, вклад по свойствам, дБ/слово | Не найдено в такой форме. Родственные измерения есть | Parisel 2026 (MI через границу), Rozanova & Temerev 2026, artwaste.land, Lindemann & Bowern |
| 4. Стык и сандхи/мутации; 15 пар несут 80 % | Не найдено (сравнения с сандхи/мутациями нет). Сам стык измерен | Smith & Ponzi 2019; Parisel 2026; Feaster 2022 (позиционное объяснение); сандхи только в комментарии блога |
| 5. Количественная проверка Фридмана | Не найдено | только обсуждения и сопоставление с Эсперанто (arXiv 1611.09122, не открыт) |

## Не открыто / ограничения
Academia.edu 180128705 (403), Stolfi Note 053 (403), GitHub PR #63 (404), форумные ответы за логином в темах 5131, 5911, 4475, 5718, поисковые сводки по Voynich Ninja 4869/5021/4226/4961/4965, arXiv 1611.09122, 1303.0347, CEUR paper 6/8/9/7, Vogt 2012, Timm 2014. Цитаты, помеченные «через пересказ», надо сверить по оригиналу перед публикацией.
