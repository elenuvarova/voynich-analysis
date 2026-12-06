# Проверка предшествующих работ (2023–2026) по пяти утверждениям о новизне

Дата проверки: 6 декабря 2026 года.  
Проверены: форум `voynich.ninja` (разделы «Analysis of the text» и «Theories & Solutions» за 2023–2026 гг., дополнительно «Codicology and Paleography»), статьи и препринты 2024–2026 гг. (arXiv, *Cryptologia*, *Digital Medievalist*, *Digital Humanities Quarterly*, OpenAlex — в т. ч. препринты и пререгистрации на Zenodo, OSF, Research Square, личных страницах), а также блоги `ciphermysteries.com` (Nick Pelling) и `voynich.nu` (René Zandbergen). В отчёт включено только то, что проверено непосредственно в самих источниках; ограничения доступа указаны в отдельном разделе в конце.

---

## 1. Сводная таблица по пяти утверждениям

| № | Утверждение о новизне | Статус | Ключевые источники и граница совпадения |
|---|---|---|---|
| **1** | **Двойной лист (бифолий) как единица словаря**: две половины одного бифолия делят частоты слов сильнее нынешнего разворота; обе стороны развёрнутого листа одинаково; держится внутри одной руки и одного языка; рисунки растений не объясняют; меняется частота целых семей слов, а не написание внутри семьи (в отличие от немецких писцов 1400–1450) | **Частично** | **Найдено:** словарная связь между половинами одного бифолия (сильнее разворота / других страниц тетради) уже опубликована в 2026 г.: Layfield & Davis (*Digital Medievalist* 2026, LSA, гипотеза «сингулионов»), Dominik (Zenodo, окт. 2026, TF-IDF по ZL3b, 33/54 = 61,1 %, $p = 0{,}00005$), Morales (Zenodo, окт. 2026), Averyanov (Zenodo, окт. 2026 — вёрстка по бифолию), а также ветки `voynich.ninja` (`thread-5131`, `thread-6308`, `thread-6219`, `thread-6244`, `thread-6262`). **Не найдено:** проверка внутри одной руки и одного языка (гербарий A) с контролем рисунков; равенство обеих сторон развёрнутого листа (у `dashstofsk` в `thread-6308` для языка B заявлен перевес внутренней стороны); разделение «частота целых семей слов vs орфография внутри семьи» и контраст с немецкими писцами 1400–1450 гг. |
| **2** | **Отметка обоих краёв строки и сравнение с рукописями эпохи**: начало строки имеет свои формы (`y-`/`d-`, лишний знак перед `ch`/`sh`), конец — `-m`; ни в одной из 118 рукописей эпохи (34 немецких и 84 латинских/итальянских/французских из CATMuS) оба края одновременно не отмечены | **Частично** | **Найдено:** сама двусторонняя отметка начала (`y-`/`d-`/`s-`, лишний знак перед `ch`/`sh`) и конца (`-m`, короткие формы) в рукописи Войнича подробно измерена в 2023–2026 гг.: Steckley & Steckley (`arXiv:2404.13069`), Rozanova & Temerev (`arXiv:2608.17096`, §3.6), Zenil & Uthamacumaran (`arXiv:2610.08861`), Schwartz (окт. 2026), `voynich.ninja` (`thread-4343`, `thread-4929`, `thread-5021`, `thread-5309`, `thread-5612`, `thread-5644`, `thread-4018`, `thread-4869`), Pelling (08.11.2026). **Не найдено:** систематическая количественная проверка *одновременной отметки обоих краёв строки* на корпусе средневековых рукописей эпохи (немецких и/или CATMuS). |
| **3** | **Единый счёт всех свойств с весами, стык — половина**: единая шкала предсказания следующего слова в децибанах (лестница моделей: стык 51 % / +0,60 дБ из +1,17, страница 21 %, бифолий 14 %, края строки 8 %, правка недавнего слова 5 %; остаток у общего символьного предсказателя лишь +0,11 дБ) | **Частично** | **Найдено (близко по методологии):** оценка моделей в единой шкале бит/токен на отложенных страницах и контраст слабого порядка целых слов с сильным стыком знаков описаны в 2026 г.: Schwartz (окт. 2026, $G_{\text{order}}$, $G_{\text{lex}}$, +0,14–0,19 бит/токен от позиции и длины), Rozanova & Temerev (`arXiv:2608.17096`, <1 % энтропии целого токена vs 0,197 бит на стыке), Zhang & Sheng (`arXiv:2610.34499`), Stellar (авг. 2026), многокритериальные тесты Ou (май 2026, 8 метрик) и Torres (OSF, нояб. 2026, 18 статистик), генератор `quimqu` (`thread-6219`). **Не найдено:** единая аддитивная «лестница» всех пяти свойств (включая бифолий) в децибанах или битах на слово с относительными весами (стык ≈ 51 %) и измерение остатка (+0,11 дБ) поверх всех пяти. |
| **4** | **Стык по силе как у языков с сандхи и мутациями, но из 15 пар**: сила стыка (0,18 бита) сравнима с санскритом (0,79) и валлийским/ирландским (0,14–0,15), но 80 % сосредоточено в 15 парах против 29–91 у языков; обрыв стыка на конце строки как в 4 стихотворных традициях | **Частично** | **Найдено:** сила стыка ~0,17–0,20 бита (Parisel `arXiv:2604.19762v2`: 0,181 в A / 0,165 в B; Rozanova & Temerev `arXiv:2608.17096`: 0,197 бита и концентрация в нескольких парах, прежде всего `y`→`q`), обрыв стыка на конце строки (Zhang & Sheng `arXiv:2610.34499v2`; Huffnagle OSF `bc5zr`/`tzhq7`; `quimqu` `thread-6265`), аналогия с французской liaison (`thread-6265`) и синтетический контроль «орфографического сандхи» на шифрах/слотах (Airapetian, Zenodo, 02.12.2026). Также на Zenodo выложен пакет Овчинникова (03.12.2026) о взаимной информации на стыке слов (внутрь архива не заглядывали). **Не найдено:** эмпирическое сравнение силы стыка и *числа пар, несущих 80 % взаимной информации* (15 против 29–91), с реальными языками с сандхи и начальными мутациями (санскрит, валлийский, ирландский), а также сравнение обрыва стыка со стихотворными традициями против прозы. |
| **5** | **Количественная проверка философского языка**: кодирование гербария Калпепера в схему Уилкинса (род + различие + вид по классам Роже) на тех же мерах (даёт соседей в 1 знак 16,7/1000 против 2,8 у случайного кода и 25,5 в рукописи, но не даёт стык, словарь и бифолий) | **Не найдено** | На `voynich.ninja` (`thread-4226`, `thread-4978`) Уилкинс и Далгарно обсуждаются качественно, без численного эксперимента; `thread-6320` предлагает 13-фасетную нотацию для самого EVA (~90 % разбора), но не кодирует внешний текст по схеме Уилкинса. У Zandbergen (`voynich.nu/extra/wordent.html`) отмечено, что анализ энтропии языка Далгарно из версии 1998 г. отсутствует в обновлённой версии 2019 г. У Kinnison (*Cryptologia*, сент. 2026) среди контролей указаны искусственные языки (*constructed languages*), но полный текст закрыт пейволлом и перечень языков не виден. Количественной проверки схемы «род + различие + вид» на тех же мерах (соседи в 1 знак, стык, словарь, бифолий) в открытых источниках **не найдено**. |

---

## 2. Источники с цитатами

### 2.1. Форум `voynich.ninja` (2023–2026)

> **Важно об ограничениях доступа:** на `voynich.ninja` незарегистрированному посетителю видно **только первое сообщение** каждой ветки; все ответы (начиная со 2-го поста) скрыты сообщением `Register or login to view the content` (как в основном интерфейсе, так и в `/archive/index.php/`), а гиперссылки в 1-м сообщении заменены на `You are not allowed to view links. Register or Login to view.`. Встроенный поиск (`search.php`) также требует авторизации. Поэтому ниже зафиксировано только то, что реально присутствует в первых сообщениях веток разделов «Analysis of the text» (`forum-41`, просмотрены стр. 1–16 за 2023–2026 гг.), «Theories & Solutions» (`forum-58`, стр. 1–9 за 2023–2026 гг.) и «Codicology and Paleography» (`forum-48`).

#### Бифолии, тетради, порядок листов (Утверждение 1)

