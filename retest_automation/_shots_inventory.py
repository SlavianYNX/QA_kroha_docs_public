#!/usr/bin/env python3
"""Инвентарь: факты sweep + существующие скриншоты для ID из запроса заказчика."""
import json
import re
from pathlib import Path

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
SWEEP = ROOT / "retest_automation" / "results" / "sweep_results.json"
SHOTS = ROOT / "retest_automation" / "results" / "sweep"

GROUP1 = [5, 13, 24, 113, 198, 229, 233, 237, 241]
GROUP2 = [11, 12, 36, 40, 48, 59, 61, 67, 68, 70, 72, 73, 75, 86, 104, 115, 196, 197, 202]
GROUP3 = [56, 147]
GROUP4 = [205, 206, 210, 211, 216]

sweep = json.loads(SWEEP.read_text(encoding="utf-8"))
shots = sorted(p.name for p in SHOTS.glob("*.png"))

def find_shots(i):
    pat = re.compile(rf"(^|[_\-]){i}([_\-\.]|$)")
    return [s for s in shots if pat.search(s)]

for name, ids in (("G1-скриншоты", GROUP1), ("G2-вёрстка", GROUP2),
                  ("G3", GROUP3), ("G4-видео", GROUP4)):
    print(f"\n=== {name} ===")
    for i in ids:
        v = sweep.get(str(i))
        if not v:
            print(f"  #{i}: НЕТ В SWEEP")
            continue
        fs = find_shots(i)
        print(f"  #{i} [{v['verdict']}] group={v.get('group')} shot_field={v.get('shot')!r} files={fs}")
        print(f"      fact: {v.get('fact','')[:150]}")
