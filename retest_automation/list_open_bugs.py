#!/usr/bin/env python3
"""Список открытых (FAIL) дефектов с названиями и краткими фактами."""
import json
import sys

from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

results = {int(k): v for k, v in json.loads(
    (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
defects = {d["num"]: d for d in json.loads(
    (OUT / "all_defects.json").read_text(encoding="utf-8"))}

fails = sorted(n for n, v in results.items() if v["verdict"] == "FAIL")
print("ОТКРЫТЫЕ (FAIL):", len(fails))
print("ключи дефекта:", list(defects[fails[0]].keys()))
for n in fails:
    d = defects.get(n, {})
    v = results[n]
    print(f"#{n:>3} | {d.get('summary', '')[:110]} | {v['fact'][:100]}")