1. **Bifolio as a functional unit?**  
   - Ссылка: https://www.voynich.ninja/thread-5131.html (раздел *Analysis of the text*, 5 стр.)  
   - Автор и дата: `Bernd`, 13-12-2025  
   - Что утверждается: ставится вопрос, проверялось ли текстовое сходство внутри одного бифолия (4 страницы на одном листе пергамента) в предположении, что рукопись изначально представляла собой стопку отдельных бифолиев. В ветке отвечали `tavie`, `LisaFaginDavis`, `dashstofsk`, `nablator`, `kckluge`, но все ответы скрыты.  
   - Есть ли числа: в видимом 1-м посте чисел нет.  
   - Цитата: *"Assuming the VM originally existed as a stack of loose bifolia, has it ever been tested if there are textual similarities within a bifolio (4 pages on the same vellum sheet)?"*

2. **Folded First**  
   - Ссылка: https://www.voynich.ninja/thread-6308.html (раздел *Analysis of the text*, 2 стр.)  
   - Автор и дата: `dashstofsk`, 17-11-2026  
   - Что утверждается: автор ранее приводил корреляции «страница–страница» в пользу письма лист за листом, а теперь заявляет, что в языке B корреляции сильнее между левой и правой страницами *внутренней* стороны сложенного листа, чем *внешней* (сильнее всего в тетради 20, слабее в Q13 и Herbal B2) — вывод: листы сначала сгибали. (Это расходится с утверждением № 1 о равенстве обеих сторон развёрнутого бифолия.)  
   - Есть ли числа: упомянуты средние и стандартные отклонения во вложении `GC_20261116_183736.pdf` (68,32 KB), но само вложение без регистрации не открыто.  
   - Цитата: *"the language B page-page correlations are stronger for the left and right pages of a side of a sheet that is folded inwards and less for the left / right pages on the outside."*

3. **Bifolia created using previous as reference**  
   - Ссылка: https://www.voynich.ninja/thread-6262.html (раздел *Theories & Solutions*, 3 стр.)  
   - Автор и дата: `npcompl33t`, 01-11-2026  
   - Что утверждается: по пространственным координатам (отступ полей *margin offset* и наклон текста *text angle*) автор утверждает, что предыдущий бифолий использовался для разметки следующего, подтверждая гипотезу сингулионов Layfield & Davis и порядок производства листов.  
   - Есть ли числа: в 1-м посте приведены графики/ссылки (скрыты для гостей), явных таблиц чисел в тексте нет.  
   - Цитата: *"Viewing the bifolia in the correct sequences shows that these values carry over between most bifolia, while slowly drifting over time, and serve as a completely text-independent marker of production sequence."*

4. **Relation between word types and vocabulary density.**  
   - Ссылка: https://www.voynich.ninja/thread-6244.html (раздел *Analysis of the text*, 2 стр.)  
   - Автор и дата: `Koen G`, 25-10-2026  
   - Что утверждается: три разных метода сериации (LSA по общим словам у Davis & Layfield, биграммы знаков у `npcompl33t` и плотность словаря MATTR) дают сходный порядок бифолиев при предположении сингулионов; главная ось MDS1 соответствует градиенту Currier A–B.  
   - Есть ли числа: в 1-м посте обсуждаются графики (изображения/вложения не видны без логина).  
   - Цитата: *"If we assume bifolios are sequential and not supposed to be nested (singulions vs quire structure), then three seemingly different approaches point to the same order."*

5. **Folio, Quire and Section Word Correlation**  
   - Ссылка: https://www.voynich.ninja/thread-4475.html (раздел *Analysis of the text*, 1 стр.)  
   - Автор и дата: `008348dc760f858fd668476b75fb6f`, 28-01-2025  
   - Что утверждается: матрица общих слов длиннее 3 знаков между листами, нормированная на длину страницы, с цветовой разметкой границ тетрадей; выделена корреляция разделов «бани», «рецепты» и второй половины гербария.  
   - Есть ли числа: только качественное описание тепловой карты (сам CSV/рисунок не встроен в текст).  
   - Цитата: *"Can we establish correlation between folios and sections based on the number of words shared."*

#### Края строки, LAAFU (Утверждение 2)

6. **About the construction of lines in the MS**  
   - Ссылка: https://www.voynich.ninja/thread-5612.html (раздел *Analysis of the text*, 6 стр.)  
   - Автор и дата: `quimqu`, 15-04-2026  
   - Что утверждается: модель предсказывает реальные переносы строк по четырём признакам промежутка между словами (качество конца строки, качество начала следующей строки, соответствие длине строки, малый переходный член) с кросс-валидацией по абзацам и контролем со случайной перестановкой меток. Обе границы (и конец, и начало) работают независимо.  
   - Есть ли числа: да, подробные таблицы AUC. Biological: Real AUC = 0,891 ± 0,057 (Null 0,459 ± 0,119), End AUC = 0,708, Start AUC = 0,763, Fit AUC = 0,797. Herbal: Real AUC = 0,905 ± 0,036 (Null 0,461 ± 0,131), End AUC = 0,752, Start AUC = 0,763, Fit AUC = 0,780. Межраздельный перенос Herbal↔Biological: AUC 0,804 / 0,809; перенос на остальные разделы: 0,727–0,958. Сравнения с другими средневековыми рукописями нет.  
   - Цитата: *"Real line breaks systematically look better than interior gaps on all three dimensions... line breaks tend to occur where the preceding segment ends in a statistically good way and the following segment begins in a statistically good way"*.

7. **The first glyph of every line – a hint at a cipher?**  
   - Ссылка: https://www.voynich.ninja/thread-5644.html (раздел *Analysis of the text*, 5 стр.)  
   - Автор и дата: `JoJo_Jost`, 19-04-2026  
   - Что утверждается: первый токен каждой строки длиннее и чаще содержит внутреннюю биграмму с отрицательным PMI; эффект держится именно в первом знаке и сохраняется после удаления первых строк страниц.  
   - Есть ли числа: да. Позиции 2+ (32 425 слов): средняя длина 4,49, anomaly rate 28,2 %; позиция 1: длина 4,91, anomaly rate 41,5 %; удаление 1-го знака снижает anomaly rate на 20 п.п. в позиции 1 против 7–8 п.п. в остальных позициях; 7 начальных знаков покрывают 85,5 % начал строк (`p` — 7,2 % против 0,84 % в корпусе, ×8,5; `s` — ×5,7).  
   - Цитата: *"At position 1, removing the first unit reduces the anomaly rate by 20 percentage points; at all other positions, by only 7 to 8... If one removes precisely the first unit, the remaining word behaves statistically like a normal Voynich word."*

8. **Words around text intrusions/image breaks and towards the start/end of lines**  
   - Ссылка: https://www.voynich.ninja/thread-5309.html (раздел *Analysis of the text*, 2 стр.)  
   - Автор и дата: `zachary.kaelan`, 28-01-2026  
   - Что утверждается: проверяются частоты знаков и длина слов перед переносами и разрывами рисунками (вне первых и последних строк абзаца); отмечено добавление `d` или `y` в начале строки перед `ch`/`sh` и укорочение слов перед концом строки и рисунками.  
   - Есть ли числа: да. `e` — около 40 % от ожидаемого перед переносом строки и разрывом рисунком (60 % после рисунка); `q` — 60 % перед и 19 % после рисунка; `s` — в 3 раза чаще в начале строки и +63 % в конце строки; слова в конце строки короче на ~0,3 знака (перед рисунком — на ~0,5).  
   - Цитата: *"words at the start of lines often have a 'd' or 'y' for padding if the words starts with 'ch' or 'sh'"*.

9. **Analysis of patterns at the very start and end of lines, per line type**  
   - Ссылка: https://www.voynich.ninja/thread-4929.html (раздел *Analysis of the text*, 2 стр.)  
   - Автор и дата: `quimqu`, 15-09-2025  
   - Что утверждается: раздельный анализ первого и последнего знака строки для 5 типов строк (подписи, первая строка абзаца, внутренние строки, последняя строка абзаца, внеабзацные строки).  
   - Есть ли числа: да (дивергенция Дженсена–Шеннона). Первые строки абзаца: `JS_init ≈ 0.38` против локального и `0.52` против глобального распределения (`p, t, k, f` в начале, `-m` в конце); внутренние строки: `JS_init ~ 0.12` (`d, s, y, q, o`, мало `c`), `JS_end ~ 0.066` (избыток `m`); последние строки абзаца: `JS_init ~ 0.14`, `JS_end ~ 0.048` (`m, y, g`); внеабзацные: `o-` ≈ 66 %, `-y` ≈ 47 %, `JS_init ≈ 0.21`.  
   - Цитата: *"Distance: Starts diverge modestly (JS_init ~ 0.12); ends are low (~0.066)... while m at line end is clearly higher than we'd expect from the local body vocabulary."*

