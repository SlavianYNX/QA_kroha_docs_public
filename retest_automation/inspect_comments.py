#!/usr/bin/env python3
"""Чтение колонки L (Комментарий) реестра дефектов напрямую из XML."""
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def load(name):
    with zipfile.ZipFile(BASE / name) as z:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        sst = ["".join(t.text or "" for t in si.iter(NS + "t"))
               for si in root.findall(NS + "si")]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        out = {}
        for row in sheet.findall(".//" + NS + "row"):
            cells = {}
            for c in row.findall(NS + "c"):
                col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
                v = c.find(NS + "v")
                raw = "" if v is None else (v.text or "")
                if c.attrib.get("t") == "s" and raw:
                    raw = sst[int(raw)]
                elif c.attrib.get("t") == "inlineStr":
                    raw = "".join(t.text or "" for t in c.iter(NS + "t"))
                cells[col] = raw
            if cells.get("A", "").strip().isdigit():
                out[int(cells["A"])] = (int(row.attrib["r"]), cells)
        return out


for name in ("Дефекты_Кроха_23.11.26.xlsx",
             "Дефекты_Кроха_23.11.26_результаты.xlsx"):
    data = load(name)
    print("===", name, "| дефектов:", len(data))
    filled = [(n, v[1].get("L", "")) for n, v in sorted(data.items())
              if v[1].get("L", "").strip()]
    print("  комментариев заполнено:", len(filled))
    for n, txt in filled[:8]:
        print("   №", n, ":", txt[:180].replace("\n", " | "))
    for n in (4, 5, 108, 126, 219, 224):
        if n in data:
            r, cells = data[n]
            print(f"  №{n} строка {r}: L={cells.get('L','')[:100]!r}")
