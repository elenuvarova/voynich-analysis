# Исходный порядок листов манускрипта Войнича: сводка известных реконструкций

## Краткий ответ

**Полной, общепринятой таблицы «фолио → исходная позиция» или «бифолио → тетрадь → позиция» не существует.** Ни один из проверенных источников не содержит машиночитаемого файла (CSV, JSON, Excel) с полной реконструкцией исходного порядка всех 102 сохранившихся фолио.

Единственная работа, предлагающая конкретные перестановки на основе количественного метода, — это статья **Colin Layfield и Lisa Fagin Davis, «Singulion Structure and the Voynich Manuscript»**, опубликованная в журнале *Digital Medievalist*, том 19, 2026 [journals.openedition.org](https://journals.openedition.org/digitalmedievalist/2331) [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf). В ней предложены **гипотетические последовательности только для двух тетрадей**: Quire 13 (балнеологический раздел) и Quire 20 (раздел со звёздами на полях). Для остальных тетрадей (в частности, гербарных Quire 1–7) авторы не предлагают единого альтернативного порядка, так как их метод не дал однозначного результата [elenigmavoynich.com](https://elenigmavoynich.com/en/blog/voynich-manuscript-singulions-page-order-layfield-davis) [voynich.ninja](https://www.voynich.ninja/thread-5911.html).

Остальные исследователи (Nick Pelling, Glen Claston, René Zandbergen) предлагали лишь **частичные** реконструкции — в основном касающиеся отдельных тетрадей (Q13, Q20, Q9) или общих наблюдений о перестановках, но без полной таблицы для всего манускрипта.

Ниже — подробный разбор по источникам.

---

## 1. Colin Layfield & Lisa Fagin Davis (2026) — «Singulion Structure and the Voynich Manuscript»

### Источник
- Журнал: *Digital Medievalist*, том 19, опубликовано онлайн 10 июля 2026 [journals.openedition.org](https://journals.openedition.org/digitalmedievalist/2331)
- PDF-версия (зеркало): [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf)
- DOI (из Semantic Scholar): 10.4000/16k0a [semanticscholar.org](https://www.semanticscholar.org/paper/Singulion-Structure-and-the-Voynich-Manuscript-Layfield-Davis/7d0d15697fd687cf6a0e49402d5ca8804336988f)

### Основная гипотеза
Авторы утверждают, что манускрипт изначально состоял не из вложенных тетрадей (quires), а из отдельных **сингулионов** (singulions) — независимых бифолио, которые позже были неправильно вложены друг в друга и сшиты, вероятно, ещё в XV веке [theguardian.com](https://www.theguardian.com/culture/2026/oct/06/voynich-manuscript-research-pages-wrongly-bound) [smithsonianmag.com](https://www.smithsonianmag.com/smart-news/this-mysterious-medieval-manuscript-has-stumped-scholars-for-well-over-a-century-could-its-pages-have-been-bound-out-of-order-this-whole-time-180989737/) [gizmodo.com](https://gizmodo.com/no-wonder-we-cant-read-the-voynich-manuscript-its-pages-are-probably-out-of-order-2000829044).

**Ключевые доказательства:**
1. **Сходство текста внутри бифолио выше, чем между соседними страницами в текущем порядке.** Это измерялось с помощью латентно-семантического анализа (LSA). Для гербарных тетрадей (Quire 1–7) conjoint-страницы (две половины одного бифолио) имеют более высокое сходство, чем facing-страницы (соседние страницы в текущем переплёте) [journals.openedition.org](https://journals.openedition.org/digitalmedievalist/pdf/2331) [voynich.ninja](https://www.voynich.ninja/thread-5911.html).
2. **Смешение почерков внутри одной тетради.** В стандартном средневековом манускрипте одна тетрадь обычно пишется одним писцом, но в Войниче разные писцы (по классификации Davis 2020 — пять писцов) работают на разных бифолио внутри одной тетради, что «просто не делается» при нормальном производстве книг [gizmodo.com](https://gizmodo.com/no-wonder-we-cant-read-the-voynich-manuscript-its-pages-are-probably-out-of-order-2000829044) [ceur-ws.org](https://ceur-ws.org/Vol-3313/keynote2.pdf).
3. **Визуальные несоответствия:** изображения (например, потоки воды на f78v и f81r) продолжаются через корешок, но в текущем переплёте разделены другими страницами [livresetmanuscrits.com](https://www.livresetmanuscrits.com/en/news/the-voynich-manuscript-unreadable-because-it-was-bound-wrongly) [ciphermysteries.com](https://ciphermysteries.com/2013/05/30/evidence-of-bifolio-reordering-in-the-voynich-manuscript).

### Методика и результаты перестановок

Авторы применили метод перебора всех перестановок бифолио внутри тетради, выбирая последовательность с максимальным средним сходством (facing score) между соседними страницами.

**Quire 13 (балнеологический раздел, 5 бифолио, фолио 75–84):**
- Всего перестановок: 120 (5! = 120)
- Текущий порядок даёт score ≈ 0,461
- Лучшая найденная последовательность даёт score ≈ 0,517 (улучшение ~12%) [elenigmavoynich.com](https://elenigmavoynich.com/en/blog/voynich-manuscript-singulions-page-order-layfield-davis) [zenodo.org](https://zenodo.org/records/23688173/files/RodriguezMorales_2026_page_similarity_preprint.pdf?download=1)

**Quire 20 (раздел со звёздами, 6 сохранившихся бифолио из 7, фолио 103–108 и 111–116, центральное бифолио f109–110 утрачено):**
- Всего перестановок: 720 (6! = 720)
- Текущий порядок даёт score ≈ 0,438
- Лучшая найденная последовательность даёт score ≈ 0,526 (улучшение ~20%) [elenigmavoynich.com](https://elenigmavoynich.com/en/blog/voynich-manuscript-singulions-page-order-layfield-davis) [zenodo.org](https://zenodo.org/records/23688173/files/RodriguezMorales_2026_page_similarity_preprint.pdf?download=1)

**Таблицы в статье (по данным из PDF-зеркала и рецензий):**
- **Table 3, Table 4, Table 5** — разбивка по квирам и бифолио для контрольных текстов (Aberdeen Bestiary, Speculum) и для Войнича (с указанием отсутствующих листов в скобках) [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf)
- **Table 12, Table 13** — результаты эксперимента с бифолио (conjoint vs facing scores) [journals.openedition.org](https://journals.openedition.org/digitalmedievalist/pdf/2331) [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf)
- **Table 14** — гипотетические последовательности для Quire 13 и Quire 20 [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf)
- **Table 15** — вторая по величине последовательность для Quire 13 [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf)

**Важное ограничение:** авторы **не публикуют полную таблицу перестановок для всех тетрадей**. Для гербарного раздела (Quire 1–7) они прямо признают, что данные не поддерживают однозначную реконструкцию порядка, так как каждая страница гербария, по-видимому, представляет отдельный ботанический сюжет [journals.openedition.org](https://journals.openedition.org/digitalmedievalist/2331) [voynich.ninja](https://www.voynich.ninja/thread-5911.html).

### Supplementary materials / данные
- В статье упоминаются файлы транслитерации с сайта voynich.nu: [https://www.voynich.nu/transcr.html](https://www.voynich.nu/transcr.html) [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf)
- Отдельного репозитория с данными (GitHub/Zenodo/OSF) **не найдено**. Поиск по запросам «Layfield Davis Voynich supplementary data», «Voynich manuscript Layfield Davis 2026 data repository» не выявил отдельного дата-сета, связанного именно с этой статьёй [github.com](https://github.com/noah-chelednik/voynich-data) [zenodo.org](https://zenodo.org/records/23688173).
- Связанный, но независимый препринт на Zenodo — Rodriguez Morales (2026), «Does page similarity reveal quire structure? A controlled test of the reordering procedure proposed for the Voynich manuscript» — критикует методологию Layfield & Davis, но сам файл PDF не удалось прочитать (повреждён при загрузке) [zenodo.org](https://zenodo.org/records/23688173/files/RodriguezMorales_2026_page_similarity_preprint.pdf?download=1).

### Критика гипотезы
Методологический обзор Torsten Timm, «The Singulion and the Sequence: A Methodological Review of Layfield and Davis on the Voynich Manuscript» [academia.edu](https://www.academia.edu/170072857/The_Singulion_and_the_Sequence_A_Methodological_Review_of_Layfield_and_Davis_on_the_Voynich_Manuscript) и обсуждение на форуме Voynich Ninja [voynich.ninja](https://www.voynich.ninja/thread-5911.html) указывает на следующие проблемы:
1. Разница в сходстве между conjoint и facing страницами может быть артефактом того, что conjoint-страницы всегда принадлежат одному «языку» Currier (A или B), тогда как facing-страницы могут пересекать границу A/B.
2. Предпосылка, что «правильный» порядок текста максимизирует лексическое сходство соседних страниц, опровергается собственными калибровочными текстами Layfield & Davis (Aberdeen Bestiary, Speculum).
3. В эксперименте отсутствует контрольное распределение перестановок (permutation null distribution) и калибровка на специально перемешанном известном тексте.
4. Lisa Fagin Davis в дискуссии на форуме признаёт, что «данные для гербарного раздела сами по себе НЕ поддерживают интерпретацию гербарных бифолио как сингулионов», хотя приводит другие аргументы (иллюстрации, пересекающие корешок, отсутствующие бифолио 91|92 и 97|98) [voynich.ninja](https://www.voynich.ninja/thread-5911.html).

---

## 2. René Zandbergen (voynich.nu)

### Источники
- Основная страница описания: [voynich.nu/descr.html](https://www.voynich.nu/descr.html)
- Страница структуры тетрадей: [voynich.nu/layout.html](https://www.voynich.nu/layout.html)
- Страница фолио: [voynich.nu/folios.html](https://www.voynich.nu/folios.html)
- Страница о происхождении: [voynich.nu/origin.html](https://www.voynich.nu/origin.html)
- Страница о дополнительных темах (происхождение, порядок страниц): [voynich.nu/extra/sp_origin.html](https://www.voynich.nu/extra/sp_origin.html)
- Страницы отдельных тетрадей: [voynich.nu/q01/index.html](https://www.voynich.nu/q01/index.html), [voynich.nu/q13/index.html](https://www.voynich.nu/q13/index.html), [voynich.nu/q20/index.html](https://www.voynich.nu/q20/index.html)

### Структура манускрипта по Zandbergen
- 102 сохранившихся фолио (изначально, вероятно, 116, 14 утрачены)
- 18 сохранившихся тетрадей (изначально, вероятно, 20, тетради 16 и 18 полностью утрачены)
- Стандартная тетрадь — 4 бифолио (8 фолио, 16 страниц)
- Размеры стандартного бифолио: ~32 × 23 см, фолио: ~23 × 16 см [voynich.nu](https://www.voynich.nu/descr.html)

### Коллационная формула (от Barbara Shailor, цитируется Zandbergen)
```
I–VII^8 (f. 12 missing)
VIII^4 (leaves foliated 59 through 64 missing from center of quire)
IX^2 (double and triple fold-out leaves)
X^2 (1 triple fold-out)
XI^2 (1 quadruple fold-out)
XII^2 (f. 74 missing, followed by stubs of conjugate leaves)
XIII^10
XIV^1 (sextuple fold-out)
XV^4 (1 triple and 1 double fold-out)
XVI^4 (1 double fold-out; ff. 91, 92, 97, 98 missing, 2 stubs between 94 and 95)
XVII^4 (2 double fold-outs)
XVIII^12 (ff. 109-110, central bifolium, missing)
```
[pre1600ms.beinecke.library.yale.edu](https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM) [voynichrevisionist.com](https://voynichrevisionist.com/2019/04/26/expert-opinion-myth-vs-materials-science-pt3/)

### Позиция Zandbergen относительно перестановок
Zandbergen **не предлагает собственной полной реконструкции порядка**. На странице [voynich.nu/extra/sp_origin.html](https://www.voynich.nu/extra/sp_origin.html) он пишет:

> «From all of the above, we may conclude with high confidence that the present order of the folios in the MS is not the originally planned one. It has not yet been possible to reconstruct the most likely original order, and it is also not entirely clear how many pages are presently missing (beside the 14 missing numbers in the foliation).»

То есть: текущий порядок определённо не оригинальный, но **реконструировать наиболее вероятный исходный порядок пока не удалось**.

Zandbergen предлагает лишь **tentative reconstruction** процесса производства:
1. Все бифолио подготовлены (контуры рисунков и текст добавлены чернилами)
2. Планируемый порядок бифолио был нарушен (кем-то, кто не был оригинальным автором)
3. Тетради были пронумерованы, затем фолио пронумерованы
4. Книга была разобрана и раскрашена (или раскраска завершена), при этом 6 бифолио утеряны
5. Книга была переплетена заново в том же порядке, но с утерянными бифолио
6. Позже фолио 12 и 74 были вырезаны [voynich.nu](https://www.voynich.nu/extra/sp_origin.html)

### Отдельные наблюдения Zandbergen
- **f18v–f23r** могут быть центральным бифолио тетради (на это позже указал Nick Pelling, см. ниже) [ciphermysteries.com](https://ciphermysteries.com/2010/02/17/rene-zs-bifolio-surprise)
- Расширение классификации языков Currier (RZ languages A, B, C) на уровне бифолио [voynich.nu](http://www.voynich.nu/extra/rz_lang.html)

**Таблицы:** На voynich.nu нет единой таблицы «фолио → исходная позиция». Есть:
- Схематические изображения тетрадей (schema01.gif, schema13.gif, schema20.gif и т.д.) [voynich.nu](https://www.voynich.nu/layout.html) [voynich.nu](https://www.voynich.nu/q13/index.html) [voynich.nu](https://www.voynich.nu/q20/index.html)
- Таблица сравнения идентификации почерков Currier и Lisa Fagin Davis [voynich.nu](https://www.voynich.nu/writing.html)
- Таблицы частотных слов для кластеров языков Currier [voynich.nu](https://www.voynich.nu/extra/lang.html)

---

## 3. Nick Pelling

### Источники
- Книга: *The Curse of the Voynich* (Compelling Press, 2006) — текст частично доступен на [compellingpress.com](http://www.compellingpress.com/voynich/textextract.html)
- Блог Cipher Mysteries: множество постов, в частности:
  - [Evidence of bifolio reordering in the Voynich Manuscript](https://ciphermysteries.com/2013/05/30/evidence-of-bifolio-reordering-in-the-voynich-manuscript)
  - [Glen Claston on Quire 13 (from 2009)](https://ciphermysteries.com/2016/03/24/glen-claston-on-quire-13-from-2009)
  - [Q13 and Voynich balneology sources](https://ciphermysteries.com/2009/06/18/q13-and-voynich-balneology-sources)
  - [Voynich Quire 20 notes](https://ciphermysteries.com/2010/08/26/voynich-quire-20-notes)
  - [Introducing the Block Paradigm](https://ciphermysteries.com/2014/12/07/introducing-the-block-paradigm-for-voynich-manuscript-research-part-1)
  - [Voynich Centenary — Nick's quire number presentation](https://ciphermysteries.com/2012/04/22/voynich-centenary-nicks-quire-number-presentation-preliminary)

### Наблюдения Pelling о перестановках (список из 15 пунктов, 2013) [ciphermysteries.com](https://ciphermysteries.com/2013/05/30/evidence-of-bifolio-reordering-in-the-voynich-manuscript):
1. Номера фолио не обязательно корректны
2. Бифолио не обязательно расположены правильной стороной вверх
3. Номера тетрадей не обязательно корректны
4. Переплёт не обязательно корректен
5. Тетради не обязательно в правильном порядке
6. Состав тетрадей не обязательно корректен
7. Краски и цвета не обязательно оригинальны
8. Номера тетрадей и фолио не согласованы (примеры: Q9 был переплетён по другому сгибу после добавления номера тетради, но до нумерации фолио; то же для Q14)
9. Штрихи некоторых номеров тетрадей продолжаются в неправильных тетрадях (пример: штрих цифры «9» в «29» продолжается на странице в Q6; штрих «5» в «5t9» — на странице в Q3)
10. Разрывы пергамента с параллельной ориентацией могут указывать на общее происхождение бифолио (примеры: f16–f9, f10–f15, f38–f35, f36–f37)
11. Бифолио Currier «Herbal A» и «Herbal B» перемешаны
12. Три рисунка, похожих на подсолнух (f33v, f40v, f50r), похоже, были разделены
13. Q13 и Q20, возможно, изначально были двумя меньшими тетрадями, позже объединёнными
14. Две страницы с маргиналиями «chicken scratch» (f66v в Q8 и f86v3 в Q14), возможно, изначально были соседними
15. Некоторые бифолио, которые, вероятно, были центральными в тетради, теперь таковыми не являются (f84v–f78r должно быть центром Q13; f18v–f23r, возможно, был центром тетради; f33v и f40r — аналогично)

### Конкретные предложения по перестановкам

**Quire 13 (совместно с Glen Claston):**
Pelling согласен с гипотезой Claston о разделении Q13 на Q13a (медицинский/галеновский) и Q13b (балнеологический) [ciphermysteries.com](https://ciphermysteries.com/2009/06/18/q13-and-voynich-balneology-sources).

**Quire 20:**
Pelling предполагает, что Q20 изначально состоял из двух отдельных тетрадей (Q20a и Q20b), где f103–f116 было отдельным бифолио, а f105/f114 — внешним бифолио Q20a [ciphermysteries.com](https://ciphermysteries.com/2010/08/26/voynich-quire-20-notes).

**«Block Paradigm» (2014):**
Pelling предлагает подход, при котором исследователи должны искать блоки текста, которые могут встречаться в других манускриптах, а не пытаться декодировать отдельные буквы или слова [ciphermysteries.com](https://ciphermysteries.com/2014/12/07/introducing-the-block-paradigm-for-voynich-manuscript-research-part-1).

**Таблицы:** У Pelling нет единой таблицы перестановок для всего манускрипта. Его наблюдения разбросаны по множеству постов в блоге, многие из которых носят спекулятивный характер (помечено как «не рецензировано», так как Cipher Mysteries — личный блог).

---

## 4. Glen Claston

### Источники
- Гостевой пост на Cipher Mysteries: [Glen Claston on the Voynich Manuscript](https://ciphermysteries.com/2009/03/18/glen-claston-on-the-voynich-manuscript)
- Email от Claston, опубликованный Pelling: [Glen Claston on Quire 13 (from 2009)](https://ciphermysteries.com/2016/03/24/glen-claston-on-quire-13-from-2009)
- Упоминания в других источниках: [voynichviews.wordpress.com](https://voynichviews.wordpress.com/2015/10/10/voynich-manuscript-re-ordering-the-folios-in-quire-13/), [herculeaf.wordpress.com](https://herculeaf.wordpress.com/2021/06/17/salvation/)

### Предложение по Quire 13
Glen Claston (в письме от 7 марта 2009, цитируемом Pelling) предложил, что Q13 изначально состоял из двух отдельных тетрадей, позже объединённых:

**Q13a — medical – biological – Galenic:**
- 76r/76v — bifolio 2 > medical
- 80r/80v — bifolio 5 — flipped > medical
- 77r/77v — bifolio 3 > biological
- 82r/82v — bifolio 3 > Galenic
- 79r/79v — bifolio 5 — flipped > Galenic
- 83r/83v — bifolio 2 > Galenic

**Q13b — Balneological:**
- 84r/84v — bifolio 1 — flipped > balneological
- 78r/78v — bifolio 4 > balneological
- 81r/81v — bifolio 4 > balneological
- 75r/75v — bifolio 1 — flipped > balneological

[ciphermysteries.com](https://ciphermysteries.com/2016/03/24/glen-claston-on-quire-13-from-2009)

Claston также предполагал, что Q13b была создана первой, а Q13a — позже, на основе эволюции языка между двумя частями [ciphermysteries.com](https://ciphermysteries.com/2009/06/18/q13-and-voynich-balneology-sources).

### Другие наблюдения Claston [ciphermysteries.com](https://ciphermysteries.com/2009/03/18/glen-claston-on-the-voynich-manuscript):
- Квирные метки и фолиация — не работа оригинального автора
- Манускрипт прошёл как минимум три переплёта, ни один из которых не отражает оригинальный порядок
- Фолиация, вероятно, XVII века; квирные метки старше
- Розеточный разворот (Quire 14) не на своём месте, возможно, был вырван и вставлен случайно
- Манускрипт существовал в несшитом виде значительную часть жизни автора

**Важно:** оригинальные заметки/статьи Glen Claston не найдены в открытом доступе как отдельный документ — информация о его гипотезах известна только через пересказ Nick Pelling на Cipher Mysteries, что следует пометить как **не рецензированный источник, вторичная передача** [ciphermysteries.com](https://ciphermysteries.com/2016/03/24/glen-claston-on-quire-13-from-2009).

---

## 5. Lisa Fagin Davis — работа о писцах (2020)

### Источник
- Статья: «How Many Glyphs and How Many Scribes? Digital Paleography and the Voynich Manuscript», *Manuscript Studies: A Journal of the Schoenberg Institute for Manuscript Studies*, Vol. 5, No. 1, Spring 2020, pp. 164–180 [muse.jhu.edu](https://muse.jhu.edu/pub/56/article/754633/pdf) — доступ заблокирован paywall/CAPTCHA, содержание известно только из вторичных источников
- Конференционный доклад: «Voynich Paleography», CEUR-WS, Vol-3313 [ceur-ws.org](https://ceur-ws.org/Vol-3313/keynote2.pdf)

### Основные выводы (по вторичным источникам):
Davis идентифицировала **пять различных писцов** на основе палеографического анализа форм глифов (в частности, глифов <k> и <n>) [ciphermysteries.com](https://ciphermysteries.com/2024/08/19/voynich-manuscript-f1r-five-scribes-five-vibes) [edukatesg.com](https://edukatesg.com/2026/08/29/voynich-everything-edukate-knows-and-tested-the-scribe-problem/).

**Распределение писцов по фолио (по данным voynich.nu, сравнивающее Currier и Davis):**

| Folio(s) | Currier's | Lisa Fagin Davis |
| --- | --- | --- |
| f57v, f89, f90, f99-f102 | - | 1 |
| f115r (1st 12 lines) | - | 2 |
| f58, f65, f107-f116r | - | 3 |
| f67-f73 | - | 4 |
| f66 | - | 5 |
| f41, f48, f57r | 2 | 5 |
| fRos (obverse) | 3 | 2 |
| fRos (main) | 3 | 4 |
| f87, f88, f93, 96 | 4 | 1 |
| f94, f95 | 5 | 3 |
| f103, f104, f106 | X | 3 |
| f105 | Y | 3 |

[voynich.nu](https://www.voynich.nu/writing.html)

**Критика гипотезы пяти писцов:**
Torsten Timm в статье «One Hand, Five Labels: A Critical Examination of the Five-Scribe Hypothesis for the Voynich Manuscript» [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/One_Hand_Five_Labels_A_Critical_Examinat.pdf) [zenodo.org](https://zenodo.org/records/19119470/files/one_hand_five_labels.pdf?download=1) (файл не загрузился) утверждает, что:
- Диагностические глифы <k> и <n> встречаются в обоих вариантах почти на каждой странице
- Статистические критерии (частоты биграмм <qo> и <ed>) отражают формат текста и эволюционную стадию, а не индивидуальность писца
- Пять писцов сводятся к уже известным категориям Currier (языки A/B) и различию между заголовками и связным текстом

### Связь с гипотезой сингулионов (2026)
В статье 2026 года с Layfield Davis использует данные о пяти писцах как дополнительное доказательство неправильного переплёта: в стандартной тетради один писец пишет всю тетрадь, но в Войниче разные писцы работают на разных бифолио внутри одной тетради [gizmodo.com](https://gizmodo.com/no-wonder-we-cant-read-the-voynich-manuscript-its-pages-are-probably-out-of-order-2000829044) [smithsonianmag.com](https://www.smithsonianmag.com/smart-news/this-mysterious-medieval-manuscript-has-stumped-scholars-for-well-over-a-century-could-its-pages-have-been-bound-out-of-order-this-whole-time-180989737/).

---

## 6. McCrone Associates (2009) — анализ пигментов и чернил

### Источник
- Отчёт McCrone Associates: [library.yale.edu](https://library.yale.edu/sites/default/files/2026-06/voynich_analysis.pdf) — **файл повреждён, текст не извлечён**
- Вторичные обзоры: [herbalgram.org](https://www.herbalgram.org/resources/herbalgram/issues/100/table-of-contents/hg100-feat-voynich/), [edukatesg.com](https://edukatesg.com/2026/08/30/voynich-everything-edukate-knows-and-tested-ink-pigment-parchment-and-the-physical-evidence/), [ciphermysteries.com](https://ciphermysteries.com/2011/06/01/voynich-the-mccrone-report-now-online/)

### Результаты (по вторичным источникам):
- Чернила: железо-галловые (iron, sulphur, potassium, calcium)
- Пигменты: минеральные, совместимые с докмодерной практикой (красная охра, свинец и др.)
- **Связь со структурой:** анализ пигментов не даёт прямых данных о порядке листов, но может использоваться для проверки гипотез о том, какие страницы были соседними в момент раскраски (например, совпадение оттенков зелёной краски на соседних страницах) [ciphermysteries.com](https://ciphermysteries.com/2010/02/17/rene-zs-bifolio-surprise)

---

## 7. Другие источники и базы данных

### Официальная коллация Beinecke Library (Barbara Shailor)
- Каталог: [pre1600ms.beinecke.library.yale.edu](https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM)
- Коллационная формула приведена выше в разделе о Zandbergen.

### GitHub-репозитории с данными о структуре:
- [noah-chelednik/voynich-data](https://github.com/noah-chelednik/voynich-data) — содержит датасет `voynich-manuscript-metadata` с таблицами `pages`, `folios`, `quires` (227 страниц, 102 фолио, 18 квиров), доступный через Hugging Face [github.com](https://github.com/noah-chelednik/voynich-data) — **но Hugging Face-страница вернула 404** [huggingface.co](https://huggingface.co/Ched-ai/voynich-manuscript-metadata)
- [antenore/voynich-toolkit](https://github.com/antenore/voynich-toolkit) — инструменты статистического анализа, но без данных о структуре тетрадей [github.com](https://github.com/antenore/voynich-toolkit)
- [johnpippett/voynich](https://github.com/johnpippett/voynich/blob/main/docs/research/physical-groups.md) — определение бифолио и анализ foldout-листов, но без таблицы conjugate pairs [github.com](https://github.com/johnpippett/voynich/blob/main/docs/research/physical-groups.md)

### Другие реконструкции (неполные/спекулятивные):
- **Voynich Views** (блог): предложение по перестановке фолио в Quire 13 на основе типов layout M и C [voynichviews.wordpress.com](https://voynichviews.wordpress.com/2015/10/10/voynich-manuscript-re-ordering-the-folios-in-quire-13/) — **не рецензировано**
- **Herculeaf** (блог): интерпретация Q13a/Q13b через религиозную символику [herculeaf.wordpress.com](https://herculeaf.wordpress.com/2021/06/17/salvation/) — **не рецензировано**
- **Voynich Attacks** (блог, 2010): анализ сходства фолио через кластеризацию, но без окончательной реконструкции порядка [voynichattacks.wordpress.com](https://voynichattacks.wordpress.com/2010/02/26/folio-similarities/) — **не рецензировано**
- **Rodriguez Morales (2026)** — препринт на Zenodo, критикующий методологию Layfield & Davis, но файл не загрузился [zenodo.org](https://zenodo.org/records/23688173/files/RodriguezMorales_2026_page_similarity_preprint.pdf?download=1)

---

## Сводная таблица известных реконструкций

| Источник | Год | Тип реконструкции | Охват | Машиночитаемые данные |
|----------|-----|-------------------|-------|----------------------|
| Layfield & Davis | 2026 | LSA-оптимизация порядка бифолио | Только Q13 и Q20 | Таблицы 12–15 в статье (PDF), но не отдельный файл |
| Glen Claston (через Pelling) | 2009 | Тематическое разделение Q13 на Q13a/Q13b | Только Q13 | Текстовый список в блоге Pelling |
| Nick Pelling | 2006–2016 | Различные кодикологические наблюдения | Частично (Q9, Q13, Q14, Q20) | Слайды презентации (PPT), блог |
| René Zandbergen | 2004–2026 | Описание текущей структуры, tentative reconstruction процесса | Полный охват структуры, но не порядка | Схемы (GIF), нет таблицы перестановок |
| Lisa Fagin Davis | 2020 | Идентификация 5 писцов | Полный охват | Таблица в voynich.nu (вторичный источник) |
| Barbara Shailor (Beinecke) | 1984 | Официальная коллация | Полный охват структуры | Каталог Beinecke (HTML) |

---

## Ограничения и нерешённые вопросы

1. **Отсутствие единого машиночитаемого файла.** Ни один источник не предоставляет CSV/JSON-файл с полной реконструкцией порядка. Ближайшее — датасет `voynich-manuscript-metadata` на GitHub/Hugging Face, но он содержит только текущую структуру (folios, quires), а не реконструированный порядок, и ссылка на Hugging Face вернула 404.

2. **Расхождение между источниками.** Layfield & Davis (2026) предлагают количественный метод, но он даёт результат только для двух тетрадей. Claston и Pelling предлагают качественные, тематические реконструкции для Q13, которые частично совпадают, частично расходятся с результатами LSA.

3. **Критика методологии.** Работа Torsten Timm ставит под сомнение как гипотезу сингулионов, так и гипотезу пяти писцов, указывая на методологические проблемы в обоих случаях.

4. **Непроверенные источники.** Значительная часть информации о гипотезах Claston и ранних работах Pelling известна только через пересказ в блоге Cipher Mysteries, который не является рецензируемым источником.

5. **Недоступные источники.** Несколько ключевых документов не удалось прочитать полностью:
   - Полный текст статьи Davis 2020 в Manuscript Studies (paywall)
   - Отчёт McCrone Associates (повреждённый PDF)
   - Препринт Rodriguez Morales на Zenodo (повреждённый PDF)
   - Книга Nick Pelling «The Curse of the Voynich» (доступен только фрагмент)
   - NSA/Elegant Enigma PDF (не загрузился)

---

## Вывод для вашей задачи

Для измерения «кучности» слов на масштабе 4–8 страниц **наиболее надёжной доступной реконструкцией** являются результаты Layfield & Davis (2026) для Quire 13 и Quire 20, поскольку они основаны на количественном методе и опубликованы в рецензируемом журнале. Для остальных тетрадей (особенно гербарных Q1–7) **не существует общепринятой реконструкции порядка** — ни Layfield & Davis, ни другие исследователи не предлагают однозначного альтернативного порядка для этих разделов.

Если вам нужен машиночитаемый файл, ближайший кандидат — репозиторий [noah-chelednik/voynich-data](https://github.com/noah-chelednik/voynich-data) с метаданными о текущей структуре (folios, quires), но он не содержит реконструированный порядок. Вам, вероятно, придётся самостоятельно извлечь таблицы 12–15 из PDF-версии статьи Layfield & Davis [ic.unicamp.br](https://ic.unicamp.br/~stolfi/EXPORT/papers/by-tag/papers/voynich/general/projects/voynich/docs/2026-layfield-davis-2331.pdf) и комбинировать их с данными о текущей структуре из voynich.nu или каталога Beinecke.

### Исходный порядок листов манускрипта Войнича: сводка известных реконструкций