10. **Opinions on: line as a functional unit**  
    - Ссылка: https://www.voynich.ninja/thread-5021.html (раздел *Analysis of the text*, 14 стр.)  
    - Автор и дата: `Kaybo`, 05-11-2025  
    - Что утверждается: качественное наблюдение почти эксклюзивных слов начала строки вне начала абзаца (`dshedy`, `ycheor`, `ycheol`, `dchedy`, `ychain`) и конца строки (`chary`, `opam`, `orom`, `okam`).  
    - Есть ли числа: в 1-м посте нет.  
    - Цитата: *"I looked at the manuscript and found some words that are nearly only exclusive at the line start like dshedy, ycheor, ycheol, dchedy, ychain. I also found some nearly exclusive at the line end like chary, opam, orom, okam"*.

11. **Can LAAFU effects be modeled?**  
    - Ссылка: https://www.voynich.ninja/thread-4869.html (раздел *Analysis of the text*, 4 стр.)  
    - Автор и дата: `pfeaster` (Patrick Feaster), 03-09-2025  
    - Что утверждается: обзор LAAFU и критика трёх гипотез (переносы слов, сокращения на конце строки, стих/структура содержания); отмечено без счёта, что в рукописях эпохи сокращения обычно не скапливались у конца строки. (Эта ветка уже упомянута в `docs/history.md`.)  
    - Есть ли числа: нет.  
    - Цитата: *"in practice, abbreviations didn't typically cluster at line-end in manuscripts of the period, so this would be a stranger explanation than it might seem at first glance."*

12. **Summary of Voynich Day presentation on Line Patterns**  
    - Ссылка: https://www.voynich.ninja/thread-4343.html (раздел *Analysis of the text*, 2 стр.)  
    - Автор и дата: `tavie`, 08-08-2024  
    - Что утверждается: раздельное сравнение начал и концов строк по трём писцам Дэвис (Herbal A / Scribe 1, Balneological / Scribe 2, Stars / Scribe 3); у всех трёх избегание `ch` в начале строки и избыток `y, d, s` (кластеры `ych, dch`), а в конце строки избегание `-y` и избыток `-m`; дополнительно описан «Vertical Impact Effect» (избегание `o-o` и `q-q` на соседних строках).  
    - Есть ли числа: частично (`ch` — 24 % начал в середине Herbal A, ожидалось ~300 в начале строки, фактически 64; ожидалось >40 вертикальных пар `o-o`, найдена 1).  
    - Цитата: *"At Line Start: all three hate initial ch, and are attracted to initial y, d, s, hence the clusters ych, dch, etc... At Line End : all averse to final y and attracted to final m"*.

13. **-m,-g typically ends a line.**  
    - Ссылка: https://www.voynich.ninja/thread-4018.html (раздел *Analysis of the text*, 2 стр.)  
    - Автор и дата: `Addsamuels`, 19-06-2023  
    - Что утверждается: подсчёт доли конечных позиций в строке для `m` и `g`.  
    - Есть ли числа: да (`m`: 778/1105; `*m`: 768/1092; `*g`: 62/80; `g`: 71/96).  
    - Цитата: *"For a strong *m search, there are 1092 matches, 768 are line-ends. It's a similar story with *g with 62/80 line ends"*.

14. **Syllables at the end of a line in VMS**  
    - Ссылка: https://www.voynich.ninja/thread-4090.html (раздел *Analysis of the text*, 3 стр.)  
    - Автор и дата: `bi3mw`, 12-10-2023  
    - Что утверждается: сравнение числа «слогов» в последнем слове строки (VMS с латинской подстановкой против «Божественной комедии» Данте и Вульгаты).  
    - Есть ли числа: да (среднее число слогов в последнем слове строки: Данте 2,427, Вульгата 2,174, VMS 1,443).  
    - Цитата: *"Average syllables per line ( last words ): 1.442974890"* (против 2,427 у Данте и 2,174 в Вульгате).

#### Стык слов, генераторы, энтропия и языковые модели (Утверждения 3 и 4)

15. **Liaisons in the Voynich text**  
    - Ссылка: https://www.voynich.ninja/thread-6265.html (раздел *Analysis of the text*, 6 стр.)  
    - Автор и дата: `quimqu`, 03-11-2026  
    - Что утверждается: внутрисловные запреты на пары знаков продолжают действовать через пробел между словами; при столкновении писец вставляет один из четырёх знаков (`y`, `o`, `q`, `d`). Эффект пропадает на расстоянии 2 слов и сбрасывается на переносе строки; проверена зависимость от физической ширины пробела на сканах; проведена аналогия с французской liaison и английским `a / an`. Сравнения с санскритом/кельтскими языками и подсчёта MI в 1-м посте нет.  
    - Есть ли числа: да. `ytaiin` 23/23 при столкновении против `taiin` 21/30 без него; таблица 4 столкновений: `(n,r,d,s,m + gallows) -> y`: 69 % vs 23 %, `-> o`: 95 % vs 70 %; `(o,y + o) -> q`: 63 % vs 23 % (82 % при узком пробеле, 34 % при широком); `(o,y + a) -> d`: 89 % vs 34 %.  
    - Цитата: *"What I found is that these same prohibitions keep working across the space between words... Only the word written right before counts, and the line break resets it... If there is a language behind the text, this is what sounds do when speech runs on and not when it pauses (French liaison does exactly that)"*.

16. **Writing a fake Voynich by rules: copies, habits and the link between words**  
    - Ссылка: https://www.voynich.ninja/thread-6219.html (раздел *Analysis of the text*, 9 стр.)  
    - Автор и дата: `quimqu`, 18-10-2026  
    - Что утверждается: описан 7-шаговый генератор *"the scribe"* на ZL3b, который объединяет почти все пять свойств из нашего списка (привычки 4-страничного бифолия, 35 % копирования недавних слов с правкой 1 знака почти в половине копий, стык `-y` → `q-` и `d-`, края строки и начало абзаца), но без единого счёта вкладов в дБ/битах на слово.  
    - Есть ли числа: частично (35 % копирования, половина — с правкой 1 знака, убывание вдвое каждые ~3 строки).  
    - Цитата: *"First it picks the habits of the sheet. Every sheet (the folded piece of vellum, four pages) has its own taste for some free choices... About a third of the time (35%) it copies a word that is already on the page... How a word starts depends on how the previous one ended."*

17. **How LLM models try to understand Voynichese**  
    - Ссылка: https://www.voynich.ninja/thread-4803.html (раздел *Analysis of the text*, 1 стр.)  
    - Автор и дата: `quimqu`, 16-07-2025  
    - Что утверждается: обучение GPT с нуля на EVA с `block_size = 4`, анализ кросс-энтропийных потерь и saliency предыдущих токенов.  
    - Есть ли числа: да (22,40 % сгенерированных 2-грамм и 0,80 % 3-грамм встречаются в EVA).  
    - Цитата: *"% of 2-grams found in Voynich EVA with block_size 4: 22.40% (224/1000) % of 3-grams found in Voynich EVA with block_size 4: 0.80% (8/999)"*.

18. **Analysis of Voynich Average Cross-Entropy Loss**  
    - Ссылка: https://www.voynich.ninja/thread-5020.html (раздел *Analysis of the text*, 1 стр.)  
    - Автор и дата: `Trithemius`, 04-11-2025  
    - Что утверждается: LSTM обучается на случайном тексте с той же длиной слов и частотой знаков и оценивает посимвольное удивление на реальном VMS и Вульгате.  
    - Есть ли числа: графики без табличных чисел в тексте.  
    - Цитата: *"Interestingly, they both share comparable levels of order relative to their random controls."*

19. **How multi-character substitution might explain the voynich’s strange entropy**  
    - Ссылка: https://www.voynich.ninja/thread-4769.html (раздел *Analysis of the text*, 3 стр.)  
    - Автор и дата: `quimqu`, 27-06-2025  
    - Что утверждается: сравнение кривых n-граммной энтропии 10 классических преобразований латинского текста (*De Docta Ignorantia*) с CUVA; «горб» энтропии при $n = 3\text{–}6$ воспроизводится многосимвольной подстановкой.  
    - Есть ли числа: описательно по графикам ($n = 3\text{–}6$).  
    - Цитата: *"the method did reproduce an entropy curve similar to the Voynich CUVA profile, especially in the characteristic 'bump' around n=3–6."*

