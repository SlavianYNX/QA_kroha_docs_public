#!/usr/bin/env python3
"""Слияние фрагментов results/frag_*.json в results/sweep_results.json.

Источник истины — sweep_results.json; фрагменты — производные результаты
локальных прогонов (_run_group.py). Скрипт идемпотентен: повторный запуск
применит те же фрагменты. Перед записью создаётся бэкап.

usage: python _merge_frags.py [--dry]
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
SWEEP = RES / "sweep_results.json"

# ID, которые должны закрыться фрагментами (34 пробела ретеста)
EXPECTED = {
    25, 60, 62, 66, 82, 87, 91, 93, 97, 111, 113, 118, 122, 124, 127, 132,
    162, 164, 174, 175, 183, 185, 187, 191, 194, 200, 201, 229, 230, 231,
    232, 233, 234, 235,
}


def main() -> int:
    dry = "--dry" in sys.argv
    sweep = json.loads(SWEEP.read_text(encoding="utf-8"))
    before = len(sweep)

    frags = sorted(RES.glob("frag_sweep_g1*.json"))
    if not frags:
        print("Нет фрагментов frag_sweep_g1*.json")
        return 1

    merged = {}
    errors = []
    for f in frags:
        data = json.loads(f.read_text(encoding="utf-8"))
        for k, v in data.items():
            if v.get("verdict") == "ERROR":
                errors.append((f.name, k, str(v.get("fact"))[:80]))
            merged[k] = v

    print(f"Фрагментов: {len(frags)}, записей: {len(merged)}")
    for f in frags:
        d = json.loads(f.read_text(encoding="utf-8"))
        print(f"  {f.name}: {len(d)} -> {sorted(int(k) for k in d)}")

    new = sorted(k for k in merged if k not in sweep)
    changed = sorted(k for k in merged if k in sweep and sweep[k] != merged[k])
    print(f"Новых ID: {len(new)} -> {new}")
    print(f"Изменённых существующих: {len(changed)} -> {changed}")
    if errors:
        print(f"ERROR-записей во фрагментах: {len(errors)}")
        for e in errors:
            print("   ", e)

    missing = sorted(EXPECTED - {int(k) for k in merged})
    print(f"Пробелов без фрагмента: {missing or 'нет'}")

    if dry:
        print("[dry] запись не выполнена")
        return 0

    backup = RES / f"sweep_results.bak_{date.today().strftime('%d.%m.%Y')}_pre_gaps.json"
    if not backup.exists():
        backup.write_text(json.dumps(sweep, ensure_ascii=False, indent=1),
                          encoding="utf-8")
        print(f"Бэкап: {backup.name}")

    sweep.update(merged)
    SWEEP.write_text(json.dumps(sweep, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    from collections import Counter
    cnt = Counter(v["verdict"] for v in sweep.values())
    print(f"Записано: {before} -> {len(sweep)} {dict(cnt)}")
    return 2 if errors or missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
