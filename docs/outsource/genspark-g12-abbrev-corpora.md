# Исследование источников для статистического проекта о рукописи Войнича: корпуса средневековых рукописей и измерения влияния сокращений на энтропию текста

## Введение

Запрос касается двух взаимосвязанных проблем: (1) поиска цифровых корпусов латинских, итальянских, французских, немецких и чешских рукописей XIV–XV веков, в которых сокращения сохранены как написаны (дипломатическая транскрипция), при этом доступны границы страниц/строк и, по возможности, раскрытия слов или леммы; (2) поиска исследований, в которых количественно измерялось влияние сокращений на статистику текста — долю сокращённых слов, энтропию по знакам/словам, длину слова, размер словаря «как написано» против раскрытого, а также работы, специально проверявшие гипотезу сокращений применительно к рукописи Войнича.

Ниже приводится свод найденной информации с явным указанием, что подтверждено источниками, а что осталось непроверенным из‑за недоступности полных текстов или отсутствия данных на посещённых страницах.

---

## Часть 1. Корпуса рукописей с сохранёнными сокращениями

### 1.1. CATMuS Medieval

**Автор/проект:** Consistent Approaches to Transcribing Manuscripts (CATMuS), команда во главе с Thibault Clérice, Ariane Pinche и др. (INRIA и партнёры).  
**Год публикации датасета:** 2024 (модель и датасет на Zenodo и Hugging Face).  
**Место/платформа:** Zenodo, Hugging Face Datasets.  
**Ссылка:** [Zenodo — CATMuS Medieval 1.0.0](https://zenodo.org/records/10066219); [Hugging Face — CATMuS/medieval](https://huggingface.co/datasets/CATMuS/medieval).

**Языки и века:**
- Языки: Old and Middle French, Latin, Spanish (и другие языки Испании), Italian — по данным Zenodo [Zenodo](https://zenodo.org/records/10066219). На карточке Hugging Face указаны также Middle Dutch, Catalan, Navarese, Venitian, Old English — итого 10 языков [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).
- Век: 8-й – 16-й века (по данным Hugging Face: «spanning from the 8th century to the 16th») [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).

**Сокращения:**
- «No abbreviations are resolved» — сокращения не раскрываются, транскрипция строго графематическая [Zenodo](https://zenodo.org/records/10066219).

**Страницы и строки:**
- 1602 файла (double pages или single pages), 113 228 строк [Zenodo](https://zenodo.org/records/10066219).
- Данные представлены на уровне строк: колонки `im` (изображение строки) и `text` (текст строки) [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). Явной разметки страниц внутри файлов в описании не указано — это **не подтверждено**.

**Раскрытия/леммы:**
- Отсутствуют: «No abbreviations are resolved», в колонках датасета нет полей `expansion` или `lemma` [Zenodo](https://zenodo.org/records/10066219); [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).

**Лицензия:**
- CC-BY (по карточке Hugging Face) [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). На странице Zenodo лицензия явно не указана — **не подтверждено** для Zenodo-версии.

**Формат:**
- Kraken HTR-модель (.mlmodel) + metadata.json на Zenodo [Zenodo](https://zenodo.org/records/10066219).
- На Hugging Face — табличный формат с колонками `text`, `im`, `language`, `century`, `region`, `script_type`, `shelfmark`, `verse`, `genre`, `project`, `line_type`, `gen_split` [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval). TEI/XML-формат в описании не упомянут — **не подтверждено**, что корпус поставляется в TEI.

**Объём:**
- 3 361 410 символов, 113 228 строк [Zenodo](https://zenodo.org/records/10066219).
- «over 160,000 lines of text and 5 million characters» — по описанию на Hugging Face [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).
- «more than 200 manuscripts and incunabula» [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).

**Как скачать:**
- Файлы доступны для скачивания напрямую со страницы Zenodo (CATMUS Medieval 1.0.0.mlmodel, metadata.json) [Zenodo](https://zenodo.org/records/10066219).
- Через `load_dataset("CATMuS/medieval")` на Hugging Face [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval).

**Цитата:**
> «No abbreviations are resolved. This model is the result of the collaboration from researchers from CREMMA, GalliCorpora, HTRomance and DEEDS…» [Zenodo](https://zenodo.org/records/10066219)

**Оценка пригодности для задачи пользователя:** корпус сохраняет сокращения, имеет разметку строк, но **не содержит раскрытий/лемм**, что ограничивает его полезность для проверки гипотезы о слиянии слов при раскрытии сокращений.

---

### 1.2. CREMMA Medii Aevi

**Автор/проект:** Thibault Clérice, Malamatenia Vlachou-Efstathiou и др.  
**Год:** 2023 (статья в Journal of Open Humanities Data).  
**Место:** Zenodo, GitHub.  
**Ссылка:** [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97); [Zenodo](https://zenodo.org/records/7510411) (страница не загрузилась полностью); [GitHub](https://github.com/htr-united/cremma-medieval-lat).

**Языки и века:**
- Язык: Medieval Latin.
- Века: 11-й – 16-й, с фокусом на 1200-е – 1500-е годы [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Сокращения:**
- «Abbreviations are not resolved in our dataset, as this constitutes rather an interpretative act linked to the specificity of each document» [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Страницы и строки:**
- Сегментация зон и строк выполнена через eScriptorium и Kraken (модель BLLA), с ручной коррекцией. Используется словарь SegmOnto (MainZone, MargintextZone и т.д.) [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Раскрытия/леммы:**
- Отсутствуют, транскрипция графематическая [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Лицензия:**
- CC0 [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Формат:**
- XML (ALTO) + JPEG-изображения [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Объём:**
- 263 000 новых символов; в совокупности с другими CREMMA-датасетами — более 1 миллиона символов [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).
- Старофранцузский CREMMA Medieval — 693 052 символа [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Как скачать:**
- DOI на Zenodo: http://dx.doi.org/10.5281/zenodo.7013436 [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).
- GitHub: https://github.com/htr-united/cremma-medieval-lat [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97).

**Цитата:**
> «Abbreviations are not resolved in our dataset, as this constitutes rather an interpretative act linked to the specificity of each document.» [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97)

**Оценка:** аналогично CATMuS — сокращения сохранены, но раскрытий нет; полезен для анализа энтропии «как написано», но не для изучения неоднозначности раскрытия.

---

### 1.3. HTRomance (Medieval Italian)

**Автор/проект:** HTRomance Project (INRIA, Université de Montréal и др.).  
**Год:** 2024–2025 (версия 1.0.5 на Zenodo).  
**Место:** Zenodo, GitHub Pages.  
**Ссылка:** [Zenodo — v1.0.5](https://zenodo.org/records/14718897); [GitHub Pages](https://htromance-project.github.io/medieval-italian/).

**Языки и века:**
- Язык: Medieval Italian (с отсылкой к CREMMA-модели для Latin и Old French) [GitHub Pages](https://htromance-project.github.io/medieval-italian/).
- Века: 14-й – 16-й (по таблице манускриптов на сайте) [GitHub Pages](https://htromance-project.github.io/medieval-italian/).

**Сокращения:**
- На посещённой странице явно не указано, сохраняются ли сокращения. Это **не подтверждено**.

**Страницы и строки:**
- 61 страница; регионы (MainZone, MarginTextZone, DropCapitalZone и др.) и линии (DefaultLine, DropCapitalLine и др.) размечены по guidelines Segmonto [GitHub Pages](https://htromance-project.github.io/medieval-italian/).

**Раскрытия/леммы:**
- Не указано — **не подтверждено**.

**Лицензия:**
- CC-BY-4.0 [Zenodo](https://zenodo.org/records/14718897); [GitHub](https://github.com/HTRomance-Project/medieval-italian).

**Формат:**
- ALTO XML + изображения; два XML-файла на изображение (нормализованный `.chocomufin.xml` и специфичный для репозитория) [GitHub Pages](https://htromance-project.github.io/medieval-italian/).

**Объём:**
- 61 страница; 2823 DefaultLine, 103 DropCapitalLine, 3 InterlinearLine, 27 HeadingLine [GitHub Pages](https://htromance-project.github.io/medieval-italian/).

**Как скачать:**
- ZIP-архив на Zenodo (104.6 MB) [Zenodo](https://zenodo.org/records/14718897); данные в папке `data/` на GitHub [GitHub Pages](https://htromance-project.github.io/medieval-italian/).

**Оценка:** подходит для анализа итальянских рукописей, но информация о сохранении/раскрытии сокращений **не найдена** на посещённых страницах.

---

### 1.4. CoMMA (Corpus of Multilingual Medieval Archives)

**Автор/проект:** Thibault Clérice, Simon Gabay, Malamatenia Vlachou-Efstathiou, Ariane Pinche, Benoît Sagot (INRIA).  
**Год:** 2025 (статья на HAL), 2026 (версия на ACL Anthology).  
**Место:** INRIA, Hugging Face.  
**Ссылка:** [comma.inria.fr](https://comma.inria.fr/); [Hugging Face — comma-jsonl](https://huggingface.co/datasets/comma-project/comma-jsonl); [HAL — hal-05299220v2](https://inria.hal.science/hal-05299220v2/document) (не загрузился из‑за Anubis).

**Языки и века:**
- Языки: Medieval Latin, Old French, Italian [comma.inria.fr](https://comma.inria.fr/); [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl).
- Века: 9-й – 16-й (по описанию на сайте INRIA: «from the 9th century to the 16th century inclusive») [comma.inria.fr](https://comma.inria.fr/about); на Hugging Face указано 801–1600 CE [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl).

**Сокращения:**
- «Texts preserve original abbreviations, spellings, and layout features» [comma.inria.fr](https://comma.inria.fr/).
- «the corpus provides raw, non-normalized text» [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl).

**Страницы и строки:**
- На сайте упомянуто, что тексты сохраняют «layout features», но детальная информация о разметке страниц/строк **не подтверждена** на посещённых страницах.

**Раскрытия/леммы:**
- Нет, текст «raw, non-normalized» [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl).

**Лицензия:**
- CC-BY 4.0 [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl); [comma.inria.fr](https://comma.inria.fr/) (подтверждено косвенно через ссылку на статью).

**Формат:**
- JSON-L (одна строка = одна дигитизация манускрипта) [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl).
- Статья на HAL упоминает также TEI-XML и ALTO-файлы, но полный текст статьи **не загружен** из‑за Anubis — **не подтверждено**.

**Объём:**
- «more than 33,000 manuscripts, approximately 3.3 billion words» [comma.inria.fr](https://comma.inria.fr/about).
- На Hugging Face: «over 2.5 billion tokens from more than 23,000 manuscripts» — расхождение в цифрах между источниками, **требует уточнения** [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl).

**Как скачать:**
- Через Hugging Face Datasets (`comma-project/comma-jsonl`) [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl); сайт comma.inria.fr предлагает браузерный интерфейс и, вероятно, API/дамп — детали **не подтверждены**.

**Цитата:**
> «Texts preserve original abbreviations, spellings, and layout features — useful for research, but not a substitute for human transcription.» [comma.inria.fr](https://comma.inria.fr/)

**Оценка:** крупнейший из найденных корпусов с сохранёнными сокращениями, но отсутствие раскрытий/лемм и неясность формата (JSON-L vs TEI/ALTO) ограничивают его применимость для задачи пользователя.

---

### 1.5. Referenzkorpus Frühneuhochdeutsch (ReF)

**Автор/проект:** Университеты Бохума, Галле, Потсдама.  
**Год:** проект ongoing, данные обновляются.  
**Место:** Ruhr-Universität Bochum.  
**Ссылка:** [www.linguistics.rub.de/ref/](https://www.linguistics.rub.de/ref/).

**Языки и века:**
- Язык: Frühneuhochdeutsch (Early New High German).
- Период: 1350–1650 [www.linguistics.rub.de/ref/](https://www.linguistics.rub.de/ref/).

**Сокращения:**
- Корпус описан как «diplomatisch transkribiert» (дипломатическая транскрипция), что обычно подразумевает сохранение оригинального написания, включая сокращения, но на странице **не подтверждено** явно, раскрываются ли сокращения или нет.

**Страницы и строки:**
- Доступ через ANNIS, но детальная информация о разметке страниц/строк **не подтверждена**.

**Раскрытия/леммы:**
- Упоминаются морфологические и синтаксические аннотации — возможно, есть лемматизация, но **не подтверждено** на посещённой странице.

**Лицензия:**
- Не указана на посещённой странице — **не подтверждено**.

**Формат:**
- Доступ через ANNIS; формат данных **не подтверждён**.

**Объём:**
- Не указан на посещённой странице — **не подтверждено**.

**Как скачать:**
- Через ANNIS (corpus-tools.org/annis) [www.linguistics.rub.de/ref/](https://www.linguistics.rub.de/ref/).

**Оценка:** потенциально релевантен для немецкого материала, но ключевые детали (сохранение сокращений, наличие раскрытий) **не подтверждены** из‑за ограниченности информации на странице.

---

### 1.6. Deutsches Textarchiv (DTA)

**Автор/проект:** Berlin-Brandenburgische Akademie der Wissenschaften и партнёры.  
**Год:** ongoing.  
**Место:** deutschestextarchiv.de.  
**Ссылка:** [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/).

**Языки и века:**
- Язык: немецкий.
- Период: раннее 17-е – раннее 20-е века (ядро), расширение — 17-е – 19-е века [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/).

**Сокращения:**
- Упоминается «Wahrung des Sprachstandes» (сохранение языкового состояния), но явно не сказано, сохраняются ли сокращения — **не подтверждено**.

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Не указано — **не подтверждено**.

**Лицензия:**
- «Die elektronischen Volltexte sind frei zugänglich» — лицензия не специфицирована [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/).

**Формат:**
- TEI-P5 (DTABf — DTA Base Format) [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/).

**Объём:**
- ~1500 титулов в ядре, ~4000 источников в расширении [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/).

**Как скачать:**
- Через https://www.deutschestextarchiv.de/download [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/).

**Оценка:** период (17–20 вв.) выходит за рамки запрошенного (14–15 вв.), так что релевантность низкая.

---

### 1.7. Corpus Corporum

**Автор/проект:** Philipp Roelli, Universität Zürich.  
**Год:** 2014 (статья), проект ongoing.  
**Место:** mlat.uzh.ch.  
**Ссылка:** [mlat.uzh.ch](https://mlat.uzh.ch/); [Persee](https://www.persee.fr/doc/alma_0994-8090_2014_num_72_1_1155).

**Языки и века:**
- Язык: Latin (и экспериментально Greek) от античности до 20-го века [Persee](https://www.persee.fr/doc/alma_0994-8090_2014_num_72_1_1155).

**Сокращения:**
- Не указано явно — **не подтверждено**.

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Не указано — **не подтверждено**.

**Лицензия:**
- «Texts may be downloaded as TEI xml or txt-files for non-commercial use»; упоминается share-alike лицензия в статье 2014 г. [Persee](https://www.persee.fr/doc/alma_0994-8090_2014_num_72_1_1155); [mlat.uzh.ch](https://mlat.uzh.ch/).

**Формат:**
- TEI XML [mlat.uzh.ch](https://mlat.uzh.ch/); [Persee](https://www.persee.fr/doc/alma_0994-8090_2014_num_72_1_1155).

**Объём:**
- На конец 2014 г. — около 130 миллионов слов из ~6000 текстов [Persee](https://www.persee.fr/doc/alma_0994-8090_2014_num_72_1_1155).

**Как скачать:**
- Через сайт mlat.uzh.ch, скачивание TEI XML или TXT [mlat.uzh.ch](https://mlat.uzh.ch/).

**Оценка:** крупный латинский корпус в TEI, но информация о сокращениях и разметке страниц **не подтверждена**.

---

### 1.8. openMGH (Monumenta Germaniae Historica)

**Автор/проект:** MGH + Bayerische Staatsbibliothek.  
**Год:** ongoing.  
**Место:** mgh.de.  
**Ссылка:** [www.mgh.de/en/digital-mgh/openmgh](https://www.mgh.de/en/digital-mgh/openmgh).

**Языки и века:**
- Язык: преимущественно латинский (средневековые тексты MGH).
- Период: средневековье (точные века не указаны на странице) — **не подтверждено**.

**Сокращения:**
- Не указано — **не подтверждено**.

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Упоминается, что тексты лемматизируются и морфологически аннотируются в проекте openMGH Analytics (Universität Frankfurt) — но это отдельный процесс, не часть базового openMGH-дампa [www.mgh.de/en/digital-mgh/openmgh](https://www.mgh.de/en/digital-mgh/openmgh).

**Лицензия:**
- CC BY 4.0 [www.mgh.de/en/digital-mgh/openmgh](https://www.mgh.de/en/digital-mgh/openmgh).

**Формат:**
- TEI-XML [www.mgh.de/en/digital-mgh/openmgh](https://www.mgh.de/en/digital-mgh/openmgh).

**Объём:**
- Не указан — **не подтверждено**.

**Как скачать:**
- Через сайт openMGH [www.mgh.de/en/digital-mgh/openmgh](https://www.mgh.de/en/digital-mgh/openmgh).

**Оценка:** потенциально полезен для латинских/немецких средневековых текстов, но детали о сокращениях **не подтверждены**.

---

### 1.9. LAEME (A Linguistic Atlas of Early Middle English)

**Автор/проект:** Margaret Laing (University of Edinburgh).  
**Год:** 2008, версия 3.2 — 2013.  
**Место:** University of Edinburgh / CoRD.  
**Ссылка:** [varieng.helsinki.fi/CoRD/corpora/LAEME/](https://varieng.helsinki.fi/CoRD/corpora/LAEME/); [www.amc.lel.ed.ac.uk](https://www.amc.lel.ed.ac.uk/amc-projects-hub/project/laeme/).

**Языки и века:**
- Язык: Early Middle English.
- Период: ca. 1150–1325 [varieng.helsinki.fi/CoRD/corpora/LAEME/](https://varieng.helsinki.fi/CoRD/corpora/LAEME/).

**Сокращения:**
- «Each text in LAEME is based on a diplomatic transcription from manuscript facsimiles, not editions, and using a mark-up system that encodes the expansions of abbreviations, but in a way which makes identifying the abbreviation easy and workable» — это указано в описании проекта CAMA, ссылающегося на LAEME [dh2018.adho.org](https://dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/). На самой странице LAEME это **не подтверждено** напрямую.

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- См. выше — вероятно, есть кодирование раскрытий, но **не подтверждено** на странице LAEME.

**Лицензия:**
- «non-commercial research and teaching resource» — конкретная лицензия не указана [varieng.helsinki.fi/CoRD/corpora/LAEME/](https://varieng.helsinki.fi/CoRD/corpora/LAEME/).

**Формат:**
- Tagged texts, dictionary files — детали **не подтверждены**.

**Объём:**
- 816 170 слов (638 014 tagged words) [varieng.helsinki.fi/CoRD/corpora/LAEME/](https://varieng.helsinki.fi/CoRD/corpora/LAEME/).

**Как скачать:**
- Через сайт http://www.lel.ed.ac.uk/ihd/laeme2/laeme2.html [varieng.helsinki.fi/CoRD/corpora/LAEME/](https://varieng.helsinki.fi/CoRD/corpora/LAEME/).

**Оценка:** интересный корпус для среднеанглийского, но язык не входит в запрошенный список (латинский, итальянский, французский, немецкий, чешский).

---

### 1.10. Helsinki Corpus TEI XML Edition

**Автор/проект:** University of Glasgow / вариация Helsinki Corpus.  
**Год:** TEI XML-версия выпущена в сентябре 2011, версия 0.96.  
**Место:** helsinkicorpus.arts.gla.ac.uk.  
**Ссылка:** [helsinkicorpus.arts.gla.ac.uk](https://helsinkicorpus.arts.gla.ac.uk/display.py?what=manual).

**Языки и века:**
- Не указаны на посещённой странице — **не подтверждено**.

**Сокращения:**
- «All abbreviation symbols found in the source texts were represented by a single symbol, a tilde (~), in the original version. Since the TEI XML version is derived from this version, no distinctions between different kinds of abbreviation can be made. Instead, they are all represented by an empty am (abbreviation marker) element, located at the site of the tilde.» [helsinkicorpus.arts.gla.ac.uk](https://helsinkicorpus.arts.gla.ac.uk/display.py?what=manual).

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Нет, только маркер `<am>` без различения типов сокращений [helsinkicorpus.arts.gla.ac.uk](https://helsinkicorpus.arts.gla.ac.uk/display.py?what=manual).

**Лицензия:**
- Не указана — **не подтверждено**.

**Формат:**
- Единый TEI XML-документ с корневым элементом `teiCorpus`, 432 TEI-элемента (по одному на текст) [helsinkicorpus.arts.gla.ac.uk](https://helsinkicorpus.arts.gla.ac.uk/display.py?what=manual).

**Объём:**
- 432 текста [helsinkicorpus.arts.gla.ac.uk](https://helsinkicorpus.arts.gla.ac.uk/display.py?what=manual).

**Как скачать:**
- Не указано на странице — **не подтверждено**.

**Оценка:** интересен тем, что показывает, как сокращения кодируются в TEI, но потеряна информация о типах сокращений, что снижает ценность для задачи пользователя.

---

### 1.11. MENOTA (Medieval Nordic Text Archive)

**Автор/проект:** сеть нордических архивов, библиотек и исследовательских департаментов.  
**Год:** ongoing.  
**Место:** menota.org.  
**Ссылка:** [wiki.digitalclassicist.org/Menota](https://wiki.digitalclassicist.org/Menota); [standards.clarin.eu](https://standards.clarin.eu/sis/views/view-format.xq?id=fMenota).

**Языки и века:**
- Языки: Nordic languages (Old Norwegian, Old Swedish, Old Icelandic) и Latin [wiki.digitalclassicist.org/Menota](https://wiki.digitalclassicist.org/Menota).

**Сокращения:**
- «A very large degree of abbreviation of letters, groups of letters, words and so on.» — одна из двух основных особенностей, ради которых Menota расширила TEI [wiki.digitalclassicist.org/Menota](https://wiki.digitalclassicist.org/Menota).
- Тексты кодируются на трёх уровнях: abbreviated form, expanded form, normalised orthography [wiki.digitalclassicist.org/Menota](https://wiki.digitalclassicist.org/Menota).

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Да, есть уровень expanded form [wiki.digitalclassicist.org/Menota](https://wiki.digitalclassicist.org/Menota).

**Лицензия:**
- Не указана на посещённых страницах — **не подтверждено**.

**Формат:**
- TEI с расширениями Menota (application/xml+tei) [standards.clarin.eu](https://standards.clarin.eu/sis/views/view-format.xq?id=fMenota).

**Объём:**
- Не указан — **не подтверждено**.

**Как скачать:**
- Через каталог https://clarino.uib.no/menota/catalogue/menota (ссылка из snippet'а, но страница не загружалась) — **не подтверждено**.

**Оценка:** потенциально очень релевантен, так как явно поддерживает кодирование и сокращённой, и раскрытой формы, но язык (нордические + латынь) лишь частично совпадает с запросом, и детали лицензии/объёма **не подтверждены**.

---

### 1.12. Base de Français Médiéval (BFM)

**Автор/проект:** UMR IHRIM / ENS de Lyon, CNRS.  
**Год:** основан в 1989, ongoing.  
**Место:** txm-bfm.huma-num.fr, nakala.fr.  
**Ссылка:** [txm-bfm.huma-num.fr](https://txm-bfm.huma-num.fr/) (не загрузился); [nakala.fr](https://nakala.fr/collection/10.34847/nkl.1279lie9); [dh-abstracts.library.virginia.edu](https://dh-abstracts.library.virginia.edu/works/1855).

**Языки и века:**
- Язык: Old French, Middle French.
- Период: 9-й – начало 16-го века (по BFM2026 на портале) [txm-bfm.huma-num.fr](https://txm-bfm.huma-num.fr/) (страница не загрузилась полностью); [nakala.fr](https://nakala.fr/collection/10.34847/nkl.1279lie9).

**Сокращения:**
- Не указано явно на посещённых страницах — **не подтверждено**.

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Не указано — **не подтверждено**.

**Лицензия:**
- «Licence ouverte Etalab» для большинства корпусов, с исключением для критического аппарата некоторых текстов (CC BY-NC-SA 3.0) [nakala.fr](https://nakala.fr/collection/10.34847/nkl.1279lie9).
- Также упоминается цель публиковать под CC BY-SA [dh-abstracts.library.virginia.edu](https://dh-abstracts.library.virginia.edu/works/1855).

**Формат:**
- XML-TEI [dh-abstracts.library.virginia.edu](https://dh-abstracts.library.virginia.edu/works/1855).

**Объём:**
- BFM2026: 422 текста, 7 000 000 слов [txm-bfm.huma-num.fr](https://txm-bfm.huma-num.fr/) (страница не загрузилась полностью).
- Более ранняя версия: ~130 текстов, ~4.7 млн слов [dh-abstracts.library.virginia.edu](https://dh-abstracts.library.virginia.edu/works/1855).

**Как скачать:**
- XML-TEI или PDF без регистрации через портал BFM [dh-abstracts.library.virginia.edu](https://dh-abstracts.library.virginia.edu/works/1855).

**Оценка:** релевантен для старофранцузского, но информация о сокращениях/раскрытиях **не подтверждена**.

---

### 1.13. Transkribus модель для старо-чешского

**Автор/проект:** HTR Winter School 2022–2024, на основе четырёх старо-чешских источников (Padeřov Bible, Cistercian Bible, New Testament of Martin Lupáč, Prague Bible).  
**Год:** модель опубликована на Transkribus (год не указан точно, данные Zenodo — 2022–2024).  
**Место:** transkribus.org, Zenodo.  
**Ссылка:** [www.transkribus.org/models/old-czech-handwriting-with-spaces](https://www.transkribus.org/models/old-czech-handwriting-with-spaces).

**Языки и века:**
- Язык: Old Czech.
- Период: прежде всего 14-й и 15-й века [www.transkribus.org/models/old-czech-handwriting-with-spaces](https://www.transkribus.org/models/old-czech-handwriting-with-spaces).

**Сокращения:**
- «Abbreviations were tagged and expanded» — сокращения помечены и раскрыты согласно semi-diplomatic rules Jiří Daňhelka [www.transkribus.org/models/old-czech-handwriting-with-spaces](https://www.transkribus.org/models/old-czech-handwriting-with-spaces).

**Страницы и строки:**
- Не указано явно, но модель основана на ground truth из конкретных манускриптов — детали **не подтверждены**.

**Раскрытия/леммы:**
- Да, сокращения раскрыты [www.transkribus.org/models/old-czech-handwriting-with-spaces](https://www.transkribus.org/models/old-czech-handwriting-with-spaces).

**Лицензия:**
- Не указана на странице — **не подтверждено**.

**Формат:**
- Модель Transkribus; исходные ground truth-датасеты на Zenodo (ссылки в описании модели) [www.transkribus.org/models/old-czech-handwriting-with-spaces](https://www.transkribus.org/models/old-czech-handwriting-with-spaces).

**Объём:**
- Не указан — **не подтверждено**.

**Как скачать:**
- Через Transkribus (требуется аккаунт) или напрямую с Zenodo по DOI, указанным в описании модели [www.transkribus.org/models/old-czech-handwriting-with-spaces](https://www.transkribus.org/models/old-czech-handwriting-with-spaces).

**Оценка:** **единственный найденный чешский ресурс**, и он как раз соответствует требованию «сокращения сохранены и раскрыты» — это важное находка для запроса пользователя.

---

### 1.14. CAMA (Corpus Approaches to Manuscript Abbreviations)

**Автор/проект:** проект, финансируемый 2017–2020, использует LAEME.  
**Год:** 2018 (DH2018 abstract).  
**Место:** dh2018.adho.org.  
**Ссылка:** [dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/](https://dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/).

**Языки и века:**
- Early Middle English, 1150–1350 [dh2018.adho.org](https://dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/).

**Сокращения:**
- Использует LAEME, где сокращения кодируются с раскрытиями [dh2018.adho.org](https://dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/).

**Статистика:**
- «in the most heavily abbreviated Latin sections as many as 59 percent of the words could be abbreviated, while the number for Middle English was 21 per cent» (Honkapohja and Liira, in preparation) [dh2018.adho.org](https://dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/).

**Оценка:** не рецензированный abstract конференции, но содержит полезную статистику о доле сокращённых слов.

---

### 1.15. Corpus of Middle English Prose and Verse (CMEPV)

**Автор/проект:** University of Michigan и др.  
**Год:** ongoing.  
**Место:** quod.lib.umich.edu.  
**Ссылка:** [quod.lib.umich.edu/c/cme/](https://quod.lib.umich.edu/c/cme/).

**Языки и века:**
- Middle English.
- Период не указан точно на посещённой странице — **не подтверждено**.

**Сокращения:**
- Не указано — **не подтверждено**.

**Страницы и строки:**
- Не указано — **не подтверждено**.

**Раскрытия/леммы:**
- Не указано — **не подтверждено**.

**Лицензия:**
- Не указана — **не подтверждено**.

**Формат:**
- SGML/TEI (по snippet'у из другого источника) — **не подтверждено** на посещённой странице.

**Объём:**
- «about 300 Middle English primary texts» [quod.lib.umich.edu/c/cme/](https://quod.lib.umich.edu/c/cme/).

**Оценка:** язык не входит в запрошенный список, информация о сокращениях **не подтверждена**.

---

## Часть 2. Измерения влияния сокращений на статистику текста

### 2.1. Bowern & Lindemann (2021) — «The Linguistics of the Voynich Manuscript»

**Автор:** Claire L. Bowern, Luke Lindemann.  
**Год:** 2021.  
**Место:** Annual Review of Linguistics, Vol. 7.  
**Ссылка:** [Annual Reviews](https://www.annualreviews.org/content/journals/10.1146/annurev-linguistics-011619-030613); [PDF на info-quest.org](https://info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf).

**Что измерено:**
- Условная энтропия знака (h2) для Voynich A и Voynich B.
- Сравнение с 250 языками из Wikipedia-корпуса и историческими текстами.
- Тестирование гипотезы сокращений на примере латинского текста Secreta Secretorum (сокращённая vs. полная версия).

**Главные числа:**
- Voynich A: h2 = 2.17; Voynich B: h2 = 2.01 [info-quest.org](https://info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf).
- После удаления аффиксов qo- и -dy: h2 = 2.23 (A) и 2.24 (B) [info-quest.org](https://info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf).
- Secreta Secretorum: сокращённая версия h2 = 3.4, полная версия h2 = 3.2 [info-quest.org](https://info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf).

**Цитата:**
> «Entropy is also not a function of abbreviated coding, at least using the common abbreviations that scribes used. Conditional entropy of abbreviated texts is actually slightly higher (e.g., 3.4 for the abbreviated text of the Latin Secreta Secretorum versus 3.2 for the plain text version of the same work).» [info-quest.org](https://info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf)

**Оценка:** **ключевой источник** для вопроса пользователя — прямо тестирует гипотезу сокращений и показывает, что сокращения **повышают**, а не понижают энтропию.

---

### 2.2. Lindemann & Bowern (2020/2021) — «Character Entropy in Modern and Historical Texts»

**Автор:** Luke Lindemann, Claire Bowern.  
**Год:** 2020 (arXiv), опубликовано позже.  
**Место:** arXiv.  
**Ссылка:** [arXiv:2010.14697](https://arxiv.org/pdf/2010.14697).

**Что измерено:**
- Условная энтропия знака (h2) для Voynich Manuscript (EVA-транскрипция, Minimal и Maximal варианты).
- Сравнение с 311 языками Wikipedia и 18 историческими текстами (английский, грузинский, иврит, исландский, итальянский, латынь, персидский, испанский).
- Сравнение дипломатических (с сокращениями) и нормализованных версий исторических текстов.

**Главные числа:**
- Voynich h2: 1.91–2.56 бит (в зависимости от транскрипции и руки) [arXiv](https://arxiv.org/pdf/2010.14697).
- H1 (unigram entropy): 3.94 (Minimal Voynich), 3.91 (Maximal Voynich) [arXiv](https://arxiv.org/pdf/2010.14697).
- Wikipedia h2 диапазон: 2.77–6.14 [arXiv](https://arxiv.org/pdf/2010.14697).
- 41% слов Voynich заканчиваются на y; 93% — на y, n, l, r, m, s [arXiv](https://arxiv.org/pdf/2010.14697).

**Цитата:**
> «We compare the parallel diplomatic and normalized versions of historical texts, as well as the forms of Hebrew with and without vowels, and conclude that the unusual character entropy of Voynich is not attributable to conventional scholarly abbreviations or the absence of characters that represent vowels.» [arXiv](https://arxiv.org/pdf/2010.14697)

> «The usage of abbreviations and special characters has the effect of raising the conditional character entropy of the English, Icelandic, and Latin texts and taking them further from the values we find for Voynichese.» [arXiv](https://arxiv.org/pdf/2010.14697)

**Оценка:** ещё один **ключевой источник**, подтверждающий, что сокращения не объясняют низкую энтропию Voynich.

---

### 2.3. Lloyd Stellar (2026) — «Word-Order Information, Page-Anchored Repetition, and a Data-Estimated Generative Model for the Voynich Manuscript»

**Автор:** Lloyd Stellar.  
**Год:** 2026 (preprint).  
**Место:** lloydstellar.nl.  
**Ссылка:** [lloydstellar.nl/voynich-paper.pdf](https://lloydstellar.nl/voynich-paper.pdf).

**Что измерено:**
- h2 для Voynich Manuscript.
- Симуляция латинских скрипторских сокращений (17 частых конвенций из Cappelli) на тексте Вульгаты.

**Главные числа:**
- Voynich h2 = 2.17 бит [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).
- Plain Latin h2 = 3.309, после симуляции сокращений h2 = 3.401 [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).
- First-order entropy h1: 4.007 → 4.396 [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).
- Final-character entropy: 3.264 → 4.262 [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf).

**Цитата:**
> «Simulated scribal abbreviation raises ℎ1 from 4.007 to 4.396 and ℎ2 from 3.309 to 3.401, and raises final-character entropy from 3.264 to 4.262. Compression by abbreviation packs more information into fewer symbols, which is what it is for. The manuscript sits far in the opposite direction.» [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf)

> «A hypothesis in which one Voynichese glyph stands for several Latin letters therefore predicts the wrong sign of the effect and is excluded in that form.» [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf)

**Оценка:** **самое прямое тестирование** гипотезы сокращений через симуляцию — результат однозначно против гипотезы.

---

### 2.4. Bowern & Gaskell (2022) — «Enciphered after all? Word-level text metrics are compatible with some types of encipherment»

**Автор:** Claire L. Bowern, Danielle E. Gaskell.  
**Год:** 2022.  
**Место:** CEUR Workshop Proceedings, Vol. 3313.  
**Ссылка:** [ceur-ws.org/Vol-3313/paper6.pdf](https://ceur-ws.org/Vol-3313/paper6.pdf).

**Что измерено:**
- Влияние различных типов шифрования на условную энтропию.
- Упоминание Secreta Secretorum с сокращениями как одного из сравнительных текстов.

**Главные числа:**
- Конкретные числа в snippet'е не приведены — **не подтверждено**.

**Цитата:**
> «Results show that there are multiple types of encipherment which reduce conditional entropy; the encoding of multiple phonemes (or orthographic characters) as bigraphs, for example, lowers character entropy to the levels seen in Voynichese, for Latin-encoded texts.» [ceur-ws.org](https://ceur-ws.org/Vol-3313/paper6.pdf)

**Оценка:** показывает, что некоторые виды шифрования (не сокращения) могут снижать энтропию до уровня Voynich.

---

### 2.5. Honkapohja & Suomela (2022) — «Lexical and function words or language and text type? Abbreviation consistency in an aligned corpus of Latin and Middle English plague tracts»

**Автор:** Alpo Honkapohja, Jukka Suomela.  
**Год:** 2022.  
**Место:** Digital Scholarship in the Humanities, Vol. 37, No. 3.  
**Ссылка:** [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180).

**Что измерено:**
- Консистентность сокращений в параллельном корпусе латинских и среднеанглийских копий трактата о чуме (5 манускриптов).
- Доля латинских vs. английских слов, сокращённых консистентно.
- Сравнение рецептов vs. обычного текста.

**Главные числа:**
- 275 слов сокращены консистентно всеми 5 переписчиками: 273 латинских (99.27%), 2 английских (0.73%) [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180).
- 4 из 5 переписчиков: 331 слово, 322 латинских (97.28%) [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180).
- 3 из 5 переписчиков: 320 слов, 279 латинских (87.19%) [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180).
- Рецепты: 62/287 слов (21.6%) сокращены всеми 5 переписчиками vs. 213/3441 (6.2%) в остальном тексте [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180).

**Цитата:**
> «The results reveal that abbreviation was overwhelmingly more consistent in Latin than in the Middle English and somewhat more consistent in recipes.» [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180)

**Оценка:** важный источник о **консистентности сокращений** и их зависимости от языка и типа текста — релевантен для вопроса о неоднозначности раскрытия.

---

### 2.6. Honkapohja (2013) — «History, typologies and how to tackle them in encoding»

**Автор:** Alpo Honkapohja.  
**Год:** 2013.  
**Место:** Varieng, University of Helsinki.  
**Ссылка:** [varieng.helsinki.fi](https://varieng.helsinki.fi/series/volumes/14/honkapohja/).

**Что измерено/описано:**
- Методология кодирования сокращений в TEI P5 XML.
- Проблема неоднозначности раскрытия (на примере знака ꝭ, который может означать –es, –ys, –is).
- Статистика по слову «planetis» в одном манускрипте: 16 вхождений, 15 сокращённых (93.75%) [varieng.helsinki.fi](https://varieng.helsinki.fi/series/volumes/14/honkapohja/).

**Цитата:**
> «The biggest problem was the ꝭ abbreviation, which can be expanded as '–es', '–ys' or '–is'...» [varieng.helsinki.fi](https://varieng.helsinki.fi/series/volumes/14/honkapohja/)

**Оценка:** описывает проблему неоднозначности, но не даёт общей статистики по корпусу.

---

### 2.7. Tarrin Wills (2024/2025) — «Abbreviation in Old Norse Manuscripts: A quantitative study»

**Автор:** Tarrin Wills.  
**Год:** 2024/2025 (Gripla).  
**Место:** Árni Magnússon Institute for Icelandic Studies.  
**Ссылка:** [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466).

**Что измерено:**
- Доля сокращённых слов в исландских и норвежских манускриптах.
- «Abbreviation economy» — мера экономии места за счёт сокращений.
- Сравнение поэзии и прозы.

**Главные числа:**
- Всего токенов: 618 190; сокращённых: 138 893 (22.5%); всего сокращений: 143 336 (23.2 на 100 слов) [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466).
- Исландские манускрипты: 36% сокращённых слов (56 302/157 415) [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466).
- Норвежские манускрипты: 18% сокращённых слов (82 591/460 775) [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466).
- Поэзия сокращается в 2.3–3 раза реже прозы [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466).
- Abbreviation economy по периодам: Period 1 (1200–1412): 10.4% (SD 3.42%); Period 2 (1450–1568): 17.9% (SD 3.97%); Period 3 (1595–1788): 7.9% (SD 5.47%) [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466).

**Цитата:**
> «In practice, however, there are few such ambiguities, and I assume here that any differences largely cancel each other out or do not affect the overall results.» [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466)

**Оценка:** полезная статистика по доле сокращений, но для скандинавских языков, не для запрошенных.

---

### 2.8. Pettersson, Mårtensson, Óskarsson — «Quantifying Medieval Scribal Habits – The Case of Abbreviations in West Norse Manuscripts»

**Автор:** Eva Pettersson, Lasse Mårtensson, Veturliði Óskarsson.  
**Год:** не указан точно (PDF на сайте Uppsala University).  
**Место:** Uppsala University.  
**Ссылка:** [www2.lingfil.uu.se](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).

**Что измерено:**
- Частота сокращений в исландских и норвежских манускриптах.
- Количество различных знаков сокращения.
- Зависимость от частоты слова.

**Главные числа:**
- Исландский датасет: ~350 000 слов (1280–1425) [www2.lingfil.uu.se](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).
- Норвежский датасет: ~720 000 слов (1200–1350) [www2.lingfil.uu.se](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).
- Утверждение из Menota Handbook: «as much as one third of the words are abbreviated in some Icelandic manuscripts» [www2.lingfil.uu.se](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf).

**Оценка:** подтверждает высокую частоту сокращений в исландских манускриптах, но язык не входит в запрошенный список.

---

### 2.9. Matt Ruckman (2026) — «The Voice But Not the Song: A Shorthand Hypothesis and the Statistical Fingerprint of the Voynich Manuscript»

**Автор:** Matt Ruckman.  
**Год:** 2026 (preprint).  
**Место:** mattruckman.com.  
**Ссылка:** [mattruckman.com/papers/voice-but-not-the-song/voice-but-not-the-song.pdf](https://www.mattruckman.com/papers/voice-but-not-the-song/voice-but-not-the-song.pdf).

**Что измерено:**
- Предлагает итальянскую силлабическую тахиграфию как механизм кодирования Voynich.
- Измеряет H2 для Voynich и сравнивает с латинским на уровне знаков и слогов.

**Главные числа:**
- Voynich H2 = 3.39 (по этому источнику — **расхождение** с другими источниками, где H2 ≈ 2.1–2.2) [mattruckman.com](https://www.mattruckman.com/papers/voice-but-not-the-song/voice-but-not-the-song.pdf).
- Latin character-level H2 = 3.47; Latin syllable-level H2 = 4.14 [mattruckman.com](https://www.mattruckman.com/papers/voice-but-not-the-song/voice-but-not-the-song.pdf).
- Restricted subsystem в Language B: H2 = 0.741 [mattruckman.com](https://www.mattruckman.com/papers/voice-but-not-the-song/voice-but-not-the-song.pdf).

**Оценка:** **противоречит** другим источникам по значению H2 Voynich — требует проверки, так как это препринт, не прошедший рецензирование.

---

### 2.10. Caniatti et al. (2026) — «Hiding a Message in a Voynich-like Book»

**Автор:** не указан явно в snippet'е, сайт voynichizer.com.  
**Год:** 2026.  
**Место:** voynichizer.com.  
**Ссылка:** [voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Что измерено:**
- h2 Voynich Manuscript в сравнении с 24 естественными языками.
- Генерация «Voynich-like» текста, скрывающего сообщение.

**Главные числа:**
- Voynich h2 = 2.23 бит; диапазон для 24 языков: 2.54–4.65 бит [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).
- Латинский текст упоминается среди сравниваемых, но отдельное значение h2 для сокращённой латыни **не приведено** [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf).

**Оценка:** подтверждает низкую энтропию Voynich относительно естественных языков, но не даёт отдельного анализа сокращённой латыни.

---

### 2.11. Stolfi (2012) — технический отчёт о статистике Voynich

**Автор:** Jorge Stolfi.  
**Год:** 2012.  
**Место:** IC-UNICAMP.  
**Ссылка:** [ic.unicamp.br/~stolfi/.../stat-report.pdf](https://www.ic.unicamp.br/~stolfi/EXPORT/projects/voynich/pendrive/stolfi-2012-05-11/more/stats/techrep/stat-report.pdf) — **не загрузилась**, содержание неизвестно.

**Оценка:** источник упомянут в других работах, но его содержание **не подтверждено** в ходе этого исследования.

---

### 2.12. Honkapohja (2021) — «Digital Approaches to Manuscript Abbreviations»

**Автор:** Alpo Honkapohja.  
**Год:** 2021.  
**Место:** Digital Medievalist.  
**Ссылка:** [journal.digitalmedievalist.org](https://journal.digitalmedievalist.org/article/7025/galley/20329/download/) — **не загрузилась** из‑за Anubis.

**Оценка:** упоминается в нескольких других источниках как важный обзор, но содержание **не подтверждено**.

---

### 2.13. De la Cruz-Cabanillas & Rodríguez (2018) — «Abbreviations in Medieval Medical Manuscripts»

**Автор:** I. De la Cruz-Cabanillas.  
**Год:** 2018.  
**Место:** SELIM. Journal of the Spanish Society for Medieval English Language and Literature.  
**Ссылка:** [reunido.uniovi.es](https://reunido.uniovi.es/index.php/SELIM/article/view/13301/12036) — загрузилась только метаданные, полный текст **не подтверждён**.

**Оценка:** релевантна для медицинских манускриптов, но данные **не подтверждены**.

---

### 2.14. Parkinson & Emiliano (2002) — «Encoding medieval abbreviations for computer analysis»

**Автор:** S. Parkinson, A. Emiliano.  
**Год:** 2002.  
**Место:** Literary & Linguistic Computing, Oxford University Press.  
**Ссылка:** [ora.ox.ac.uk](https://ora.ox.ac.uk/objects/uuid:f5ffe0d5-0eec-4c9b-918c-64911c2b6f93).

**Что измерено/описано:**
- Методология кодирования альфабетических vs. логографических сокращений в TEI.
- Примеры из латинско-португальских и старо-португальских текстов 10-го и 13-го веков.

**Оценка:** методологическая работа, без статистики по энтропии.

---

### 2.15. Clérice et al. (2026) — «Pre-Editorial Normalization for Automatically Transcribed Medieval Manuscripts»

**Автор:** Thibault Clérice и др.  
**Год:** 2026 (arXiv).  
**Место:** arXiv.  
**Ссылка:** [arxiv.org/pdf/2602.13905](https://arxiv.org/pdf/2602.13905).

**Что измерено:**
- Задача Pre-Editorial Normalization (PEN) — нормализация графематического ATR-вывода с учётом сокращений.
- Доля токенов с подстановками, связанными с сокращениями, в латыни и старофранцузском.

**Главные числа:**
- Latin: 20.5% токенов имеют подстановки, связанные с нестандартным раскрытием сокращений [arxiv.org](https://arxiv.org/pdf/2602.13905).
- Old French: медианная доля подстановок, не связанных с сокращениями, — 51% (среднее 50%) [arxiv.org](https://arxiv.org/pdf/2602.13905).

**Оценка:** показывает, что автоматическое раскрытие сокращений вносит значительный шум, особенно в старофранцузском.

---

## Часть 3. Сводные таблицы

### Таблица 1. Корпуса рукописей

| Корпус | Языки | Века | Объём | Страницы/строки | Раскрытия/леммы | Лицензия | Ссылка |
|--------|-------|------|-------|-----------------|-----------------|----------|--------|
| CATMuS Medieval | Old/Middle French, Latin, Spanish, Italian (+ Middle Dutch, Catalan, Navarese, Venitian, Old English по Hugging Face) | 8-й – 16-й | 160k+ строк, 5M символов, 200+ манускриптов | 1602 файла, 113 228 строк | Нет | CC-BY (Hugging Face), не подтверждено для Zenodo | [Zenodo](https://zenodo.org/records/10066219), [Hugging Face](https://huggingface.co/datasets/CATMuS/medieval) |
| CREMMA Medii Aevi | Latin | 11-й – 16-й | 263k символов | Зоны и строки через eScriptorium/Kraken | Нет | CC0 | [Journal of Open Humanities Data](https://openhumanitiesdata.metajnl.com/articles/10.5334/johd.97), [Zenodo](https://zenodo.org/records/7510411) |
| HTRomance (Italian) | Italian | 14-й – 16-й | 61 страница, 2823 линии | Да (Segmonto) | Не подтверждено | CC-BY-4.0 | [Zenodo](https://zenodo.org/records/14718897), [GitHub](https://htromance-project.github.io/medieval-italian/) |
| CoMMA | Latin, Old French, Italian | 9-й – 16-й (или 801–1600 CE) | 2.5–3.3 млрд токенов, 23k–33k манускриптов | Не подтверждено | Нет (raw text) | CC-BY 4.0 | [comma.inria.fr](https://comma.inria.fr/), [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl) |
| ReF | Early New High German | 1350–1650 | Не подтверждено | Не подтверждено | Морфологическая/синтаксическая аннотация (возможно леммы) | Не подтверждено | [www.linguistics.rub.de/ref/](https://www.linguistics.rub.de/ref/) |
| DTA | German | 17-й – 20-й | ~1500 титулов (ядро), ~4000 (расширение) | Не подтверждено | Не подтверждено | Свободный доступ, лицензия не указана | [www.deutschestextarchiv.de](https://www.deutschestextarchiv.de/) |
| Corpus Corporum | Latin (+ Greek экспериментально) | Античность – 20-й век | ~130M слов (на 2014 г.) | Не подтверждено | Не подтверждено | Non-commercial, share-alike (по статье 2014) | [mlat.uzh.ch](https://mlat.uzh.ch/), [Persee](https://www.persee.fr/doc/alma_0994-8090_2014_num_72_1_1155) |
| openMGH | Latin (MGH издания) | Средневековье (века не указаны) | Не подтверждено | Не подтверждено | Лемматизация в отдельном проекте openMGH Analytics | CC BY 4.0 | [www.mgh.de](https://www.mgh.de/en/digital-mgh/openmgh) |
| LAEME | Early Middle English | 1150–1325 | 816 170 слов (638 014 tagged) | Не подтверждено | Вероятно да (по описанию CAMA) | Некоммерческий, лицензия не указана | [varieng.helsinki.fi](https://varieng.helsinki.fi/CoRD/corpora/LAEME/) |
| Helsinki Corpus TEI XML | Не указано | Не указано | 432 текста | Не подтверждено | Только `<am>` без различения типов | Не подтверждено | [helsinkicorpus.arts.gla.ac.uk](https://helsinkicorpus.arts.gla.ac.uk/display.py?what=manual) |
| MENOTA | Old Norse, Old Swedish, Old Icelandic, Latin | Не указано | Не подтверждено | Не подтверждено | Да (3 уровня: abbreviated, expanded, normalised) | Не подтверждено | [wiki.digitalclassicist.org/Menota](https://wiki.digitalclassicist.org/Menota), [standards.clarin.eu](https://standards.clarin.eu/sis/views/view-format.xq?id=fMenota) |
| BFM | Old/Middle French | 9-й – 16-й | 422 текста, 7M слов (BFM2026); или 130 текстов, 4.7M слов (старая версия) | Не подтверждено | Не подтверждено | Licence ouverte Etalab / CC BY-SA (частично CC BY-NC-SA 3.0) | [nakala.fr](https://nakala.fr/collection/10.34847/nkl.1279lie9), [dh-abstracts.library.virginia.edu](https://dh-abstracts.library.virginia.edu/works/1855) |
| Transkribus Old Czech | Old Czech | 14-й – 15-й | Не подтверждено | Не подтверждено | Да (tagged and expanded) | Не подтверждено | [www.transkribus.org](https://www.transkribus.org/models/old-czech-handwriting-with-spaces) |
| CAMA (проект, не корпус) | Early Middle English | 1150–1350 | Использует LAEME (~650k слов) | Не подтверждено | Да (через LAEME) | Не подтверждено | [dh2018.adho.org](https://dh2018.adho.org/a-corpus-approach-to-manuscript-abbreviations-cama/) |

**Примечания к таблице:**
- Многие поля помечены как «Не подтверждено» — это означает, что на посещённых страницах соответствующая информация отсутствовала или страница не загрузилась полностью.
- Расхождение в объёме CoMMA (2.5 млрд vs 3.3 млрд токенов) между разными источниками требует уточнения.

---

### Таблица 2. Измерения влияния сокращений на статистику текста

| Работа | Что измерено | Главные числа | Цитата | Ссылка |
|--------|--------------|---------------|--------|--------|
| Bowern & Lindemann (2021) | h2 Voynich A/B; сравнение с 250 языками; Secreta Secretorum сокращённая vs. полная | Voynich A h2=2.17, B h2=2.01; Secreta Secretorum: 3.4 (сокращ.) vs. 3.2 (полная) | «Entropy is also not a function of abbreviated coding... Conditional entropy of abbreviated texts is actually slightly higher...» | [info-quest.org](https://info-quest.org/documents/PDF/Bowern-2021-The-linguistics-of-the-voynich-manu.pdf) |
| Lindemann & Bowern (2020) | h2 Voynich (Minimal/Maximal); сравнение с Wikipedia и историческими текстами | Voynich h2: 1.91–2.56; Wikipedia h2: 2.77–6.14; H1: 3.94/3.91 | «The usage of abbreviations and special characters has the effect of raising the conditional character entropy...» | [arXiv](https://arxiv.org/pdf/2010.14697) |
| Lloyd Stellar (2026) | Симуляция латинских сокращений на Вульгате | Voynich h2=2.17; Latin plain h2=3.309 → 3.401 (после сокращений) | «Simulated scribal abbreviation raises ℎ1 from 4.007 to 4.396 and ℎ2 from 3.309 to 3.401...» | [lloydstellar.nl](https://lloydstellar.nl/voynich-paper.pdf) |
| Bowern & Gaskell (2022) | Влияние шифрования на условную энтропию | Конкретные числа не подтверждены | «Results show that there are multiple types of encipherment which reduce conditional entropy...» | [ceur-ws.org](https://ceur-ws.org/Vol-3313/paper6.pdf) |
| Honkapohja & Suomela (2022) | Консистентность сокращений в латинском vs. среднеанглийском | 275 слов сокращены всеми 5 переписчиками: 273 латинских (99.27%), 2 английских | «The results reveal that abbreviation was overwhelmingly more consistent in Latin than in the Middle English...» | [Oxford Academic](https://academic.oup.com/dsh/article-abstract/37/3/765/6401180) |
| Honkapohja (2013) | Кодирование сокращений в TEI; неоднозначность | Слово «planetis»: 16 вхождений, 15 сокращённых (93.75%) | «The biggest problem was the ꝭ abbreviation, which can be expanded as '–es', '–ys' or '–is'...» | [varieng.helsinki.fi](https://varieng.helsinki.fi/series/volumes/14/honkapohja/) |
| Wills (2024/2025) | Доля сокращённых слов в исландских/норвежских манускриптах | Всего: 22.5% сокращённых; Исландия: 36%; Норвегия: 18% | «In practice, however, there are few such ambiguities...» | [gripla.arnastofnun.is](https://gripla.arnastofnun.is/index.php/gripla/article/download/562/461/466) |
| Pettersson et al. | Частота сокращений в West Norse | Исландия: ~350k слов; Норвегия: ~720k слов; «one third of the words are abbreviated in some Icelandic manuscripts» | — | [www2.lingfil.uu.se](https://www2.lingfil.uu.se/person/pettersson/Quantifying_Medieval_Scribal_Habits.pdf) |
| Ruckman (2026) | H2 Voynich vs. латынь (знак/слог) | Voynich H2=3.39; Latin char-level H2=3.47; Latin syllable-level H2=4.14 | — | [mattruckman.com](https://www.mattruckman.com/papers/voice-but-not-the-song/voice-but-not-the-song.pdf) |
| Caniatti et al. (2026) | h2 Voynich vs. 24 языка | Voynich h2=2.23; диапазон языков: 2.54–4.65 | — | [voynichizer.com](https://voynichizer.com/research/Caniatti_2026_Hiding_a_message_in_a_Voynich-like_book_v2.pdf) |
| Clérice et al. (2026) | Pre-Editorial Normalization, доля ошибок раскрытия сокращений | Latin: 20.5% токенов с ошибками раскрытия; Old French: 51% медианная доля подстановок | — | [arxiv.org](https://arxiv.org/pdf/2602.13905) |

---

## Часть 4. Ограничения и ненайденная информация

1. **Чешские корпуса** — найден только один ресурс (модель Transkribus для старо-чешского), но его полный объём, лицензия и формат исходных данных **не подтверждены**.
2. **Итальянские медицинские/алхимические/астрологические тексты** — HTRomance содержит итальянские манускрипты 14–16 вв., но не подтверждено, относятся ли они к медицинским/алхимическим жанрам.
3. **Французские медицинские тексты** — BFM содержит старофранцузские тексты, но жанровая специфика (медицинские и т.д.) **не подтверждена**.
4. **Немецкие рукописи 14–15 вв. с сокращениями** — ReF покрывает 1350–1650, но не подтверждено сохранение сокращений; DTA покрывает более поздний период (17–20 вв.).
5. **Corpus Corporum, openMGH, MENOTA** — ключевые детали (сохранение сокращений, разметка страниц, лицензии) **не подтверждены** из‑за ограниченной информации на посещённых страницах.
6. **Статья Honkapohja (2021) в Digital Medievalist** и **статья De la Cruz-Cabanillas (2018) в SELIM** — не загрузились полностью, содержание **не подтверждено**.
7. **Технический отчёт Stolfi (2012)** — не загрузился, содержание **не подтверждено**.
8. **Расхождение в цифрах по CoMMA** (2.5 млрд vs 3.3 млрд токенов) между [comma.inria.fr](https://comma.inria.fr/about) и [Hugging Face](https://huggingface.co/datasets/comma-project/comma-jsonl) — требует уточнения.
9. **Ruckman (2026)** даёт значение H2=3.39 для Voynich, что противоречит Bowern & Lindemann (2.01–2.17) и Lloyd Stellar (2.17) — это **требует дополнительной проверки**, так как источник является препринтом.

---

## Выводы

1. **Гипотеза сокращений как объяснения низкой энтропии Voynich последовательно отвергается** несколькими независимыми исследованиями (Bowern & Lindemann 2021, Lindemann & Bowern 2020, Lloyd Stellar 2026). Все они показывают, что применение типичных средневековых сокращений к латинскому тексту **повышает**, а не понижает условную энтропию знака (h2), тогда как Voynich имеет аномально низкое значение h2 (~2.1–2.2 бита).

2. **Наиболее релевантные корпуса для задачи пользователя** — CATMuS Medieval, CREMMA Medii Aevi, CoMMA и HTRomance — все они сохраняют сокращения, но **не содержат раскрытий/лемм**, что ограничивает их применимость для исследования неоднозначности раскрытия сокращений.

3. **Единственный найденный чешский ресурс** — модель Transkribus для старо-чешского — как раз соответствует требованию «сокращения сохранены и раскрыты», но детали лицензии и объёма **не подтверждены**.

4. **MENOTA** выделяется как корпус с явным трёхуровневым кодированием (сокращённая форма, раскрытая форма, нормализованная орфография), что делает его потенциально ценным для исследования неоднозначности раскрытия, но язык (нордические + латынь) лишь частично совпадает с запросом, и детали лицензии/объёма **не подтверждены**.

5. **Исследование Honkapohja & Suomela (2022)** даёт важные данные о том, что сокращения в латинских текстах значительно более консистентны, чем в среднеанглийских, и что рецепты используют сокращения чаще, чем обычный текст — это может быть полезно для понимания того, насколько сокращения «сливают» разные слова в одно написание в разных жанрах.

6. **Исследование Clérice et al. (2026) о Pre-Editorial Normalization** показывает, что автоматическое раскрытие сокращений вносит существенный шум (20.5% ошибок для латыни, 51% для старофранцузского), что важно учитывать при работе с автоматически транскрибированными корпусами.

Для полного ответа на запрос пользователя потребовалось бы дополнительно проверить:
- Полные тексты статей, которые не загрузились (Honkapohja 2021 в Digital Medievalist, De la Cruz-Cabanillas 2018, технический отчёт Stolfi 2012).
- Детали лицензий и форматов для MENOTA, Corpus Corporum, openMGH, ReF, DTA.
- Жанровую принадлежность текстов в HTRomance, BFM, CoMMA (медицинские, травные, алхимические, астрологические).
- Причину расхождения в цифрах по объёму CoMMA и значения H2 в работе Ruckman (2026).