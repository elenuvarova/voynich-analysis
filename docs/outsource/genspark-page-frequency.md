---

## Итоговый отчёт: Неравномерность распределения слов в текстах и сравнение с манускриптом Войнича

### 1. Классические модели неравномерности слов по документам

#### 1.1 Church & Gale 1995 — «Poisson mixtures»

**Источник**: [Cambridge University Press](https://www.cambridge.org/core/journals/natural-language-engineering/article/poisson-mixtures/52E7F9429D0EC03EEC6674E071727B64)

**Мера**: Poisson mixture model — смесь распределений Пуассона, где параметр θ варьируется по документам согласно плотности φ. Negative Binomial является частным случаем, когда φ — гамма-распределение.

**Числа**: Модель позволяет оценивать дисперсию частоты слова по документам (σ²), энтропию (H), обратную документную частоту (IDF) и адаптацию Pr(x ≥ 2 | x ≥ 1).

**Дословная цитата**: «Poisson mixtures fit the data better than standard Poissons, producing more accurate estimates of the variance over documents (σ²), entropy (H), inverse document frequency (IDF), and adaptation (Pr(x ≥ 2 | x ≥ 1)).»

---

#### 1.2 Katz 1996 — «Distribution of content words and phrases in text and language modelling»

**Источник**: [Cambridge University Press](https://www.cambridge.org/core/journals/natural-language-engineering/article/distribution-of-content-words-and-phrases-in-text-and-language-modelling/EB3C843581872E629502A818C5D0082F)

**Мера**: K-mixture model — лингвистически мотивированный подход к моделированию распределения слов и фраз.

**Тексты**: 100-миллионное собрание технических документов (~13 000 документов).

**Примечание**: Полные числовые параметры не удалось извлечь из доступных источников — требуется доступ к полному тексту статьи.

---

#### 1.3 Madsen, Kauchak & Elkan 2005 — «Modeling Word Burstiness Using the Dirichlet Distribution»

**Источник**: [ICML 2005 Proceedings](https://icml.cc/Conferences/2005/proceedings/papers/069_WordBursting_MadsenEtAl.pdf)

**Мера**: Dirichlet compound multinomial (DCM) — «bag-of-bags-of-words». Параметр α (alpha) регулирует burstiness: меньшие α дают более «всплесковое» (bursty) распределение.

**Числа**:
- Примеры векторов параметров α:
  - (a) 0.44, 0.25, 0.31 (low-scaled DCM — высокая burstiness)
  - (b) 1.32, 0.75, 0.93 (mid-scaled DCM)
  - (c) 3.94, 2.25, 2.81 (high-scaled DCM — низкая burstiness)

**Тексты**:
- Industry Sector: 9 555 документов, 104 класса, словарь 55 055 слов, средняя длина документа 606 слов
- 20 Newsgroups: 18 828 документов, 20 классов, словарь 61 298 слов, средняя длина 116 слов
- Reuters-21578: 10 789 документов, 90 классов, словарь 15 996 слов, средняя длина 70 слов

**Дословная цитата**: «The smaller the α parameters are, the more the emission of words is bursty. When the parameters are small, most probability mass is located near the corners of the simplex. When the parameters are large, most mass is near the center of the simplex, modeling word counts that are not bursty.»

---

#### 1.4 Altmann, Pierrehumbert & Motter 2009 — «Beyond Word Frequency: Bursts, Lulls, and Scaling in the Temporal Distributions of Words»

**Источник**: [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0007678)

**Мера**: stretched exponential (Weibull) distribution of recurrence times, burstiness parameter β. β < 1 указывает на burstiness (всплесковость), β = 1 — экспоненциальное (Poisson), β > 1 — регулярное.

**Числа**:
- Для talk.origins USENET group: β от ~0.3 до ~0.9
- 'theory': β ≈ 0.5
- 'also': β ≈ 0.8

**Тексты**: USENET-группы (talk.origins, comp.os.linux.misc), дебаты Обама-Маккейн 2008, роман «Os Sertões» (португальский), «War and Peace» (английский), «Principia» Ньютона.

**Дословная цитата**: «Recurrence patterns of words are well described by a stretched exponential distribution of recurrence times, an empirical scaling that cannot be anticipated from Zipf's law. The extent of deviation from a Poisson process depends strongly on semantic type (logicality/permutability) and less on frequency.»

---

#### 1.5 Ortuño et al. 2002 — «Keyword detection in natural languages and DNA»

**Источник**: [ResearchGate](https://www.researchgate.net/publication/230923517_Keyword_detection_in_natural_languages_and_DNA)

**Мера**: стандартное отклонение σ нормализованных расстояний между последовательными вхождениями слова. σ = 1 — Poisson (случайно), σ > 1 — притяжение (clustering), σ < 1 — отталкивание.

**Числа**:
- Для Poisson-распределения: σ = 1
- В Bible: 20 слов с наибольшим σ имеют значения от 7.39 до 24.18 (Table I)
- В человеческой ДНК: CG-динуклеотиды имеют σ = 1.43

**Тексты**: «The Quijote» Сервантеса, Bible, техническая книга о хаосе, геномы E. coli, S. cerevisiae, C. elegans, H. sapiens (хромосома 22).

**Дословная цитата**: «For a Poisson distribution σ = 1, while if there is attraction σ > 1 and in the case of repulsion σ < 1. The standard deviation of the distance between successive occurrences of a word is an excellent parameter to quantify this self-attraction, and provides us with an effective tool for automatic keyword extraction.»

---

#### 1.6 Montemurro & Zanette 2010 — «Towards the quantification of the semantic information encoded in written language»

**Источник**: [arXiv](https://arxiv.org/pdf/0907.1558)

**Мера**: информационно-теоретическая мера ΔI(s) — количество информации, которое несёт распределение слов о секциях текста размера s.

**Числа**:
- Максимальная информация для естественных языков: ~0.2 bits/word
- Характеристический масштаб: 1000–3000 слов
- Для конкретных текстов:
  - «The Origin of Species»: максимум при 1216 для слова 'plants' (335 вхождений), при 4864 для 'instinct' (69 вхождений), при 76 для 'for' (1123 вхождения)
  - Корпус из 5258 книг: максимум информации narrowly centred at 0.2 bits/word

**Тексты**: «The Origin of Species» Дарвина, «Analysis of the Mind» Рассела, «Moby Dick» Мелвилла, корпус 5258 книг из Project Gutenberg.

**Дословная цитата**: «We show that there is a characteristic scale, roughly around a few thousand words, which establishes the typical size of the most informative segments in written language. The scales at which the information is maximal, roughly between 1000 and 3000 words in length, are much larger than the scope of grammatical rules.»

---

### 2. Оценки параметров отрицательного биномиального распределения для текстов

#### 2.1 Church & Gale 1995 — упоминание Negative Binomial

**Источник**: [Cambridge University Press](https://www.cambridge.org/core/journals/natural-language-engineering/article/poisson-mixtures/52E7F9429D0EC03EEC6674E071727B64)

**Мера**: Negative Binomial как частный случай Poisson mixture, когда φ — гамма-распределение.

**Примечание**: Конкретные числовые значения параметров отрицательного биномиального распределения (k, p) для латинских или средневековых текстов в доступных источниках не найдены — требуется доступ к полному тексту статьи.

---

#### 2.2 Alexeyeva & Alexandre 2013 — «The negative binomial model of word usage»

**Источник**: [Academia.edu](https://www.academia.edu/download/65959786/41166726.pdf)

**Мера**: параметр k отрицательного биномиального распределения.

**Примечание**: Полный текст недоступен для извлечения конкретных числовых значений.

---

#### 2.3 Baayen 1992 — «Statistical models for word frequency distributions: A linguistic evaluation»

**Источник**: [Springer](https://link.springer.com/article/10.1007/BF00136980)

**Мера**: логнормальное распределение, параметры μ и σ².

**Примечание**: Конкретные числовые значения параметров для латинских или средневековых текстов в доступных источниках не найдены — требуется доступ к полному тексту статьи.

---

### 3. Корреляция частоты слова между соседними главами или страницами

#### 3.1 Montemurro & Pury 2002 — «Long-range fractal correlations in literary corpora»

**Источник**: [arXiv](https://arxiv.org/pdf/cond-mat/0201139)

**Мера**: Hurst exponent H — показатель долгосрочных корреляций (long-range correlations). H = 0.5 — случайный процесс, H > 0.5 — долгосрочные корреляции.

**Числа**:
- Shakespeare (36 пьес, 885 534 слова): H = 0.687 ± 0.040
- Dickens (56 книг, 5 616 403 слова): H = 0.738 ± 0.033
- Darwin (11 книг, 1 508 483 слова): H = 0.745 ± 0.045
- Simon's model: H = 0.550 ± 0.040
- Markovian text (память 7 букв): H = 0.533 ± 0.028
- Webster's dictionary: H = 0.690 ± 0.031

**Тексты**: 36 пьес Шекспира, 56 книг Диккенса, 11 книг Дарвина, словарь Webster's.

**Дословная цитата**: «By applying this analysis to the coded texts we found conclusive evidence for long-range correlation in the use of words over spans as long as the whole corpora under study. These correlations are not merely due to grammar or short-range syntactic rules, as shuffling sentences reduces but does not eliminate correlations.»

---

#### 3.2 Altmann, Cristadoro & Degli Esposti 2012 — «On the origin of long-range correlations in texts»

**Источник**: [PNAS](https://www.pnas.org/doi/10.1073/pnas.1117723109)

**Мера**: долгосрочные корреляции, показатель γ (гамма) для корреляционной функции.

**Числа**:
- Гласные в «War and Peace»: γ от 1.18 до 1.61
- Среднее по буквам в «War and Peace»: 1.40 ± 0.09
- Среднее по всем книгам: 1.26 ± 0.11
- После M1 shuffling: 1.10 ± 0.08 (War and Peace), 1.07 ± 0.08 (все книги)
- После M2 shuffling: 1.33 ± 0.08 (War and Peace), 1.20 ± 0.09 (все книги)

**Тексты**: 10 английских переводов международных романов, включая «War and Peace» Толстого.

**Дословная цитата**: «In this paper we explain how long-range correlations flow from highly structured linguistic levels down to the building blocks of a text (words, letters, etc.). By combining calculations and data analysis we show that correlations take form of a bursty sequence of events once we approach the semantically relevant topics of the text.»

---

#### 3.3 Hogenraad, McKenzie & Martindale 1996 — «The enemy within: Autocorrelation bias in content analysis of narratives»

**Источник**: [Springer](https://link.springer.com/article/10.1007/BF00057939)

**Мера**: автокорреляция в анализе содержания повествовательных текстов.

**Тексты**: Текст из 2 частей по 23 главы каждая, всего 101 034 слова, 8 330 типов.

**Примечание**: Полные числовые значения автокорреляции не удалось извлечь из доступных источников — требуется доступ к полному тексту статьи.

---

#### 3.4 Ogura 2019 — «Measuring Dynamic Correlations of Words in Written Texts with an Autocorrelation Function»

**Источник**: [SCIRP](https://www.scirp.org/journal/paperinformation?paperid=92643)

**Мера**: автокорреляционная функция для динамических корреляций слов в письменных текстах.

**Примечание**: Полные числовые значения не удалось извлечь из доступных источников.

---

### 4. Применение мер к манускрипту Войнича

#### 4.1 Montemurro & Zanette 2013 — «Keywords and Co-Occurrence Patterns in the Voynich Manuscript: An Information-Theoretic Analysis»

**Источник**: [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0066344)

**Мера**: информационно-теоретический анализ, mutual information, ко-встречаемость слов, характеристический масштаб.

**Числа**:
- Максимальная информация для Voynich: slightly above English (~0.2 bits/word), significantly below Chinese (~0.6 bits/word)
- Оптимальный масштаб: 807 слов
- Средний размер «тематических» секций: above 7500 слов
- Для естественных языков максимальная информация: от ~0.2 bits/word (Latin) до ~0.6 bits/word (Chinese)
- Масштаб максимальной информации для естественных языков: around 600–800 words

**Сравнение**: Voynich сравним с реальными человеческими языками, несовместим с DNA дрожжей и Fortran-кодом.

**Дословная цитата**: «These results suggest that the overall statistics of word distribution over the text in the Voynich manuscript is comparable with that of real human languages. The accumulated evidence about organization at different levels, limits severely the scope of the hoax hypothesis and suggests the presence of a genuine linguistic structure.»

---

#### 4.2 Amancio et al. 2013 — «Probing the Statistical Properties of Unknown Texts: Application to the Voynich Manuscript»

**Источник**: [PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0067310)

**Мера**: assortativity r, clustering coefficient C, intermittency I, repeated bigrams |R|, network metrics.

**Числа**:
- Voynich mostly compatible with natural languages for most measurements
- Исключения: |R| (number of repeated bigrams) much greater than expected by chance (unlike natural languages)
- I_top (intermittency of most frequent words) higher than typically observed in natural languages
- Абсолютное значение intermittency для наиболее частотных слов в Voynich близко к естественным языкам

**Тексты**: Voynich Manuscript, New Testament на 15 языках, различные книги на английском и португальском.

**Дословная цитата**: «We show that it is mostly compatible with natural languages and incompatible with random texts. We also obtain candidates for key-words of the Voynich Manuscript which could be helpful in the effort of deciphering it. Since the intermittency I is related to large scale distribution of a (key) word in the text, we speculate that the reason for these observations may be the fact that the VMS is a compendium of different topics.»

---

#### 4.3 Sterneck, Polish & Bowern 2021 — «Topic Modeling in the Voynich Manuscript»

**Источник**: [arXiv](https://arxiv.org/abs/2107.02858)

**Мера**: topic modeling (LDA, LSA, NMF), кластеризация страниц.

**Числа**:
- LDA: один доминирующий топик (topic 2) содержит большинство страниц
- NMF показывает наиболее чёткое разделение между Currier A и B
- NMF с 40-словными документами сохраняет сильные кластеры
- В Voynich обнаружено 5 scribal hands (Davis) и 2 основных Currier languages (A, B)

**Сравнение**: Вычислительно полученные кластеры совпадают с conjunction of scribe and subject matter.

**Дословная цитата**: «We find that computationally derived clusters match closely to a conjunction of scribe and subject matter (as per the illustrations), providing further evidence that the Voynich Manuscript contains meaningful text. We consider this strong evidence that the Voynich Manuscript is some form of enciphered human language, rather than 'meaningless' generated text.»

---

#### 4.4 Другие работы о Voynich

**Landini** (упоминается в работах): продемонстрировал, что распределение частот слов в Voynich следует закону Ципфа более близко, чем многие естественные языки.

**Zandbergen & Stolfi**: Takahashi transcription используется в современных анализах.

---

### Сводная таблица ключевых параметров

| Работа | Мера | Типичные значения | Тексты |
|--------|------|-------------------|--------|
| Church & Gale 1995 | Poisson mixture, σ² | σ² > mean (overdispersion) | Large document collections |
| Madsen et al. 2005 | DCM α | α ∈ [0.25, 3.94] | Industry, Newsgroups, Reuters |
| Altmann et al. 2009 | β (Weibull) | β ∈ [0.3, 0.9] | USENET, novels, debates |
| Ortuño et al. 2002 | σ | σ ∈ [7.39, 24.18] (Bible keywords) | Bible, Quijote, DNA |
| Montemurro & Zanette 2010 | ΔI(s) | ~0.2 bits/word | 5258 books |
| Montemurro & Pury 2002 | H (Hurst) | 0.687–0.745 | Shakespeare, Dickens, Darwin |
| Altmann et al. 2012 | γ | 1.26 ± 0.11 | 10 novels |
| Montemurro & Zanette 2013 | ΔI(s) | ~0.2 bits/word, scale 807 words | Voynich Manuscript |
| Amancio et al. 2013 | I, r, C | I_top higher than typical | Voynich, New Testament |
| Sterneck et al. 2021 | Topic clusters | Matches scribe + subject | Voynich Manuscript |

---

### Ограничения данных

Следующие данные не удалось получить из доступных источников:
1. Конкретные числовые значения параметров отрицательного биномиального распределения (k, p) для латинских или средневековых текстов — требуется доступ к полным текстам статей Church & Gale 1995 и Alexeyeva & Alexandre 2013.
2. Конкретные значения параметров σ и ρ для латинских прозы Цезаря и итальянской прозы Боккаччо (упомянуты в запросе пользователя как 0.90 и 0.89) — требуется доступ к исходной работе пользователя или дополнительным источникам.
3. Полные числовые значения автокорреляции для глав/страниц из Hogenraad et al. 1996 — требуется доступ к полному тексту статьи.

Все приведённые числа и цитаты взяты непосредственно из открытых источников, доступных через поиск и crawling.

### Неравномерность распределения слов в текстах и сравнение с манускриптом Войнича: итоговый отчёт
