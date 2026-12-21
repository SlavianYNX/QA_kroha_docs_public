#!/usr/bin/env python3
"""Анализ скачанного из Яндекс Документов реестра Дефекты_Кроха.xlsx."""
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

X = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\Дефекты_Кроха_YA_11.12.2026.xlsx")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

with zipfile.ZipFile(X) as z:
    wb = z.read("xl/workbook.xml").decode("utf-8")
    print("SHEETS:", re.findall(r'<sheet name="([^"]+)"', wb))
    try:
        ss = z.read("xl/sharedStrings.xml").decode("utf-8")
    except KeyError:
        ss = ""
    sheet_names = [n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n)]
    print("worksheet files:", sheet_names)
    shared = []
    if ss:
        root = ET.fromstring(ss)
        for si in root.findall(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")

root = ET.fromstring(sheet)
data = root.find(NS + "sheetData")


def cells(row):
    out = {}
    for c in row:
        ref = c.get("r")
        col = re.match(r"[A-Z]+", ref).group()
        t = c.get("t")
        v = c.find(NS + "v")
        isel = c.find(NS + "is")
        if t == "s" and v is not None:
            val = shared[int(v.text)]
        elif t == "inlineStr" and isel is not None:
            val = "".join(x.text or "" for x in isel.iter(NS + "t"))
        elif v is not None:
            val = v.text or ""
        else:
            val = ""
        out[col] = val
    return out


rows = list(data)
print("row elements:", len(rows))
hdr = cells(rows[0])
cols = sorted(hdr, key=lambda c: (len(c), c))
print("\nHEADER:")
for c in cols:
    print(f"  {c} = {hdr[c][:70]!r}")

print("\nfirst data rows:")
for row in rows[1:6]:
    cc = cells(row)
    rid = row.get("r")
    print(f"  r{rid}: A={cc.get('A','')!r} B={cc.get('B','')[:50]!r} M={cc.get('M','')[:30]!r}")

# count populated rows by column A
ids = []
for row in rows[1:]:
    cc = cells(row)
    a = cc.get("A", "").strip()
    if a and re.fullmatch(r"\d+", a):
        ids.append(int(a))
print("\nID count:", len(ids), "min/max:", (min(ids), max(ids)) if ids else None)
missing = [i for i in range(min(ids), max(ids) + 1) if i not in set(ids)] if ids else []
print("missing ids:", missing[:40])
