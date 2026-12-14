"""Rebuild the local report, primary results and examples from saved tables. Standard library only."""

import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/sequential-2026-12-14"
LABELS = {
    "order": "Исходный порядок двух слов, %",
    "inner": "Верный стык внутри строки, %",
    "gap": "Разница внутри и через перенос, п. п.",
    "seen": "Уже встречались в прошлых строках, %",
    "unknown": "Не встречались на обучающих листах, %",
    "gain": "Прибавка попаданий из пяти, п. п.",
    "rep1": "Одинаковые соседи на 1 000 пар",
    "step": "Повтор через слово минус соседний на 1 000",
    "near1": "Соседи в одной правке на 1 000 пар",
    "anynear": "Пары в одной правке на странице на 1 000",
    "cross": "Верный стык через перенос, %",
    "basehit": "Попадания из пяти без истории, %",
    "pagehit": "Попадания из пяти с историей, %",
    "rep2": "Повторы через слово на 1 000 пар",
    "near2": "Одна правка через слово на 1 000 пар",
    "core_near1": "Одна правка внутри без краёв на 1 000",
    "last_m": "Строки, оканчивающиеся на m, %",
    "types": "Разных форм на странице на 100 слов",
}
MODES = {
    "full": [
        "Свободная генерация",
        "Модель пишет с пустой страницы. Во всех позициях действует одно правило выбора слова. При переносе сбрасывается только влияние последнего знака.",
    ],
    "static": [
        "Без памяти страницы",
        "Остаются посимвольная цепочка, частоты на обучающих листах и правило стыка. Их веса перенормированы.",
    ],
    "neutral": [
        "Без правила стыка",
        "Знак в конце предыдущего слова не влияет на выбор начала следующего. Память страницы сохранена.",
    ],
    "carry": [
        "Стык через перенос",
        "Стык действует даже между строками. Память сбрасывается при переходе к новой странице.",
    ],
    "edges": [
        "Заданы края строк",
        "Условная проверка. Первое и последнее слова каждой строки взяты из оригинала. Стыки через перенос при этом известны заранее.",
    ],
    "roles": [
        "Отдельный выбор краёв",
        "Дополнительная свободная генерация. Крайние слова берутся из списков по позиции на других листах той же группы.",
    ],
    "uniform": [
        "Задан набор, случайный порядок",
        "Условная проверка. Сохраняются края строк и точный запас внутренних слов страницы. Каждое оставшееся вхождение равновероятно. Число незнакомых слов и сходство по всей странице заданы.",
    ],
    "bag": [
        "Задан набор, порядок по стыкам",
        "Условная проверка. Заданы края и запас внутренних слов страницы. Выбор без возвращения учитывает стык слева и, на последнем внутреннем месте, стык с правым краем. Число незнакомых слов и сходство по всей странице заданы.",
    ],
    "selective": [
        "Избирательное копирование",
        "Дополнительная свободная генерация. При точном копировании предпочтение отдано словам из обучающего словаря. Вес предпочтения получен на других листах.",
    ],
}


def read(name):
    return json.loads((OUT / name).read_text())


def num(v, k=2):
    if abs(v) < 0.5 * 10 ** (-k):
        v = 0.0
    return f"{v:.{k}f}".replace(".", ",").replace("-", "−")


def bar(title, vals, limit, unit="", digits=1):
    items = "".join(
        f'<span><i style="width:{100 * v / limit:.4f}%"></i><b>{num(v, digits)}{unit}</b></span>'
        for v in vals
    )
    return f'<div class="bar"><strong>{escape(title)}</strong><div>{items}</div></div>'


