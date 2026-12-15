> Нашёл агент Claude с поиском по вебу, 15 декабря 2026 года (вместо Genspark). Убраны только служебные строки агента. Ссылки и числа мной не проверены.

# G20: какие виды письма дают слабый порядок слов

Дата 15.12.2026. Прочитано только чтением (WebFetch/WebSearch, pdftotext со stdout). Пометки: [открыто] = страницу/PDF читал сам; [сниппет] = только выдача поиска, "не проверено"; [аннотация] = только аннотация.

## Таблица

| практика | осмысленно? | 5 000+ слов? | ссылка | что измерено |
|---|---|---|---|---|
| Gaskell & Bowern 2022, "gibberish" 42 добровольца | нет | суммарно 10 095 слов в 38 файлах, но один файл 79-482 слов (медиана 272) | github.com/danielgaskell/voynich/data/gibberish_transcriptions.zip | 42 метрики на выборках по 200 слов: повтор слов/букв, тройные повторы, bias позиции слова в строке, автокорреляция длины слов, flipped_pairs, энтропия, Zipf |
| Enochian Sloane 3188 (Dee/Kelley, 1583) | считается бессмыслицей (Laycock) | 4 079 слов / 19 087 букв | github.com/alexanderboxer/voynich-attack (RefText `enoch`, csv) | Boxer 2022: эпизевксис 0,15 %, 86 % из 2 716 типов - hapax, доля hapax >50 % всё время |
| Liber Loagaeth (Sloane 3189) | неясно/бессмыслица | 49 листов x 2 стороны x 49x49 = 235 298 единиц, но почти всё - отдельные буквы, не слова | esotericarchives.com/dee/sl3189.htm (HTML, (c) Peterson 1998, без лицензии на копирование) | Daruka (Cryptologia 2020) заявил "same linguistic universality class" с Войничем [только аннотация, форум] |
| Глоссолалия (Link & Tomaschek 2023) | нет | 7 486 слоговых токенов, ~34 мин, 11 говорящих | doi 10.1177/00238309231163170; данные osf.io/navp9 [страницу OSF открыть не удалось] | Zipf по слогам, rho=.94 с немецким, 11,6 % редупликации, перекрытие слогов между говорящими ~0,2 |
| Samarin 1972 / Goodman 1969-72 | нет | не проверено; корпус - несколько часов записей, расшифровки в книге, не скачать | Tongues of Men and Angels (Macmillan) [сниппет] | фонемные частоты, просодия |
| Греческие вазы, "nonsense inscriptions" | нет (часть оспаривается) | нет: >1 500 коротких надписей | avi.unibas.ch (поиск, без выгрузки); Mayor et al., Hesperia 83.3 (2014) | Mayor: лингвистический разбор 12 ваз; статистики повторов нет |
| Hélène Smith / Flournoy 1900 | нет (марсианский язык) | не проверено; марсианских фраз мало | gutenberg.org/ebooks/63092 (англ. перевод) | у Flournoy - лексика и грамматика, не статистика |
| Hildegard, Lingua ignota | да (тайный словарь) | 1 011 слов, список, не текст | Riesencodex, Higley 2007 | не измерялось, это глоссарий |
| Voces magicae, PGM | да | нет единого машинного корпуса | papyri.info; Faraone & Torallas Tovar 2022 (eScholarship, CC BY 3.0 по DCLP) [сниппет] | лемматизация обещана проектом Chicago "Voices" [сниппет] |
| Fontana, Secretum (шифр целой книги) | да | не проверено | BnF NAL 635; BSB Cod.icon. 242 (Bellicorum) | палеография, не статистика |
| Tiron notes (Schmitz 1893) | да | ~13 000 знаков, список [сниппет] | роспись на archive.org не проверена | нет |
| Llull, Ars generalis ultima | да | текст есть только в печатном CCCM 75; онлайн нет | brepols CCCM 75 [сниппет] | нет |
| Abulafia | да | транскрипции нет, только факсимиле (e-codices B251) | e-codices.unifr.ch/en/list/one/bc/b-0251 [сниппет] | нет |
| Rohonc | спорно | ~448 страниц, транскрипция не проверена | Láng, Cryptologia 2010 [сниппет] | нет |
| Патологическое письмо | нет | не найдено корпусов | PMC7891721 и др. [сниппет] | TTR, Zipf на малых выборках |

## 1. Бессмысленный текст

