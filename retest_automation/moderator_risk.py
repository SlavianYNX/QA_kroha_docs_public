#!/usr/bin/env python3
"""Какие дефекты связаны с ролью модератора и статусом модерации."""
import json
import sys

from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

results = {int(k): v for k, v in json.loads(
    (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
defects = json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))

print("=== упоминания 'модератор' в summary/preconditions ===")
for d in defects:
    text = (d.get("summary", "") + " " + d.get("preconditions", "")).lower()
    if "модератор" in text or "на проверке" in text or "на модерац" in text:
        n = d["num"]
        v = results.get(n, {}).get("verdict", "НЕ ПРОВЕРЕНО")
        print(f"#{n:<4} {v:<14} {d['summary'][:110]}")

print("\n=== вердикты кейсов, чувствительных к данным ===")
for n in (41, 43, 46, 53, 69, 73, 77, 78, 83, 88, 89, 90, 131, 142, 143, 144, 181, 186, 7, 85, 129, 130):
    d = next((x for x in defects if x["num"] == n), None)
    v = results.get(n, {})
    print(f"#{n:<4} {v.get('verdict','?'):<14} {d['summary'][:100] if d else '?'}")