20. **Split: Entropy digression**  
    - Ссылка: https://www.voynich.ninja/thread-5894.html (раздел *Analysis of the text*, 2 стр.)  
    - Автор и дата: `ReneZ` (René Zandbergen), 08-07-2026  
    - Что утверждается: пересчёт посимвольной энтропии на транскрипции v101 (158 знаков), показывающий, что $h_2$ остаётся низкой независимо от транскрипции.  
    - Есть ли числа: да (без пробела: $H_1 = 4{,}131$, $H_2 = 6{,}501$, $h_2 = 2{,}370$; с пробелом: $h_2 = 2{,}572$).  
    - Цитата: *"Single char entropy H1 = 4.131 Character pair entropy H2 = 6.501 Conditional ch entropy h2 = 2.370"*.

21. **Harvard physicist's take on the VMS**  
    - Ссылка: https://www.voynich.ninja/thread-6147.html (раздел *Analysis of the text*)  
    - Автор и дата: `magnesium`, 02-10-2026  
    - Что утверждается: анонс препринта Matthew D. Schwartz (*How the Voynich Manuscript was written*, 01.10.2026) с полной цитатой аннотации (подробнее разобран в разделе 2.2 ниже).

22. **Evidence for 2 rules linking words in Herbal A->B**  
    - Ссылка: https://www.voynich.ninja/thread-6112.html (раздел *Analysis of the text*, 4 стр.)  
    - Автор и дата: `npcompl33t`, 24-09-2026  
    - Что утверждается: два внутрисловных правила трансформации `chy -> edy` и `chy -> chdy` (17 пар слов) между ранним Herbal A и Herbal B; косвенно относится к вопросу «разные семьи vs орфография» (Утверждение 1), но здесь речь о переходе A→B, а не о бифолиях внутри одной руки и одного языка.

23. **n-grams while ignoring spaces?**  
    - Ссылка: https://www.voynich.ninja/thread-4390.html (раздел *Analysis of the text*, 2 стр.)  
    - Автор и дата: `Koen G`, 20-10-2024  
    - Что утверждается: обсуждение идеи проверять n-граммы без пробелов; чисел нет.

#### Философский / искусственный язык (Утверждение 5)

24. **The Constructed Language Hypothesis**  
    - Ссылка: https://www.voynich.ninja/thread-4226.html (раздел *Analysis of the text*, 4 стр.)  
    - Автор и дата: `pfeaster`, 02-04-2024  
    - Что утверждается: обсуждение гипотезы искусственного языка (Фридман, Тилтман, Боуэрн и Линдеманн 2020) и философских языков XVII века (Уилкинс, Далгарно, Кейв Бек, *Polygraphia Nova* Кирхера).  
    - Есть ли числа: в 1-м посте нет.  
    - Цитата: *"Still, for a constructed language that diverges from expected patterns, the work of Wilkins, Dalgarno, Cave Beck, and so on might be more relevant: even though they're all a couple hundred years later than the VMs, they might help give us some idea of how 'weird' an early constructed language might be"*.

25. **Possibility for an a-priori constructed philosophical mathematical language**  
    - Ссылка: https://www.voynich.ninja/thread-4978.html (раздел *Analysis of the text*, 2 стр.)  
    - Автор и дата: `qoltedy`, 10-10-2025  
    - Что утверждается: аргумент в пользу сравнения рукописи Войнича именно с иерархическими априорными философскими языками (Уилкинс, Лейбниц, Ифкуиль), а не с натуралистическими конлангами вроде *Lingua Ignota*.  
    - Есть ли числа: нет.  
    - Цитата: *"I think this idea should be taken seriously as an avenue of research, and compare the Voynich Manuscript more to languages like Wilkin's ordered mathematical language, or even modern examples line Ithkuil"*.

26. **Is the Voynich Text a Faceted Notation?**  
    - Ссылка: https://www.voynich.ninja/thread-6320.html (раздел *Analysis of the text*, 2 стр.)  
    - Автор и дата: `realpanoptes`, 20-11-2026  
    - Что утверждается: предложена 13-фасетная (таблично-слотовая) нотация для самого EVA-текста; по сути это описание морфологических слотов Voynichese, но не кодирование внешнего корпуса схемой Уилкинса и не проверка стыка/соседей/бифолия.  
    - Есть ли числа: да (~90 % слов рукописи однозначно декодируются в запись против ~33 % при перемешивании знаков в словах).  
    - Цитата: *"Now taking all the running text in the Voynich manuscript, this notation will 'decode' approximately 90% of the words... if you retain all the same words in the same order but simply shuffle their signs, that percentage drops to approximately 33%"*.

27. **An Artificial Construction**  
    - Ссылка: https://www.voynich.ninja/thread-4764.html (раздел *Analysis of the text*, 7 стр.)  
    - Автор и дата: `dashstofsk`, 25-06-2025  
    - Что утверждается: в `k`- и `t`-словах языка B выбор начальной и конечной части почти независим, что автор трактует как искусственное построение слов.  
    - Есть ли числа: да (напр., из 6546 `k`-слов 1343 начинаются на `ok`, 537 кончаются на `kedy`; ожидалось 110 `okedy`, фактически 108, отношение 0,98).  
    - Цитата: *"The general parity between the observed and expected tells us that the choice of initial and final is largely independent"*.

---

### 2.2. arXiv, рецензируемые журналы и препринты (2024–2026)

#### Рецензируемые журналы (2024–2026)

1. **Colin Layfield, Lisa Fagin Davis (2026). *Singulion Structure and the Voynich Manuscript*.** *Digital Medievalist*, Vol. 19. https://doi.org/10.4000/16k0a  
   - **Задевает утверждение:** № 1 (бифолий как единица словаря).  
   - **Что измерено (по аннотации OpenAlex):** латентно-семантический анализ (LSA) текста по страницам, листам, бифолиям и тетрадям в сравнении с контрольными кодексами (*Aberdeen Bestiary*, *Speculum Humanae Salvationis*); вывод — рукопись изначально задумывалась как стопка отдельных бифолиев («сингулионов»), читаемых последовательно, а не вложенных тетрадей.  
   - **Дословная цитата (из аннотации):** *"we, again, use Latent Semantic Analysis (LSA) to explore the text recorded on pages, leaves, bifolia, and quires of the manuscript, looking for patterns that may be evidence of the original structure of the manuscript. Through comparisons with known texts such as the Aberdeen Bestiary and the Speculum Humanae Salvationis we have found strong evidence that the Voynich manuscript is not meant to be bound in quires at all (as is the norm) but, instead, was originally a collection of individual bifolia meant to be read in sequence (called “singulions”)."*

2. **Colin Layfield, Lisa Fagin Davis (15 мая 2026). *The Application of Latent Semantic Analysis to the Voynich Manuscript*.** *Digital Humanities Quarterly*, 20(1). https://doi.org/10.63744/2ezxpskcezq4 (открытый HTML: https://dhq.digitalhumanities.org/vol/20/1/000857/000857.html)  
   - **Задевает утверждение:** № 1 (косвенно — тематическая связность страниц и перестановка листов).  
   - **Что измерено:** LSA-сходство соседних и удалённых текстовых блоков на границах страниц и разделов (с контролем *Speculum Humanae Salvationis*).  
   - **Дословная цитата (из аннотации):** *"In this paper, we explore the coherence and flow of the manuscript using Latent Semantic Analysis (LSA)... by comparative analysis of text samples that are near each other, farther away from each other, at section breaks, or even page breaks."*

3. **Rod Kinnison (7 сентября 2026). *The Voynich Manuscript’s positional entropy collapse: comparative evidence from languages and ciphers*.** *Cryptologia*. https://doi.org/10.1080/01611194.2026.2697318  
   - **Задевает утверждения:** № 3 (информационные меры предсказуемости) и № 5 (сравнение с искусственными языками — перечень последних в аннотации не раскрыт).  
   - **Что измерено (по аннотации OpenAlex):** биграммные и триграммные биты на символ (BPC), прирост от контекста ($\Delta\text{BPC}$), позиционная кросс-энтропия внутри слов и локальное лексическое пересечение при минимальном редакционном расстоянии с разделением recto–verso train–test; сравнение с естественными языками, искусственными языками и многословным подстановочным шифром на основе латыни.  
   - **Дословная цитата (из аннотации):** *"The analysis measures bigram and trigram bits per character, the marginal gain from higher-order context (ΔBPC), positional cross-entropy within words, and local lexical overlap under minimal edit distance... The results show that Voynichese exhibits a pronounced collapse of medial positional entropy and a consistently small ΔBPC. These properties persist across manuscript sections and transcription layers and are not reproduced by natural or constructed languages under identical conditions. Applying the same analysis to a verbose substitution cipher derived from a Latin source text demonstrates that this cipher reproduces the Voynich statistical profile with high fidelity."*

