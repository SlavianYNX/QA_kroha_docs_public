#!/usr/bin/env python3
"""Диагностика reconcile: почему load_doc даёт 0 строк."""
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import detect_prefix, load_shared, parse_row, XLSX, SHEET  # noqa: E402

with zipfile.ZipFile(XLSX) as z:
    sheet = z.read(SHEET).decode("utf-8")
p = detect_prefix(sheet)
print("prefix:", repr(p), "sheet len:", len(sheet))
row_pat = re.compile(
    r"<" + p + r"row\b[^>]*\br=\"(\d+)\"[^>]*>(.*?)</" + p + r"row>", re.S)
rows = dict(row_pat.findall(sheet))
print("rows found:", len(rows))
with zipfile.ZipFile(XLSX) as z:
    shared = load_shared(z, p)
print("shared:", len(shared))
cnt = 0
for rn, body in rows.items():
    c = parse_row(body, shared, p)
    if c.get("A", "").isdigit():
        cnt += 1
        if cnt <= 5:
            print("id", c.get("A"), "M=", repr(c.get("M", "")),
                  "B=", c.get("B", "")[:30])
print("digit A rows:", cnt)
