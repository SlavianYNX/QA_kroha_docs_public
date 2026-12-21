#!/usr/bin/env python3
"""Корректировка неточных автоматических вердиктов g8 и пересборка отчётов."""
import json
import runpy
import sys

import sweep_all
from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    path = OUT / "sweep_results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    fixed = json.loads((OUT / "sweep_74_150.json").read_text(encoding="utf-8"))

    for num, (verdict, fact, shot) in fixed.items():
        data[num] = {"group": "sweep_g8_unblock", "verdict": verdict,
                     "fact": fact, "shot": shot, "date": sweep_all.DATE}
        print(f"#{num} → {verdict}")

    data["7"]["verdict"] = "BLOCKED"
    data["7"]["fact"] += " Попап нативного datalist не читается — нужна ручная проверка."
    data["190"]["verdict"] = "BLOCKED"
    data["190"]["fact"] = "На бесплатном лоте item/17 нет кнопки «Хочу купить» — сценарий недоступен."
    print("#7 → BLOCKED, #190 → BLOCKED")

    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    sweep_all.verdicts = {int(k): v for k, v in data.items()}
    sweep_all.write_reports()
    runpy.run_path("build_full_report.py", run_name="__main__")
    runpy.run_path("write_registry_sweep.py", run_name="__main__")
    runpy.run_path("verify_registry_sweep.py", run_name="__main__")
    from collections import Counter
    print("финальные вердикты:", dict(Counter(v["verdict"] for v in data.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
