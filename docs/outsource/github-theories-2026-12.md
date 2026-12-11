# Репозитории GitHub и популярные теории о рукописи (поиск 11 декабря 2026)

Поиск сделал агент Claude по GitHub (`gh search repos`, около 150 репозиториев, обновлённых с 2025 года), HN Algolia, Zenodo и прессе. Прочитаны в основном README (первые ~1800 знаков) и страницы записей Zenodo, PDF не открывались. **Не прочитаны:** Reddit (доступ отклонён), TikTok (только пересказ IBTimes), Codeberg, voynich-decoded.com (страница на JS), neuralgrimoire.com, README dmitrijkiltau/voynich (404). Числа ниже взяты у авторов и нами не проверены.

## Репозитории с проверяемым утверждением или генератором

| репозиторий | что утверждает | что проверять у нас |
|---|---|---|
| [SachekDenis/voynich-fingerprint](https://github.com/SachekDenis/voynich-fingerprint) | бессмысленный генератор из 5 частей даёт 44 статистики рукописи со средней ошибкой 3,7 % | прогнать его текст через наши меры (стык, края строки, двойной лист, порядок в звёздах). **Сделано в разделе 112:** словарь, стык и правило `q`- как у рукописи; обрыв стыка на строке, оба края, двойной лист и лестница — нет |
| [epilectrik/voynich](https://github.com/epilectrik/voynich) | язык B устроен по строкам: форма слова зависит от места в строке, конец слова ограничивает начало следующего, соседние строки не начинаются одним знаком | третье свойство у нас не мерилось |
| [gabrielmeleiro1/voynich-line-boundaries](https://github.com/gabrielmeleiro1/voynich-line-boundaries) | PPM-C с позицией в слове и строке, генератор Тимма–Шиннера на началах строк | сверить с разделами 46, 86 |
| [gogogooghhahhah-lab/boundary-collapse-test](https://github.com/gogogooghhahhah-lab/boundary-collapse-test) | связь через пробел чисто орфографическая (ΔI_cond ≈ 0 при ΔD1 +91…+203 мбит), у Naibbe так же | пересчитать на наших текстах и шифрах. **Раздел 113:** числа автора воспроизводятся, но мера не проходит известный ответ — рукопись, перемешанная внутри строк, даёт тот же ΔI_cond (+17,4, z 3,6); прогона нет. **Раздел 114:** с нулём «перемешивание внутри строк» утверждение верно — у рукописи избыток +3 мбит, у языков с записанным стыком +107…+273 |
| [AndreottiVIII/voynich-research](https://github.com/AndreottiVIII/voynich-research) | препринт Caniatti 2026: стеганографический генератор, 716 экспериментов с предрегистрацией | генератор на наших мерах |
| [eo777/vms-dynamic-citation](https://github.com/eo777/vms-dynamic-citation) | генератор Тимма, управляемый позиционной моделью по 50 двойным листам | двойной лист (разделы 32–36) |
| [kyourin/voynich-vowel-boundary-hypothesis](https://github.com/kyourin/voynich-vowel-boundary-hypothesis) | пробел кодирует одну из 5 гласных, слова — согласные латыни | бюджет битов (92) |
| [Last-Attempt/Voynich-Null-Cipher](https://github.com/Last-Attempt/Voynich-Null-Cipher) | каждый второй знак пустой | вероятно, отпадает по h2 |
| [disputache/voynich-decipherment-illusion](https://github.com/disputache/voynich-decipherment-illusion) | контроль: при свободе «анаграммы и два языка» 81 % слов «читается» и в рукописи, и в бессмысленном тексте (57 %) | контроль для любых «прочтений» |
| [Frostbyrne/voynich-testbench](https://github.com/Frostbyrne/voynich-testbench) | мощность теста против марковского нуля 3-го порядка падает до ~6 % | к нашим порогам мощности |

Заявления «прочтений» без чисел (старосингальский, венецианский, старославянский, иврит, золотое сечение и т. п.): okesipoke, Ecstatic-Magician, holdulv-2nd, dmitrijkiltau, DarrinRBourgeois-Maker и другие. Их проверяют только тестом вида Disputache.

## Популярные теории

| кто / где | утверждение | проверяемо? |
|---|---|---|
| TikTok «WitchTok» (IBTimes, 30.09.2026) | записи о женском здоровье, лунная вода | нет, это толкование рисунков |
| «ИИ расшифровал» (вирусные новости 2026) | без данных | нет |
| [Hafner, Zenodo 19675941](https://zenodo.org/records/19675941) | травник A — средневаллийский; IC 0,0795, наклон Ципфа 0,775, 7 из 10 растений вслепую | IC и наклон пересчитываются |
| [Brindley, Zenodo 19372575](https://zenodo.org/records/19372575) | грамматика из 4 слоёв покрывает 91–97 % слов на отложенных блоках | пересчитать вместе с перемешанными контролями |
| [Wilkins, Zenodo 20109175](https://zenodo.org/records/20109175) | f99r — итальянские анаграммы | анаграммы отпали (24, 109) |
| [Émile и Yau, Zenodo 16981869](https://zenodo.org/records/16981869) | текст — команды, задающие форму растения | нужен PDF |
| voynich-decoded.com (HN, 24.03.2026) | 87,8 % слов — латынь и окситанский | страница не открылась |
| Layfield & Davis, Naibbe, Parisel, Rozanova | уже учтены у нас | — |
