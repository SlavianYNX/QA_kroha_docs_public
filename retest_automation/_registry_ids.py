#!/usr/bin/env python3
"""Диапазоны ID в реестрах 30.11.26 и 02.12.26 (только чтение)."""
import re
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]

ROW = re.compile(r'<(?:\w+:)?row\b[^>]*\br="(\d+)"[^>]*>(.*?)</(?:\w+:)?row>', re.S)
CELL_A = re.compile(r'<(?:\w+:)?c\b[^>]*\br="A(\d+)"[^>]*>(.*?)</(?:\w+:)?c>', re.S)
T = re.compile(r'<(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>', re.S)
V = re.compile(r'<(?:\w+:)?v>(.*?)</(?:\w+:)?v>', re.S)


def ids_of(name):
    with zipfile.ZipFile(BASE / name) as z:
        s = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "replace")
    ids = set()
    for m in ROW.finditer(s):
        rn, body = m.group(1), m.group(2)
        a = CELL_A.search(body)
        if not a:
            continue
        t = T.search(a.group(2))
        v = V.search(a.group(2))
        val = (t or v).group(1) if (t or v) else ""
        if val.strip().isdigit():
            ids.add(int(val.strip()))
    return sorted(ids)


for name in ("Дефекты_Кроха_30.11.26.xlsx", "Дефекты_Кроха_02.12.26.xlsx"):
    ids = ids_of(name)
    print(f"{name}: count={len(ids)} min={ids[0]} max={ids[-1]}")
    print("  >=229:", [i for i in ids if i >= 229])
    missing = [i for i in range(1, ids[-1] + 1) if i not in ids]
    print("  пропуски в 1..max:", missing)
