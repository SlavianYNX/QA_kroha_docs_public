#!/usr/bin/env python3
"""Полные описания дефектов-пробелов (все колонки A..L) из реестра 02.12."""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import detect_prefix, load_shared, parse_row, XLSX, SHEET  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
RT = BASE / "retest_automation"
GAPS = json.loads((RT / "results" / "qa" / "coverage_gaps_02.12.json")
                  .read_text(encoding="utf-8"))
IDS = [g["id"] for g in GAPS["gaps"]]


def load_doc():
    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
        shared = load_shared(z, detect_prefix(sheet))
    p = detect_prefix(sheet)
    row_pat = re.compile(
        r"<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>(.*?)</' + p + r"row>", re.S)
    rows = dict(row_pat.findall(sheet))
    doc = {}
    for rn, body in rows.items():
        if rn == "1":
            continue
        c = parse_row(body, shared, p)
        if c.get("A", "").isdigit():
            doc[int(c["A"])] = c
    header = parse_row(rows["1"], shared, p)
    return doc, header


def main() -> int:
    doc, header = load_doc()
    print("HEADER:", {k: v for k, v in sorted(header.items())})
    for i in IDS:
        c = doc.get(i, {})
        print(f"\n===== #{i} =====")
        for col in sorted(c):
            if col in ("M", "R", "S", "T", "U", "V"):
                continue
            val = " ".join(str(c[col]).split())
            print(f"  {col}: {val}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