4. **Torsten Timm (7 сентября 2026). *The challenge of analyzing a dynamic text: why the Voynich manuscript resists conventional interpretation*.** *Cryptologia*. https://doi.org/10.1080/01611194.2026.2693462  
   - **Задевает утверждения:** № 1 и № 3 (косвенно — постепенный дрейф словаря и сеть похожих слов как довод в пользу самокопирования).  
   - **Что измерено (по аннотации OpenAlex):** сеть похожих слов, корреляция частоты слова с числом похожих форм, направленная эволюция словаря по рукописи.  
   - **Дословная цитата (из аннотации):** *"The text exhibits continuous development throughout the manuscript, with vocabulary, character usage, and word frequency distributions shifting gradually from beginning to end. This dynamic character is evidenced by a single, highly connected network of similar words spanning the entire manuscript, a strong correlation between word frequency and number of similar word forms, and asymmetric vocabulary distribution indicating directional evolution."*

5. **Michael A. Greshko (26 ноября 2025). *The Naibbe cipher: a substitution cipher that encrypts Latin and Italian as Voynich Manuscript-like ciphertext*.** *Cryptologia*. https://doi.org/10.1080/01611194.2025.2566408  
   - **Задевает утверждения:** уже учтён в репозитории (разделы 55, 57б).  
   - **Дословная цитата (из аннотации):** *"The resulting cipher—a verbose homophonic substitution cipher I call the Naibbe cipher—can be done entirely by hand with 15th-century materials, and when it encrypts a wide range of Latin and Italian plaintexts, the resulting ciphertexts remain fully decipherable and also reliably reproduce many key statistical properties of the Voynich Manuscript at once."*

6. **Raj V. Ponnaluri (10 ноября 2024). *The Voynich Manuscript was written in a single, natural language*.** *Cryptologia*. https://doi.org/10.1080/01611194.2024.2414128  
   - **Задевает утверждения:** косвенно (отрицает разделение на два «языка» Карриера и опирается на законы Ципфа, Хипса и краткости; ни одного из 5 утверждений напрямую не воспроизводит).  
   - **Дословная цитата (из аннотации):** *"Following a comprehensive analysis of word types, token, ranks, characters, placement, and frequencies, this work proceeds to demonstrate that there is no evidence for two ‘languages’ or dialects."*

#### arXiv (2024–2026)

7. **Liudmila Rozanova, Alexander Temerev (17 августа 2026). *A Glyph Is Not a Letter, a Token Is Not a Word, a Space Is Not a Space: What the Units of Voynichese Are Not*.** https://arxiv.org/abs/2608.17096 (проверен полный HTML `2608.17096v1`)  
   - **Задевает утверждения:** № 2 (разложение эффекта начала строки), № 3 (сопоставление предсказуемости целых токенов и краевых знаков) и № 4 (сила стыка 0,197 бит и концентрация на малом числе пар).  
   - **Что измерено:** на ZL (3880 строк, 206 страниц, 50 бифолиев, 16 тетрадей) с перевыборкой по тетрадям: условная энтропия знаков (2,7 бит против ~3,5 у латыни/итальянского/английского), предсказуемость следующего целого токена (<1 % энтропии токена против 2–10 % у контролей), взаимная информация краевых знаков на стыке (**0,197 бит** в целом; 0,137 в A; 0,248 в B; 0,188 в сыром EVA; 88–93 % разрушается при перемешивании внутри строки), ширина пробелов на сканах (AUC 0,905), разложение эффекта начала строки на первые строки абзаца (JSD = 0,528) и остальные строки (JSD = 0,179). **Не проверяли:** сравнение стыка с сандхи/мутациями (санскрит, валлийский, ирландский), сравнение краёв строки со средневековыми рукописями, бифолий как единицу словаря, философский язык, единый счёт 5 свойств в дБ.  
   - **Дословные цитаты (из аннотации и §3.2, §3.6):**  
     - *"Tokens form a plausible vocabulary, yet the identity of one token predicts the next by under 1% of token entropy, below every matched control (2-10%), while the glyphs at token edges share 0.2 bits of mutual information, more than in any prose control."*  
     - *"On the same corpora and shuffle null, the shuffle-corrected information between adjacent edge glyphs is 0.197 bits in Voynichese, 5.7% of the entropy of the next token’s first glyph... Nearly half of it is a single pair, y followed by q, with r or s followed by a and the avoidance of y before ch or sh supplying most of the remainder"*.  
     - *"Splitting lines by paragraph position gives a line-initial Jensen–Shannon divergence (line-initial glyphs against mid-line token-initial glyphs of the same lines) of 0.528 for the 717 paragraph-first lines versus 0.179 for the 3,163 others"*.

8. **Xin Zhang, Victor S. Sheng (25 октября 2026; ред. v2 от 4 ноября 2026). *Can Statistics Tell Whether an Undeciphered Text Is Language? Calibrated Tests on the Voynich Manuscript*.** https://arxiv.org/abs/2610.34499 (проверен полный HTML `2610.34499v2`)  
   - **Задевает утверждения:** № 3 (сравнение моделей и генераторов на отложенных статистиках) и № 4 (обрыв стыка слов на конце строки; уже упомянута в `docs/history.md`).  
   - **Что измерено:** калиброванное сравнение программ самокопирования и шифров на 28 текстах 16 естественных языков, повторяемость пар слов в строке, физические зазоры между знаками на сканах и обрыв межсловной связи на переносе строки. Полнотекстовая проверка HTML показала **0 упоминаний** `bifol*`, `sandhi`, `Welsh`, `Irish`, `Sanskrit`, `Wilkins`, `Dalgarno`, `philosophical`, `deciban`.  
   - **Дословная цитата (из текста, раздел «The boundary between words»):** *"The last glyph of a word constrains the first glyph of the next more strongly in the manuscript than in our plaintexts and in most of our generated texts, and this link carries most of the structure that a solver finds... The link does not come from where words stand in the line, and it ends at the line break, where the words of every plaintext stay linked."*

9. **Christophe Parisel (26 марта 2026). *Evidence of Layered Positional and Directional Constraints in the Voynich Manuscript: Implications for Cipher-Like Structure*.** https://arxiv.org/abs/2604.19762 (проверен HTML `2604.19762v2`)  
   - **Задевает утверждение:** № 4 (сила стыка знаков через границу слова и её лево-правая направленность).  
   - **Что измерено:** направленная асимметрия внутри слов (справа налево) и через границу слов (слева направо), взаимная информация на границе слов (**0,181 бита** для Currier A, **0,165 бита** для Currier B), проверка слотового генератора и решётки Кардано против 4 критериев на 4 языках сравнения (английский, французский, иврит, арабский).  
   - **Дословные цитаты (из аннотации и текста):**  
     - *"revealing two complementary structural layers: a character-level right-to-left optimization in word-internal sequences and a left-to-right dependency at word boundaries, a directional dissociation not observed in any of our four comparison languages (English, French, Hebrew, Arabic)."*  
     - *"the VMS target (0.181 bits for Currier A, 0.165 bits for Currier B)."*

10. **Christophe Parisel (28 апреля 2026). *A Quantitative Confirmation of the Currier Language Distinction*.** https://arxiv.org/abs/2604.25979 (проверен HTML `2604.25979v2`)  
    - **Задевает утверждение:** № 1 (косвенно — единица анализа здесь лист/фолио, а не бифолий; уже упомянута в `docs/history.md`).  
    - **Что измерено:** бета-биномиальная смесь по 185 листам (точность 89,2 % на отложенных листах), бинарный переключатель гласного после `ch`/`sh` ($\Delta\text{AIC} = 2549$, 195 из 197 листов).  
    - **Дословная цитата (из аннотации):** *"a Beta-Binomial mixture model applied to character-pair substitution ratios across 185 folios, without access to Currier's labels, selects 2 by BIC and predicts held-out folio labels at 89% accuracy... Its dominant component is a discrete boolean 'switch' set once per folio, governing the vowel following the digraphs ch and sh."*

11. **Christophe Parisel (11 сентября 2025). *Directionality of the Voynich Script*.** https://arxiv.org/abs/2509.10573  
    - **Задевает утверждения:** № 3 (косвенно — асимметрия перплексии n-граммной модели, но для определения направления письма).  
    - **Дословная цитата (из аннотации):** *"We introduce a statistical method that leverages n-gram perplexity asymmetry to determine directional bias in character sequences."*

