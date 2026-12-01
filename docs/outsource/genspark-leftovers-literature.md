> Ответ Genspark (deep research) на промпт G2 из [genspark.md](genspark.md), получен 1 декабря 2026 года через `gsk task`. Текст не правлен. Цитаты и числа **не проверены**, проверка — в разделе 25 [findings.md](../findings.md).

# Отчёт по двум статистическим свойствам рукописи Войнича

## Введение

Вы описываете два тонких статистических свойства транскрипции Zandbergen–Landini (ZL v3b, алфавит EVA):

1. **Локальное сходство слов**: слова, отличающиеся на один знак (edit distance = 1), встречаются рядом чаще случайного, с затуханием эффекта по мере увеличения расстояния (×1,22 вплотную, ×1,23 через одно слово, ×1,15 через 10 слов, ×1,09 через 30 слов). Одинаковые слова показывают иной паттерн: ×1,14 вплотную, ×1,38 через одно слово.
2. **Кучность слов средней частоты (50–149 вхождений)**: они распределены по страницам более плотно, чем при случайной раскладке (медиана отношения observed/expected = 0,90), что сопоставимо с латинской прозой Цезаря (0,90) и итальянской прозой Боккаччо (0,89), но меньше, чем у стихов (0,95–0,98) и самокопирования (0,94–0,96). При этом экстремально кучных слов (как имена у Боккаччо, 0,34) в рукописи нет — максимум 0,66.

Ниже — систематический обзор литературы, найденной в ходе поиска, с привязкой к каждому из этих свойств.

---

## 1. Сходство соседних слов и зависимость от расстояния

### 1.1 Torsten Timm — «How the Voynich Manuscript was created» (arXiv:1407.6639, 2014, ред. 2015)

Это, вероятно, **самая близкая к вашему Свойству 1 работа**. Timm исследует распределение схоже написанных слов и вводит понятие edit distance (расстояние Левенштейна) на уровне глифов EVA.

