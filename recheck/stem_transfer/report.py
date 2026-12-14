"""Generate offline report from the saved tables, without external libraries."""

import csv
import gzip
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/stem-transfer-2026-12-14"
TASKS = {"L1": "Начало · 1", "L2": "Начало · 2", "R1": "Конец · 1", "R2": "Конец · 2"}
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


def main():
    choices = [r for r in read("scores.csv") if r["unit"] == "glyph"]
    data = {
        "|".join(r[k] for k in ("reading", "subset", "task")): {
            k: float(r[k]) for k in ["gain", "n", "lo", "hi", "lo95", "hi95"]
        }
        for r in choices
    }
    with gzip.open(OUT / "examples.csv.gz", "rt") as s:
        cases = [
            {
                k: (
                    int(r[k])
                    if k in ["sim_both", "sim_full", "possibilities"]
                    else r[k]
                )
                for k in ["pid", "line", "position", "left", "right", "stem", "word", "aY", "bX", "bY", "sim_both", "sim_full", "possibilities"]
            }
            for r in csv.DictReader(s)
            if r["reading"] == "ZL" and r["cut"] == "1+1" and r["full"] == "1"
        ]
    assert len(cases) == 278 and len({r["stem"] for r in cases}) == 92
    out = {"STATS": embed(data), "CASES": embed(cases), "TASKS": embed(TASKS)}
    rows = []
    with (OUT / "results.csv").open("w", encoding="utf-8-sig", newline="") as s:
        writer = csv.writer(s, delimiter=";")
        writer.writerow(
            [
                "Чтение",
                "Пропуск в глифах",
                "Позиций",
                "Разных основ",
                "Примеров с поддержкой от 5 основ",
                "Бит на цель",
                "Нижняя 98,75%",
                "Верхняя 98,75%",
                "Точность базы",
                "Точность с аналогиями",
            ]
        )
        for name, label in READINGS.items():
            for task, title in TASKS.items():
                r = next(
                    r
                    for r in choices
                    if r["subset"] == "all"
                    and r["reading"] == name
                    and r["task"] == task
                )
                writer.writerow(
                    [
                        label,
                        title,
                        r["n"],
                        r["stems"],
                        r["support5"],
                        *[
                            f"{float(r[k]):.6f}".replace(".", ",")
                            for k in ("gain", "lo", "hi", "base_accuracy", "accuracy")
                        ],
                    ]
                )
                if name == "ZL":
                    rows.append(
                        [
                            title,
                            r["n"],
                            pct(r["base_accuracy"]),
                            pct(r["accuracy"]),
                            r["wins"],
                            r["losses"],
                        ]
                    )
    out["ACCURACY"] = table(
        "ZL3b · Точность первого ответа",
        ["Пропуск", "Позиций", "База", "С аналогиями", "Исправлено", "Испорчено"],
        rows,
    )
    rows = []
    for name, label in READINGS.items():
        r = next(
            r
            for r in read("rectangles.csv")
            if r["reading"] == name
            and r["cut"] == "1+1"
            and r["comparison"] == "both_full"
            and r["support"] == "20"
        )
        rows.append(
            [
                label,
                r["hits"] + " из " + r["n"],
                pct(r["actual"]),
                pct(r["generator"]),
                fmt(100 * float(r["lo"]), 1) + " … " + fmt(100 * float(r["hi"]), 1),
            ]
        )
    out["CORNERS"] = table(
        "Сопоставимые позиции · Интервалы разности в процентных пунктах",
        ["Чтение", "Третий угол", "Текст", "Генератор", "Интервал 95%"],
        rows,
    )
    out["GEN"] = table(
        "Выигрыш в битах на цель · ZL3b",
        ["Пропуск", "Рукопись", "Среднее full", "Центральные 95% full"],
        [
            [
                TASKS[r["task"]],
                fmt(r["gain"]),
                fmt(r["gen_gain"]),
                fmt(r["gen_lo"]) + " … " + fmt(r["gen_hi"]),
            ]
            for r in sorted(read("comparison.csv"), key=lambda r: r["task"])
        ],
    )
    html = (HERE / "template.html").read_text()
    for k, v in out.items():
        html = html.replace("@@" + k + "@@", v)
    assert "@@" not in html
    (OUT / "index.html").write_text(html)
    print(len(cases), "examples")


if __name__ == "__main__":
    main()