12. **Andrew Steckley, Noah Steckley (14 апреля 2024; также HistoCrypt 2024). *Subtle Signs of Scribal Intent in the Voynich Manuscript*.** https://arxiv.org/abs/2404.13069 (проверен HTML `2404.13069v1`)  
    - **Задевает утверждение:** № 2 (длина и позиционные предпочтения слов у начала/конца строк и разрывов рисунками; уже учтена в `docs/history.md`).  
    - **Что измерено:** средняя длина токенов и позиционные частоты целых токенов (без разбора знаков краёв строки и без сравнения со средневековыми рукописями).  
    - **Дословная цитата (из раздела 8 «Conclusions»):** *"1. Tokens immediately preceding the intrusion of a drawing on an otherwise continuous line of script, and tokens at the ends of lines, tend to be shorter than tokens located elsewhere. 2. Tokens in the top lines of paragraphs, at the beginnings of lines, and immediately following a drawing intrusion, tend to be longer."*

13. **Hector Zenil, Abicumaran Uthamacumaran (5 октября 2026). *Reconstruction of Geometric and Structural Aspects of Undeciphered Messages by Information-theoretic Methods*.** https://arxiv.org/abs/2610.08861 (проверен HTML `2610.08861v1`)  
    - **Задевает утверждение:** № 2 (предсказуемость переносов строк по краевым знакам слов).  
    - **Что измерено для Войнича:** на 207 страницах (4130 строк, 34 963 токена) наивный байесовский классификатор по первым двум знакам, последним двум знакам и длине слова предсказывает переносы строк с AUC **0,84** (0,82–0,86; после исключения совпадающих пар 0,851) и выигрышем кода 0,11–0,128 бит на кандидата; сравнение с Фестским диском, кипу, ронгоронго, письмом Инда и египетскими текстами (средневековых европейских рукописей нет).  
    - **Дословная цитата (из текста):** *"Voynich supplies a larger layout test. The selected transcription contains 207 body pages, 4,130 lines and 34,963 word-like units. We represent a word by a categorical tuple containing its first two characters, last two characters and length capped at 12... Voynich retained nearly identical median AUCs before and after exact-pair embargo (0.851 and 0.851), with corresponding predictive code gains of 0.124 and 0.128 bits per candidate."*

14. **Nicolas Turenne (28 июля 2026). *A Generative Grammar Underlying the Voynich Manuscript, the Pastiche Hypothesis: Evidence from Large Language Models*.** https://arxiv.org/abs/2609.20835  
    - **Задевает утверждения:** косвенно № 3 (позиционно-зависимые вероятностные грамматики и LLM-сопоставление с гербариями Псевдо-Апулея; ни одного из 5 утверждений напрямую не покрывает).  
    - **Дословная цитата (из аннотации):** *"Word- and letter-level distributions are modeled using position-dependent probabilistic grammars, while phonetic patterns are compared across Indo-European, Semitic, and Asian languages."*

#### Препринты и пререгистрации 2026 г. (вне arXiv, обнаруженные через OpenAlex и ссылки статей)

15. **Matthew D. Schwartz (1 октября 2026). *How the Voynich Manuscript was written*.** Препринт, Department of Physics, Harvard University. https://bootloops.ai/voynich.pdf (проверен полный PDF; в заголовке указано: *«This work is preliminary. Some content remains AI-generated and is still being validated.»*)  
    - **Задевает утверждения:** № 2 (граничные слова строки и вклад позиции/длины), № 3 (единая шкала отложенной кросс-энтропии в битах на токен для моделей и генераторов) и № 4 (сильный стык краевых знаков при слабом порядке целых слов).  
    - **Что измерено:** проверка 18 языков и шифров (включая Naibbe) как вероятностных моделей на отложенной половине страниц писца (bits per token): $G_{\text{order}} = H_{\text{vocab}} - H_{\text{chain}}$, $G_{\text{lex}} = H_{\text{letter}} - H_{\text{vocab}}$; проверка 22 сводных статистик; совместный вклад позиции в строке и длины (+0,14–0,19 бит/токен). Полнотекстовая проверка PDF: **0 упоминаний** `bifol*`, `sandhi`, `Sanskrit`, `Irish`, `Wilkins`, `philosophical`, `deciban`. Примечательное расхождение с нашим утверждением № 2: Schwartz пишет, что граничные слова строки выглядят как *отдельные* слова, а не модификации обычных.  
    - **Дословные цитаты (из аннотации и текста):**  
      - *"We turn each proposed reading, and each proposed generator of meaningless text, into a probability model and put it to one test: fit it on half of a scribe’s pages, then score how well it predicts the other half... Within the manuscript, knowing a word barely helps predict the next, less than in any comparison text, glossaries included, yet the edge glyphs of adjacent words are coupled as strongly as in a recipe collection... No proposed generator, ours included, reproduces the edge-glyph coupling."*  
      - *"The boundary words appear to be distinct words rather than ordinary words modified at the line’s edge: we find no pairs of modified and unmodified forms beyond chance. Refitted jointly, the line-position and length terms gain +0.14 to +0.19 bits per token over reuse, copying and coinage"*.

16. **Matthew Dominik (14 октября 2026). *Recovering Voynich Manuscript Bifolium Conjugacy from Textual Similarity*.** Zenodo. https://doi.org/10.5281/zenodo.23374299  
    - **Задевает утверждение:** № 1 (прямое совпадение по словарной связи половин одного бифолия внутри тетради).  
    - **Что измерено (по аннотации OpenAlex):** TF-IDF по униграммам токенов ZL3b на 27 бифолиях (54 направленных запроса в 7 тетрадях): правильная парная половина бифолия занимает 1-е место в 33/54 случаях (61,1 %) против 26,0 % при 20 000 перестановок внутри тетради ($p = 0{,}00005$); контрольное 20-признаковое представление даёт 22/54 (40,7 %).  
    - **Дословная цитата (из аннотации):** *"Using the original Zandbergen–Landini ZL3b IVTFF transcription and published codicological pair labels, 27 bifolia generate 54 oriented retrieval queries across seven quires. Raw EVA token-unigram TF–IDF retrieves the correct partner first in 33/54 cases (61.1%), against a 26.0% average under 20,000 within-quire matching-preserving permutations (one-sided Monte Carlo p=0.00005)."*

17. **Carlos Rodríguez Morales (27 октября 2026). *Does page similarity reveal quire structure? A controlled test of the reordering procedure proposed for the Voynich manuscript*.** Zenodo. https://doi.org/10.5281/zenodo.23688172  
    - **Задевает утверждение:** № 1 (проверка метода перестановки бифолиев Layfield & Davis 2026b на контрольных средневековых рукописях с известной структурой тетрадей — Auchinleck и AM 619 4to, используя LSA, TF-IDF и Jaccard).  
    - **Дословная цитата (из аннотации):** *"Where text runs continuously across pages, the procedure recovers the true nested arrangement of a quire (mean normalised rank 0.035 over five quires, p = 4 × 10⁻⁵)... The improvement from reordering as singulions, the quantity that selects the proposed orders, is not unusual under nulls built from pages without continuity: the published +12.1% and +20% lie between the 9th and 14th percentiles at their own quire sizes"*.

18. **Vitaly Averyanov (8 октября 2026). *The bifolium as a unit of layout in the Voynich herbal: root position and text block agree within a bifolium (preregistered automatic-mask test)*.** Zenodo. https://doi.org/10.5281/zenodo.23229719  
    - **Задевает утверждение:** № 1 (дополнительное нетекстовое свидетельство: в гербарии положение корней растений $z = +3{,}72, p = 0{,}0005$ и положение текстового блока $z = +3{,}35, p = 0{,}0015$ согласуются по всем 4 страницам одного бифолия, но не по развороту).  
    - **Дословная цитата (из аннотации):** *"agreement holds for all four pages of a bifolium (honest null - bifolium labels permuted among leaves - p 0.0005; same in absolute pixels) and not for facing pages, neighbouring pages, other bifolia of the same quire or different quires."*