Gaskell & Bowern 2022 [открыто]. "Gibberish after all? Voynichese is statistically similar to human-produced samples of meaningless text", International Conference on the Voynich Manuscript 2022, CEUR Vol-3313 paper4, https://ceur-ws.org/Vol-3313/paper4.pdf, CC BY 4.0. 42 добровольца, каждый "filling three pages with fake, meaningless text in a 'language' that you make up as you go". Метрики на случайных 200-словных кусках, среднее по 100 итерациям. Результат: gibberish даёт "higher repetition of words and characters, including triple repeats; greater biases in character placement within lines and word placement within sections; positive autocorrelation of word lengths; weaker fit to Zipf". Ограничение: "our writing samples are too short to test whether the higher-level structure of VMS pages and quires could also be produced by gibberish." Данные: 3 zip в /data (gibberish 36 KB, voynichese 324 KB, meaningful 13,4 MB), модифицированная MIT. Я посчитал в памяти (без записи на диск): 38 txt, 10 095 слов, 79-482 слов на файл. Вывод: файлы слишком коротки для проверки "весь том 35 000 слов": ни дрейфа, ни самокопирования на масштабе книги. Метрики flipped_pairs (пары слов, встречающиеся и в обратном порядке) прямо про "нет повторяющихся пар/слабый порядок".

Enochian / Loagaeth [открыто] Boxer, "Fingerprinting Gibberish: A Quantitative Comparison of the Voynich and Sloane MS 3188", CEUR Vol-3313 paper1, https://ceur-ws.org/Vol-3313/paper1.pdf. Цитата: "Enochian is the clear outlier, exhibiting a running fraction of hapax legomena that remains well over 50% for the entirety of the text." Цитата Laycock там же: "All the facts seem compatible with Kelley pouring out a string of gibberish while in a trance state." Вывод Boxer: Войнич "cannot be gibberish in the same way". Это самый близкий "исторический" бессмысленный текст, но по объёму 4 079 слов, и слов в нём нет почти ни в одном повторе пары.
Liber Loagaeth: Boxer: "each containing a 49 x 49 grid of text for a grand total of 235,298 textual units"; единицы были словоподобными только на первой странице (Sl.3188), "By the conclusion of the book's second page, the 49 units of each row had become simply 49 individual letters". Транскрипция Peterson [открыто]: HTML, 448 961 символ, строки типа "zu-resch od adaph mal ses geno au marlan ...", далее по букве на клетку; "© 1998 by Joseph H. Peterson", ссылки на скачивание нет, лицензии нет. Значит для сравнения "слова" нужны лишь первые ~2 листа (4 079 слов), остальное - буквенные таблицы. Daruka (Cryptologia 2020) сопоставил Loagaeth и Войнич [только аннотация со слов форума voynich.ninja, thread 3208; полного текста не открыл; ни числа слов, ни источника транскрипции не знаю].

Глоссолалия [открыто] Link & Tomaschek, Language and Speech 67(1):72-94 (2024, online 2023), PMC10916350. Цитата: "We tested whether the syllable sequences in glossolalia are truly random". 15 записей, 11 носителей, одна церковь в ФРГ, около 2 минут каждая; токены 7 486 (текст) против 7 931 (сумма таблицы). n-граммы слогов 1-5, Zipf, rho=.94 с немецким, 381 из 597 типов есть в немецком, редупликация 11,6 %. Для текста "порядок слабый, но не нулевой" полезны n-граммы слогов; но слоги, не слова. Старые работы [сниппет]: Bryant & O'Connell 1971 (Psychonomic Science, 9 образцов), Goodman 1969 JSSR, UVic thesis (3 записи одного говорящего), GMU thesis 2014 (3 говорящих), испанская работа (2 мин 44 с). Samarin 1972, Tongues of Men and Angels: не проверено, определение "meaningless but phonologically structured human utterance" только по сниппету.

Греческие вазы [открыто PDF] Mayor, Colarusso, Saunders, Hesperia 83.3 (2014) 447-493, https://www.ascsa.edu.gr/uploads/media/Hesperia_83_3_Amazons_Mayor.pdf. "More than 1,500 'nonsense' inscriptions appear on ancient Athenian vases", 12 ваз изучено. Корпус из коротких надписей, никакого длинного текста; AVI (avi.unibas.ch) только веб-поиск, массовой выгрузки не нашёл; теперь встроен в BAPD Оксфорда [сниппет].

