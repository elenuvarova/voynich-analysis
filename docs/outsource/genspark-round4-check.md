# Сверка ответов Genspark G7 и G8 по первоисточникам

Отдельный агент прочитал источники сам (arXiv HTML, CEUR-WS PDF, страницы правил CATMuS и карточку Hugging Face) и сверил главные утверждения из `genspark-transcriptions.md` и `genspark-paragraph-order.md`. Ниже — итог; цитаты дословные.

## Rozanova & Temerev 2026, arXiv 2608.17096 (прочитано целиком)
- Подтверждено: «the identity of one token predicts the next by under 1% of token entropy, below every matched control (2–10%)»; §3.1: «the observed Voynich order contributes 0.0661 bits beyond the shuffled baseline, or 0.79% of token entropy».
- Подтверждено: §3.2 «the shuffle-corrected information between adjacent edge glyphs is 0.197 bits in Voynichese» (5,7 %), у контрольных текстов 0,018–0,120; «Nearly half of it is a single pair», y → q. **Неточность Genspark:** 88–93 % разрушения перемешиванием сказано о паре y → q, а не обо всей связи.
- Подтверждено: одноразовых типов 69,7 %; AUC 0,905 по координатам рамок слов на изображении («Bounding-box gap alone gives AUC 0.9053»), по самим чернилам различение гораздо слабее; сомнительные пробелы — I = 0,494 против 0,029 у уверенных (§3.3); 717 первых строк абзаца против 3163, JSD 0,528 / 0,179 (прил. A.7).
- **Порядок сверх краевых глифов у них не проверен.** Нулевой модели, сохраняющей последний глиф предыдущего слова и первый глиф следующего, нет; «edge-composition null» (§2.4) относится к мере границ, а не к порядку слов. Есть только сравнение (§3.2): «knowing the whole preceding token predicts the next first glyph no better than its last glyph does». Вывод «order sits at the edges» держится на сравнении безусловных величин.
- Контрольные тексты: проза на латыни, английском, французском, немецком, итальянском, латинская медицинская и ботаническая проза, английский травник, каталог Линнея; шифр Naibbe; генератор Тимма и Шиннера. Smith & Ponzi 2019 цитируют; Zhang & Sheng — нет.

## Zhang & Sheng 2026, arXiv 2610.34499 (v2, прочитано ~200 из 218 тыс. знаков)
- Табл. 12, «Adjacent-word information»: ZL 0,116, IT 0,099. **Genspark переставил транскрипции.**
- §5.2: «its adjacent words share less information (0.116 against at least 0.127 bits)» — подтверждено.
- §4.5: «The last glyph of a line and the first glyph of the next line of the same paragraph share no more than position gives (−0.001 bits, p=0.56, and as little in ZLj and IT)» — подтверждено (в первом прочтении в этой сессии это место пропущено, раздел 57в исправлен).
- Порядка слов сверх краевых глифов в §5 нет.

## Parisel 2026, arXiv 2604.19762 — подтверждено
0,230 бита против 0,054–0,173 у четырёх языков; 97 % — в переходах внутри позиционных классов; после перемешивания 0,223 → 0,049; отношение вперёд/назад 4,5 : 1.

## Feaster 2022 (CEUR-WS 3313, paper12) — подтверждено
«Rightward and Downward Grapheme Distributions in the Voynich Manuscript»: [Sh] 0,434 (2456) против [ch] 0,514 (4050), [qo] 0,468 против [o] 0,534; позиционные различия «permeate the whole text and are not confined to its edges» и касаются глифов, а не слов целиком. Форм начала строки `y-`/`d-` перед `ch`/`sh` нет; `-m` упомянут только как известное («the preference of [m] and [g] for the ends of lines»). Связывает перекос `y.q` / `n.q` Smith & Ponzi с позиционными факторами.

## Stafford 2022 (CEUR-WS 3313, paper13) — подтверждено
Доля `p` в начале абзаца у писцов 1, 2, 3: 34,9 % (37/106), 53,9 % (62/115), 52,1 % (138/265).

## Блог antiqueparchments.com (Maksim Zintsov, 24–26 окт. 2026) — числа в тексте есть, не рецензировано
0,192 внутри строки, 0,013 через перенос; A 0,117 / −0,001; после уверенного пробела 0,166, после сомнительного 0,537; по ширине пробела (23 033 пробела на 201 листе) — узкие 0,330, широкие 0,110. Как мерили ширину пробела — не сказано; код и данные не опубликованы («can be shared on request»).

## CATMuS: правила и карточка набора
- Подтверждено: «Abbreviations MUST be reproduced and MUST NOT be expanded»; u/v, i/j в средневековых рукописях пишутся как u и i; «Capital letters MUST be preserved».
- Длинное ſ: явного правила на странице букв нет (общее — «modern Latin alphabet»); **утверждение Genspark «ſ → s» не подтверждено**.
- Перенос: правила противоречат друг другу — страница сегментации требует `-` (U+002D), страница пунктуации — `¬` (U+00AC).
- Поля набора: `text`, `im`, `language`, `century`, `region`, `script_type`, `shelfmark`, `verse`, `genre`, `project`, `line_type`, `gen_split`. **Поля с номером страницы или порядком строк нет.**

## Reddy & Knight 2011 — подтверждено
Табл. 4: VMS B 2,30 % / 2,50 % / прирост 8,85 %; английский 151 %, арабский 252 %, венгерский 123 %. §5.1: «One of the most puzzling features of the VMS is its weak word order».