19. **Vladyslav Airapetian (2 декабря 2026). *boundary-collapse-test: BCT v2.0 (v1.1.0) — Constructive Controls & The Sandhi Backfire Effect*.** Zenodo. https://doi.org/10.5281/zenodo.24740413  
    - **Задевает утверждение:** № 4 (стык слов и модельное «орфографическое сандхи»).  
    - **Что измерено (по описанию Zenodo):** конструктивный слотовый генератор с 1-графемным пограничным сандхи ($p_{\text{sandhi}} = 34\,\%$) воспроизводит силу стыка ($\Delta D_1 = +121{,}0\text{ mbit}$) при нулевой надграничной информации ($\Delta I_{\text{Cond}} = -0{,}6\text{ mbit}$); добавление орфографического сандхи в шифр Naibbe на текстах Данте и Плиния доводит $\Delta D_1$ до уровня Voynich B ($+201{,}3\text{–}210{,}5\text{ mbit}$), но вызывает утечку открытого текста поверх границы ($+64{,}3$ и $+79{,}4\text{ mbit}$, в 3,9–4,8 раза выше Voynich B). Эмпирических корпусов санскрита/валлийского/ирландского и анализа концентрации в 15 парах в описании нет.  
    - **Дословная цитата (из описания Zenodo):** *"The Sandhi Backfire Effect: Forcing official Naibbe tables to mimic orthographic sandhi (0% → 50% → 100%) raises ΔD₁ to the exact Voynich B level (+201.3 to +210.5 mbit), but amplifies supra-boundary plaintext leakage (+64.3 mbit, Z = +12.7σ on Dante; +79.4 mbit, Z = +15.8σ on Pliny—3.9× to 4.8× above Voynich B at matched ΔD₁)."*

20. **Stepan A. Ovchinnikov (3 декабря 2026). *Data and code for: Mutual information of glyphs across word boundaries in the Voynich manuscript (Informatika i ee Primeneniya, 2026)*.** Zenodo. https://doi.org/10.5281/zenodo.24779928  
    - **Задевает утверждение:** № 4 (и, возможно, частично № 2/3 — точный перечень контрольных языков и таблиц находится внутри `iip_word_junction_mi.zip`, см. раздел 3).  
    - **Дословная цитата (из описания Zenodo):** *"Reproduction package for the paper «Взаимная информация знаков на стыке слов в рукописи Войнича» (submitted to Informatika i ee Primeneniya / Informatics and Applications). It contains the analysis code (Python), the result files of every number reported in the paper, preregistrations and protocols, and a script that downloads the third-party transliterations (Zandbergen–Landini ZL3b, Takahashi IT2a) and control texts and checks them against SHA-256 hashes."*

21. **F. Siegfried Huffnagle (1 ноября 2026). Три пререгистрации на OSF:**  
    - *Replication of line-bounded word-edge coupling in the Voynich manuscript across transcriptions, scribes and glyph conventions* — https://doi.org/10.17605/osf.io/bc5zr  
    - *Is the line-break reset of word-edge coupling in the Voynich manuscript an artefact of line-edge glyphs?* — https://doi.org/10.17605/osf.io/tzhq7  
    - *Unbiased intervals for word-boundary statistics in the Voynich manuscript* — https://doi.org/10.17605/osf.io/png5s  
    - **Задевает утверждения:** № 2 и № 4 (пререгистрации проверки обрыва стыка на конце строки, его устойчивости к транскрипциям/писцам и независимости от привычек краёв строки).  
    - **Дословная цитата (`tzhq7`):** *"Control study for a result on word-edge coupling in the Voynich manuscript (Beinecke MS 408): coupling between a word's last glyph and the next word's first glyph is near zero across line breaks. This plan tests whether that reset survives removing line-edge glyph habits"*.

22. **Yang Ou (20 мая 2026). *A Statistical Turing Test for the Voynich Manuscript: Evaluating Eight Quantitative Linguistic Properties Across Nine Generative Model Families*.** Research Square. https://doi.org/10.21203/rs.3.rs-9755825/v1  
    - **Задевает утверждение:** № 3 (косвенно — одновременная оценка 18 вариантов генераторов из 9 семейств по 8 метрикам, без единой аддитивной шкалы в дБ/битах и без бифолия).  
    - **Дословная цитата (из аннотации):** *"No model passes all eight criteria simultaneously; the best model (section-stratified interpolated bigram, L8b) passes 7/8. The Cardan grille simulation proposed by Rugg (2004) passes only 1/8... We find that positional vocabulary divergence (M7) is the metric most resistant to stationary generators"*.

23. **Jorge Agustin Torres (3 ноября 2026). *E1: Comparing proposed generating mechanisms for the Voynich Manuscript text against a single preregistered battery of 18 statistics on a held-out half of the manuscript*.** OSF. https://doi.org/10.17605/osf.io/cdwj4  
    - **Задевает утверждение:** № 3 (косвенно — пререгистрация сравнения генераторов и шифров по 18 статистикам M1–M15 на отложенной половине рукописи ZL3b).  
    - **Дословная цитата (из аннотации):** *"The manuscript's paragraph text (Zandbergen–Landini transcription ZL v3b) is split once and for all into a calibration half (odd-numbered folios: 102 pages, 17,031 words) and an evaluation half (even-numbered folios: 104 pages, 17,789 words)... Each mechanism generates 20 texts (seeds 0–19) of the size of the evaluation half, and each text is scored on 18 values (metrics M1–M15)."*

24. **Lloyd Stellar (3 августа 2026). *Word-Order Information, Page-Anchored Repetition, and a Data-Estimated Generative Model for the Voynich Manuscript*.** Веб-изложение: https://lloydstellar.nl/voynich.html  
    - **Задевает утверждение:** № 3 (информация о порядке слов на расстоянии 1 и 2, привязанные к странице повторы — примерно на 40 % выше внутри страницы, чем через границу страницы, и генеративная модель на ZL3b; бифолий и единая шкала дБ на веб-странице не фигурируют).  
    - **Дословная цитата:** *"Words do influence their direct neighbor, a little, about five times weaker than in Latin. And then, at distance 2, the signal falls off a cliff... the echo rate is about 40 percent higher inside a single page than it is across a page boundary."*

---

### 2.3. Блоги `ciphermysteries.com` (Nick Pelling) и `voynich.nu` (René Zandbergen)

#### `ciphermysteries.com` (Nick Pelling)

1. **Did Davis and Layfield's singulion analysis accidentally prove the Voynich is enciphered?** (06-12-2026)  
   - Ссылка: https://ciphermysteries.com/2026/12/06/did-davis-and-layfields-singulion-analysis-accidentally-prove-the-voynich-is-enciphered  
   - О чём: разбор гипотезы сингулионов Layfield & Davis (2026); Пеллинг напоминает, что со времён Карриера общепризнано письмо каждого бифолия за один присест одним писцом и что нынешний («omega») порядок вложения бифолиев отличается от исходного («alpha»), но возражает против беспрецедентности непереплетённой стопки сингулионов в средневековой кодикологии.  
   - Цитата: *"As Prescott Currier pointed out fifty or so years ago, each Voynich Manuscript bifolio appears to have been written in one go (and almost always by a single scribe)... there seems plenty of evidence that the ‘omega’ (i.e. final) folding and nesting state handed down to us was not the same as the manuscript’s ‘alpha’ (i.e. original) folding and nesting state."*

2. **The mysterious Word 2 sh-initial boost…** (08-11-2026)  
   - Ссылка: https://ciphermysteries.com/2026/11/08/the-mysterious-word-2-sh-initial-boost  
   - О чём: новое LAAFU-наблюдение в тетради 20 (транскрипция Takahashi): второе слово строки аномально часто начинается на `sh-` (на первых строках абзаца — 21,2 % против 9,9 % в середине строки, ×2,14; на остальных строках — 16,7 % против 6,8 %, ×2,46), затем доля `sh-` спадает к концу строки.  
   - Цитата: *"On Tiltman lines (the top line of a paragraph) in Q20, the second word is about 2.14x as likely to be an sh-initial word (21.2% vs 9.9%) than in mid-line: on non-Tiltman lines in Q20, the second word is about 2.46x as likely to be an sh-initial word (16.7% vs 6.8%) than in mid-line."*

3. **Voynich Codicology** и **Evidence of bifolio reordering in the Voynich Manuscript…** (30-05-2013)  
   - Ссылки: https://ciphermysteries.com/the-voynich-manuscript/voynich-codicology ; https://ciphermysteries.com/2013/05/30/evidence-of-bifolio-reordering-in-the-voynich-manuscript  
   - О чём: сводка физических/кодикологических аргументов о перестановке бифолиев и тетрадей (разрывы рисунков труб между f78v и f81r, отпечатки красной краски, несогласованность нумерации тетрадей и листов в Q9 и Q14). Словарной статистики по бифолиям здесь нет.  
   - Цитата: *"Water flows from the bath on f78v [below left] right under a separate bifolio before reappearing on f81r [below right]. These two pages must therefore have faced each other in the original page layout"*.

4. **Rene Z's Bifolio Surprise** (17-02-2010)  
   - Ссылка: https://ciphermysteries.com/2010/02/17/rene-zs-bifolio-surprise  
   - О чём: наблюдение Рене Зандбергена, что пара корней на двух ныне разнесённых половинах бифолия f18v–f23r (Herbal A) воспроизведена рядом внизу f102r2 в фармацевтическом разделе.  
   - Цитата: *"the pair of roots depicted on the two (now separated) halves of the Herbal A f18v-f23r bifolio recur side-by-side at the bottom of f102r2 in the pharma section."*

