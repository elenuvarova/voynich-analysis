# Voynich analysis

**In English.** Statistical tests of hypotheses about the Voynich manuscript (Yale, Beinecke MS 408): what the text resembles and what it certainly does not. This is not a decipherment. Each measure is first checked on a text with a planted, known answer, and the expected outcome is written down before the real run. The working record is in Russian; a short English summary is in [docs/summary.en.md](docs/summary.en.md). Code is MIT, texts are CC BY 4.0 (see [LICENSE](LICENSE)); how to cite: [CITATION.cff](CITATION.cff).

Статистическая проверка гипотез о манускрипте Войнича (Йель, Beinecke MS 408): на что текст похож и на что точно не похож. Это не расшифровка, а последовательная проверка гипотез на реальных данных.

- [docs/summary.md](docs/summary.md) / [docs/summary.en.md](docs/summary.en.md) — короткий итог на 2–3 страницы (по-русски и по-английски)
- [docs/expectations.md](docs/expectations.md) — все ожидания, записанные до запуска, и как они сбылись
- [docs/findings.md](docs/findings.md) — все проверки, таблицы и выводы
- [docs/history.md](docs/history.md) — датировка рукописи и прежние попытки расшифровки, с источниками
- [docs/outsource/forum-post.en.md](docs/outsource/forum-post.en.md) — черновик сообщения для voynich.ninja (не опубликован)
- [docs/outsource/](docs/outsource/) — промпты для Antigravity, Genspark, Codex и GitHub Copilot, их отчёты и ответы (проверка — в разделе 25 findings.md)
- [docs/outsource/g9-prior-work-report.md](docs/outsource/g9-prior-work-report.md), [docs/outsource/prior-work-2026-report.md](docs/outsource/prior-work-2026-report.md) — пятый заход: кто сделал то же до нас (G9, A11; сверка — в разделе 67 findings.md)
- [docs/session-2026-12-01.md](docs/session-2026-12-01.md) — полная расшифровка сессии, в которой всё это делалось (`scripts/export_session.py`)

## Как воспроизвести

