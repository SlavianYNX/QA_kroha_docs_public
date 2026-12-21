#!/usr/bin/env python3
"""Что в колонке E «Окружение (Environment)» Яндекс-документа + её связь со статусом M."""
import re
import collections
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

X = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\Дефекты_Кроха_YA_11.12.2026.xlsx")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

with zipfile.ZipFile(X) as z:
    try:
        ss = z.read("xl/sharedStrings.xml").decode("utf-8")
    except KeyError:
        ss = ""
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")

shared = []
if ss:
    root = ET.fromstring(ss)
    for si in root.findall(NS + "si"):
        shared.append("".join(t.text or "" for t in si.iter(NS + "t")))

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


e_vals = []
rows_e = {}
for row in list(data)[1:]:
    cc = cells(row)
    a = cc.get("A", "").strip()
    if a and re.fullmatch(r"\d+", a):
        e = cc.get("E", "").strip()
        rows_e[int(a)] = e
        e_vals.append(e)

filled = {i: v for i, v in rows_e.items() if v}
print("rows:", len(rows_e), "| E filled:", len(filled), "| E empty:", len(rows_e) - len(filled))

# нормализуем и группируем
def norm(s):
    return re.sub(r"\s+", " ", s).strip()

groups = collections.Counter(norm(v) for v in filled.values())
print("\nunique E values:", len(groups))
for v, n in groups.most_common(15):
    print(f"  {n:4d}  {v[:160]!r}")

# пустые E — какие ID
empty = [i for i, v in sorted(rows_e.items()) if not v]
print("\nIDs with empty E:", empty[:60], "..." if len(empty) > 60 else "")

# примеры заполненных
print("\nsamples:")
for i in list(filled)[:6]:
    print(f"  #{i}: {norm(filled[i])[:200]!r}")
