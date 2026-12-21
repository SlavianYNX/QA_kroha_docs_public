#!/usr/bin/env python3
"""Разбор 19 BLOCKED-кейсов: причина и что нужно для разблокировки."""
import json
import sys

from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

results = {int(k): v for k, v in json.loads(
    (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
defects = {d["num"]: d for d in json.loads(
    (OUT / "all_defects.json").read_text(encoding="utf-8"))}

blocked = sorted(n for n, v in results.items() if v["verdict"] == "BLOCKED")
print("BLOCKED:", len(blocked), blocked)
for n in blocked:
    v = results[n]
    d = defects.get(n, {})
    print(f"\n#{n} [{v.get('group')}] {d.get('summary','')[:120]}")
    print(f"   факт: {v.get('fact','')[:400]}")
    print(f"   шаги: {d.get('steps','')[:300]}")
