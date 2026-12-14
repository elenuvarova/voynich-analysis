"""Generate self-contained interactive tables. No data needed outside the local output folder."""

import csv
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/line-process-2026-12-13"
NAMES = ("ZL", "RF", "IT")
GROUPS = ("AB", "A", "B")
DATA = {}


def read(name):
    return json.loads((OUT / f"{name}.json").read_text())


def num(v, k=3, signed=False):
    if abs(v) < 0.5 * 10**-k:
        v = 0.0
    prefix = "+" if signed and v > 0 else ""
    return prefix + f"{v:.{k}f}".replace(".", ",").replace("-", "−")


def integer(n):
    return f"{int(n):,}".replace(",", " ")


def table(title, heads, rows):
    cells = "".join(f'<th scope="col">{escape(h)}</th>' for h in heads)
    body = []
    for label, *v in rows:
        tds = "".join(
            f'<td data-label="{escape(h)}">{value}</td>'
            for h, value in zip(heads[1:], v, strict=True)
        )
        body.append(f'<tr><th scope="row">{escape(label)}</th>{tds}</tr>')
    return f'<div class="scroll"><table><caption>{escape(title)}</caption><thead><tr>{cells}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def write_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def add(name, task, data):
    if "summary" not in data:
        return
    for g, v in data["summary"].items():
        for key, z in v["stats"].items():
            DATA[name, g, task, key] = {
                "transcription": name,
                "group": g,
                "task": task,
                "measure": key,
                "n": v["n"],
                "pages": v["pages"],
                "bifolia": v["sheets"],
                **z,
                **{f"fold{i}": v["folds"].get(str(i), {}).get(key) for i in range(3)},
            }


def ingest():
    for name in NAMES:
        add(name, "joint", read("joint_" + name))
        for tag in ("forecast", "novel", "robust"):
            for task, data in read(tag + "_" + name).items():
                if isinstance(data, dict):
                    add(name, tag + "_" + task, data)
        for path in sorted(OUT.glob("exchange_" + name + "_*.json")):
            condition = path.stem.split("_", 2)[-1]
            for task, data in read(path.stem).items():
                add(name, condition + "_" + task, data)
    write_csv("all_measures.csv", list(DATA.values()))


def field(name, g, task, key):
    return DATA[name, g, task, key]


def avg(name, g, task, key):
    return field(name, g, task, key)["mean"]


def summary_rows():
    rows = []
    for name in NAMES:
        for g in GROUPS:

            def val(task, key, name=name, g=g):
                return avg(name, g, task, key)

            rows.append(
                {
                    "Чтение": name,
                    "Группа": g,
                    "Слов": field(name, g, "joint", "page")["n"],
                    "Строк": field(name, g, "forecast_line", "page")["n"],
                    "Без истории, % строк": 100 * val("forecast_line", "base"),
                    "С историей, % строк": 100 * val("forecast_line", "page"),
                    "Страница, бит на слово": val("joint", "page"),
                    "Стык, бит на слово": val("joint", "edge"),
                    "Вместе, бит на слово": val("joint", "joint"),
                    "Страница сверх стыка, бит на слово": val(
                        "joint", "page_over_edge"
                    ),
                    "Стык сверх страницы, бит на слово": val("joint", "edge_over_page"),
                    "Короткая память сверх страницы, бит на слово": val(
                        "joint", "window_gain"
                    ),
                    "Строка сверх памяти, бит на слово": val(
                        "joint", "line_after_windows"
                    ),
                    "Состав сверх расстояния, бит на выбор": val(
                        "main_bag", "specific"
                    ),
                    "Порядок, % верных с половиной за ничью": 100
                    * val("main_order", "edge_acc"),
                }
            )
    write_csv("summary.csv", rows)
    return rows