Hélène Smith: Flournoy, Des Indes à la planète Mars (1900) [сниппет]; англ. перевод Gutenberg 63092; фр. полного текста свободно не нашёл. Rohonc, патологическое письмо, ассемическое письмо: корпусов 5 000+ слов с расшифровкой не нашёл [Rohonc и патология: только сниппеты].

## 2. Осмысленное письмо без обычного порядка слов

Fontana [открыто historyofinformation.com/detail.php?entryid=2854]: Secretum (BnF NAL 635) - "The entire manuscript, excepting the table of contents, title and concluding formula is in cipher"; Bellicorum instrumentorum liber (BSB Cod.icon.242, ок. 1420) - подписи частично шифром. Pamela Long о мотиве: показ техники кодирования, не секрет [сниппет].
Hildegard, Lingua ignota [открыто Wikipedia]: глоссарий из 1 011 слов, две рукописи ок. 1200 (Wiesbaden Riesencodex, Berlin). Цитата письма Wolmarus: "ubi tunc vox inauditae melodiae? et vox inauditae linguae?".
Steganographia Trithemius: латынь, три книги, HTML на esotericarchives.com/tritheim; дата ок. 1499-1500, напечатана 1606 [сниппет, не проверено]. Это шифровальный трактат, замаскированный под магию, с длинными списками имён духов.
Ars Notoria: 13 в., около 50 рукописей, Véronèse 2007 (латинский текст в диссертации) [сниппет]; бесплатной цифровой копии не нашёл. Молитвы напоминают voces magicae.
PGM: никакого единого машинночитаемого корпуса не нашёл; Preisendanz 1928-31 в Heidelberg digital [сниппет].
Tiron notes: Schmitz 1893, список ~13 000 знаков [сниппет, Roger Pearse].
Llull: критический текст CCCM 75 (Madre 1986, 535 с.) в печати; Llull DB (ub.edu/llulldb) только библиография, с регистрацией [сниппет].
Abulafia: транскрипции нет; факсимиле e-codices B251 и Bodleian Reggio 25 [сниппет].
Литании, нотации, табулатуры: не искал по существу.

Замечание про сходство соседних слов: алфавитные глоссарии и списки (Tironian notes, Lingua ignota, словари) дают сильную близость соседей по построению. Это осмысленные тексты с нулевым порядком, но "сходство" в них - сортировка, а не самокопирование. Это стоит сказать при сравнении.

## 3. Практика XV в. (первичные источники)

Документированный мотив делать длинную бессмысленную книгу до 1500 не найден. Задокументированы: шифрование целой книги (Fontana Secretum, первая половина XV в., BnF NAL 635; прямых слов Fontana о мотиве не читал) и вымышленный язык/письмо (Hildegard, XII в., Riesencodex, письмо Wolmarus), а также псевдописьмо в искусстве (Mack; Iafrate 2019 Viator, "It's All Arabic to Me" [сниппет]). Первичные тексты, где автор объявляет цель, я не открывал: "не проверено".

## Не найдено / не удалось
- WebFetch 403: sagepub, medium.com, Wikipedia-подобные не все; osf.io/navp9 (только "OSF"); worldhistory.org.
- Полный текст Daruka (Cryptologia 2020), Samarin 1972, Goodman, Neal о Fontana, Véronèse, Schmitz 1893, Llull полный текст, PGM-корпус, AVI-выгрузка: не открыты.
- Скачивание образцов в g20/ и запись g20-report.md не делались: режим планирования разрешает писать только в этот план.

## 5 лучших текстов для численного сравнения
1. Gaskell-Bowern gibberish: 38 файлов, 10 095 слов суммарно (но 79-482 слов на файл), https://github.com/danielgaskell/voynich (data/gibberish_transcriptions.zip).
2. Enochian Sloane 3188, 4 079 слов, https://github.com/alexanderboxer/voynich-attack.
3. Liber Loagaeth (Sloane 3189), 235 298 единиц, в основном буквы, https://esotericarchives.com/dee/sl3189.htm (авторское право Peterson).
4. Glossolalia Link-Tomaschek, 7 486 слоговых токенов, https://pmc.ncbi.nlm.nih.gov/articles/PMC10916350/ (OSF osf.io/navp9, не проверен).
5. Voynich-Boxer transcription 33 669 токенов (как контрольный), https://github.com/alexanderboxer/voynich-attack (CC-BY 4.0).
