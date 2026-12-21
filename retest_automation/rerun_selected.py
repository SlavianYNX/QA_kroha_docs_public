#!/usr/bin/env python3
"""Дозапуск технически упавших проверок + нормализация вердиктов."""
import json
import sys
import traceback
from pathlib import Path

import sweep_all
from sweep_utils import BASE, OUT, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RETRY = {
    "sweep_g2_form": {16, 119, 216, 226},
    "sweep_g4_account": {223, 224},
}


def main():
    data = json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8"))
    for k, v in data.items():
        v["verdict"] = {"PASSED": "PASS", "FAILED": "FAIL"}.get(
            v["verdict"], v["verdict"])

    p, browser = launch()
    try:
        for module, wanted in RETRY.items():
            print(f"\n=== повтор {module}: {sorted(wanted)} ===")
            mod = __import__(module)
            ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                      ignore_https_errors=True)
            ctx.set_default_timeout(15000)
            page = ctx.new_page()

            def capture(num, verdict, fact, shot=""):
                num = int(num)
                if num in wanted:
                    data[str(num)] = {"group": module, "verdict": str(verdict).upper(),
                                      "fact": str(fact), "shot": str(shot),
                                      "date": sweep_all.DATE}
                    print(f"  #{num} {verdict}: {str(fact)[:130]}")

            try:
                mod.run(page, capture)
            except Exception as e:
                print("  сбой:", e)
                traceback.print_exc()
            finally:
                ctx.close()
    finally:
        browser.close()
        p.stop()

    missing = [n for n, want in RETRY.items() for n in want
               if data.get(str(n), {}).get("verdict") == "ERROR"]
    print("\nосталось ERROR:", missing)
    (OUT / "sweep_results.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    sweep_all.verdicts = {int(k): v for k, v in data.items()}
    sweep_all.write_reports()
    return 0


if __name__ == "__main__":
    sys.exit(main())
