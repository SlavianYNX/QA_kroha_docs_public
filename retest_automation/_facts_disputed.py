#!/usr/bin/env python3
"""Полные факты по спорным ID из отчёта 17.12."""
import json
from pathlib import Path

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
sw = json.loads((ROOT / "retest_automation" / "results" / "sweep_results.json").read_text(encoding="utf-8"))
results = sw.get("results", sw)

IDS = [5, 56, 198, 205, 206, 210, 211, 216, 242, 243, 4, 169, 14, 85, 219, 221, 234, 8, 24, 233, 241, 104, 115, 196, 197, 202, 61, 40, 48, 11, 12]
for n in IDS:
    r = results.get(str(n)) or results.get(n)
    if not r:
        print("#%d — нет записи" % n)
        continue
    print("=" * 100)
    print("#%s verdict=%s group=%s date=%s shot=%s" % (
        n, r.get("verdict"), r.get("group"), r.get("date"), r.get("shot")))
    print("FACT: %s" % r.get("fact"))
    if r.get("expected"):
        print("EXPECTED: %s" % r.get("expected"))
