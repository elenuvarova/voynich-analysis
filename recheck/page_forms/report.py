"""Generate the offline Russian report from the saved comparisons."""

import csv
import gzip
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/page-forms-2026-12-14"
NAMES = {"ZL": "ZL3b", "RF": "RF1b", "IT": "IT2a"}


def read(name):
    with (OUT / name).open() as s:
        return list(csv.DictReader(s))


def fmt(v, k=4, sign=True):
    return (
        format(float(v), ("+" if sign else "") + f".{k}f")
        .replace(".", ",")
        .replace("-", "−")
    )


def table(title, cols, rows):
    s = '<div class="scroll"><table><caption>' + title + "</caption><thead><tr>"
    s += (
        "".join('<th scope="col">' + x + "</th>" for x in cols) + "</tr></thead><tbody>"
    )
    for row in rows:
        s += '<tr><th scope="row">' + escape(row[0]) + "</th>"
        s += (
            "".join(
                '<td data-label="' + h + '">' + escape(v) + "</td>"
                for h, v in zip(cols[1:], row[1:], strict=True)
            )
            + "</tr>"
        )
    return s + "</tbody></table></div>"


def embed(data):
    return json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", "\\u003c")


def main():
    stats = {
        r["reading"] + "|" + r["subset"]: {
            k: float(r[k]) for k in ("gain", "lo", "hi", "pages", "sheets", "n")
        }
        for r in read("halves.csv")
        if r["scope"] == "sheet"
    }
    assert len(stats) == 30
    f = {
        (r["reading"], r["scope"]): r
        for r in read("followup.csv")
        if r["subset"] == "all"
    }
    mid = {
        (r["reading"], r["scope"]): r
        for r in read("interior.csv")
        if r["subset"] == "all"
    }
    art = {
        (r["reading"], r["feature"]): r
        for r in read("pictures.csv")
        if r["scope"] == "default"
    }
    with gzip.open(OUT / "cases_ZL.csv.gz", "rt") as s:
        cases = [
            {k: r[k] for k in ("pid", "position", "Y", "own", "other")}
            | {"gain": float(r["gain"])}
            for r in csv.DictReader(s)
            if r["active"] == "1"
        ]
    cases.sort(key=lambda r: -abs(r["gain"]))
    assert len(cases) == 504 and sum(r["gain"] > 0 for r in cases) == 262
    out = {"DATA": embed(stats), "CASES": embed(cases)}
    levels = ""
    for v, label in [
        ("common_own_other", "Своя страница"),
        ("common_sheet_other", "Другая страница того же двойного листа"),
    ]:
        x = float(f["ZL", v]["gain"])
        levels += f'<div class="bar"><strong>{label}</strong><div><span><i style="width:{x * 2000:.2f}%"></i><b>{fmt(x)}</b></span></div></div>'
    out["LEVELS"] = levels
    par = {
        "eligible_par": "До исключения своего абзаца",
        "paragraph": "После исключения",
        "paragraph_single": "После исключения, только единичные формы",
    }
    out["PAR"] = table(
        "Преимущество своей страницы в битах на слово",
        ["Условие", "Позиций ZL", *NAMES.values()],
        [
            [title, f["ZL", k]["n"], *[fmt(f[n, k]["gain"]) for n in NAMES]]
            for k, title in par.items()
        ],
    )
    modes = {
        "free": "Только число подсказок",
        "length": "Длина",
        "ends": "Первый и последний знаки",
        "interior": "Длина и оба края",
        "frequency": "Длина, края и частота",
    }
    out["INNER"] = table(
        "ZL3b · Настоящее распределение слов по страницам против перестановок",
        ["Что сохраняем", "Меняются позиции", "Бит на слово", "p"],
        [
            [
                v,
                mid["ZL", k]["active"],
                fmt(mid["ZL", k]["gain"]),
                fmt(mid["ZL", k]["p"], sign=False),
            ]
            for k, v in modes.items()
        ],
    )
    attrs = {
        "plant": "12 признаков растения",
        "style": "9 признаков манеры",
        "all": "Все 21 признак",
    }
    out["ART"] = table(
        "ZL3b · Связь между рисунками и прогнозом",
        ["Набор", "Пар с общим признаком", "Коэффициент", "p"],
        [
            [
                v,
                art["ZL", k]["shared"],
                fmt(art["ZL", k]["beta"]),
                fmt(art["ZL", k]["p"], sign=False),
            ]
            for k, v in attrs.items()
        ],
    )
    with (OUT / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as s:
        writer = csv.writer(s, delimiter=";")
        writer.writerow(
            [
                "Чтение",
                "Сравнение",
                "Единица",
                "Позиций или пар",
                "Оценка",
                "Нижняя граница",
                "Верхняя граница",
                "Интервал",
                "p",
            ]
        )
        for n, title in NAMES.items():

            def add(label, r, level, title=title):
                writer.writerow(
                    [
                        title,
                        label,
                        "бита на цель",
                        int(r["n"]),
                        *[
                            str(round(float(r[k]), 7)).replace(".", ",")
                            for k in ("gain", "lo", "hi")
                        ],
                        level,
                        r.get("p", "").replace(".", ","),
                    ]
                )

            add(
                "Своя страница против другой на том же двойном листе",
                stats[n + "|all"],
                "97,5%",
            )
            for k, v in {
                **par,
                "common_own_sheet": "Общий размер, своя против другой на том же листе",
                "common_own_other": "Общий размер, своя против другого двойного листа",
                "common_sheet_other": "Общий размер, тот же двойной лист против другого",
            }.items():
                add(v, f[n, k], "97,5%")
            for k, v in modes.items():
                add("При перестановке сохраняются · " + v, mid[n, k], "95%")
            for k, v in attrs.items():
                a = art[n, k]
                writer.writerow(
                    [
                        title,
                        v,
                        "бита на единицу Жаккара",
                        a["pairs"],
                        a["beta"].replace(".", ","),
                        "",
                        "",
                        "",
                        a["p"].replace(".", ","),
                    ]
                )
    page = (HERE / "template.html").read_text()
    for k, item in out.items():
        page = page.replace("@@" + k + "@@", item)
    assert "@@" not in page
    (OUT / "index.html").write_text(page)
    print(len(stats), "subsets", len(cases), "cases")


if __name__ == "__main__":
    main()
