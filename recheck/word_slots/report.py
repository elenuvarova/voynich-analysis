"""Generate offline report from the saved tables, without external libraries."""

import csv
import gzip
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/word-slots-2026-12-14"
READINGS = {"ZL": "ZL3b", "RF": "RF1b", "IT": "IT2a"}


def read(name):
    with (OUT / name).open() as s:
        return list(csv.DictReader(s))


def fmt(v, k=3):
    return f"{float(v):+.{k}f}".replace(".", ",").replace("-", "−")


def pct(v):
    return f"{float(v) * 100:.2f}%".replace(".", ",")


def table(title, heads, rows):
    s = '<div class="scroll"><table><caption>' + title + "</caption><thead><tr>"
    s += (
        "".join('<th scope="col">' + x + "</th>" for x in heads)
        + "</tr></thead><tbody>"
    )
    for row in rows:
        s += '<tr><th scope="row">' + escape(row[0]) + "</th>"
        s += (
            "".join(
                '<td data-label="' + h + '">' + escape(v) + "</td>"
                for h, v in zip(heads[1:], row[1:], strict=True)
            )
            + "</tr>"
        )
    return s + "</tbody></table></div>"


def embed(d):
    return json.dumps(
        d, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", "\\u003c")


LABELS = {
    "pos_gain": "Положение",
    "far": "Окружение",
    "aligned": "Профиль",
    "fixed": "Ручной шаблон",
    "joint": "Обе подсказки",
}
MAIN = {"pos_gain", "aligned", "fixed"}


def main():
    out = {}
    out["LEAD"] = (
        "Положение знака помогает восстановить его в новом слове. Модель с пропускаемыми ячейками немного улучшает оценку вероятности ответа даже с учётом окружающих знаков. По точности первого ответа её преимущество не подтверждается."
    )
    out["GAIN"] = "+0,0103"
    groups = {}
    for r in read("slots.csv"):
        key = r["reading"] + "-" + r["fold"]
        groups.setdefault(key, []).append([r["g0"], round(float(r["p0"]) * 100)])
    examples = {}
    seen = set()
    with gzip.open(OUT / "paths.csv.gz", "rt") as s:
        for r in csv.DictReader(s):
            k = r["reading"] + "-" + r["fold"]
            if (k, r["word"]) in seen:
                continue
            seen.add((k, r["word"]))
            assert (
                r["path"].replace("|", "") == r["word"] and r["path"].count("|") == 11
            )
            examples.setdefault(k, []).append(
                [
                    r["word"],
                    r["pid"],
                    int(r["line"]),
                    int(r["position"]),
                    r["path"],
                    round(float(r["mass"]), 6),
                    int(r["covered"]),
                ]
            )
    out.update(GROUPS=embed(groups), EXAMPLES=embed(examples))
    out["PATHS"] = (
        "В ZL3b медианная вероятность самого правдоподобного разбора составляет 47,3%. Только в 7,4% случаев она превышает 90%. Обычно одно написание можно разместить по ячейкам несколькими способами."
    )
    scores = {(r["reading"], r["subset"], r["contrast"]): r for r in read("scores.csv")}
    values = {}
    rows = []
    with (OUT / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as s:
        writer = csv.writer(s, delimiter=";")
        writer.writerow(
            [
                "Чтение",
                "Подсказка",
                "Слов",
                "Бит на пропуск",
                "Нижняя граница",
                "Верхняя граница",
                "Интервал",
                "Точность базы в %",
                "Точность с подсказкой в %",
            ]
        )
        for n, title in READINGS.items():
            for sub in ("all", "A", "B", "short", "long", "types"):
                key = n + "-" + sub
                values[key] = []
                for k, lab in LABELS.items():
                    r = scores[n, sub, k]
                    primary = sub == "all" and k in MAIN
                    v = [
                        float(r[field])
                        for field in (
                            "gain",
                            "lo" if primary else "lo95",
                            "hi" if primary else "hi95",
                        )
                    ]
                    values[key].append([*v, int(r["n"])])
                    if sub == "all":
                        writer.writerow(
                            [
                                title,
                                lab,
                                r["n"],
                                *[f"{x:.6f}".replace(".", ",") for x in v],
                                "98,33%" if primary else "95%",
                                *[
                                    f"{100 * float(r[z]):.3f}".replace(".", ",")
                                    for z in ("base_accuracy", "accuracy")
                                ],
                            ]
                        )
                        if n == "ZL":
                            rows.append(
                                [
                                    lab,
                                    fmt(v[0], 4),
                                    fmt(v[1], 4) + " … " + fmt(v[2], 4),
                                    pct(r["base_accuracy"]),
                                    pct(r["accuracy"]),
                                ]
                            )
    out["SCORES"] = embed(values)
    out["MAIN"] = table(
        "ZL3b · Все 2 660 слов",
        ["Подсказка", "Прирост", "Интервал", "Точность до", "Точность после"],
        rows,
    )
    out["COMPARE"] = (
        "Профиль прибавляет +0,0103 бита в ZL3b, +0,0082 в RF1b и +0,0092 в IT2a. При подсчёте каждого написания по одному разу в ZL3b остаётся +0,0104. Правильный знак в среднем получает немного больше вероятности. При этом доля первых верных ответов в ZL3b меняется с 67,24% до 67,11%."
    )
    cov = {
        (r["reading"], r["scope"]): r
        for r in read("coverage.csv")
        if r["unit"] == "tokens"
    }

    def coverage(row):
        return (
            row["fits"]
            + " из "
            + row["n"]
            + " · "
            + pct(int(row["fits"]) / int(row["n"]))
        )

    out["COV"] = table(
        "Доля употреблений по шаблону §10",
        ["Чтение", "Весь отбор по длине", "Только новые слова"],
        [
            [label, coverage(cov[n, "all"]), coverage(cov[n, "new"])]
            for n, label in READINGS.items()
        ],
    )
    modes = {
        "independent": "Независимые ячейки §10",
        "chain": "Ячейки цепочкой §10",
        "markov": "По предыдущему глифу",
        "full": "Генератор full",
    }
    syn = read("synthetic.csv")
    assert len(syn) == 32
    rows = [
        [
            "Рукопись ZL3b",
            *[fmt(scores["ZL", "all", k]["gain"], 4) for k in ("aligned", "fixed")],
        ]
    ]
    for mode, label in modes.items():
        t = [r for r in syn if r["mode"] == mode]
        assert len(t) == 8 and all(0 < int(r["n"]) <= 1500 for r in t)
        rows.append(
            [
                label,
                *[
                    fmt(sum(float(r[k]) for r in t) / 8, 4)
                    for k in ("aligned", "fixed")
                ],
            ]
        )
    out["SYN"] = table(
        "Выигрыш в битах на пропуск", ["Источник", "Профиль", "Ручной шаблон"], rows
    )
    out["ENDTITLE"] = "Порядок знаков предсказуем, число ячеек остаётся открытым"
    out["END"] = (
        "Пропускаемые позиции полезны как приближение. Сходный выигрыш есть и у генератора full, которому никто не задавал двенадцать ячеек. Полученный результат совместим с несколькими способами построения текста и ничего не говорит о значениях отдельных знаков."
    )
    html = (HERE / "template.html").read_text()
    for k, item in out.items():
        html = html.replace("@@" + k + "@@", item)
    assert "@@" not in html
    (OUT / "index.html").write_text(html)
    print(len(seen), "examples;", len(values), "panels")


if __name__ == "__main__":
    main()
