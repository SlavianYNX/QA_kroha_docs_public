#!/usr/bin/env python3
"""Сверка статусов колонки M скачанного Яндекс-документа со sweep_results.json."""
import json
import re
import collections
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

X = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\Дефекты_Кроха_YA_11.12.2026.xlsx")
SWEEP = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\results\sweep_results.json")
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


doc = {}
for row in list(data)[1:]:
    cc = cells(row)
    a = cc.get("A", "").strip()
    if a and re.fullmatch(r"\d+", a):
        doc[int(a)] = {
            "M": cc.get("M", "").strip(),
            "R": cc.get("R", "").strip(),
            "S": cc.get("S", "").strip(),
            "L": cc.get("L", "").strip()[:60],
        }

sweep = {int(k): v for k, v in json.loads(SWEEP.read_text(encoding="utf-8")).items()}

print("doc ids:", len(doc), "| sweep ids:", len(sweep))
print("M distribution:", collections.Counter(v["M"] for v in doc.values()))
print("R distribution:", collections.Counter(v["R"] for v in doc.values() if v["R"]))

MAP = {"PASSED": "PASS", "FAILED": "FAIL", "BLOCKED": "BLOCKED", "NOT CHECKED": None}
agree = 0
conflicts = []
only_doc = []
for i in sorted(doc):
    m = doc[i]["M"]
    expected = MAP.get(m, m)
    if i not in sweep:
        only_doc.append((i, m))
        continue
    got = sweep[i]["verdict"]
    if expected == got:
        agree += 1
    else:
        conflicts.append((i, m, got))

print(f"\nagree={agree} conflicts={len(conflicts)} only_in_doc={len(only_doc)}")
print("\nconflicts (id, doc M, our sweep):")
for c in conflicts:
    print("  ", c)
if only_doc:
    print("\nonly in doc:", only_doc)

# какие колонки R–V реально заполнены
rv_filled = [i for i, v in doc.items() if any(v.get(k) for k in "RSTUV")]
print("\nrows with R–V filled:", len(rv_filled), sorted(rv_filled))
for i in sorted(rv_filled):
    print("  ", i, doc[i])
