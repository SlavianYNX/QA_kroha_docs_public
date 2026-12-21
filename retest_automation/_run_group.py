#!/usr/bin/env python3
"""Локальный прогон одного sweep-модуля → results/frag_<module>.json.

Не трогает results/sweep_results.json (источник истины) — результаты
пишутся в отдельный фрагмент, который затем сливается централизованно.

usage:
  python _run_group.py sweep_g11_form 97,127,183
  python _run_group.py sweep_g11_form            # все ID из модуля

Модуль получает фильтр через env KROHA_ONLY (через запятую) — модуль
должен запускать только эти проверки, если переменная задана.
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import traceback
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = Path(__file__).resolve().parent / "results"
DATE = date.today().strftime("%d.%m.%Y")


def main() -> int:
    argv = sys.argv[1:]
    if not argv:
        print(__doc__)
        return 1
    module_name = argv[0]
    ids = []
    if len(argv) > 1 and argv[1].strip():
        ids = [int(x) for x in argv[1].replace(";", ",").split(",") if x.strip()]
    if ids:
        os.environ["KROHA_ONLY"] = ",".join(str(i) for i in ids)

    mod = importlib.import_module(module_name)
    if not ids:
        ids = sorted(getattr(mod, "CHECKS", {}).keys())
        if not ids:
            print("Модуль не экспортирует CHECKS и ID не заданы")
            return 1

    results: dict[str, dict] = {}

    def log(num, verdict, fact, shot=""):
        v = str(verdict).upper()
        v = {"PASSED": "PASS", "FAILED": "FAIL"}.get(v, v)
        results[str(num)] = {
            "group": module_name,
            "verdict": v,
            "fact": str(fact)[:500],
            "shot": str(shot),
            "date": DATE,
        }
        print(f"  RESULT|{num}|{v}|{str(fact)[:160].replace(chr(10), ' ')}|{shot}")

    p, browser = launch()
    rc = 0
    try:
        context = browser.new_context(
            viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
        context.set_default_timeout(15000)
        page = context.new_page()
        try:
            mod.run(page, log)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            for n in ids:
                if str(n) not in results:
                    results[str(n)] = {
                        "group": module_name, "verdict": "ERROR",
                        "fact": f"group error: {type(e).__name__}: {e}"[:500],
                        "shot": "", "date": DATE}
            rc = 2
        finally:
            context.close()
    finally:
        browser.close()
        p.stop()

    missing = [n for n in ids if str(n) not in results]
    for n in missing:
        results[str(n)] = {
            "group": module_name, "verdict": "ERROR",
            "fact": "check не отработал (не вызвал log)", "shot": "",
            "date": DATE}
        rc = 2

    frag = OUT / f"frag_{module_name}.json"
    # слияние с прошлым прогоном модуля (частичные запуски не теряют ID)
    if frag.exists():
        try:
            prev = json.loads(frag.read_text(encoding="utf-8"))
            merged = {**prev, **results}
            results = merged
        except Exception:  # noqa: BLE001
            pass
    frag.write_text(json.dumps(results, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    from collections import Counter
    print(f"FRAG {frag.name}: {len(results)} "
          f"{dict(Counter(v['verdict'] for v in results.values()))}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