```bash
./scripts/fetch_data.sh          # скачивает все корпуса в data/ (в git не попадает); нужна Java в PATH (brew install openjdk) для генератора Тимма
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
# третья часть (разделы 18–21 и «Правила строки сняты»)
python3 -I scripts/linerules.py data/pages.json
python3 -I scripts/junction.py  data/pages.json data/herbal/macer.raw
python3 -I scripts/units.py     data/pages.json data/ref/latin.words data/herbal/macer.raw data/verse/aeneid.txt data/verse/dante.txt data/verse/decameron.txt
python3 -I scripts/burst.py     data/pages.json data/ref/latin.words data/herbal/macer.raw data/verse/dante.txt data/verse/decameron.txt
python3 -I scripts/synth.py     data/pages.json
# четвёртая часть (разделы 22–26)
python3 -I scripts/scales.py    data/pages.json data/pages_rf.json data/ZL3b-n.txt data/ref/latin.words data/verse/decameron.txt data/herbal/macer.raw data/verse/dante.txt
python3 -I scripts/selfcopy2.py data/pages.json      # около получаса; --quick — грубая сетка за 3 минуты
python3 -I scripts/simple.py    data/pages.json data/ref/latin.words data/verse/dante.txt data/verse/decameron.txt data/slav/dalimil.txt
python3 -I scripts/gibberish.py data/pages.json data/gibberish/ex data/gibberish/timm_generated.txt
# пятая и шестая части (разделы 27–28)
python3 -I scripts/activevocab.py data/pages.json            # около часа; --quick — 4 минуты; --posthoc — разбор после запуска
python3 -I scripts/activevocab2.py data/pages.json           # около 40 минут; --signal — сигнал в точке самопроверки
python3 -I scripts/neighbour_edits.py data/pages.json --inner  # раздел 29; без --inner — со словами краёв строки
# раздел 25: задачи, сделанные в Antigravity (отчёты — в docs/outsource/)
python3 -I recheck/recheck.py                        # независимая сверка, без кода из scripts/
./scripts/fetch_agglut.sh && python3 -I scripts/agglut.py
python3 -I scripts/qrule.py     data/pages.json
# раздел 30: второй заход на стороне (отчёты — в docs/outsource/)
python3 -I recheck/av_recheck.py                     # A4, независимая проверка активного словаря
python3 -I scripts/pagerates.py                      # A5, колебание частот слов по страницам
python3 -I scripts/pagerates_check.py                # проверка A5: писец, тетрадь, края строк
python3 -I scripts/abbrevcombo.py data/pages.json data/ref/latin.words data/verse/dante.txt data/verse/decameron.txt   # A6
python3 -I scripts/pagerates_units.py                 # раздел 31: σ частых единиц для слогов и морфем (страница 300; последним аргументом 150)
python3 -I scripts/pagecov.py --selftest             # раздел 32: самопроверка новой оценки
python3 -I scripts/flatcore.py                       # 32а: ровные частые слова, счёт через перемешивание
python3 -I scripts/pagerates_comove.py --merges      # 32б–в: что колеблется вместе, слияние похожих знаков (--selftest — известный ответ)
python3 -I scripts/pagerates_leaf.py --real          # 32г: лист, разворот, двойной лист
python3 -I scripts/pagerates_leaf.py --sides --real  # 33: стороны развёрнутого двойного листа
python3 -I scripts/pagerates_leaf.py --sections --real  # 34: двойной лист в гербарии и без рисунков растений
python3 -I scripts/pagerates_drawings.py --real     # 35: рисунки гербария (Gheuens/Rapaport) и двойной лист
python3 -I scripts/pagerates_family.py --real       # 36: выбор внутри семьи похожих слов или частота семьи
python3 -I scripts/pagerates_modes.py --real        # 37: режимы семей по двойным листам, ось A–B
python3 -I scripts/pagerates_timm.py FILE...          # 38: генератор Тимма на мерах 32г, 36, 37
python3 -I scripts/pagerates_family_de.py --real    # 39: выбор и частота у немецких рукописей 1400–1450
python3 -I scripts/choice_context.py --real          # 40: выбор варианта — правило окружения или привычка по страницам
python3 -I scripts/choice_context.py --joint --real  # 41: окружение и страница вместе (около 3 минут)
python3 -I scripts/choice_context.py --qrule --real  # 44: правило q-: стык или серия, через перенос строки
python3 -I scripts/dante_junction.py --real          # 45: артикль у Данте и q- у рукописи — обрывает ли строка правило стыка
python3 -I scripts/line_forms.py --real              # 46: формы края строки — позиция или окружение
python3 -I scripts/junction_classes.py --real        # 47: одно правило стыка или несколько
python3 -I scripts/line_forms_de.py --real           # 48: формы края строки у немецких писцов 1400–1450
python3 -I scripts/line_forms_de.py --verse --real   # 49: то же у стихотворных рукописей 1350–1450 (счёт в основах, где форма есть)
python3 -I scripts/rhyme.py --real                   # 50: рифма на концах соседних строк (немецкие стихи, Данте, проза, Тимм для сравнения)
python3 -I scripts/line_end_space.py --real          # 51: -m и нехватка места (короткие последние строки абзаца, разрыв рисунком; калибровка на немецких писцах)
python3 -I scripts/junction_cuts.py --real           # 52: таблица стыков — правило или разрезанные слова (склейка, виды пробелов, RF1b, писцы)
python3 -I scripts/line_lists_de.py --real           # 53: списки и реестры с короткими строками: края строки, калибровка -m
python3 -I scripts/same_position.py --real           # 54: копирование слова с того же места строки выше (механизм Тимма)
python3 -I scripts/naibbe.py                         # 55: шифр Naibbe (шифротекст автора) на батарее; пишет data/naibbe/nathist_lines.txt
python3 -I scripts/pagerates_timm.py data/naibbe/nathist_lines.txt   # 55: двойной лист и семьи у шифротекста Naibbe
python3 -I scripts/timm_rules.py                     # 56: генератор Тимма + таблица стыков + формы края строки; пишет data/gibberish/timm_rules_s*.txt
python3 -I scripts/pagerates_timm.py data/gibberish/timm_rules_s{19,55,7}.txt   # 56: двойной лист у генератора с правилами
./scripts/fetch_timm_full.sh && python3 -I scripts/timm_full.py --sweep; python3 -I scripts/timm_full.py --eval C19_stat_err10   # 57а (A7): генератор Тимма, 30 настроек и полная таблица стыков (нужна Java)
python3 -I scripts/naibbe_context.py                 # 57б (A8): шифр Naibbe с выбором слова по предыдущему
python3 -I recheck/recheck_49_56.py                  # 57д (Codex C2): независимая сверка разделов 49–56
python3 -I scripts/junction_table.py                 # 57е (Codex C1): полная таблица стыка и что остаётся без выбора начал
python3 -I scripts/order_junction.py --full          # 58а (A9): стык через порядок слов без изменения словаря (около 25 минут, нужна Java)
./scripts/fetch_catmus.sh && python3 -I scripts/line_forms_catmus.py --real   # 58б (A10): края строки в 84 рукописях CATMuS Medieval
python3 -I scripts/word_order.py --calibrate; python3 -I scripts/word_order.py   # 59а (Codex C3): порядок слов сверх крайних глифов
python3 -I recheck/recheck_41_48.py                  # 59б (Codex C4): независимая сверка разделов 41, 44–48
python3 -I recheck/recheck_33_40.py                  # 59б (Copilot P1): независимая сверка разделов 33–40
python3 -I scripts/paragraphs.py                     # 59в (Copilot P2): абзац как единица
python3 -I scripts/stream.py                         # 60: шифры с бегущим ключом (семья «Энигмы») и одноразовый блокнот; пишет data/stream/ (--selftest — расшифровка обратно); запускать до разделов 61, 63 и 65: они читают data/stream/
python3 -I scripts/line_message.py --real              # 61: строка как сообщение (около 10 минут; --selftest — шифры раздела 60, --explore — разбор после запуска)
python3 -I scripts/cribs.py --real                     # 62: вероятные слова на страницах зодиака (около 3 минут; --selftest — известный ответ)
python3 -I scripts/bans.py --real                      # 63: единый счёт в децибанах на слово (около 30 секунд; --selftest — нормировка и известный ответ)
./scripts/fetch_sandhi.sh && python3 -I scripts/sandhi.py --real   # 64: стык у санскрита, иврита, валлийского и ирландского (--selftest — известный ответ)
python3 -I scripts/ceiling.py --real                   # 65: потолок предсказуемости сверх лестницы раздела 63 (около 10 минут; --selftest — нормировка и известный ответ)
./scripts/fetch_philosophical.sh && python3 -I scripts/philosophical.py --real   # 66: философский язык по Уилкинсу на травнике Калпепера (--selftest — известный ответ)
python3 -I scripts/bans_order.py                       # 68: лестница раздела 63 в трёх порядках ступеней (доля стыка от порядка не зависит)
python3 -I recheck/recheck_63_65.py                    # 68: независимая сверка разделов 63–65 (Copilot P3, около минуты)
python3 -I recheck/recheck_60_74.py                    # 79: независимая сверка разделов 60–62, 69, 71, 73–74 (Copilot P4, около минуты)
python3 -I recheck/recheck_64_sanskrit.py              # 70: свой пересчёт 52 пар санскрита (раздел 64), около 10 секунд
python3 -I scripts/sides_inout.py --real                # 69: внутренняя сторона листа против внешней, по языкам A и B (около 3 минут)
python3 -I scripts/labels_otal.py                       # 71: подписи o[tk]…al у нимф и у звёзд, ZL3b и RF1b (--selftest — проверка на известном ответе)
# 72: units.chapters теперь пропускает межъязыковые ссылки Викитеки; команды units, burst, scales, simple, pagerates, abbrevcombo, flatcore, pagerates_comove --text dante --merges, junction_table, word_order выше дают числа Данте раздела 72
python3 -I scripts/alphabet_pairs.py --selftest          # 73: K80 на заложенных правилах (не проходит: правило на 29 пар даёт 13), около 10 минут
python3 -I scripts/rule_size.py --selftest; python3 -I scripts/rule_size.py --real   # 74: сколько клеток «конец → начало» задевает правило стыка, около 10 секунд
python3 -I scripts/rule_alphabet.py --selftest; python3 -I scripts/rule_alphabet.py --real   # 75: ширина правила при алфавите краёв рукописи (23 × 22), около 1 минуты
python3 -I scripts/rule_stability.py --selftest; python3 -I scripts/rule_stability.py --real   # 76: интервалы K по подвыборкам строк, штраф BIC ×0,5/1/2, 200 перемешиваний, объём; около 4 минут
python3 -I scripts/rule_variants.py --check; python3 -I scripts/rule_variants.py --real   # 78: мера K на правилах с новыми вариантами знаков (вид A13) и на генераторе Airapetian, около 30 секунд
python3 -I scripts/rule_size_calib.py                  # 80: калибровка меры раздела 74 на независимых заложенных правилах (Codex C5, около 7 минут)
python3 -I scripts/alternation.py                     # 81: чередование qo- и ch-/sh-, утверждение Gemo Zero (Codex C6, около 9 минут)
python3 -I -u scripts/alternation_null.py --real      # 84: серии qo-/ch- против нуля, сохраняющего таблицу стыка (ворота и сходимость печатаются первыми; --selftest, --gates — только проверки), около 2,5 часа
python3 -I scripts/rule_size2.py --selftest             # 82: мера ширины правила с обратным исключением и заменой строк и столбцов (кандидат 3; --candidate1/--candidate2 — 82а/82б), около 2 минут; --real по правилу остановки не запускался
bash scripts/fetch_g10.sh && python3 -I scripts/corpora_g10.py --real   # 83: стык и обрыв на строке на корпусах G10 («Илиада», пали, Коран, кельтские UD; --selftest — проверка на известном ответе), около 2 минут
python3 -I scripts/a13_residual.py                    # 85: варианты A13 на Данте без меры K против рукописи (h2, словарь, длина, края строки; --selftest), около 10 минут
python3 -I scripts/ceiling_split.py --real            # 86: остаток раздела 65 (6A − 6W) по местам и после ступеней «стык 2 + 2», «формы края», «первая строка абзаца» (--selftest), около 9 минут
python3 -I scripts/drawing_break.py --real            # 87: разрывы строки рисунком — стык через рисунок, формы начала и конца (ворота мощности печатаются первыми), около 5 минут
python3 -I scripts/edge_freq.py --real                # 88б: связь частот форм края и их основ в середине строки (ворота и калибровка печатаются первыми), около 6 минут на загруженной машине
python3 -I scripts/pharma_pairs.py --real             # 89: подпись фрагмента фармы и страница травника с тем же растением (--pairs — таблица пар, --selftest, --gates — ворота, около 8 минут), несколько секунд
sh scripts/fetch_parisel.sh && python3 -I scripts/parisel_sig.py --real   # 90: четыре признака Паризеля на 44 наших текстах (--list — тексты, --selftest — его таблица 1, --gates — ворота, --robust — устойчивость, около 2,5 часа), около 10 минут
python3 -I scripts/sheet_order.py --real             # 91: порядок листов Layfield & Davis в тетрадях 13 и 20 на их стоп-словах (--selftest, --gates — ворота)
python3 -I scripts/sheet_order.py --weight --real    # 91а: сколько остаётся от «1 из 720» в тетради 20 при двух перестановочных нулях (--weight --gates — ворота, около 3 минут), несколько секунд
python3 -I scripts/a13_verbose.py --real             # 92: бюджет бит на слово у 22 основ, таблицы «буква → группа знаков» на Данте, порядок слоёв на 16 вариантах A13 (--selftest, --gates — ворота, около 2 минут), около 7 минут
python3 -I scripts/unit_budget.py --real             # 93: граница бит на слово для слогов, основы + окончания и слов; таблицы на Данте; правило A13 поверх кода слов (--selftest, --gates — ворота, около 2 минут), около 10 минут
python3 -I scripts/word_code_families.py --real      # 94: код целых слов раздела 93 и соседи на один знак: вплотную, по словарю, в одной строке; три раздачи кодов, правило-кандидат и 16 вариантов поверх (--selftest; --gates — ворота, около 3 минут)
python3 -I scripts/line_ladder.py --real             # 95: сходство слов на один знак в стороне по ступеням (строка, страница, раздел, язык) у рукописи и у текстов: Данте, код слов, философский язык, номенклатор по темам, генератор Тимма (--selftest; --gates — ворота, около 10 секунд), около минуты
python3 -I scripts/line_set.py data/pages.json --real   # 96: набор строки поверх активного словаря раздела 27, подбор по ступени строки на половине страниц, проверка на другой; модели 27 и 28 для сравнения (--selftest, --gates — ворота, около 4 минут; 12 процессов)
python3 -I scripts/line_or_distance.py data/pages.json --real   # 97: строка или расстояние — пары внутри строки против пар через перенос на том же расстоянии; модель раздела 27 с выключенными частями (--selftest, --gates — ворота, около 4 минут; 12 процессов)
python3 -I scripts/recency_scale.py data/pages.json --real      # 98: масштаб давности — внутри строки (d = 1–2), между строками страницы, через страницы; модели 27 и 28 на том же профиле (--selftest, --gates — ворота, около 4 минут; 12 процессов)
python3 -I scripts/skip_one.py data/pages.json --real            # 99: избыток через одно слово внутри строки — короткое слово между соседними длинными или рисунок «A x A′»; контроль — модель 27 (около минуты; --selftest, --gates — ворота, около 30 секунд; 12 процессов)
python3 -I scripts/skip_class.py data/pages.json --real          # 100: «A x A′» и классы qo- / ch-, sh- — стандартизация по классам и первому знаку, чередование без похожих пар; по языкам и разделам (несколько секунд; --selftest, --gates — ворота; 12 процессов)
python3 -I scripts/skip_junction.py data/pages.json --real       # 101: отталкивание соседей по классу и стык — ожидание по последнему знаку, поправка по клетке стыка; модель 27 со стыком и без (около 1,5 минуты; --selftest, --gates — ворота; 12 процессов)
python3 -I -u scripts/line_class_order.py --real            # 102: серии qo-/ch- и соседи одного класса против нуля, который держит состав строки и стык каждой строки (около 10 минут вместе с воротами; --selftest, --gates — проверки; 12 процессов)
python3 -I -u scripts/star_runs.py --real                   # 103: остаток серий qo-/ch- в звёздах — правило класса или копии через одно слово (серии без копий против цепи раздела 102 на строках звёзд, обе половины; около 6 минут вместе с воротами; --selftest, --gates — проверки; 12 процессов)
python3 -I -u scripts/star_runs_it.py --real                # 104: то же на третьей, независимой транскрипции (Такахаси, IT2a; data/pages_it.json из fetch_data.sh; около 2 минут)
python3 -I -u scripts/star_feature.py --gates               # 105: порядок в звёздах по классу или по длине / концу / виселице — ворота не проходят (цепь, держащая признак, держит и правило класса), основной прогон не делался; около 3 минут
python3 -I -u scripts/star_fclass.py --real                # 106: есть ли у длины / конца / виселицы порядок сверх последовательности классов в звёздах — у длины и виселицы да, у конца нет; около 5 минут
python3 -I -u scripts/star_nocopy.py --real               # 107: порядок по виселице в звёздах без соседей-копий — остаётся; длина ворота не прошла (около 8 минут вместе с воротами; --selftest, --gates)
./scripts/fetch_lb.sh && python3 -I scripts/corpora_lb.py --real   # 108: корпус Lindemann & Bowern (294 образца Википедии, 22 исторических текста) на h2, длине, словаре, стыке и битах на слово (--selftest, --gates — ворота), около 30 секунд; загрузка около 360 МБ
python3 -I scripts/star_reach.py --gates                 # 111: соседи или участок строки — ворота не прошли (заложенный участок при d = 2 не виден), прогона нет
python3 -I -u scripts/section_order.py --real              # 110: порядок по виселице сверх класса в других разделах — доказан только в звёздах; купальни того же размера, но ворота не прошли (около 15 минут вместе с воротами; --selftest, --gates)
python3 -I scripts/brindley.py --real   # 115: грамматика Brindley (слои A и B) на генераторах — покрытие 82–90 % у всех, как у рукописи (87,7 %); Naibbe проходит всё; несколько секунд (--gates)
python3 -I scripts/disputache.py --real   # 116: «машина прочтений» Disputache (код автора, словарь kjv; VOCAB=big EN_DICT=… — словарь Debian из фильма) — генераторы без смысла «читаются» как рукопись, немецкий лучше; ~30 мин на словарь (--gates)
python3 -I scripts/key_period.py --real   # 134: ключ по кругу (7, 12, 28, 30 положений) на слово или строку — периода нет на ZL и RF1b; заложенный ключ на 10–20 % слов находится; около 8 минут (--gates — около 6 минут, --selftest)
python3 -I scripts/numeral_systems.py --real   # 135: номер слова Данте в 20 системах счисления — формы слова рукописи не даёт ни одна; таблица раздела 93 не даёт распределения длин; около 8 минут (--gates, --selftest)
python3 -I scripts/near_lb.py --real   # 117: сходство близких слов у языков бюджета битов (Википедия Lindemann & Bowern, строки по 9 слов, страницы по 29 строк) — у языков с коротким словом нет (1,02–1,18), у десяти обычных языков есть и сильнее рукописи (1,25–4,26 при 1,28); около 40 секунд (--gates)
python3 -I scripts/near_anatomy.py --real   # 118: из чего состоит избыток пар на один знак на странице — у рукописи пары частых слов (с редким 7–12 %), различие в первом знаке и в середине; у языков — окончание; у модели раздела 27 — новые редкие варианты; около 30 секунд (--gates)
python3 -I scripts/page_families.py --gates   # 119: модель семей (у страницы свои предпочтения среди соседей на один знак) — ворота не прошли: предпочтения избыток убирают, а не создают; ноль, держащий семьи страниц, даёт около 57 % избытка; около 20 секунд
python3 -I scripts/page_families2.py --gates   # 120: модель «страница пишет несколько форм одной семьи» — ворота не прошли: параметр ничего не меняет; ноль с ровным выбором формы даёт около 70 % избытка, остаток не объяснён; около минуты
python3 -I scripts/near_residual.py --gates   # 121: разложение остатка избытка страницы по чередованиям — ворота не прошли: заложенное предпочтение o / a мера «страница − другие» показывает с обратным знаком; около 30 секунд
python3 -I scripts/near_mix.py --real   # 122: смешивает ли страница формы семьи при заданной частоте семьи — нет, держится своих форм (M 0,84; языки A и B 0,89), как тексты на языке (Данте 0,93, Википедия 0,57–0,79); около минуты (--gates)
python3 -I scripts/family_null.py --real   # 123: ноль с непересекающимися семьями (формы перемешаны внутри семьи по тексту) — даёт 46 % избытка страницы (1,14 против 1,31); остальное — выбор форм внутри семьи, свой у страницы; около минуты (--gates)
python3 -I scripts/subfamily_null.py --real   # 125: тот же ноль на мелких семьях (подъём на k = 1, 2, 3 шага) — доля избытка растёт с 46 % до 65 %; подсемьи есть, последнюю треть даёт выбор одной формы, свой у страницы; около двух минут (--gates)
python3 -I scripts/nomenclator_order.py --real   # 126: номенклатор раздела 93 на Данте с кодами по порядку первого появления — «страница / другая» 1,41 при K = 0 (рукопись 1,32), h2 в допуске: сходство страницы код даёт; строка 1,95 против 1,19; около 15 секунд (--gates)
python3 -I scripts/nomenclator_anatomy.py --real   # 127: состав пар у того же кода с правилом писца поверх — пар с редким словом 0,78–0,81 при 0,05–0,08 у рукописи, двух частых 0,02–0,04 при 0,67–0,79: по составу код не совпадает; давность у кода гаснет через 3–5 строк; около 4 минут (--gates около 2)
python3 -I scripts/length_code.py --real   # 128: код целых слов с длинами, заданными по квотам частоты — σ 1,83, расстояние длин 0,020, h2 2,13, с правилом писца ядро раздела 93: довод раздела 135 снят; края строки (+0,17) и состав пар (с редким 0,74) по-прежнему не те; около 4 минут (--gates около 2)
python3 -I scripts/family_code.py --real   # 129: номенклатор, где формы одного слова (по основе / по соседям на один знак) получают соседние коды — на Данте «страница / другая» 1,00 (рукопись 1,32): формы одного слова у Данте на странице не собираются; ядро раздела 93 теряется (гапаксы); около 5 минут (--gates около 2)
python3 -I scripts/family_code_bases.py --real   # 136: тот же код на латыни и немецком Википедии и на немецких писцах ReF — немецкий даёт страницу 1,45–1,54, но с редким 0,60–0,70; латынь не вмещается в таблицу; ReF с леммами: состав как у рукописи (0,10 / 0,68), избытка почти нет (1,04); около 8 минут (--gates около 3)
python3 -I scripts/stem_form_code.py --real   # 137: номенклатор «код семьи + знак формы» — латынь и немецкий Википедии не вмещаются в таблицу на 26 знаков; на ReF с леммами состав пар как у рукописи (с редким 0,08, FF 0,78), но страница 1,10 и распределение длин вне допуска; около 8 минут (--gates около 3)
python3 -I scripts/ref_bases_code.py --real   # 138: код «семья + форма» на рукописях ReF с наибольшим избытком страницы (отбор из 133) — состав рукописи у F229, F243 (и F312), но страница 1,02–1,12: код переносит только пары форм одной леммы; около 20 минут (--gates около 4)
python3 -I scripts/lemma_excess.py --real   # 139: избыток страницы у 133 писцов ReF по классам пар (одна лемма и форма / одна лемма / разные леммы) — избыток одной леммы не выше 0,153 (F120), ни у кого не ≥ 0,162; с избытком кода раздела 138 не связан (Спирмен 0,05); около 20 секунд
python3 -I scripts/code_pair_anatomy.py --real   # 140: основа / код без правила / код с правилом на 11 рукописях раздела 138 — избыток теряется на раздаче (рвутся пары разных лемм на один знак), правило писца его прибавляет; около 4 минут
python3 -I scripts/spelling_writing.py --real   # 141: запись по буквам / слогам / основам (таблицы раздела 93) на 11 основах ReF — по буквам страница сохраняется (с правилом A в допуске рукописи), но не бюджет и не состав; по слогам и основам теряется; около 4 минут
python3 -I scripts/abbrev_writing.py --real   # 142: сокращения (частые слова, окончания, без гласных, усечение) перед записью по буквам на 11 основах ReF — бюджет (без гласных) или страница (усечение, окончания), вместе только у одного описания ценой слияния 57 % слов; около 10 минут
python3 -I scripts/oracle_handout.py --real   # 143: раздача кодов, подобранная оракулом (словарь рукописи, раздача по квантилям, перестановки в полосах частоты) на нечётных страницах, мера на чётных — избыток страницы вне выборки 1,73–1,97 (на F229 в бюджете), но не состав (FF 0,26–0,44 при 0,73) и не строка; около 2 минут
python3 -I scripts/real_abbrev.py   # 144а (A14): рукописи ReF и CATMuS как написаны, с сокращениями писцов, — в бюджете 0 из 133 и 0 из 84 (h2 2,96–3,57), избыток страницы у немецких сохраняется
python3 -I scripts/abbrev_latin.py   # 144б (A15): схемы сокращений разделов 141–142 на латыни, итальянском, французском Википедии и Данте — «ни то, ни другое», ни одна строка правила не в бюджете
python3 -I scripts/homophone_scribe.py --real   # 145: омофонный код и писец, выбирающий омофон на один знак от слова перед глазами (copy bias Zhang & Sheng), 45 настроек на F229 и F120 — избыток страницы 1,2–1,9 в бюджете, но без состава (с редким и FF разменяются); около 10 минут
bash scripts/fetch_ciphers.sh && python3 -I scripts/real_ciphers.py   # 146а (A16): настоящие шифртексты XVII–XVIII веков — номенклаторы и кодовые книги избытка страницы не дают (0,996–1,006), простая замена даёт, но с чужим составом и h2 3,3–3,4
python3 -I scripts/page_within_hand.py   # 146б (A17): избыток страницы внутри писца 1,27, внутри писца и раздела 1,22, FF 0,79–0,83; у языка A отдельно состав вне интервалов
python3 -I scripts/homophone_choice_real.py   # 146в: выбирали ли шифровальщики Catinat и Деболи похожий омофон — нет (0,98 и 1,01); Catinat избегает повтора (0,41)
python3 -I scripts/lang_a_composition.py --real   # 147: против одного языка A (объём и форма страниц A, словарь A) писец с омофонами даёт избыток, состав и бюджет A на 3 отрезках из 4, всё вместе со строкой — на F229 с начала (6 настроек); итог «код даёт язык A», слабый
python3 -I scripts/lang_b_half.py --real       # 148: против половины языка B того же объёма (форма страниц и словарь половины) писец с омофонами проходит всё только на начале F229 против половины 2 (3 настройки, FF на краю интервала); на остальных 7 отрезках состава B нет; итог «код даёт язык B», слабый
python3 -I recheck/recheck_codex.py   # 149: свой пересчёт пяти чисел разведки Codex 13–14 декабря (повторы вплотную 283 при 282,1; пары на один знак 20,7 / 15,7 на тысячу; новые формы 12,8 %; тройки local_forms; стык через перенос 7 %), около секунды; работы Codex — recheck/CODEX.md
python3 -I scripts/code_absolute.py --real    # 150: коды 126–148 на абсолютных числах; взаимно однозначный код несёт повторы основы (0,03–0,23 ожидаемого при 1,00 у рукописи), писец-копировщик догоняет число повторов, но повторяет редкие слова, а не частые; итог «повторы по числу, но не по составу», в целом «не проходит»; около 1,5 мин
python3 -I scripts/page_signs.py --real      # 151: своя страница помогает предсказать слово на 1,6–2,6 бита, и 72–84 % помощи остаётся без всех слов на два знака в стороне; итог «знаки» в A и B, но у немецких писцов и Данте так же (родственники несут 41–52 % и 26–41 %, у рукописи 16–21 %); --near — контроль по разделу; около 1 мин
python3 -I scripts/page_chunks.py --real     # 152: без слов с общим куском из 3 знаков у рукописи остаётся 54–64 % помощи страницы (итог «предпочтения» в A и B), у Данте и немецких писцов 27–40 % и меньше — у языка помощь несут куски слов; около 1,5 мин
python3 -I scripts/page_chunks_lb.py --real  # 153: мера 152 на образцах Википедии; хакка, минь-нань, йоруба, самоанский дают «предпочтения», как рукопись (Q3 0,51–0,77), обычные языки на T2 — нет (0,15–0,39); итог «есть у языков с коротким словом»; около 4 мин
python3 -I scripts/both_signs.py --real     # 154: все 318 текстов на диске на оба признака страницы (избыток 117 и «предпочтения» 152); у 51 из 291 оба, в том числе суахили, тагальский, гавайский, Codex Wormianus; итог «есть текст с обоими признаками»; около 45 мин
python3 -I scripts/arena.py arena/gen/g0_03/cand.py --seed 1   # 155: стенд арены — открытый счёт файла-кандидата (--enc для записи текста, --closed для закрытого, --gates для ворот); около 4 с
python3 -I scripts/arena_final.py           # 155: финал арены — десять финалистов, открытый счёт на зёрнах 1–5 и закрытый на зерне 1; итог «ни одна» (лучшие держат 3 закрытых условия из 5, K2 не далось девяти); 26–42 мин
python3 -I scripts/arena2.py arena/gen/r2_23/cand.py --seed 1 --full   # 156: стенд второго раунда — 18 открытых условий (--enc: ещё три условия верности записи; --gates: ворота)
python3 -I scripts/arena2_final.py r2_24 r2_11 r2_14   # 156: финал второго раунда — шесть финалистов, зёрна 11–15; итог «обе», порядок слов (N3) не дался никому; закрытый счёт — scripts/arena2_closed.py; около 14 мин
python3 -I scripts/order_parts.py --real      # 157: остаток порядка слов 59а по частям — правила знаков 50 %, сгущение строки 12 %, остаток «пары слов» 38 %; итог «смешанное», пары «не показаны»; --gates — ворота, --power — чувствительность на объёмах A и B
python3 -I scripts/pair_transfer.py --real    # 158: переносится ли избыток пар частых слов с одной половины листов на другую — у языка B 0,040 («не повторяется»), у латыни и итальянского 0,21–0,44; --gates — ворота; 6–10 мин
python3 -I scripts/local_pairs.py --real      # 159: возвращаются ли пары соседей на той же странице — у языка B не чаще, чем дальние слова («местного повтора нет»); --gates — ворота, --book FILE.json — книга другого генератора; около 4 мин
python3 -I recheck/recheck_codex2.py          # 160: свой пересчёт чисел Codex от 15 декабря (выбор порядка слов на чужих листах, повтор продолжений, чётность); около 1 мин
python3 -I recheck/codex_book_tests.py cand.py 401 402   # 160: генератор из другой ветки на стенде 156 и в тестах 157–159 (файл — arena/codex-order/run/short_off/cand.py ветки outsource/arena-order); около 9 мин на пять зёрен
python3 -I scripts/order_places.py --real     # 161: одни ли правила порядка слов во всей книге — да, и у тем языка B, и у языков A и B («одни на все части»); --gates — ворота, --rules — список правил; около 5 мин
python3 -I scripts/few_rules.py --real        # 162: сводится ли порядок слов к пяти простым правилам — «частью» (Q 0,51), но в текстах по ним лишь 9 % порядка рукописи; --gates — ворота; около 20 мин
python3 -I scripts/order_scale.py --real      # 163: порядок слов — соседство внутри строки или состав строк: пополам (S 0,54); --gates — ворота, --own — калибровка на каждом тексте; около 15 мин
python3 -I scripts/order_lists.py --real      # 164: слабый ли порядок слов у рецептов и перечней; --shape — объёмы и подвижность, --gates — ворота; корпуса CoReMA, DBNL, DCCLT в data/lists
python3 -I scripts/order_gloss.py --real      # 164, часть вторая: европейские списки и мера с равной долей частых слов; --cover .45 — другая доля, --gates — ворота; сканы archive.org в data/lists/gloss
python3 -I recheck/recheck_lists.py           # 164: независимый пересчёт рукописи, рецептов и шумерских списков
python3 -I recheck/recheck_codex3.py                # 163: свой пересчёт чисел Codex от вечера 15 декабря (пары p/f, порядок внутри строки, перенос строки); около 1 мин
# 130: что в выводах держится на рамке «Европа, первая половина XV века» — разбор в findings.md, без скрипта
python3 -I scripts/line_forms_time.py --real   # 131: формы края строки у немецких писцов до 1350 (ReM, ./scripts/fetch_rem.sh) и после 1450 (ReF) — оба края отмечают 1 из 69 и 4 из 20, в 1450–1500 — 0 из 18; около 5 минут (--gates)
python3 -I scripts/line_edges_world.py --real   # 132: строка вне Европы (./scripts/fetch_world.sh): по правилу обрывают стык 1QIsaa и 4Q418 (R −0,06 и 0,03; см. 133); формы края — только описание; около 2 минут (--gates, --posthoc)
python3 -I scripts/line_edges_world.py --score  # 133: доля стыка через перенос по весам пар внутри строки — рукопись 0,05, 27 текстов с настоящими строками 0,41–1,05; обрыв 1QIsaa — шум меры R, 4Q418 — обломки слов; около 3 минут
python3 -I scripts/bct_line.py --real   # 114: связь половин соседних слов сверх пограничных знаков против перемешивания внутри строк — у рукописи нет (+3 мбит), у восьми языков +107…+273; около 2 минут (--gates)
python3 -I scripts/bct.py --gates   # 113: тест Boundary Collapse (репозиторий в data/bc/repo, коммит d82b3e1) — ворота не прошли: рукопись, перемешанная внутри строк, даёт тот же ΔI_cond (+17,4, z 3,6), прогона нет; около 20 секунд
python3 -I scripts/sachek_gen.py && python3 -I -u scripts/sachek.py --real   # 112: генератор SachekDenis/voynich-fingerprint (репозиторий в data/sachek/repo, коммит a6d7558, плюс копия data/IT2a-n.txt) на наших мерах — даёт словарь и стык, не даёт обрыва на строке, краёв, двойного листа и лестницы; около 4 минут (--selftest, --gates)
python3 -I scripts/play_codes.py --real   # 109: идеи из ролика — п-язык и перемешивание внутренних букв в батарее 24, пары с перестановкой соседних внутренних знаков против буквенной цепочки, читает ли их IT2a иначе (--selftest, --gates)
python3 -I scripts/pagerates_timm.py --context data/gibberish/timm_sheet_4200_s{19,55,7}.txt   # 42: генератор Тимма, «страница» = двойной лист (lines_per_page=116)
python3 -I scripts/pagerates_timm.py --dilute data/gibberish/timm_sheet_4200_s19.txt data/gibberish/timm_4200_s19.txt   # 43: разбавление до силы связи рукописи (пары для зёрен 19, 55, 7)
python3 -I scripts/pagerates_timm.py --context data/gibberish/timm_sheet_{statistic,voynich}_4200_s{19,55,7}.txt   # 43: canFollow=statistic и voynich
python3 -I scripts/period_ms.py; python3 -I scripts/period_ms.py --fair   # 32д: немецкие рукописи 1350–1450
python3 -I scripts/scribal.py                        # 32е: привычки писца на текстах эпохи
python3 -I recheck/pagecov_recheck.py                # 32: независимая реализация оценки
# разделы 2–3: русский и древнечешский
python3 -I scripts/compare.py   data/pages.json data/ref/latin.words data/slav/ru_wiki.txt data/slav/dalimil.txt
python3 -I scripts/translit.py  data/pages.json data/slav/ru_wiki.txt data/slav/dalimil.txt
```

