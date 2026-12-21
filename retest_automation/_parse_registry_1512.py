#!/usr/bin/env python3
"""XML-safe парсер реестра 15.12.26 (openpyxl не читает Yandex-формат).

Вывод: заголовки, число строк, первые строки, все колонки со статусами.
"""
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
P = ROOT / "Дефекты_Кроха_15_12_26.xlsx"


def col_of(ref):
    return re.match(r"([A-Z]+)", ref).group(1)


def load(z, sheet):
    root = ET.fromstring(z.read(sheet))
    rows = []
    for r in root.findall(".//" + NS + "row"):
        cells = {}
        for c in r.findall(NS + "c"):
            ref = c.get("r")
            t = c.get("t")
            v = c.find(NS + "v")
            is_el = c.find(NS + "is")
            if t == "s" and v is not None:
                val = SS[int(v.text)]
            elif t == "inlineStr" and is_el is not None:
                val = "".join(x.text or "" for x in is_el.iter(NS + "t"))
            else:
                val = v.text if v is not None else ""
            cells[col_of(ref)] = val
        rows.append((int(r.get("r")), cells))
    return rows


z = zipfile.ZipFile(P)
wbx = z.read("xl/workbook.xml").decode("utf-8")
print("sheets:", re.findall(r'name="([^"]+)"', wbx))

SS = []
root = ET.fromstring(z.read("xl/sharedStrings.xml"))
for si in root.findall(NS + "si"):
    SS.append("".join(t.text or "" for t in si.iter(NS + "t")))
print("sharedStrings:", len(SS))

rows = load(z, "xl/worksheets/sheet1.xml")
print("sheet1 rows:", len(rows))

# первые 4 строки целиком
for rn, cells in rows[:4]:
    print(rn, {k: str(v)[:50] for k, v in sorted(cells.items())})

# сохранить всё в JSON для дальнейшей работы
out = {str(rn): cells for rn, cells in rows}
Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\results"
     r"\registry_15_12_dump.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("dump -> results/registry_15_12_dump.json")
