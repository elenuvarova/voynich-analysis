"""Generate local tables and an offline report for the frozen December 14 run."""

import csv
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "data/alternations-2026-12-14"
LABELS = {
    "qo": "o- / qo-",
    "ch": "ch- / sh-",
    "kt": "k / t",
    "e": "e / ee",
    "i": "i / ii",
    "ao": "a / o",
    "lr": "-l / -r",
    "dy": "-y / -dy",
}


def read(name):
    with (OUT / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def fmt(v, k=2, signed=False):
    x = float(v)
    if abs(x) < 0.5 * 10**-k:
        x = 0
    return (
        (("+" if signed and x > 0 else "") + f"{x:.{k}f}")
        .replace(".", ",")
        .replace("-", "−")
    )


def table(heads, rows, title):
    header = "".join(f'<th scope="col">{escape(h)}</th>' for h in heads)
    body = []
    for row in rows:
        tds = "".join(
            f'<td data-label="{escape(h)}">{s}</td>'
            for h, s in zip(heads[1:], row[1:], strict=True)
        )
        body.append(f'<tr><th scope="row">{row[0]}</th>{tds}</tr>')
    return f'<div class="scroll"><table><caption>{title}</caption><thead><tr>{header}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def examples():
    cards = []
    for ex in json.loads((OUT / "examples.json").read_text()):
        text = []
        for j, (a, b, c) in zip(ex["j"], ex["text"]):
            text.append(
                f"<p>Строка {j}<br><code>{escape(a)} <mark>{escape(b)}</mark> <b>{escape(c)}</b></code></p>"
            )
        label = "Верный выбор" if ex["correct"] else "Ошибка"
        cards.append(
            f"<article><h3>{ex['pid']} · {label}</h3>{''.join(text)}</article>"
        )
    return "".join(cards)


def plot():
    out = []
    rows = {r["test"]: r for r in read("context_ZL.csv") if r["group"] == "AB"}
    for i, title in [
        (-2, "Два слова слева"),
        (-1, "Сразу слева"),
        (1, "Сразу справа"),
        (2, "Два слова справа"),
    ]:
        rr = rows["lag" + str(i)]
        val, lo, hi = [float(rr[k]) for k in ("pp", "lo", "hi")]
        out.append(
            f'<div class="effect"><span>{title}</span><div class="track" aria-hidden="true"><i style="left:{(lo + 10) * 4}%;width:{(hi - lo) * 4}%"></i><b style="left:{(val + 10) * 4}%"></b></div><div><strong>{fmt(val, 2, True)}</strong> <small>от {fmt(lo, 2, True)} до {fmt(hi, 2, True)}</small></div></div>'
        )
    return "".join(out)


def run():
    primary = read("primary.csv")
    direct = {r["rule"]: r for r in primary if r["effect"] == "direct"}
    beyond = {r["rule"]: r for r in primary if r["effect"] == "beyond"}
    assert {k for k, r in beyond.items() if r["passed"] == "True"} == {"ch"}
    assert {k for k, r in direct.items() if r["passed"] == "True"} == {"qo", "lr"}
    items = []
    for k, label in LABELS.items():
        v = beyond[k]
        items.append(
            [
                f"<code>{label}</code>",
                int(float(v["pairs"])),
                fmt(direct[k]["gain"], 4, True) if k in direct else "—",
                fmt(v["gain"], 4, True),
                fmt(v["both_lo"], 4, True) + " … " + fmt(v["both_hi"], 4, True),
            ]
        )
    main = table(
        ["Чередование", "Пар форм", "На стыке", "Сверх стыка", "Разброс сверх стыка"],
        items,
        "Выигрыш в битах на выбор, обе группы ZL",
    )
    detailed = {}
    csvrows = []
    for row in read("transfer.csv"):
        n, g, m, k = [row[t] for t in ("reading", "group", "mode", "rule")]
        if g not in ("AB", "A", "B", "matched", "bybase", "bychoice"):
            continue
        key = f"{n}-{g}-{m}"
        values = [
            int(row["bases"]),
            int(row["choices"]),
            *[round(100 * float(row[t]), 8) for t in ("acc0", "acc1", "acc2")],
            round(float(row["beyond"]), 9),
        ]
        detailed.setdefault(key, {})[k] = values
        csvrows.append([n, g, m, LABELS[k], *values])
    assert len(detailed) == 72 and all(len(x) == 8 for x in detailed.values())
    with (OUT / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "Чтение",
                "Группа или вес",
                "Условия",
                "Чередование",
                "Пар форм",
                "Сравнений",
                "Разметка, %",
                "Со стыком, %",
                "Оба соседа, %",
                "Сверх стыка, бит на выбор",
            ]
        )
        writer.writerows(csvrows)
    forward = [
        r for r in read("forward.csv") if r["subset"] == "AB" and r["model"] == "basic"
    ]
    forecasts = table(
        ["Чтение", "Слов", "Без начала", "С началом", "Бит на выбор"],
        [
            [
                r["reading"],
                r["n"],
                fmt(100 * float(r["acc0"])) + "%",
                fmt(100 * float(r["acc1"])) + "%",
                fmt(r["gain"], 4, True),
            ]
            for r in forward
        ],
        "Прогноз o- или qo- по уже прочитанному слову",
    )
    gen = {
        r["mode"] + r["measure"]: r
        for r in read("synthetic.csv")
        if r["reading"] == "ZL"
    }
    bars = []
    for k, title in [
        ("plain", "Прежняя модель"),
        ("plus", "С поправкой"),
        ("real", "Рукопись"),
    ]:
        x = float(gen[k + "first"]["mean"])
        bars.append(
            f'<div class="bar"><strong>{title}</strong><div><span><i style="width:{100 * x / 13:.3f}%"></i><b>{fmt(x, 2, True)}</b></span></div></div>'
        )
    template = (HERE / "template.html").read_text()
    for k, v in {
        "MAIN": main,
        "PLOT": plot(),
        "EXAMPLES": examples(),
        "BARS": "".join(bars),
        "FWD": forecasts,
        "JSON": json.dumps(
            {"rows": detailed, "rules": LABELS},
            ensure_ascii=False,
            separators=(",", ":"),
        ),
    }.items():
        marker = "[[" + k + "]]"
        assert template.count(marker) == 1
        template = template.replace(marker, v)
    (OUT / "index.html").write_text(template)
    print(len(detailed), "views", len(csvrows), "rows")


if __name__ == "__main__":
    run()
