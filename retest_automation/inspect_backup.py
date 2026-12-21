#!/usr/bin/env python3
"""Структура исходного (до записи) реестра из бэкапа."""
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def colnum(ref):
    n = 0
    for ch in ref:
        if ch.isalpha():
            n = n * 26 + ord(ch) - 64
    return n


name = "Дефекты_Кроха_23.11.26.bak_25.11.26.xlsx"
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

hdr = rows[1]
print("ШАПКА БЭКАПА:")
for ref in sorted(hdr, key=colnum):
    if hdr[ref]:
        print(f"  {ref}: {hdr[ref][:110]!r}")

for rnum in (2, 19, 25, 494):
    print(f"\nСТРОКА {rnum}:")
    for ref in sorted(rows[rnum], key=colnum):
        print(f"  {ref}: {rows[rnum][ref][:90]!r}")

print("\nЗНАЧЕНИЯ КОЛОНКИ M (все строки):")
cnt = Counter()
samples = []
for rnum, cells in sorted(rows.items()):
    if rnum == 1 or not cells.get(f"M{rnum}", "").strip():
        continue
    val = cells[f"M{rnum}"]
    cnt[val[:60]] += 1
    if len(samples) < 12:
        samples.append((rnum, cells.get(f"A{rnum}", ""), val[:60]))
for rnum, num, val in samples:
    print(f"  строка {rnum}, №{num}: {val!r}")
print("  распределение:", cnt.most_common(10))

print("\nЗАПОЛНЕННОСТЬ КОЛОНОК (кроме A-L):")
for col in "MNOPQRSTUVWXYZ":
    filled = sum(1 for r, c in rows.items() if r > 1 and c.get(f"{col}{r}", "").strip())
    if filled:
        print(f"  {col}: {filled}")
