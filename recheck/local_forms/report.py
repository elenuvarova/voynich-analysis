"""Generate a self-contained offline report for the December 14 analysis from its tables."""

import csv
import gzip
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/local-forms-2026-12-14"
NAMES = {"ZL": "ZL3b", "RF": "RF1b", "IT": "IT2a"}
BANDS = ("1-8", "1-1", "2-2", "3-4", "5-8", "9-20", "21-40", "41-80")
OPTIONS = {
    "main": "Основной расчёт · 1–8 слов",
    "clear": "Уверенные пробелы",
    "glyph": "Подсчёт в глифах",
    "rare": "Центр ≤ 2, соседи ≥ 5 в обучении",
    "single": "Один раз на странице",
    "within": "Одна строка",
    "across": "Разные строки",
    "unrestricted": "Без фиксации краёв",
}
KEYS = [
    "n",
    "left",
    "right",
    "null_l",
    "null_r",
    "informative",
    "excess",
    "excess_lo",
    "excess_hi",
    "direction",
    "direction_lo",
    "direction_hi",
]


def read(name):
    with (OUT / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fmt(v, k=2, signed=False):
    x = float(v)
    if abs(x) < 0.5 * 10**-k:
        x = 0
    return ("+" if x > 0 and signed else "") + f"{x:,.{k}f}".replace(",", " ").replace(
        ".", ","
    ).replace("-", "−")


def interval(row, key="", k=2):
    lo, hi = (key + "_lo", key + "_hi") if key else ("lo", "hi")
    return (
        fmt(row[key or "gain"], k, True)
        + "<br><small>["
        + fmt(row[lo], k, True)
        + " … "
        + fmt(row[hi], k, True)
        + "]</small>"
    )


def table(title, heads, rows):
    s = '<div class="scroll"><table><caption>' + escape(title) + "</caption><thead><tr>"
    s += (
        "".join('<th scope="col">' + escape(h) + "</th>" for h in heads)
        + "</tr></thead><tbody>"
    )
    for row in rows:
        s += '<tr><th scope="row">' + escape(row[0]) + "</th>"
        s += (
            "".join(
                '<td data-label="' + escape(h) + '">' + x + "</td>"
                for h, x in zip(heads[1:], row[1:], strict=True)
            )
            + "</tr>"
        )
    return s + "</tbody></table></div>"


def distance(b):
    a, z = b.split("-")
    return a if a == z else a + "–" + z


def plots():
    dat = {}
    for row in read("direction.csv"):
        if row["group"] not in ("AB", "A", "B"):
            continue
        choice = row["mode"] if row["band"] == "1-8" else row["band"]
        dat["|".join((row["reading"], row["group"], choice))] = {
            k: float(row[k]) for k in KEYS
        }
    opts = {**OPTIONS, **{b: "Расстояние · " + distance(b) for b in BANDS[1:]}}
    assert len(dat) == 9 * len(opts)
    options = "".join(
        '<option value="' + key + '">' + escape(v) + "</option>"
        for key, v in opts.items()
    )
    sims = {}
    for fn in ("calibration.csv", "calibration_extra.csv"):
        for r in read(fn):
            sims.setdefault(f"{100 * float(r['rate']):g}", {})[r["arm"]] = {
                k: float(r[k])
                for k in (
                    "direction",
                    "direction_lo",
                    "direction_hi",
                    "excess",
                    "draws",
                    "reps",
                )
            }
    assert len(sims) == 7
    rows = []
    for b in BANDS:
        r = dat["ZL|AB|" + ("main" if b == "1-8" else b)]
        rows.append(
            [
                distance(b),
                fmt(r["n"], 0),
                interval(r, "excess"),
                interval(r, "direction"),
            ]
        )
    tab = table(
        "ZL3b · Избыток на тысячу троек, интервалы 97,5%",
        ["Расстояние", "Троек", "Сходство", "Направление"],
        rows,
    )
    return dat, {
        "DATA": json.dumps(dat, separators=(",", ":")),
        "OPTIONS": options,
        "CAL": json.dumps(sims, separators=(",", ":")),
        "DISTANCE": tab,
    }


def main():
    stats, data = plots()
    check = json.loads((OUT / "refined_checks.json").read_text())
    data["PD"] = fmt(check["permutation_direction_two_sided"], 3)
    with gzip.open(OUT / "triples_ZL.csv.gz", "rt") as s:
        examples = {
            (r["pid"], r["line"], r["word"]): (r["X_left"], r["Y"], r["X_right"])
            for r in csv.DictReader(s)
            if r["d"] == "1"
        }
    assert examples["f1v", "10", "5"] == ("chody", "schody", "pol") and examples[
        "f86v5", "26", "4"
    ] == ("shoar", "pshody", "shody")
    p = {
        (r["reading"], r["measure"]): r
        for file in ("prediction", "vocabulary", "forward")
        for r in read(file + ".csv")
        if r["group"] == "AB"
    }
    data["MATCHED"] = table(
        "Прирост в битах на цель относительно прогноза по знакам",
        ["Чтение", "Целей", "Слева", "Справа", "Обе стороны", "Контроль страницы"],
        [
            [label, p[name, "left_gain"]["n"]]
            + [
                fmt(p[name, m]["gain"], 3, True)
                for m in ("left_gain", "right_gain", "both_gain", "page_gain")
            ]
            for name, label in NAMES.items()
        ],
    )
    labels = {
        "page_increment": "Вся история",
        "far_increment": "Без последних восьми",
        "recent_increment": "Дополнительный вес последних восьми",
    }
    chart = ""
    for name, label in NAMES.items():
        chart += (
            '<div class="bar"><strong>'
            + label
            + " · "
            + fmt(p[name, "page_increment"]["n"], 0)
            + "</strong><div>"
        )
        for k in list(labels)[:2]:
            gain = float(p[name, k]["gain"])
            assert 0 < gain < 0.07
            chart += f'<span><i style="width:{gain / 0.07 * 100:.3f}%"></i><b>{fmt(gain, 3, True)}</b></span>'
        chart += "</div></div>"
    data["HISTORY"] = chart
    data["FORWARD"] = table(
        "Прирост в битах на целевое слово, интервалы 95%",
        ["Подсказка", *NAMES.values()],
        [
            [title, *[interval(p[n, k], k=4) for n in NAMES]]
            for k, title in labels.items()
        ],
    )
    with (OUT / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as s:
        writer = csv.writer(s, delimiter=";")
        writer.writerow(
            [
                "Чтение",
                "Показатель",
                "Единица",
                "Количество",
                "Оценка",
                "Нижняя граница",
                "Верхняя граница",
                "Интервал",
            ]
        )
        for n, label in NAMES.items():
            r = stats[n + "|AB|main"]
            for k, title in (
                ("excess", "Сходство сверх контроля"),
                ("direction", "Перевес слева сверх контроля"),
            ):
                writer.writerow(
                    [
                        label,
                        title,
                        "на 1 000 троек",
                        int(r["n"]),
                        *[
                            fmt(r[k + s], 6).replace("−", "-")
                            for s in ("", "_lo", "_hi")
                        ],
                        "97,5%",
                    ]
                )
            for k, title in {
                "left_gain": "Прогноз слева",
                "right_gain": "Прогноз справа",
                "direct": "Разность прогноза слева и справа",
                "both_gain": "Обе стороны",
                "page_gain": "Контроль страницы",
                "local_over_page": "Обе стороны сверх контроля страницы",
                "recent": "Последние восемь сверх фона",
                "all_past": "Вся история сверх фона",
                "reference": "Словарь других листов сверх фона",
                **labels,
            }.items():
                row = p[n, k]
                writer.writerow(
                    [
                        label,
                        title
                        + (
                            " сверх словаря других листов"
                            if k in ("page_increment", "far_increment")
                            else ""
                        ),
                        "бит на цель",
                        row["n"],
                        *[
                            fmt(row[c], 6).replace("−", "-")
                            for c in ("gain", "lo", "hi")
                        ],
                        "95%",
                    ]
                )
    html = (HERE / "template.html").read_text()
    for k, v in data.items():
        html = html.replace("@@" + k + "@@", v)
    assert "@@" not in html and "NaN" not in html
    (OUT / "index.html").write_text(html)
    print("Report ready", len(stats), "comparisons,", len(html), "characters")


if __name__ == "__main__":
    main()
