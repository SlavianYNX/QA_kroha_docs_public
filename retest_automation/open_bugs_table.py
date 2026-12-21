#!/usr/bin/env python3
"""Короткая таблица открытых багов: номер, severity, priority, название."""
import json
import sys
from collections import Counter

from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

results = {int(k): v for k, v in json.loads(
    (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
defects = {d["num"]: d for d in json.loads(
    (OUT / "all_defects.json").read_text(encoding="utf-8"))}
fails = sorted(n for n, v in results.items() if v["verdict"] == "FAIL")
print("Severity:", Counter(defects[n]["severity"] for n in fails))
print("Priority:", Counter(defects[n]["priority"] for n in fails))
for n in fails:
    d = defects[n]
    print(f"{n}|{d['severity']}|{d['priority']}|{d['summary'].strip()}")