Все случайные числа идут с фиксированным зерном, повторный запуск даёт те же цифры. Исключение — тексты Википедии: каждый раз скачиваются случайные статьи.

Русский текст — вводные разделы случайных статей Википедии, поэтому цифры разделов 2–3 при повторной загрузке немного сдвигаются.

## Данные
- Транскрипция: Zandbergen–Landini, ZL v3b (13.05.2025), IVTFF/EVA — [voynich.nu](https://www.voynich.nu/)
- Латынь: Цезарь, *De bello Gallico* — [The Latin Library](https://www.thelatinlibrary.com/)
- Травник: Одо из Мёна (Макер Флорид), *De viribus herbarum* — la.wikisource
- Рецепты: Апиций, книги 1–5 — The Latin Library
- Языки с удвоением и романские языки: [Leipzig Corpora Collection](https://wortschatz.uni-leipzig.de/)
- Вергилий, «Энеида» — The Latin Library; Данте, «Ад» и «Чистилище», Боккаччо, «Декамерон» — it.wikisource
- Русский — Википедия; «Хроника Далимила» — cs.wikisource
- Финский — Leipzig Corpora Collection
- Турецкий связный текст: рассказы Ömer Seyfettin — tr.wikisource
- Санскрит: «Рамаяна» из Digital Corpus of Sanskrit (O. Hellwig), [github.com/OliverHellwig/sanskrit](https://github.com/OliverHellwig/sanskrit); иврит: Тора по Westminster Leningrad Codex, [Open Scriptures Hebrew Bible](https://github.com/openscriptures/morphhb); валлийские стихи XIV в. — cy.wikisource; валлийская и ирландская проза — Leipzig Corpora Collection
- Травник Калпепера (1653) и тезаурус Роже (1911): [Project Gutenberg](https://www.gutenberg.org/) № 49513 и № 10681
- Немецкие рукописи 1350–1450 в дипломатической записи: Referenzkorpus Frühneuhochdeutsch (ReF 1.0.2, CC BY-SA 4.0), [Zenodo](https://doi.org/10.5281/zenodo.5704572)
- Немецкие рукописи 1050–1350: Referenzkorpus Mittelhochdeutsch (ReM 2.0, CC BY-SA 4.0; Roussel, Klein, Dipper, Wegera, Wich-Reif 2024), [Zenodo](https://doi.org/10.5281/zenodo.12825872)
- Арабские рукописи Магриба: RASAM (Calfa, BULAC; Apache-2.0), [GitHub](https://github.com/calfa-co/rasam-dataset)
- Сирийские рукописи: Иерусалим, монастырь св. Марка, MS 36, [Zenodo](https://doi.org/10.5281/zenodo.18157525), и Вена, ÖNB Cod. Syr. 1, [Zenodo](https://doi.org/10.5281/zenodo.14714089) (обе CC BY 4.0)
- Свитки Мёртвого моря: ETCBC/dss, транскрипция Абегга (CC BY-NC 4.0, только скачивание), [GitHub](https://github.com/ETCBC/dss)
- Шифр Naibbe: шифротекст автора (Плиний, кн. 16) — Greshko 2025, [github.com/greshko/naibbe-cipher](https://github.com/greshko/naibbe-cipher) (модифицированная лицензия MIT с условием ссылки на статью: Greshko, M. A. (2025). The Naibbe cipher. *Cryptologia*, doi:10.1080/01611194.2025.2566408)
- Бессмыслица, написанная от руки, — Gaskell & Bowern 2022, [github.com/danielgaskell/voynich](https://github.com/danielgaskell/voynich) (лицензия MIT с условием ссылки на статью); текст генератора самокопирования — Timm & Schinner, [github.com/TorstenTimm/SelfCitationTextgenerator](https://github.com/TorstenTimm/SelfCitationTextgenerator) (MIT)
- Корпус Lindemann & Bowern (2020), *Character Entropy in Modern and Historical Texts* ([arXiv 2010.14697](https://arxiv.org/abs/2010.14697)): образцы Википедии на 294 языках и 22 исторических текста — [github.com/chirila/Voynich-public](https://github.com/chirila/Voynich-public), коммит `decc4caa` (лицензии нет, поэтому их код не запускается, а тексты только скачиваются)
- Признаки Паризеля: карта листов A/B, его копия RF1b-e и опубликованные числа — [github.com/labyrinthinesecurity/currier-signatures](https://github.com/labyrinthinesecurity/currier-signatures), коммит `5d50101b` (лицензии нет, поэтому его код не запускается; признаки написаны заново в `scripts/parisel_sig.py`)

Сторонние тексты в репозиторий не кладутся, только скрипт загрузки.
