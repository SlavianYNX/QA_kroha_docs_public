#!/usr/bin/env python3
"""Сверка результата полного регресса 21.12.2026 с бэкапом до прогона.

Использование:
  python _merge_regress_2112.py            # только показать дельты
  python _merge_regress_2112.py --restore  # вернуть подтверждённые 18 ID из бэкапа
"""
import json
import sys
from collections import Counter
from pathlib import Path

RES = Path(__file__).parent / "results"
SWEEP = RES / "sweep_results.json"
BAK = RES / "sweep_results.bak_21.12.2026_pre_full.json"

# подтверждённые 18.12/21.12.2026 (перепроверка вёрстки/заголовков):
CONFIRMED = ["11", "12", "36", "40", "48", "59", "61", "67", "68", "70", "72",
             "73", "75", "86", "104", "115", "196", "197", "202",
             "237", "238", "242", "244", "56", "13", "113", "143", "147",
             "205", "206", "210", "211", "216"]


def main():
    restore = "--restore" in sys.argv
    old = json.loads(BAK.read_text(encoding="utf-8"))
    cur = json.loads(SWEEP.read_text(encoding="utf-8"))
    print("OLD:", dict(Counter(v.get("verdict") for v in old.values())), "total", len(old))
    print("CUR:", dict(Counter(v.get("verdict") for v in cur.values())), "total", len(cur))
    diffs = []
    for k in sorted(old, key=int):
        ov = old[k].get("verdict")
        cv = cur.get(k, {}).get("verdict")
        if ov != cv:
            diffs.append((int(k), ov, cv,
                          str(cur.get(k, {}).get("fact", ""))[:220].replace("\n", " ")))
    print("DIFFS:", len(diffs))
    for i, ov, cv, f in diffs:
        print(f"  #{i}: {ov} -> {cv} | {f}")
    missing = sorted(set(old) - set(cur), key=int)
    if missing:
        print("MISSING in cur:", missing)
    if restore:
        restored = 0
        for k in CONFIRMED:
            if k in old and (cur.get(k, {}).get("verdict") != old[k].get("verdict")
                             or cur.get(k, {}).get("date") != old[k].get("date")):
                cur[k] = old[k]
                restored += 1
        # IDs, потерянные в cur, возвращаем целиком
        for k in old:
            if k not in cur:
                cur[k] = old[k]
                restored += 1
        SWEEP.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"RESTORED: {restored}; now:", dict(Counter(v.get("verdict") for v in cur.values())))


if __name__ == "__main__":
    main()
