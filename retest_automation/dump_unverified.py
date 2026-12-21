#!/usr/bin/env python3
"""Выгрузка шагов непроверенных дефектов для проектирования адаптивного свита."""
import json
import sys

from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

defects = json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))
results = json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8"))
unverified = [x for x in defects if str(x["num"]) not in results]
lines = []
for x in unverified:
    lines.append(f"#{x['num']} | {x.get('summary', '')}")
    steps = (x.get("steps") or "").replace("\n", " | ")[:500]
    lines.append(steps)
    lines.append("")
(OUT / "unverified_steps.txt").write_text("\n".join(lines), encoding="utf-8")
print("сохранено:", len(unverified))
