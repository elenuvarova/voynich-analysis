# Voynich analysis

Статистическая проверка гипотез о манускрипте Войнича (Йель, Beinecke MS 408): на что текст похож и на что точно не похож. Это не расшифровка, а последовательная проверка гипотез на реальных данных.

- [docs/findings.md](docs/findings.md) — все проверки, таблицы и выводы
- [docs/history.md](docs/history.md) — датировка рукописи и прежние попытки расшифровки, с источниками
- [docs/session-2026-12-01.md](docs/session-2026-12-01.md) — полная расшифровка сессии, в которой всё это делалось (`scripts/export_session.py`)

## Как воспроизвести

```bash
./scripts/fetch_data.sh          # скачивает все корпуса в data/ (в git не попадает)
python3 -I scripts/stats.py     data/pages.json data/ref/latin.words
python3 -I scripts/struct.py    data/pages.json
python3 -I scripts/slots.py     data/pages.json data/ref/latin.words
python3 -I scripts/verbose.py   data/pages.json data/ref/latin.words
python3 -I scripts/codebook.py  data/pages.json data/ref/latin.words
python3 -I scripts/genre.py     data/pages.json data/herbal/macer.raw data/herbal/apicius.raw data/ref/latin.words
python3 -I scripts/redup.py     data/pages.json data/ref/latin.words data/redup
python3 -I scripts/redup_baseline.py data/pages.json data/redup
python3 -I scripts/cheshire.py  data/pages.json data/ref/latin.words data/herbal/macer.raw data/herbal/apicius.raw data/romance_lz
# вторая часть (разделы 8–17); загрузка и метрики — в общем модуле scripts/voy.py
python3 -I scripts/neighbors.py data/pages.json --selftest      # самопроверка теста 9 на тексте с известным ответом
python3 -I scripts/neighbors.py data/pages.json data/herbal/macer.raw data/ref/latin.words data/redup/ms_wiki.txt
python3 -I scripts/slotgen.py   data/pages.json data/ref/latin.words data/redup
python3 -I scripts/edges.py     data/pages.json data/ref/latin.words data/herbal/macer.raw data/redup
python3 -I scripts/spaces.py    data/pages.json data/ref/latin.words data/redup
python3 -I scripts/labels.py    data/pages.json
python3 -I scripts/numerals.py  data/pages.json data/ref/latin.words
python3 -I scripts/dialects.py  data/pages.json
python3 -I scripts/selfcopy.py  data/pages.json
```

Все случайные числа идут с фиксированным зерном, повторный запуск даёт те же цифры. Исключение — тексты Википедии: каждый раз скачиваются случайные статьи.

`compare.py` и `translit.py` также требуют русский текст из Википедии и чешскую «Хронику Далимила» с cs.wikisource. В этой сессии они скачивались вручную, см. [docs/findings.md](docs/findings.md).

## Данные
- Транскрипция: Zandbergen–Landini, ZL v3b (13.05.2025), IVTFF/EVA — [voynich.nu](https://www.voynich.nu/)
- Латынь: Цезарь, *De bello Gallico* — [The Latin Library](https://www.thelatinlibrary.com/)
- Травник: Одо из Мёна (Макер Флорид), *De viribus herbarum* — la.wikisource
- Рецепты: Апиций, книги 1–5 — The Latin Library
- Языки с удвоением: [Leipzig Corpora Collection](https://wortschatz.uni-leipzig.de/)

Сторонние тексты в репозиторий не кладутся, только скрипт загрузки.