def comparison(data):
    primary = data["ZL"]["AB"]["full"]
    headers = [
        "Показатель",
        "Рукопись",
        "Модель",
        "Разница",
        "Разброс разницы¹",
        "Устойчиво²",
    ]
    rows = []
    for k in list(LABELS)[:10]:
        val = primary["v"][k]
        a, b, _, _, lo, hi, ok = val
        entries = [
            num(a),
            num(b),
            num(a - b),
            num(lo) + " … " + num(hi),
            "Да" if ok else "—",
        ]
        cells = "".join(
            f'<td data-label="{h}">{s}</td>' for h, s in zip(headers[1:], entries)
        )
        rows.append(
            f'<tr class="{"hit" if ok else ""}"><th scope="row">{LABELS[k]}</th>{cells}</tr>'
        )
    heads = "".join(f'<th scope="col">{s}</th>' for s in headers)
    return "<thead><tr>" + heads + "</tr></thead><tbody>" + "".join(rows) + "</tbody>"


def run():
    data = defaultdict(lambda: defaultdict(dict))
    source = []
    for name in ("results.csv", "explore.csv", "selective.csv"):
        with (OUT / name).open() as stream:
            for r in csv.DictReader(stream):
                if r["group"] not in ("AB", "A", "B") or r["measure"] not in LABELS:
                    continue
                entry = data[r["reading"]][r["group"]].setdefault(
                    r["mode"], {"books": int(r["books"]), "v": {}}
                )
                v = [
                    float(r[k]) if r.get(k) else None
                    for k in ("real", "model", "low", "high", "dlo", "dhi")
                ]
                v.append(r.get("robust") == "True")
                entry["v"][r["measure"]] = v
                source.append(
                    [
                        r["reading"],
                        r["group"],
                        MODES[r["mode"]][0],
                        int(r["books"]),
                        LABELS[r["measure"]],
                        *v[:4],
                        v[0] - v[1],
                        v[4],
                        v[5],
                    ]
                )
    with (OUT / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "Чтение",
                "Группа",
                "Условия",
                "Книг",
                "Мера",
                "Рукопись",
                "Модель",
                "Модель 2,5%",
                "Модель 97,5%",
                "Разница",
                "Разница 0,25%",
                "Разница 99,75%",
            ]
        )
        writer.writerows(source)
    d = data["ZL"]["AB"]
    assert sum(a[-1] for a in d["full"]["v"].values()) == 6
    assert len(source) == (9 + 5 + 5) * 3 * len(LABELS)
    transition = "".join(
        bar(label, d[m]["v"]["order"][:2], 80, "%", 1)
        for label, m in [
            ("Обычная модель", "full"),
            ("Без стыка", "neutral"),
            ("При заданном словаре страницы и краях", "bag"),
        ]
    )
    near = "".join(
        bar(label, d[m]["v"]["near1"][:2], 30, "", 1)
        for label, m in [
            ("Обычная модель", "full"),
            ("Заданы края строк", "edges"),
            ("Заданы края и набор слов", "bag"),
        ]
    )
    copyrows = []
    for name in data:
        stats = read(f"familiar_{name}.json")
        v = stats["totals"]["AB"]
        gain = stats["summary"]["AB"]["stats"]["soft_gain"]["mean"]
        cells = "".join(
            f'<td data-label="{label}">{value}</td>'
            for label, value in zip(
                ["Наблюдалось", "До поправки", "После поправки", "Бит на слово"],
                [
                    int(v["actual"]),
                    num(v["base"], 1),
                    num(v["partial"], 1),
                    num(gain, 4),
                ],
            )
        )
        copyrows.append(f'<tr><th scope="row">{name}</th>{cells}</tr>')
    embed = {
        "data": data,
        "labels": LABELS,
        "modes": MODES,
        "examples": read("examples.json"),
    }
    sections = {
        "ORDER": transition,
        "NEAR": near,
        "COPY": "".join(copyrows),
        "PRIMARY": comparison(data),
        "EMBED": json.dumps(embed, ensure_ascii=False, separators=(",", ":")).replace(
            "</", "<\\/"
        ),
    }
    html = (HERE / "template.html").read_text()
    for k, v in sections.items():
        marker = "[[" + k + "]]"
        assert html.count(marker) == 1
        html = html.replace(marker, v)
    (OUT / "index.html").write_text(html)
    print(len(source), "table entries", len(html.encode()), "bytes")


if __name__ == "__main__":
    run()
