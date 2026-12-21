#!/usr/bin/env python3
"""Сравнение реестров дефектов (XML-уровень, обходит битые стили openpyxl)."""
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def shared(z):
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(NS + "t"))
            for si in root.findall(NS + "si")]


def inspect(name):
    print("===", name)
    with zipfile.ZipFile(BASE / name) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = [(s.attrib.get("name"), s.attrib.get("sheetId"))
                  for s in wb.iter(NS + "sheet")]
        print("  листы:", sheets)
        sst = shared(z)
        print("  sharedStrings:", len(sst))
        for path in sorted(n for n in z.namelist()
                           if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")):
            root = ET.fromstring(z.read(path))
            rows = root.findall(".//" + NS + "row")
            print(f"  {path}: строк={len(rows)}")
            for row in rows[:3]:
                vals = []
                for c in row.findall(NS + "c"):
                    v = c.find(NS + "v")
                    raw = "" if v is None else (v.text or "")
                    if c.attrib.get("t") == "s" and raw:
                        raw = sst[int(raw)]
                    elif c.attrib.get("t") == "inlineStr":
                        raw = "".join(t.text or "" for t in c.iter(NS + "t"))
                    vals.append(str(raw)[:40])
                print("   ", row.attrib.get("r"), vals[:12])


for name in ("Дефекты_Кроха_23.11.26.xlsx",
             "Дефекты_Кроха_23.11.26_результаты.xlsx",
             "Дефекты_Кроха.xlsx"):
    try:
        inspect(name)
    except Exception as e:
        print("ОШИБКА", name, str(e)[:200])
