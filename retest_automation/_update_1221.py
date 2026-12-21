#!/usr/bin/env python3
"""Внесение подтверждённых вердиктов вёрстки в sweep_results.json (21.12.2026).

Бэкап: results/sweep_results.bak_21.12.2026_pre_update.json
Источники фактов:
  - results/recheck_layout_final_1221.json (21.12: 11,12,40,48,67,72,73,86,104,115,196,202,197)
  - results/recheck_layout_1218.json (18.12: 36,59,61,68,70,75)
"""
import json
import shutil
from datetime import date
from pathlib import Path

OUT = Path(__file__).parent / "results"
SWEEP = OUT / "sweep_results.json"
BAK = OUT / "sweep_results.bak_21.12.2026_pre_update.json"

final = json.loads((OUT / "recheck_layout_final_1221.json").read_text(encoding="utf-8"))
old1218 = json.loads((OUT / "recheck_layout_1218.json").read_text(encoding="utf-8"))
data = json.loads(SWEEP.read_text(encoding="utf-8"))

if not BAK.exists():
    shutil.copy2(SWEEP, BAK)

changed = []

# 1) 18.12: 36,59,61,68,70,75 -> PASS (факты 18.12)
for k in ("36", "59", "61", "68", "70", "75"):
    if str(old1218.get(k, {}).get("verdict")) != "PASS":
        print("SKIP 18.12 (not PASS in evidence):", k)
        continue
    ev = old1218[k]
    prev = data.get(k, {})
    data[k] = {
        "group": prev.get("group", "sweep_g10_layout"),
        "verdict": "PASS",
        "fact": str(ev.get("fact", ""))[:3500],
        "shot": ev.get("shot", ""),
        "date": "18.12.2026",
    }
    changed.append((k, prev.get("verdict"), "PASS"))

# 2) 21.12: PASS/FAIL/BLOCKED из final
for k in ("12", "40", "48", "67", "72", "73", "86", "104", "115", "196", "202"):
    ev = final[k]
    v = ev["verdict"]
    if v != "PASS":
        print("SKIP 21.12 (not PASS):", k, v)
        continue
    prev = data.get(k, {})
    data[k] = {
        "group": prev.get("group", "sweep_g10_layout"),
        "verdict": "PASS",
        "fact": str(ev.get("fact", ""))[:3500],
        "shot": ev.get("shot", ""),
        "date": "21.12.2026",
    }
    changed.append((k, prev.get("verdict"), "PASS"))

# #11 FAIL — уточнённый факт (переполняется описание .item-desc; заголовок переносится)
ev = final["11"]
prev = data.get("11", {})
data["11"] = {
    "group": prev.get("group", "sweep_g10_layout"),
    "verdict": "FAIL",
    "fact": ("21.12.2026, инъекция только в контентные элементы: " +
             str(ev.get("fact", ""))[:3300]),
    "shot": ev.get("shot", ""),
    "date": "21.12.2026",
}
changed.append(("11", prev.get("verdict"), "FAIL"))

# #197 BLOCKED — нет активных аукционов / блока «Ваша ставка»
ev = final["197"]
prev = data.get("197", {})
data["197"] = {
    "group": prev.get("group", "sweep_g10_layout"),
    "verdict": "BLOCKED",
    "fact": str(ev.get("fact", ""))[:3500],
    "shot": ev.get("shot", ""),
    "date": "21.12.2026",
}
changed.append(("197", prev.get("verdict"), "BLOCKED"))

SWEEP.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

from collections import Counter  # noqa: E402
cnt = Counter(v.get("verdict") for v in data.values())
print("BACKUP:", BAK.name)
for k, a, b in changed:
    print(f"  #{k}: {a} -> {b}")
print("COUNTS:", dict(cnt), "total", len(data))
