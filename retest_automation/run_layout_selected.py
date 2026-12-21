#!/usr/bin/env python3
"""Перезапуск только выбранных версточных кейсов и слияние в sweep_results.json."""
import json
import sys

import sweep_all
import sweep_g10_layout as g10
from sweep_utils import OUT, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TARGETS = [46, 53, 69, 73, 77, 78, 83, 88, 89, 90, 131, 186]
new = {}


def main():
    pw, browser = launch()
    data = g10.load_seed()
    sessions, owned = {}, []
    try:
        root = browser.new_context(viewport={"width": 1280, "height": 720},
                                   ignore_https_errors=True).new_page()
        root.set_default_timeout(12000)
        for num in TARGETS:
            res = g10._run_case(num, g10.CASES[num], root, sessions, owned, data)
            new[str(num)] = {
                "group": "sweep_g10_layout",
                "verdict": res["verdict"],
                "fact": res["fact"],
                "shot": res["shot"],
                "date": "30.11.2026",
            }
            print(f"#{num:<3} {res['verdict']:<8} {res['fact'][:220]}", flush=True)
    finally:
        for ctx in owned:
            try:
                ctx.close()
            except Exception:
                pass
        browser.close()
        pw.stop()

    path = OUT / "sweep_results.json"
    all_results = json.loads(path.read_text(encoding="utf-8"))
    all_results.update(new)
    path.write_text(json.dumps(all_results, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    (OUT / "sweep_g10_selected.json").write_text(
        json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "sweep_g10_selected_details.json").write_text(
        json.dumps(g10.LAST_RESULTS, ensure_ascii=False, indent=1), encoding="utf-8")
    sweep_all.verdicts = {int(k): v for k, v in all_results.items()}
    print("\nобновлено:", len(new))


if __name__ == "__main__":
    main()
