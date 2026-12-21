#!/usr/bin/env python3
"""Запуск фазы 2 (адаптивная геометрия) и слияние только версточных кейсов.

Остальные 40 непроверенных дефектов остаются «не вошли в свит»: они требуют
ручной проверки или особых данных, и не должны маскироваться под BLOCKED.
"""
import json
import runpy
import sys
import traceback
from collections import Counter

import sweep_all
import sweep_g10_layout
from sweep_utils import OUT, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

new = {}
LAYOUT_NUMS = set(sweep_g10_layout.CASES)


def capture(num, verdict, fact, shot=""):
    if int(num) not in LAYOUT_NUMS:
        return
    new[str(int(num))] = {
        "group": "sweep_g10_layout",
        "verdict": str(verdict).upper(),
        "fact": str(fact),
        "shot": str(shot),
        "date": sweep_all.DATE,
    }
    print(f"  #{num:<3} {verdict:<8} {str(fact)[:150]}")


def main():
    pw, browser = launch()
    try:
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        try:
            sweep_g10_layout.run(page, capture)
        except Exception as e:
            print("СБОЙ ГРУППЫ:", e)
            traceback.print_exc()
        ctx.close()
    finally:
        browser.close()
        pw.stop()

    (OUT / "sweep_g10_results.json").write_text(
        json.dumps(sweep_g10_layout.LAST_RESULTS, ensure_ascii=False, indent=2),
        encoding="utf-8")

    path = OUT / "sweep_results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(new)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    sweep_all.verdicts = {int(k): v for k, v in data.items()}
    sweep_all.write_reports()
    runpy.run_path("build_full_report.py", run_name="__main__")
    runpy.run_path("write_registry_sweep.py", run_name="__main__")
    runpy.run_path("verify_registry_sweep.py", run_name="__main__")
    print("\nдобавлено вердиктов:", len(new))
    print("итого:", dict(Counter(v["verdict"] for v in data.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
