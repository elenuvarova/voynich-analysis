"""Rebuild the local, self-contained Russian report from the saved measurements."""

import csv
import json
from html import escape
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/heldout-codes-2026-12-13"
ARMS = {
    "ms": "Рукопись ZL",
    "fixed": "Одна форма",
    "blind": "Выбор по весам",
    "look03": "Оглядка, мало форм",
    "look": "Оглядка",
    "mis05": "Оглядка и ошибки 5%",
    "mis20": "Оглядка и ошибки 20%",
    "previous": "Копия предыдущего",
    "anywhere": "Копия из строки",
    "padding": "Вставка по ключу",
    "shblind": "Перемешано, по весам",
    "shlook": "Перемешано, оглядка",
}
READINGS = {
    "ZL": "ZL",
    "RF": "RF",
    "IT": "IT",
    "ZL_clear": "ZL · уверенные",
    "RF_clear": "RF · уверенные",
    "IT_clear": "IT · уверенные",
}
GROUPS = {"AB": "Вместе", "A": "Только A", "B": "Только B"}


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def num(v, d=2):
    if v is None:
        return "—"
    if abs(v) < 0.5 * 10**-d:
        v = 0
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def table(title, heads, rows):
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in heads)
    body = []
    for label, *cells in rows:
        tds = "".join(
            f'<td data-label="{escape(h)}">{s}</td>'
            for h, s in zip(heads[1:], cells, strict=True)
        )
        body.append(f'<tr><th scope="row">{escape(label)}</th>{tds}</tr>')
    return f'<div class="scroll"><table><caption>{escape(title)}</caption><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def comparison(averages):
    blocks = []
    for g, groups in averages.items():
        for source, a in groups.items():
            src = {"both": "обе основы", "F229": "F229", "F120": "F120"}[source]
            title = f"{GROUPS[g]} · {src}"

            def grid(cols, desc, a=a):
                return table(
                    desc,
                    ["Вариант", *[col[1] for col in cols]],
                    [
                        [name, *[num(a[k].get(key), d) for key, _, d in cols]]
                        for k, name in ARMS.items()
                    ],
                )

            density = grid(
                [
                    ("same", "Своя", 2),
                    ("other", "Другая", 2),
                    ("ratio", "Отношение", 2),
                    ("line_ratio", "В строке", 2),
                    ("mi", "Стык, бит", 3),
                    ("copies_per_1000", "Повторы", 2),
                ],
                "Похожие пары, стык и повторы",
            )
            excess = grid(
                [
                    ("difference", "Разность", 2),
                    ("rare", "Редкие", 3),
                    ("FF20", "От 20", 3),
                    ("FFscaled", "С поправкой", 3),
                    ("FF50", "Верхние 50%", 3),
                ],
                "Вклад в разность частот похожих пар",
            )
            vocab = grid(
                [
                    ("types", "Разных", 0),
                    ("hapax", "Единичные", 3),
                    ("h2", "h₂, бит", 3),
                    ("length", "Длина", 2),
                    ("across", "Перенос, бит", 3),
                    ("obs_expected", "Повторы / фон", 2),
                ],
                "Словарь, знаки и порядок",
            )
            hidden = "" if g == "AB" and source == "both" else " hidden"
            blocks.append(
                f'<article data-panel="{g}-{source}"{hidden}><h3>{title}</h3>{density}'
                f"<details><summary>Частые и редкие слова, словарь и переносы</summary>{excess}{vocab}</details></article>"
            )
    return "".join(blocks)


def bars(a):
    rows = []
    for key in ["ms", "blind", "look", "previous", "shlook"]:
        marks = "".join(
            f'<span><i style="width:{100 * a[key][field] / 22:.4f}%"></i><b>{num(a[key][field])}</b></span>'
            for field in ("same", "other")
        )
        rows.append(
            f'<div class="bar"><strong>{ARMS[key]}</strong><div>{marks}</div></div>'
        )
    return "".join(rows)


def example():
    if not (OUT / "F002.json").exists():
        return ""
    data = read("F002")
    original, *rep = data["runs"]
    assert len(rep) == 20
    count = sum(x["meets_thresholds"] for x in rep)

    def avg(key, d):
        return num(mean(x[key] for x in rep), d)

    ffs = [x["reported_measures"]["FF"] for x in rep]
    return f"""<aside class="box"><h3 style="margin-top:0">Отдельная проверка близкого результата F002</h3>
<p>В описательной части § 145 есть пример, у которого доля пар двух частых слов едва не дотянула до порога. Мы воспроизвели исходную запись с долей {num(original["reported_measures"]["FF"], 3)} при пороге {num(data["intervals"]["FF"][0], 3)}. В 20 дополнительных запусках с теми же параметрами доля менялась от {num(min(ffs), 3)} до {num(max(ffs), 3)}. Число запусков, прошедших все численные условия § 145, составило <strong>{count} из 20</strong>.</p>
<p style="margin-top:12px">Здесь абсолютные частоты похожих пар уже близки к рукописным — {avg("same", 2)} и {avg("other", 2)} на тысячу. При этом точных повторов всего {avg("copies_per_1000", 2)} на тысячу соседей, стык даёт {avg("mi", 3)} бита. С полным ключом верно прочитано {num(100 * mean(x["accuracy"] for x in rep), 1)}% слов.</p>
<p class="note" style="margin-top:12px">F002 выбран после просмотра 450 результатов. Использованы все частоты и родные страницы по § 145, h = 0,3, b = 0,5, окно 10 слов, m = 0,05. Эти запуски не входят в проверку на отложенных листах или в официальный итог § 145.</p></aside>"""