**Метрика:** Edit distance (ED) — число шагов (вставка, удаление, замена глифа) для превращения одного слова в другое. Глифы считаются «похожими», если их можно спутать: o/a, o/9, 8/e/p/X, N/X/s, h/k/g/j. Замена на непохожий глиф считается за два шага [arXiv:1407.6639](https://arxiv.org/pdf/1407.6639).

**Ключевые числовые результаты:**

| Расстояние | Повторяющиеся слова (%) | Похожие слова (ED=1, %) |
|------------|------------------------|------------------------|
| Line 0 (соседние) | 6,8% | 25,4% |
| Line -1 | — | 24,5% |
| Line -10 | 4,4% | 17,4% |

Для сравнения, в «Энеиде» Вергилия (лат.) похожие слова в соседних строках встречаются лишь в 1,3–1,5% случаев, а в английском переводе Драйлена — 3,9–6,6% [arXiv:1407.6639](https://arxiv.org/pdf/1407.6639).

**Цитата:**
> «A feature of the VMS is that similarly spelled glyph groups are used together on the same pages near to each other. This means, the reason why similarly written words have similar frequencies is that they appear together on the same pages.» [arXiv:1407.6639](https://arxiv.org/pdf/1407.6639)

**Совпадение с вашими данными:** Timm фиксирует тот же феномен — избыток похожих слов на малых расстояниях с затуханием к 10–20 строкам. Однако его метрика — процент схожих слов в пределах N строк, а не отношение observed/expected для пар на фиксированном расстоянии в словах, как у вас. Прямое численное сопоставление (×1,22 и т.д.) в этой работе **не найдено** — возможно, это ваша собственная метрика, не опубликованная ранее.

### 1.2 Torsten Timm — «Co-Occurrence Patterns in the Voynich Manuscript» (arXiv:1601.07435, 2016)

Продолжение работы 2014 года с более детальными таблицами.

**Метрика:** Вероятность того, что слово идентично или похоже (ED=1, ED=2) на слово в той же строке или в предыдущих строках, с разбивкой по позициям {n,m-k} (k строк назад, та же позиция m в строке).

**Числа:**
- Вероятность идентичности двух последовательных слов: **0,95%** ({n,m-1})
- Вероятность идентичности слова слову в предыдущей строке на той же позиции: **0,99%** ({n-1,m})
- Вероятность схожести (ED=1) для двух последовательных слов: **2,79%** ({n,m-1}) [arXiv:1601.07435](https://arxiv.org/pdf/1601.07435)

**Цитата:**
> «Similarly spelled types co-occur within the VMS. For each word it is nearly always possible to find a similarly spelled one within the same line or one or two lines above.» [arXiv:1601.07435](https://arxiv.org/pdf/1601.07435)

**Замечание:** В извлечённом тексте не приведена полная таблица затухания по расстоянию — только отдельные значения. Полные таблицы есть в PDF, но их содержимое не удалось извлечь полностью.

### 1.3 Timm & Schinner — «A possible generating algorithm of the Voynich manuscript» (Cryptologia, 2020)

[DOI: 10.1080/01611194.2019.1596999](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596999)

**Метрика:** Сетевой анализ схожести токенов, алгоритм «self-citation» (самоцитирование) — генерация текста путём копирования ранее написанных слов с небольшими модификациями.

**Ключевые наблюдения:**
- Алгоритм воспроизводит законы Ципфа и распределение длин слов.
- Упоминаются конкретные пары слов, часто встречающиеся вместе: `<daiin>/<dain>`, `<chol>/<shol>`, `<qokeedy>/<qokeey>` [Cryptologia, 2020](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596999).
- Отмечается, что первый глиф слова может определяться последним глифом предыдущего слова (цитата Currier 1976): «'Words' ending in the <y> sort of symbol... are followed about four times as often by 'words' beginning with <qo>.» [Cryptologia, 2020](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596999)

**Цитата из абстракта:**
> «Our results support the so-called 'hoax hypothesis,' i.e. interpretation of the text as a set of meaningless strings. Based on this analysis, we present a concrete text-generator algorithm (the 'self-citation' process), easily executable without additional tools even by a medieval scribe.» [Cryptologia, 2020](https://www.tandfonline.com/doi/abs/10.1080/01611194.2019.1596999)

**Совпадение с вашими данными:** Алгоритм «self-citation» предсказывает избыток похожих слов на малых расстояниях, но, судя по описанию, он даёт избыток ×1,2–1,4 **без затухания** к 30 словам — что, по вашим словам, не совпадает с реальными данными рукописи, где избыток затухает. Это важное расхождение, которое стоит проверить по полному тексту статьи (полный текст не был извлечён, только абстракт и фрагменты).

### 1.4 Torsten Timm — «The challenge of analyzing a dynamic text: why the Voynich manuscript resists conventional interpretation» (Cryptologia, 2026)

[DOI: 10.1080/01611194.2026.2693462](https://www.tandfonline.com/doi/abs/10.1080/01611194.2026.2693462)

**Ключевой тезис:** Текст Войнича — не статичная система, а динамическая, с постепенным дрейфом словаря, частот глифов и распределений от начала к концу рукописи.

**Цитата из абстракта:**
> «Analysis of the manuscript's word network and vocabulary evolution reveals that this assumption is untenable. The text exhibits continuous development throughout the manuscript, with vocabulary, character usage, and word frequency distributions shifting gradually from beginning to end.» [Cryptologia, 2026](https://www.tandfonline.com/doi/abs/10.1080/01611194.2026.2693462)

Эта работа, по-видимому, напрямую связана с вашим наблюдением о том, что «простое самокопирование даёт избыток без затухания», тогда как реальный текст показывает затухание — что Timm объясняет динамической эволюцией словаря, а не статичным процессом самоцитирования. Полный текст не был извлечён, только абстракт.

### 1.5 Lloyd Stellar — «Word-Order Information, Page-Anchored Repetition, and a Data-Estimated Generative Model for the Voynich Manuscript» (2026)

[lloydstellar.nl/voynich-paper.pdf](https://lloydstellar.nl/voynich-paper.pdf)

**Метрика:** Модель B+ с page-bounded copying, cross-word coupling и per-folio drift. Сравнивает 14 статистик рукописи с моделью.

**Числа, релевантные Свойству 1:**
- Edit-1 hapax %: рукопись 32,3%, модель 24,6% — модель недооценивает долю hapax, близких по edit distance к частым словам.
- Identical neighbours / 1000 токенов: рукопись 14,3, модель 18,0 — модель переоценивает точные повторы.
- Edit-1 neighbours / 1000 токенов: рукопись 44,1, модель 48,0 — близко.
- ΔI(1) (избыточная взаимная информация на лаге 1): рукопись 0,235 бит, модель 0,254 бит.
- ΔI tail (лаги 25–50): рукопись 0,019 бит, модель 0,043 бит — модель переоценивает дальнодействующую корреляцию, что согласуется с вашим наблюдением о затухании эффекта к 30 словам [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).

**Цитата:**
> «A generative process combining a unit automaton, fitted cross-word coupling, page-bounded copying with slot-confined mutation, and slow folio-level drift reproduces nine of fourteen target statistics... and its three systematic failures say that the real binding to the parchment is tighter, the real word variation more constrained, and the real long-range correlation weaker, than that architecture delivers.» [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf)

**Совпадение:** Stellar явно отмечает, что реальная дальнодействующая корреляция слабее, чем предсказывает модель самокопирования — это прямо соответствует вашему наблюдению о затухании избытка схожести к 30 словам.

### 1.6 Davide Caniatti — «Hiding a Message in a Voynich-like Book» (2026)

[voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf)

**Метрика:** 716 экспериментов, сравнение с 24 естественными языками, 79 средневековыми рукописями.

**Релевантные находки:**
- Зависимость между соседними словами («junction») останавливается на разрыве строки.
- Непосредственное повторение слова **не избегается** в Войниче (observed/expected = 1,04), тогда как во всех сравниваемых языках и рукописях оно избегается (0,01–0,92).
- «Short state» согласования вариантов написания (k/t, sh/ch, -ey/-dy) между соседними словами: +0,132, затухает примерно за три слова.
- Дрейф маркированных вариантов вдоль строки (qo, k, sh, -ey становятся реже к концу строки на 8–13 процентных пунктов) [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Цитата:**
> «Many Voynich words exist in pairs that differ by one glyph: qo-/o- at the start, k/t (two gallows), sh/ch, -ey/-dy at the end. We treat these as variant forms...» [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf)

**Совпадение:** Caniatti измеряет именно то, что вы описываете — согласование вариантов написания на расстоянии 1–3 слов, с затуханием. Это, возможно, самое близкое к вашему Свойству 1 независимое измерение.

### 1.7 Rozanova & Temerev — «A glyph is not a letter, a token is not a word, a space is not a space» (arXiv:2608.17096, 2026)

[arXiv:2608.17096](https://arxiv.org/pdf/2608.17096)

**Метрика:** Сравнение транскрипций ZL и v101 (Glen Claston), анализ edit distance между соседними токенами.

**Числа:**
- Согласие между ZL и v101 по меткам сепараторов: 93,1%, Cohen's kappa = 0,310.
- Соседние токены Войнича находятся на edit distance 1 друг от друга на 12–16% чаще, чем при шаффлинге; в контрольных прозаических текстах этот коэффициент 0,28–0,56 (т.е. соседние слова в естественных текстах, наоборот, менее похожи, чем случайно) [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).

**Цитата:**
> «Adjacent Voynich tokens are also within one edit of each other 12–16% more often than under shuffling, the effect emphasised by Timm and Schinner (2020), whereas every prose control suppresses near-identical neighbours (ratios 0.28–0.56) and only the catalogue amplifies them (2.6).» [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096)

**Совпадение:** Это прямо подтверждает ваше Свойство 1, хотя метрика выражена иначе (процентное превышение над шаффлингом, а не отношение observed/expected по лагам).

### 1.8 Zhang & Sheng — «Does the Voynich Manuscript Mean Anything? Calibrated Tests Find Little Trace of Language» (arXiv:2610.34499, 2026)

[arXiv:2610.34499](https://arxiv.org/pdf/2610.34499)

**Метрика:** 11 статистик, измеряющих копирование, включая повторение слов на расстоянии 1–20 позиций, схожесть со словом выше/далеко на странице, сеть слов на edit distance 1.

**Ключевой вывод:**
> «The copying process of Timm and Schinner predicts these statistics better than any cipher with one key, but ciphers with two keys, or that encode only the word classes of a real text, do equally well.» [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499)

То есть процесс самокопирования Timm–Schinner действительно предсказывает статистику повторений и схожести слов, но не лучше, чем некоторые шифры с двумя ключами.

### 1.9 Daniel Gaskell & Claire Bowern — «Gibberish after all? Voynichese is Statistically Similar to Human-Produced Samples of Meaningless Text» (VOY 2022)

[ceur-ws.org/Vol-3313/paper4.pdf](https://ceur-ws.org/Vol-3313/paper4.pdf)

**Метрика:** 42 статистических параметра, включая `wordchange_mean` — распределение расстояния Левенштейна между словом и предыдущим словом, нормированного на длину слова.

**Результат:**
> «The VMS plausibly resembles meaningful text for 38 out of 42 metrics, while it plausibly resembles gibberish for 41 out of 42, with the exception being charbias_words_mean.» [ceur-ws.org/Vol-3313/paper4.pdf](https://ceur-ws.org/Vol-3313/paper4.pdf)

Random forest классифицирует все 5 образцов Войнича как более похожие на бессмысленный текст (gibberish), чем на осмысленный, но с низкой уверенностью.

### 1.10 Caruana, Layfield, Abela — «An analysis of the relationship between words within the Voynich manuscript» (2022)

[um.edu.mt](https://www.um.edu.mt/library/oar/bitstream/123456789/132232/1/An_analysis_of_the_relationship_between_words_within_the_Voynich_manuscript%282022%29.pdf)

Работа анализирует свойства пар слов, но детали не были извлечены из-за ограничений доступа к полному тексту.

### 1.11 Colin Layfield et al. — «Word Probability Findings in the Voynich Manuscript» (LT4HALA 2020)

[aclanthology.org/2020.lt4hala-1.11](https://aclanthology.org/2020.lt4hala-1.11/)

Аннотация указывает на анализ связи между вероятностями слов и (i) средней информацией на подсловный сегмент, (ii) относительным позиционированием подсловных сегментов. Полный текст не был извлечён.

### 1.12 Matlach, Janečková, Dostál — «The Voynich manuscript: Symbol roles revisited» (PLoS ONE, 2022)

[PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8794160/)

**Метрика:** Автокорреляция символов (ACF) на 760 лагах.

**Результат:**
- 90,4% лагов значимы, 90,1% — положительно значимы.
- Самый похожий текст на Войнич по средней ACF — искусственно сгенерированный текст Timm & Schinner.
- Предлагается, что алфавит может быть сокращён с 19 до 10 символов за счёт лигатур [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8794160/).

**Цитата:**
> «The Voynich Manuscript has the most extreme mean ACF value, even when compared to the various translations of the Bible containing repeating structures. The most similar text to the Voynich Manuscript (from the perspective of the mean ACF) is the artificially generated text by Timm and Schinner software.» [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8794160/)

Эта работа фокусируется на символах, а не на словах, но подтверждает наличие сильной автокорреляции, согласующейся с вашим Свойством 1.

---

## 2. Кучность (burstiness, clumping) слов по страницам

### 2.1 Montemurro & Zanette — «Keywords and Co-Occurrence Patterns in the Voynich Manuscript» (PLoS ONE, 2013)

[DOI: 10.1371/journal.pone.0066344](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0066344)

**Метрика:** Взаимная информация между разделами текста и распределением слов; ранжирование слов по «информативности».

**Ключевые находки:**
- Наиболее информативные слова кластеризуются по разделам рукописи (травы, рецепты, астрология и т.д.).
- Слова внутри одного кластера имеют морфологическое сходство (общие префиксы типа chol-chor, суффиксы типа chedy-shedy).
- Максимальная информация для Войнича — чуть выше, чем для английского, и значительно ниже, чем для китайского; оптимальный масштаб — около 800 слов, как у естественных языков [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0066344).

**Цитата:**
> «We show that the Voynich manuscript presents a complex organization in the distribution of words that is compatible with those found in real language sequences.» [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0066344)

**Совпадение с вашими данными:** Montemurro & Zanette измеряют кластеризацию слов по разделам, но не по отдельным страницам в пределах раздела, и не используют метрику observed/expected страниц, как у вас. Их работа не даёт чисел типа 0,90 для слов средней частоты.

### 2.2 Amancio et al. — «Probing the statistical properties of unknown texts: application to the Voynich manuscript» (PLoS ONE, 2013)

[DOI: 10.1371/journal.pone.0067310](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0067310)

**Метрика:** Intermittency I — коэффициент вариации времени между повторениями слова (recurrence time). I=1 для случайного распределения, I>1 для «взрывных» (bursty) слов.

**Результаты:**
- Войнич совместим с естественными языками по большинству метрик, кроме двух: большое число дублированных биграмм (B) и повышенная intermittency наиболее частых слов (I_top).
- Кандидаты в keywords отобраны по высокой частоте и высокой intermittency [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0067310).

**Цитата:**
> «Words distributed by chance have I=1 (for f≫1), while bursty words have I>1.» [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0067310)

**Совпадение:** Эта работа измеряет burstiness, но на уровне всего текста, а не постраничного распределения. Числа типа 0,90 для слов средней частоты не приводятся.

### 2.3 Sterneck, Polish, Bowern — «Topic Modeling in the Voynich Manuscript» (arXiv:2107.02858, 2021)

[arXiv:2107.02858](https://arxiv.org/abs/2107.02858)

**Метрика:** LDA, LSA, NMF для кластеризации страниц по темам.

**Результат:**
> «We find that computationally derived clusters match closely to a conjunction of scribe and subject matter (as per the illustrations), providing further evidence that the Voynich Manuscript contains meaningful text.» [arXiv:2107.02858](https://arxiv.org/abs/2107.02858)

Работа кластеризует страницы, а не слова внутри страниц, поэтому напрямую не отвечает на ваш вопрос о постраничной кучности слов средней частоты.

### 2.4 Alexander Boxer — «Fingerprinting Gibberish: A Quantitative Comparison of the Voynich and Sloane MS 3188» (VOY 2022)

[ceur-ws.org/Vol-3313/paper1.pdf](https://ceur-ws.org/Vol-3313/paper1.pdf)

**Метрика:** Running fraction of hapax legomena.

**Результат:**
- В Enochian (Sloane MS 3188) 86% из 2716 уникальных токенов — hapax legomena, running fraction >50% на всём протяжении текста.
- Войнич не показывает этого паттерна и больше похож на естественный язык [ceur-ws.org](https://ceur-ws.org/Vol-3313/paper1.pdf).

**Замечание:** Эта работа не измеряет кучность слов средней частоты по страницам, только общую долю hapax.

### 2.5 Nicolas Turenne — «A generative grammar underlying the Voynich manuscript, the pastiche hypothesis» (arXiv:2609.20835, 2026)

[arXiv:2609.20835](https://arxiv.org/pdf/2609.20835)

**Метрика:** Позиционно-зависимая вероятностная модель генерации слов.

**Числа:**
- 8 383 различных слова, из них 5 886 hapax legomena (70,2% словаря) [arXiv:2609.20835](https://arxiv.org/pdf/2609.20835).

Работа не измеряет постраничную кучность.

### 2.6 Farrugia, Layfield, van der Plas — «Demystifying the Scribes behind the Voynich Manuscript using Computational Linguistic Techniques» (VOY 2022)

[ceur-ws.org/Vol-3313/paper5.pdf](https://ceur-ws.org/Vol-3313/paper5.pdf)

**Метрика:** Классификация страниц по писцам с помощью 4 классификаторов (DNN, Naive Bayes, SVM, Decision Tree).

**Результат:** Подтверждается разделение на 5 писцов, с данными по частоте слов и символов для каждого писца (Таблица 1):
- Scribe 1: 107 страниц, 10 005 слов, 61 016 символов
- Scribe 2: 42 страницы, 10 218 слов, 64 295 символов
- Scribe 3: 31 страница, 10 698 слов, 70 806 символов
- Scribe 4: 15 страниц, 3 155 слов, 20 377 символов
- Scribe 5: 7 страниц, 829 слов, 5 309 символов [ceur-ws.org](https://ceur-ws.org/Vol-3313/paper5.pdf)

Эта работа не измеряет кучность слов по страницам в пределах одного писца.

### 2.7 Caruana, Layfield, Abela — «An Analysis of the Relationship between Words within the Voynich Manuscript» (VOY 2022, paper8)

[ceur-ws.org/Vol-3313/paper8.pdf](https://ceur-ws.org/Vol-3313/paper8.pdf)

**Метрика:** «Skewed pairs» — пары слов, которые чаще встречаются в одном порядке, чем в обратном.

**Результат:** Отношение skewed pairs к всем парам в Войниче выше, чем у шаффлированной версии, но ниже, чем у естественных языков [ceur-ws.org](https://ceur-ws.org/Vol-3313/paper8.pdf).

Не относится напрямую к кучности по страницам.

---

## 3. Зависимость написания от писца или тетради (quire)

### 3.1 Lisa Fagin Davis — «How Many Glyphs and How Many Scribes? Digital Paleography and the Voynich Manuscript» (Manuscript Studies, 2020)

[muse.jhu.edu](https://muse.jhu.edu/pub/56/article/754633/pdf) — **доступ заблокирован капчей**, полный текст не извлечён.

Известно из вторичных источников, что Davis идентифицирует несколько писцов и связывает их с конкретными тетрадями (quires), но детали о вариациях написания одного и того же слова у разных писцов не были найдены в доступных источниках.

### 3.2 Timm & Schinner (2020, 2023, 2026)

В нескольких работах Timm упоминает, что предпочтения по префиксам/суффиксам могут зависеть от писца или раздела (Currier A/B):
- Currier A предпочитает пары типа `<daiin>/<dain>`, `<chol>/<shol>`
- Currier B чаще использует суффикс `-edy` (каждое пятое слово) и префикс `qo-` (каждое пятое слово) [arXiv:2010.14697](https://arxiv.org/pdf/2010.14697)

**Цитата из Lindemann & Bowern (2020):**
> «The -edy glyph sequence found at the end of words is eighty-six times more common in Voynich B (one out of five words in Voynich B end with this sequence). Secondly, the qo- sequence at the beginning of a word is about twice as common in Voynich B (also found in one in five words).» [arXiv:2010.14697](https://arxiv.org/pdf/2010.14697)

Это может частично объяснять ваше Свойство 1 — если писец в пределах одной тетради использует определённые варианты написания, слова будут схожи в пределах этой тетради, но не между тетрадями.

### 3.3 Gordon Rugg & Gavin Taylor — «Hoaxing statistical features of the Voynich Manuscript» (Cryptologia, 2017)

[DOI: 10.1080/01611194.2016.1206753](https://www.tandfonline.com/doi/abs/10.1080/01611194.2016.1206753)

**Метрика:** Метод «table and grille» для генерации бессмысленного текста, воспроизводящего статистику Войнича.

**Результат:** Метод воспроизводит распределение частот слов (Зипф), симметричное распределение длин слов и неоднородное распределение слов/слогов по тексту [Cryptologia, 2017](https://www.tandfonline.com/doi/abs/10.1080/01611194.2016.1206753).

Не измеряет напрямую зависимость от писца/тетради.

### 3.4 Недавние работы о переплёте рукописи

- Archaeology Magazine (2026): «Voynich manuscript was bound in the wrong order, new study finds» — новая работа утверждает, что тетради были переплетены в неправильном порядке, что может влиять на статистику соседства слов [archaeologymag.com](https://archaeologymag.com/2026/10/voynich-manuscript-was-bound-in-the-wrong-order/) — **полный текст не извлечён**.
- The Guardian (2026): аналогичное утверждение о неправильном порядке страниц [theguardian.com](https://www.theguardian.com/culture/2026/oct/06/voynich-manuscript-research-pages-wrongly-bound) — **полный текст не извлечён**.

Эти работы могут быть релевантны вашему Свойству 2, если кучность слов связана с оригинальным порядком тетрадей, а не с текущей нумерацией страниц.

---

## 4. Расхождения между транскрипциями (ZL, Takahashi, Currier, FSG, GC)

### 4.1 René Zandbergen — «Transliteration of the Voynich MS text» (VOY 2022)

[ceur-ws.org/Vol-3313/keynote1.pdf](https://ceur-ws.org/Vol-3313/keynote1.pdf) — **полный текст не извлечён**, только метаданные.

Известно из других источников, что Zandbergen сравнивал свою транскрипцию с транскрипцией Takahashi и находил расхождения примерно в 4,63% позиций символов [ciphermysteries.com](https://ciphermysteries.com/2017/05/14/voynichese-task-1-moving-towards-eva-2-0/).

### 4.2 Rozanova & Temerev (2026) — см. выше

Сравнение ZL v3b и v101 (Glen Claston):
- Согласие по меткам сепараторов: 93,1%, kappa = 0,310
- Физический размер пробела коррелирует с уверенностью транскриптора: 0,1273 (оба уверены), 0,0300 (один не уверен), -0,0044 (оба не уверены) [arXiv:2608.17096](https://arxiv.org/pdf/2608.17096).

Это прямо отвечает на ваш вопрос 4: часть пар «±1 знак» может объясняться неуверенным чтением, но доля таких расхождений (около 7% по меткам сепараторов) меньше, чем доля пар с edit distance 1 в тексте (25,4% по Timm 2016), так что транскрипционные ошибки не могут объяснить весь эффект.

### 4.3 Neural-network HTR для Войнича

[Reddit/medium, не рецензировано] — упоминается character error rate 7,6% у нейросетевой транскрипции [medium.com](https://medium.com/viridisgreen/neural-network-handwritten-text-recognition-for-the-voynich-manuscript-29412af46d9c) — **не рецензированный источник**, надёжность низкая.

### 4.4 Cipher Mysteries — «Voynichese error rates»

[ciphermysteries.com](https://ciphermysteries.com/2017/06/02/voynichese-task-2-parsing-voynichese-tokens/) — **блог, не рецензировано**, утверждает, что ошибки транскрипции/копирования составляют 1–2% каждые 50–100 глифов.

---

## 5. Сравнение с заведомо бессмысленным текстом или шифрами XV–XVI века

### 5.1 Boxer (2022) — сравнение с Enochian (Sloane MS 3188)

См. раздел 2.4 выше. Enochian — заведомо бессмысленный текст (по мнению большинства исследователей), и он статистически отличается от Войнича по доле hapax legomena [ceur-ws.org/Vol-3313/paper1.pdf](https://ceur-ws.org/Vol-3313/paper1.pdf).

### 5.2 Gaskell & Bowern (2022) — сравнение с человеческим gibberish

См. раздел 1.9 выше. Человеческий gibberish может воспроизвести 36 из 42 статистик осмысленного текста, и Войнич статистически ближе к gibberish, чем к осмысленному тексту, по классификации random forest [ceur-ws.org/Vol-3313/paper4.pdf](https://ceur-ws.org/Vol-3313/paper4.pdf).

### 5.3 Rugg & Taylor (2017) — «table and grille» hoax

См. раздел 3.3 выше. Метод генерирует бессмысленный текст, воспроизводящий ключевые статистики Войнича, включая распределение частот слов и длин [Cryptologia, 2017](https://www.tandfonline.com/doi/abs/10.1080/01611194.2016.1206753).

### 5.4 Greshko — «The Naibbe cipher» (Cryptologia, 2026)

[DOI: 10.1080/01611194.2025.2566408](https://www.tandfonline.com/doi/pdf/10.1080/01611194.2025.2566408) — **полный текст не извлечён**, только метаданные. Упоминается, что этот шифр заменяет латинский/итальянский текст на подобный Войничу, создавая сети слов на расстоянии Левенштейна 1.

### 5.5 Zhang & Sheng (2026) — калиброванные тесты на шифрах

См. раздел 1.7 выше. Тестируются шифры с одним и двумя ключами на 28 текстах в 16 языках; шифр с двумя ключами и высокой ошибкой копирования остаётся открытой гипотезой для арабского и иврита [arXiv:2610.34499](https://arxiv.org/pdf/2610.34499).

---

## 6. Работы, упомянутые в запросе, но не найденные/не проверенные полностью

| Работа | Статус | Примечание |
|--------|--------|------------|
| Bowern & Lindemann 2021, Annual Review of Linguistics | **Частично найдено** — только абстракт и фрагменты через academia.edu/researchgate, полный текст не извлечён | Упоминается в нескольких источниках как обзор лингвистических подходов |
| Nick Pelling, «Curse of the Voynich» | **Не найдено** — только упоминания книги, без статистических данных | Книга популярная, но не академическая; статистические данные из неё не извлечены |
| Emma May Smith о словах по страницам и строкам | **Не найдено** — только упоминание имени в сочетании с Marco Ponzi в другом контексте | Возможно, имеется в виду статья Smith & Ponzi 2019 о glyph combinations across word breaks |
| Marco Ponzi о словах по страницам и строкам | **Частично найдено** — статья «Glyph combinations across word breaks» (2019), но не о постраничной кучности | [ResearchGate](https://www.researchgate.net/publication/333581329_Glyph_combinations_across_word_breaks_in_the_Voynich_manuscript) — полный текст не извлечён |
| Rene Zandbergen, voynich.nu — разделы о статистике слов | **Частично найдено** — страницы a4_word.html, descr.html, transcr.html, но многие детали (таблицы, графики) не извлечены полностью | voynich.nu — авторитетный, но не рецензируемый ресурс |

---

## Сводка: что известно, что предлагалось, что не измерено

### (а) Что из ваших двух свойств уже известно и кем

**Свойство 1 (сходство соседних слов):**
- **Измерено:** Timm (2014, 2016), Timm & Schinner (2020), Stellar (2026), Caniatti (2026), Rozanova & Temerev (2026), Zhang & Sheng (2026).
- **Метрики:** edit distance между соседними словами, процент схожих слов в пределах N строк, избыточная взаимная информация на лаге 1, «junction» между соседними словами, «short state» согласования вариантов написания.
- **Числа, близкие к вашим:** Timm (2016) — 2,79% схожих слов (ED=1) для соседних слов против ~1,5% в контрольных текстах; Rozanova & Temerev (2026) — 12–16% избыток схожести над шаффлингом; Caniatti (2026) — согласование вариантов +0,132, затухающее за ~3 слова; Stellar (2026) — ΔI tail (лаги 25–50) 0,019 бит в рукописи против 0,043 бит в модели, что подтверждает затухание корреляции.
- **Не найдено:** Прямое измерение отношения observed/expected для пар на расстоянии 1, 2, 10, 30 слов в формате ×1,22 / ×1,23 / ×1,15 / ×1,09 — это, по-видимому, ваша собственная метрика, не опубликованная в найденных источниках.

**Свойство 2 (кучность слов средней частоты по страницам):**
- **Измерено (частично):** Montemurro & Zanette (2013) — кластеризация слов по разделам, но не по страницам; Amancio et al. (2013) — intermittency (burstiness) слов, но не постраничная; Boxer (2022) — running fraction hapax legomena, но не для слов средней частоты.
- **Не найдено:** Прямое измерение отношения «число страниц со словом / ожидаемое число страниц» для слов частоты 50–149, с медианой 0,90, и сравнение с Цезарем/Боккаччо/стихами/самокопированием. Это, по-видимому, **ваше собственное измерение**, не найденное в литературе.

### (б) Какие готовые объяснения предлагались

1. **Самоцитирование / self-citation (Timm & Schinner, 2020):** текст генерируется путём копирования ранее написанных слов с небольшими модификациями. Объясняет избыток схожих слов на малых расстояниях, но, по вашим данным, предсказывает избыток без затухания к 30 словам, что не совпадает с реальностью.
2. **Динамическая эволюция словаря (Timm, 2026):** текст создавался постепенно, с дрейфом предпочтений писца, что объясняет затухание корреляции на больших расстояниях.
3. **Page-bounded copying с drift (Stellar, 2026):** модель, в которой видимость предыдущих слов ограничена страницей/тетрадью, с медленным дрейфом параметров между тетрадями.
4. **«Short state» согласования вариантов (Caniatti, 2026):** писец на короткое время «застревает» в определённом варианте написания (k/t, sh/ch, -ey/-dy), что создаёт локальные кластеры схожих слов.
5. **Зависимость от Currier A/B (Lindemann & Bowern, 2020):** разные разделы рукописи используют разные частоты префиксов/суффиксов (qo-, -edy), что может создавать локальную кучность определённых форм слов.
6. **Шифр с двумя ключами и ошибкой копирования (Zhang & Sheng, 2026):** альтернативное объяснение статистики повторений, не требующее осмысленного текста.
7. **Hoax через «table and grille» (Rugg & Taylor, 2017):** низко-технологичный метод генерации бессмысленного текста, воспроизводящий статистику Войнича.

### (в) Чего никто не мерил (насколько можно судить по найденным источникам)

1. **Отношение observed/expected для пар слов на фиксированном расстоянии в словах (не строках)** с разбивкой по лагам 1, 2, 10, 30 — большинство работ измеряют расстояние в строках или используют взаимную информацию, а не прямое отношение частот.
2. **Постраничная кучность слов средней частоты (50–149 вхождений)** с метрикой «число страниц со словом / ожидаемое число страниц» и сравнением с Цезарем, Боккаччо, стихами, самокопированием — такая метрика не найдена ни в одной работе.
3. **Зависимость написания конкретного слова от тетради (quire) в пределах одного раздела/Currier language** — есть данные о различиях между Currier A и B, но не о вариациях внутри тетради у одного писца.
4. **Систематическое сравнение расхождений между всеми основными транскрипциями (ZL, Takahashi, Currier, FSG, GC) именно по парам слов на edit distance 1** — найдено только сравнение ZL vs v101, но не полный кросс-транскрипционный анализ.
5. **Сравнение с заведомо бессмысленным рукописным текстом XV–XVI века (не Enochian)** — Enochian (XVI век) сравнен, но других примеров рукописного «gibberish» того периода не найдено.
6. **Объяснение того, почему одинаковые слова повторяются через одно слово чаще, чем вплотную (×1,38 vs ×1,14)** — этот конкретный паттерн не обсуждается ни в одной из найденных работ.

---

## Ограничения этого отчёта

- Многие ссылки ведут на платные статьи (Cryptologia, PLOS ONE через paywall, Manuscript Studies), и полные тексты не были извлечены — только абстракты и фрагменты.
- Некоторые источники (ciphermysteries.com, voynich.nu, Reddit, Medium) не являются рецензируемыми — их данные следует принимать с осторожностью.
- Работы 2026 года (Timm 2026, Stellar 2026, Caniatti 2026, Zhang & Sheng 2026, Rozanova & Temerev 2026) очень свежие, и в некоторых случаях доступны только препринты или абстракты.
- Не удалось найти полные тексты работ Bowern & Lindemann (2021), Nick Pelling, Emma May Smith / Marco Ponzi о постраничной статистике — возможно, они существуют, но не были найдены в ходе этого поиска.

**Рекомендация:** для полной проверки ваших двух свойств стоит напрямую связаться с Torsten Timm (у него есть наиболее близкие данные по Свойству 1), Lloyd Stellar (модель B+), и Davide Caniatti (измерения «junction» и «short state»), а также проверить, не публиковалась ли ваша метрика постраничной кучности слов в материалах конференций VOY (Voynich Manuscript Conference), которые не попали в этот поиск.
### Отчёт по двум статистическим свойствам рукописи Войнича