def panel(name, g):
    def score(key, task="joint", places=4, unit=1):
        stat = field(name, g, task, key)
        return num(
            stat["mean"] * unit, places, True
        ), f"{num(stat['lo'] * unit, places)} … {num(stat['hi'] * unit, places)}"

    title = {"AB": "A и B", "A": "Только A", "B": "Только B"}[g]
    tag = f"{name}-{g}"
    first = field(name, g, "joint", "page")
    head = f'<h3>{name} · {title}</h3><p class="note">{integer(first["n"])} внутренних слов, {first["pages"]} стр., {first["bifolia"]} двойных листов</p>'
    chart = ""
    for key, label in [
        ("page", "Предыдущие строки"),
        ("edge", "Стык слов"),
        ("joint", "Оба источника"),
    ]:
        v = avg(name, g, "joint", key)
        chart += f'<div class="bar"><strong>{label}</strong><div><span><i style="width:{v * 100 / 0.36:.4f}%"></i><b>{num(v, 4)}</b></span></div></div>'
    chart = f"<figure><h3>Выигрыш в битах на слово</h3>{chart}<figcaption>Длина полосы показывает прибавку к базовому прогнозу. Шкала одинакова для всех групп.</figcaption></figure>"
    headers = ["Что добавили", "Выигрыш", "Разброс по листам"]
    main = table(
        "Прогноз конкретного слова, бит на слово",
        headers,
        [
            [label, *score(key)]
            for key, label in [
                ("page", "История страницы"),
                ("edge", "Стык слов"),
                ("joint", "История и стык вместе"),
                ("page_over_edge", "История, если стык уже учтён"),
                ("edge_over_page", "Стык, если история уже учтена"),
                ("interaction", "Отклонение от суммы двух выигрышей"),
            ]
        ],
    )
    more = table(
        "Обновление памяти при чтении, бит на слово",
        headers,
        [
            [label, *score(key, places=5)]
            for key, label in [
                ("line_no_windows", "Текущая строка сверх всей страницы"),
                ("window_gain", "Последние 3, 8 и 20 слов сверх всей страницы"),
                ("line_after_windows", "Текущая строка сверх этих окон и страницы"),
            ]
        ],
    )
    swap = table(
        "Различение двух вариантов, бит на выбор",
        headers,
        [
            [label, *score(k, t)]
            for t, k, label in [
                ("main_bag", "bag_gain", "Состав строки сверх разметки"),
                ("main_bag", "distance_gain", "Расстояние сверх разметки"),
                ("main_bag", "specific", "Состав строки сверх расстояния"),
                (
                    "main_order",
                    "edge_bits",
                    "Стык при выборе порядка против равных шансов",
                ),
            ]
        ],
    )
    extra = table(
        "Сколько раз модель выбирает верный ответ, %",
        ["Задача", "Доля", "Разброс по листам"],
        [
            [label, score(k, t, 2, 100)[0].lstrip("+"), score(k, t, 2, 100)[1]]
            for t, k, label in [
                (
                    "forecast_line",
                    "base",
                    "В пятёрке есть слово строки без подсказки страницы",
                ),
                (
                    "forecast_line",
                    "page",
                    "В пятёрке есть слово строки с подсказкой страницы",
                ),
                ("main_order", "edge_acc", "Порядок, стык по одному знаку"),
                ("robust_glyph", "acc", "Порядок, стык по глифам"),
                ("main_order", "cross_acc", "Порядок, выученный на другой группе"),
                (
                    "robust_contrast",
                    "inner_acc",
                    "Сочетание знаков внутри строки, по страницам",
                ),
                (
                    "robust_contrast",
                    "cross_acc",
                    "Сочетание знаков на переносе, по страницам",
                ),
            ]
        ],
    )
    hidden = "" if tag == "ZL-AB" else " hidden"
    return f'<article data-panel="{tag}"{hidden}>{head}{chart}{main}<details><summary>Память, обмен словами и точность</summary>{more}{swap}{extra}</details></article>'


def examples(verification):
    out = []
    for key in ("Bright", "Bwrong"):
        d = verification["ZL"]["examples"][key]
        words = d["words"].copy()
        t = d["at"]
        label = f"Лист {d['page']}, строка {d['line']} в выборке"

        def show(ws, t=t):
            return " ".join(
                [
                    *(escape(w) for w in ws[:t]),
                    "<mark>" + escape(" ".join(ws[t : t + 2])) + "</mark>",
                    *(escape(w) for w in ws[t + 2 :]),
                ]
            )

        real = show(words)
        words[t], words[t + 1] = words[t + 1], words[t]
        alt = show(words)
        good = d["odds"] > 1
        factor = d["odds"] if good else 1 / d["odds"]
        choice = "рукописный порядок" if good else "вариант с перестановкой"
        out.append(
            f'<div class="example"><h3>{label}</h3><span>В рукописи</span><p>{real}</p><span>После обмена</span><p>{alt}</p><div>Модель предпочла {choice}. Его вес выше в {num(factor, 1)} раза.</div></div>'
        )
    return "".join(out)


def main():
    ingest()
    rows = summary_rows()
    v = read("verification")
    assert all(abs(info["difference_with_float_ties"]) < 1e-10 for info in v.values())
    assert v["ZL"]["top5"] == {"base": 1877, "page": 2008}
    assert num(avg("ZL", "AB", "joint", "joint"), 4) == "0,2545"
    assert all(
        field(n, "AB", "joint", "page_over_edge")["lo"] > 0
        and field(n, "AB", "joint", "edge_over_page")["lo"] > 0
        for n in NAMES
    )
    assert all(
        field(n, "AB", "main_bag", "specific")["lo"]
        < 0
        < field(n, "AB", "main_bag", "specific")["hi"]
        and field(n, "AB", "joint", "line_after_windows")["lo"]
        < 0
        < field(n, "AB", "joint", "line_after_windows")["hi"]
        for n in NAMES
    )
    selected = [
        (n, g)
        for n, g in ((n, g) for n in NAMES for g in GROUPS)
        if g == "AB" or n == "ZL"
    ]
    compact = table(
        "Переносимость результатов",
        [
            "Выборка",
            "Слов",
            "История и стык, бит/слово",
            "Строка сверх окон, бит/слово",
            "Верный порядок, %",
        ],
        [
            [
                f"{n} · {g}",
                integer(field(n, g, "joint", "page")["n"]),
                num(avg(n, g, "joint", "joint"), 4),
                num(avg(n, g, "joint", "line_after_windows"), 5, True),
                num(100 * avg(n, g, "main_order", "edge_acc"), 1),
            ]
            for n, g in selected
        ],
    )
    bars = "".join(panel(n, g) for n in NAMES for g in GROUPS)
    text = (HERE / "template.html").read_text()
    for k, data in [("COMPACT", compact), ("PANELS", bars), ("EXAMPLES", examples(v))]:
        assert text.count("[[" + k + "]]") == 1
        text = text.replace("[[" + k + "]]", data)
    assert "[[" not in text
    (OUT / "index.html").write_text(text)
    print(len(DATA), "metrics", len(rows), "groups and readings")


if __name__ == "__main__":
    main()
