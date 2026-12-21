#!/usr/bin/env python3
"""Кросс-проверка вердиктов во всех документах ретеста."""
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
STATUS = {"PASS": "PASSED", "FAIL": "FAILED", "BLOCKED": "BLOCKED"}
BASELINE = {int(k): v["verdict"] for k, v in json.loads(
    (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}


def read_xlsx(path, sheet_name=None):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        sheets = [n for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(NS + "t"))
                      for si in root.findall(NS + "si")]
        out = {}
        for sh in sheets:
            if sheet_name and sh != sheet_name:
                continue
            raw = z.read(sh).decode("utf-8")
            p = "s:" if "<s:worksheet" in raw else ""
            root = ET.fromstring(raw)
            for row in root.iter(NS + "row"):
                cells = {}
                for c in row.findall(NS + "c"):
                    v = c.find(NS + "v")
                    col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
                    val = ""
                    if c.attrib.get("t") == "inlineStr":
                        val = "".join(t.text or "" for t in c.iter(NS + "t"))
                    elif v is not None:
                        val = v.text or ""
                        if c.attrib.get("t") == "s" and val.isdigit() and shared:
                            val = shared[int(val)]
                    cells[col] = val
                rnum = int(row.attrib["r"])
                if sh.endswith("sheet1.xml") or "Ретест" in path.name:
                    out[rnum] = cells
        return out


def compare(name, got, expected):
    bad = [(n, got.get(n), e) for n, e in expected.items() if got.get(n) != e]
    print(f"{name}: проверено {len(got)} | расхождений {len(bad)}", bad[:6] if bad else "")

# Старые реестры: A -> R (FAIL/PASS/BLOCKED)
for fname in ["Дефекты_Кроха_23.11.26.xlsx", "Дефекты_Кроха_23.11.26_результаты.xlsx",
              "Дефекты_Кроха_26_11_26.xlsx"]:
    rows = read_xlsx(BASE / fname, "xl/worksheets/sheet1.xml")
    got = {int(c["A"]): c.get("R", "") for r, c in rows.items()
           if r > 1 and c.get("A", "").strip().isdigit() and c.get("R", "").strip()}
    compare(fname, got, BASELINE)

# Сводный отчёт: открыть结构和 найти колонку с вердиктом
path = BASE / "Ретест_всех_багов.xlsx"
with zipfile.ZipFile(path) as z:
    print("\nРетест_всех_багов.xlsx parts:", [n for n in z.namelist()
                                        if "worksheets/sheet" in n])
    for sh in [n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]:
        raw = z.read(sh).decode("utf-8")
        print(" ", sh, "size", len(raw), "prefix_s", "<s:worksheet" in raw)

# Markdown отчёт: сверить цифры итогов
md = (BASE / "Отчёт_по_ретесту_всех_багов.md").read_text(encoding="utf-8")
counts = {v: sum(1 for x in BASELINE.values() if x == v)
          for v in ("PASS", "FAIL", "BLOCKED")}
print("\nБаза:", len(BASELINE), counts)
for label, needle in [("189", "189"), ("131", "131"), ("39", "39"), ("19", "19")]:
    print(f"  markdown содержит '{label}':", needle in md)
