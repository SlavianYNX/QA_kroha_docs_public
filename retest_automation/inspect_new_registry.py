#!/usr/bin/env python3
"""Осмотр нового реестра Дефекты_Кроха_26_11_26.xlsx."""
import sys
import zipfile
from pathlib import Path

import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PATH = Path("D:/ПРОЕКТЫ_АКАТОСФЕРА/Кроха/Дефекты_Кроха_26_11_26.xlsx")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

try:
    from openpyxl import load_workbook
    wb = load_workbook(PATH, read_only=True)
    print("openpyxl sheets:", wb.sheetnames)
    for ws in wb.worksheets:
        print(" ", ws.title, ws.max_row, ws.max_column)
        for row in ws.iter_rows(min_row=1, max_row=min(4, ws.max_row), values_only=True):
            print("   ", [str(v)[:40] if v is not None else "" for v in row[:24]])
    wb.close()
except Exception as e:
    print("openpyxl error:", type(e).__name__, str(e)[:200])

with zipfile.ZipFile(PATH) as z:
    names = z.namelist()
    print("xml parts:", [n for n in names if "worksheets/" in n or "sharedStrings" in n])
    for n in [n for n in names if n.startswith("xl/worksheets/sheet")]:
        raw = z.read(n).decode("utf-8", errors="replace")
        print(n, "prefix s:", "<s:worksheet" in raw, "size:", len(raw))
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        sst = ["".join(t.text or "" for t in si.iter(NS + "t"))
               for si in root.findall(NS + "si")]
        print("  sharedStrings:", len(sst))
        print("  first 24:", sst[:24])
        sheet = ET.fromstring(raw)
        rows = sheet.findall(".//" + NS + "row")
        print("  rows:", len(rows))
        for row in rows[:4]:
            cells = {}
            for c in row.findall(NS + "c"):
                v = c.find(NS + "v")
                col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
                val = v.text or "" if v is not None else ""
                if c.attrib.get("t") == "s" and val.isdigit():
                    val = sst[int(val)]
                cells[col] = val
            print("   row", row.attrib.get("r"), {k: str(v)[:50] for k, v in cells.items()})