5. **Quire 20, order from chaos… (Part 1: Evidence)** (20-12-2022) и **Will The Real Q20 Please Stand Up?** (01-11-2026)  
   - Ссылки: https://ciphermysteries.com/2022/12/20/quire-20-order-from-chaos-part-1-evidence ; https://ciphermysteries.com/2026/11/01/will-the-real-q20-please-stand-up  
   - О чём: сводка кодикологических улик порядка бифолиев в тетради 20 (орнаментированный знак на f105r, ходы древоточцев f114–f116, цвет пергамента) и заметка 2026 г. о применении ИИ-скриптов к Q20.

#### `voynich.nu` (René Zandbergen)

1. **Description of the MS** (`descr.html`), **Pages / Folios** (`folios.html`) и **Layout of the MS** (`layout.html`)  
   - Ссылки: https://www.voynich.nu/descr.html ; https://www.voynich.nu/folios.html ; https://www.voynich.nu/layout.html  
   - О чём: кодикологическая структура 102 сохранившихся листов (из ~116) в 18 тетрадях (из ~20), стандартная тетрадь из 4 вложенных бифолиев (8 листов), раскладка раскладных листов и навигация между парными страницами на одной стороне одного бифолия.  
   - Цитата (`descr.html`): *"A 'standard' quire in the MS consists of a stack of four sheets or bifolios which is folded in the middle to form 8 folios."*

2. **Text Analysis – the Writing System** (`writing.html`)  
   - Ссылка: https://www.voynich.nu/writing.html  
   - О чём: смена писцов (по Дэвис 2020) проходит по границам бифолиев с тремя точными исключениями (f57v на бифолии 57/66, две стороны большого листа Q14 и первые строки f115r).  
   - Цитата: *"What both identifications have in common, is that the split between the different hands is essentially along bifolios."*

3. **Currier A and B: two different languages?** (`extra/lang.html`) и **The Currier languages revisited / RZ languages** (`extra/rz_lang.html`, обновлено 01-05-2024)  
   - Ссылки: https://www.voynich.nu/extra/lang.html ; https://www.voynich.nu/extra/rz_lang.html  
   - О чём: матрица корреляций слов между страницами (FSG) и классификация диалектов; в тетради 20 выделены две тройки бифолиев — `{103, 107, 108, 111, 112, 116}` (ближе к Bio-B, группа `S`) и `{104, 105, 106, 113, 114, 115}` (более разнообразный словарь, группа `T`). При этом в `extra/lang.html` Зандберген склоняется к тому, что наблюдаемый эффект привязан скорее к странице, и не проводит систематического теста пар «половины бифолия vs разворот» внутри одной руки.  
   - Цитата (`extra/lang.html`): *"The pages that also appear to be in Bio-B 'dialect' are those of ff. 103, 107, 108, 111,112 and 116, which are three bifolia. The other three bifolia with ff. 104, 105, 106, 113, 114 and 115 use a more varied vocabulary, but are not more correlated with A-language pages."*

4. **Prescott Currier (1976) mirror** (`extra/curr_main.html`), **Character statistics** (`a2_char.html`), **Word statistics** (`a4_word.html`), **Sentences, paragraphs, sections** (`a5_synt.html`)  
   - Ссылки: https://www.voynich.nu/extra/curr_main.html ; https://www.voynich.nu/a2_char.html ; https://www.voynich.nu/a4_word.html ; https://www.voynich.nu/a5_synt.html  
   - О чём: классическое изложение «строки как функциональной единицы» (Карриер 1976: особые частоты начал и концов строк, `-m` в конце строки), обзор посимвольной энтропии ($h_1, h_2, h_3$) и кластерного анализа страниц. Сравнения обоих краёв строки с корпусами средневековых рукописей и анализа стыка против сандхи/мутаций нет.  
   - Цитата (`extra/curr_main.html`): *"There are three things about the lines that make me believe the line itself is a functional unit. The frequency counts of the beginnings and endings of lines are markedly different from the counts of the same char-acters internally."*

5. **From bigram entropy to word entropy in the Voynich MS** (`extra/wordent.html`)  
   - Ссылка: https://www.voynich.nu/extra/wordent.html  
   - О чём: сравнение биграммной и словной энтропии (около 10 бит на слово); важное примечание для Утверждения 5 — в старой версии 1998 г. Зандберген включал в сравнение энтропии искусственный философский язык **Далгарно**, но в версии 2019 г. эти графики не восстановлены.  
   - Цитата: *"The present version is a complete remake from 2019. It does not yet include all the material that was in the original version. Analysis of texts in some 'exotic' languages (Dalgarno's, Pinyin) is still missing for the time being."*

---

## 3. Что не удалось прочитать

1. **Ответы, ссылки и поиск на `voynich.ninja`:** без регистрации видны только первые сообщения веток. Все ответы (начиная со 2-го поста, включая ответы Лизы Фейгин Дэвис, Рене Зандбергена, Хорхе Столфи, `nablator`, `MarcoP`, `Emma May Smith` и др. в ветках `thread-5131`, `thread-6265`, `thread-6219`, `thread-5612`, `thread-5021`, `thread-4869`, `thread-4226`, `thread-4978` и остальных) скрыты заглушкой `Register or login to view the content` — в том числе в `/archive/index.php/`. Ссылки внутри первых сообщений заменены заглушкой, вложения (`GC_20261116_183736.pdf` в `thread-6308` и др.) и встроенный поиск `search.php` требуют входа. Регистрация намеренно не выполнялась. Вполне возможно, что в скрытых ответах на форуме обсуждались детали по нашим пяти утверждениям, которые не попали в заголовки и первые посты.
2. **Полный текст Layfield & Davis (2026) в *Digital Medievalist*** (`https://doi.org/10.4000/16k0a` → `journals.openedition.org/digitalmedievalist/2331`): сайт закрыт proof-of-work-проверкой Anubis (*«Ce site utilise Anubis, un outil qui filtre les robots nuisibles»*); обход не выполнялся, использованы метаданные и полная аннотация из OpenAlex. Поэтому точные числа LSA по парам «бифолий vs разворот» и вопрос контроля писцов/рисунков в самой статье не проверены.
3. **Полные тексты статей *Cryptologia* (Taylor & Francis, платный доступ):** Rod Kinnison (`10.1080/01611194.2026.2697318`), Torsten Timm (`10.1080/01611194.2026.2693462`), Michael A. Greshko (`10.1080/01611194.2025.2566408`), Raj V. Ponnaluri (`10.1080/01611194.2024.2414128`). Прочитаны полные аннотации через OpenAlex; в частности, у Kinnison (2026) не удалось проверить, какие именно *constructed languages* входили в контрольный корпус (был ли там Уилкинс/Далгарно или только языки вроде эсперанто).
4. **Архивы и PDF внутри Zenodo / OSF / личного сайта:** пакет С. А. Овчинникова (`doi:10.5281/zenodo.24779928`, архив `iip_word_junction_mi.zip`, статья «Взаимная информация знаков на стыке слов в рукописи Войнича», поданная в «Информатика и её применения», 2026), архив В. Айрапетяна (`doi:10.5281/zenodo.24740413`), файлы пререгистраций F. S. Huffnagle (`osf.io/bc5zr`, `tzhq7`, `png5s`) и J. A. Torres (`osf.io/cdwj4`), а также 15-страничный PDF Ллойда Стеллара (`lloydstellar.nl`). Прочитаны открытые описания и веб-страницы, без скачивания и распаковки архивов. Особо стоит проверить работу Овчинникова (2026), когда выйдет текст статьи, на предмет пересечения с Утверждением 4 (контрольные языки и концентрация пар на стыке).
5. **Полные тексты `arXiv:2609.20835v1` (Turenne) и `arXiv:2509.10573v4` (Parisel):** HTML-версии на arXiv отсутствуют (HTTP 404); использованы аннотации из arXiv API.
6. **CrossRef API и прямой Google Scholar:** CrossRef API вернул `HTTP 429 Too Many Requests`; прямой обход ограничений Google Scholar не применялся — поиск академических публикаций 2024–2026 гг. выполнен через arXiv API, OpenAlex API и веб-поиск.
7. **Архивная версия `voynich.nu/extra/wordent.html` (1998 г.):** сам Рене Зандберген указывает, что анализ энтропии языка Далгарно был в версии 1998 г., но отсутствует в текущей версии страницы 2019 г.