def main():
    bound = read("bound")
    assert bound["all_AB"] == 273 and num(bound["max_accuracy_mean"] * 100) == "99,38"
    assert [r["available"] for r in bound["cases"]] == [26, 25, 21, 16, 16, 15]
    summary = read("summary")
    avg = summary["averages"]
    a = avg["AB"]["both"]
    prediction = read("prediction")["results"]
    cc = read("conditional")["results"]
    context = read("repeat_context")
    assert all(r["together"] == 0 for r in summary["passed"].values())
    assert all(
        any(not v for k, v in c["checks"].items() if k != "mi")
        for c in summary["cells"]
    )
    assert len(summary["cells"]) == 198
    assert num(a["look"]["same"]) == "9,60" and num(a["ms"]["same"]) == "20,63"
    assert num(prediction["ZL"]["AB"]["predicted"], 1) == "307,3"
    rows = []
    for reading in READINGS:
        for group in GROUPS:
            p = prediction[reading][group]
            d = context[reading][group]
            f = cc[reading]["fixed"][group]
            free = cc[reading]["free"][group]
            for name in ("all", "qy"):
                suffix = "_qy" if name == "qy" else ""
                assert (
                    p["observed" + suffix]
                    == f[name]["observed"]
                    == free[name]["observed"]
                )
            assert abs(d["fixed_n"] - p["uniform"]) < 1e-8
            assert abs(p["observed_score"] - d["actual"]) < 1e-8
            assert abs(p["uniform_score"] - d["fixed"]) < 1e-8
            rows.append(
                {
                    "reading": reading,
                    "group": group,
                    **{k: v for k, v in p.items() if k != "parts"},
                    "uniform_free": d["permuted_n"],
                    "uniform_free_score": d["permuted"],
                    "random_previous_score": d["eligible"],
                    **{
                        f"conditional_{flag}_{k}": v
                        for flag in ("fixed", "free")
                        for k, v in cc[reading][flag][group]["all"].items()
                    },
                    "conditional_fixed_qy": f["qy"]["expected"],
                    "conditional_free_qy": free["qy"]["expected"],
                }
            )
    with (OUT / "repeats.csv").open("w", newline="", encoding="utf-8-sig") as file:
        w = csv.DictWriter(file, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def options(group):
        return "".join(f'<option value="{k}">{v}</option>' for k, v in group.items())

    def prep(name, g):
        p = prediction[name][g]
        c = cc[name]["fixed"][g]["all"]
        return [
            num(p["observed"], 0),
            num(p["uniform"], 1),
            num(p["predicted"], 1),
            num(c["expected"], 1),
            num(c["sd"], 1),
        ]

    def score(name, g):
        p = prediction[name][g]
        return [
            num(p["observed_score"], 3),
            num(p["uniform_score"], 3),
            num(p["predicted_score"], 3),
            num(cc[name]["fixed"][g]["all"]["expected_score"], 3),
        ]

    def breakdown(fn):
        return [[label, *fn(key, "AB")] for key, label in READINGS.items()] + [
            ["ZL · " + g, *fn("ZL", g)] for g in "AB"
        ]

    content = {
        "f002": example(),
        "numbers": table(
            "Сколько раз повторилось слово подряд",
            [
                "Чтение",
                "Факт",
                "Случайно",
                "Прогноз",
                "Стыки заданы",
                "σ при заданных стыках",
            ],
            breakdown(prep),
        ),
        "scores": table(
            "Насколько типичен стык у повторившихся слов, бит",
            ["Чтение", "Факт", "Случайно", "Прогноз", "Стыки заданы"],
            breakdown(score),
        ),
        "readback": table(
            "Точное чтение при полном ключе, %",
            [
                "Вариант",
                "Слова",
                "Целые строки",
                "Доля мест с текстом",
                "Верно на 100 мест",
            ],
            [
                [
                    ARMS[k],
                    *[
                        num(100 * a[k][f], 1)
                        for f in (
                            "accuracy",
                            "line_accuracy",
                            "payload",
                            "correct_per_slot",
                        )
                    ],
                ]
                for k in ("look", "mis05", "mis20", "previous", "anywhere", "padding")
            ],
        ),
        "bars": bars(a),
        "groups": options(GROUPS),
        "panels": comparison(avg),
        "pass": table(
            "Сколько из 12 сравнений попало в допуск",
            ["Вариант", "Своя", "Другая", "Повторы", "Повторы / фон", "Стык", "Все 11"],
            [
                [
                    ARMS[k],
                    *[
                        str(r[m])
                        for m in (
                            "same",
                            "other",
                            "copies_per_1000",
                            "obs_expected",
                            "mi",
                            "together",
                        )
                    ],
                ]
                for k, r in summary["passed"].items()
            ],
        ),
    }
    page = (HERE / "template.html").read_text()
    for key, value in content.items():
        assert page.count("[[" + key + "]]") == 1
        page = page.replace("[[" + key + "]]", value)
    assert "[[" not in page
    (OUT / "index.html").write_text(page)
    print("Report and repeat tables verified")


if __name__ == "__main__":
    main()
