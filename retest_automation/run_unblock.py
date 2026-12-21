#!/usr/bin/env python3
"""Запуск повторной проверки BLOCKED и слияние результатов в общий отчёт."""
import json
import runpy
import sys
import traceback

import sweep_all
from sweep_utils import OUT, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

new = {}


def capture(num, verdict, fact, shot=""):
    new[str(int(num))] = {"group": "sweep_g8_unblock", "verdict": str(verdict).upper(),
                          "fact": str(fact), "shot": str(shot), "date": sweep_all.DATE}
    print(f"  #{num:<3} {verdict:<8} {str(fact)[:130]}")


def main():
    pw, browser = launch()
    try:
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        import sweep_g8_unblock
        try:
            sweep_g8_unblock.run(page, capture)
        except Exception as e:
            print("СБОЙ ГРУППЫ:", e)
            traceback.print_exc()
        ctx.close()
    finally:
        browser.close()
        pw.stop()

    (OUT / "sweep_g8_results.json").write_text(
        json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")

    path = OUT / "sweep_results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(new)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    sweep_all.verdicts = {int(k): v for k, v in data.items()}
    sweep_all.write_reports()
    runpy.run_path("build_full_report.py", run_name="__main__")
    runpy.run_path("write_registry_sweep.py", run_name="__main__")
    runpy.run_path("verify_registry_sweep.py", run_name="__main__")
    print("\nобновлено вердиктов:", len(new))
    return 0


if __name__ == "__main__":
    sys.exit(main())
