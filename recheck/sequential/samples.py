"""Use the first four lines of the first qualifying A and B pages, without picking by results."""

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E
import score as S


def run():
    pp = E.corpus.load("ZL")
    examples = []
    sample = {}
    for f in range(3):
        part = [p for p in pp if p["fold"] == f]
        books = {mode: book for mode, rep, book in S.texts("ZL", f, part) if rep == 0}
        for mode in ("uniform", "bag", "roles", "selective"):
            with gzip.open(E.RAW / f"example-{mode}-ZL-{f}.json.gz", "rt") as stream:
                books[mode] = json.load(stream)
        for p in part:
            pid = p["pid"]
            sample[pid] = {mode: book[pid] for mode, book in books.items()}
            for text in sample[pid].values():
                assert list(map(len, text)) == list(map(len, p["lines"]))
    for g in "AB":
        p = next(q for q in pp if q["lang"] == g and len(q["lines"]) >= 4)
        pid = p["pid"]
        examples.append(
            {"pid": pid, "group": g, "rows": {k: v[:4] for k, v in sample[pid].items()}}
        )
    (E.OUT / "examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=1) + "\n"
    )
    for mode in ("full", "selective"):
        out = [
            "Синтетический текст · "
            + ("исходная модель" if mode == "full" else "с поправкой на знакомые формы")
            + " · ZL3b · первая генерация",
            "Сохранена разметка рукописи. Все слова выбраны генератором.",
        ]
        for p in pp:
            pid = p["pid"]
            out.append(f"\n[{pid} · {p['lang']}]")
            out.extend(" ".join(line) for line in sample[pid][mode])
        (E.OUT / f"sample_{mode}.txt").write_text("\n".join(out) + "\n")
    print(
        [x["pid"] for x in examples],
        len(pp),
        sum(len(l) for p in pp for l in p["lines"]),
    )


if __name__ == "__main__":
    run()
