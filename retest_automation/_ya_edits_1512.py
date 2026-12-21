#!/usr/bin/env python3
"""Правки колонки N для дефектов, сменивших вердикт 14–15.12.2026.

Выход: results/ya_edits_15.12.json — список {id, row?, N} для вставки
в документ Яндекс (колонка N — наша). E/M заказчика не трогаем.
"""
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
# локальная копия документа Яндекс (та, что писалась 11.12)
CANDIDATES = [
    ROOT / "Дефекты_Кроха_YA_11.12.2026.xlsx",
    ROOT / "Дефекты_Кроха_02.12.26.xlsx",
]
SWEEP = ROOT / "retest_automation" / "results" / "sweep_results.json"
OUT = ROOT / "retest_automation" / "results" / "ya_edits_15.12.json"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NOTES = {
    "PASS": "Не воспроизводится — Win11/Yandex 26.8",
    "FAIL": "Воспроизводится — Win11/Yandex 26.8",
    "BLOCKED": "Не проверено — нет данных/механики",
}
CHANGED = [13, 113, 147, 238, 242, 244]


def load_sheet(path):
    with zipfile.ZipFile(path) as z:
        try:
            ss = z.read("xl/sharedStrings.xml").decode("utf-8")
        except KeyError:
            ss = ""
        sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    shared = []
    if ss:
        for si in ET.fromstring(ss).findall(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    rows = {}
    for row in ET.fromstring(sheet).find(NS + "sheetData"):
        ref = row.get("r")
        vals = {}
        for c in row:
            col = re.match(r"[A-Z]+", c.get("r")).group()
            t, v, isel = c.get("t"), c.find(NS + "v"), c.find(NS + "is")
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr" and isel is not None:
                val = "".join(x.text or "" for x in isel.iter(NS + "t"))
            elif v is not None:
                val = v.text or ""
            else:
                val = ""
            vals[col] = val
        rows[ref] = vals
    return rows


def main():
    src = next((p for p in CANDIDATES if p.exists()), None)
    if not src:
        raise SystemExit("нет локальной копии документа Яндекс")
    sweep = {int(k): v for k, v in json.loads(SWEEP.read_text("utf-8")).items()}
    rows = load_sheet(src)

    edits, seen = [], set()
    for ref, vals in rows.items():
        a = (vals.get("A") or "").strip()
        if not (a and re.fullmatch(r"\d+", a)):
            continue
        i = int(a)
        if i not in CHANGED or i in seen:
            continue
        seen.add(i)
        row_no = int(re.sub(r"\D", "", ref))
        edits.append({
            "id": i,
            "row": row_no,
            "cell": "N%d" % row_no,
            "old": (vals.get("N") or "").strip(),
            "new": NOTES[sweep[i]["verdict"]],
            "verdict": sweep[i]["verdict"],
        })

    edits.sort(key=lambda e: e["id"])
    OUT.write_text(json.dumps(edits, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print("источник:", src.name)
    print("правок:", len(edits), "| ожидается:", len(CHANGED))
    for e in edits:
        print(f"  #{e['id']} {e['cell']}: {e['old'][:40]!r} -> {e['new']!r}")
    missing = sorted(set(CHANGED) - seen)
    if missing:
        print("НЕ НАЙДЕНЫ в документе:", missing)


if __name__ == "__main__":
    main()
