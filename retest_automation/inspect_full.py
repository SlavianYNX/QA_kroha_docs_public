#!/usr/bin/env python3
"""Полный просмотр шапки и нескольких строк реестра (все колонки)."""
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def colnum(ref):
    letters = "".join(ch for ch in ref if ch.isalpha())
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def load(name):
    with zipfile.ZipFile(BASE / name) as z:
        sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        sst = ["".join(t.text or "" for t in si.iter(NS + "t"))
               for si in sst_root.findall(NS + "si")]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = {}
    for row in sheet.iter(NS + "row"):
        cells = {}
        for c in row.findall(NS + "c"):
            v = c.find(NS + "v")
            if c.attrib.get("t") == "inlineStr":
                val = "".join(t.text or "" for t in c.iter(NS + "t"))
            elif v is not None:
                val = v.text or ""
                if c.attrib.get("t") == "s" and val.isdigit():
                    val = sst[int(val)]
            else:
                val = ""
            cells[c.attrib.get("r", "")] = val
        rows[int(row.attrib["r"])] = cells
    return rows


rows = load("Дефекты_Кроха_23.11.26.xlsx")
hdr = rows[1]
print("ШАПКА (все колонки):")
for ref in sorted(hdr, key=colnum):
    print(f"  {ref}: {hdr[ref][:110]!r}")
print("\nМАКСИМАЛЬНАЯ КОЛОНКА:", max((colnum(r) for r in hdr), default=0))

for rnum in (2, 19, 25, 494):
    print(f"\nСТРОКА {rnum}:")
    for ref in sorted(rows[rnum], key=colnum):
        print(f"  {ref}: {rows[rnum][ref][:90]!r}")
