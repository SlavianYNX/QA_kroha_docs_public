#!/usr/bin/env python3
"""Run P0-Smoke + P0-Recheck-after-fix using existing sweep groups.

Usage:
  python run_p0_regression.py            # run both suites
  python run_p0_regression.py smoke      # P0-Smoke only
  python run_p0_regression.py recheck    # P0-Recheck-after-fix only
"""
import csv
import json
import re
import sys
import traceback
from collections import Counter
from pathlib import Path

from sweep_utils import BASE, OUT, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

COV = OUT / "regression_coverage.csv"
RESULTS_PATH = OUT / "sweep_results.json"
from datetime import date  # noqa: E402

DATE = date.today().strftime("%d.%m.%Y")

# Map defect num -> (module, group_name). Keep in sync with sweep_all.GROUPS
GROUP_MAP = {
    # g1
    **{n: "sweep_g1_auth" for n in [1,2,3,4,5,6,13,31,44,55,156,159,168,208,209,212,213,214,215]},
    # g2
    **{n: "sweep_g2_form" for n in [9,10,14,15,16,119,152,153,154,155,179,180,205,206,207,210,211,216,226,228]},
    # g3
    **{n: "sweep_g3_catalog" for n in [26,27,28,29,45,57,58,71,74,80,81,98,107,121,133,140,145,146,147,150,151,161,163,167,170,171,172,173,176,177,182,199,203,219,220,221,222]},
    # g4
    **{n: "sweep_g4_account" for n in [19,20,21,22,30,38,39,43,51,56,63,109,110,112,117,123,125,165,188,189,198,223,224]},
    # g5
    **{n: "sweep_g5_admin" for n in [41,65,94,95,96,129,130,134,135,136,137,138,141,142,143,144,149]},
    # g6
    **{n: "sweep_g6_social" for n in [84,101,102,103,105,106,116,120,166,181,190,217]},
    # g7: #17/#18/#24/#52/#8 перепроверяются реально 07.12 (стенд обновлён);
    # 7/85/99/204 — перенос с указанием источника. #108/#126/#160/#178/#193
    # перепроверены 03.12 и сюда не входят (их записи не перезаписываются);
    # #169 — автопроверки нет (сценарий регистрации, квота IP).
    **{n: "sweep_g7_carry" for n in [7, 8, 17, 18, 24, 52, 85, 99, 204]},
    # g8: уникальной проверки модуль не имеет — все его кейсы дублируются
    # домашними группами (g3/g4/g5/g6); #41 закреплён в OVERRIDES ниже.
    # g9: уникальна только проверка #43 (OVERRIDES).
    # g10: все версточные CASES, включая 17 ID, ранее ошибочно
    # указывавших на sweep_g8_unblock (32–158) и 61 (пропущенный при
    # построении карты).
    **{n: "sweep_g10_layout" for n in [
        11, 12, 32, 33, 34, 35, 36, 37, 40, 42, 46, 47, 48, 49, 50, 53, 54,
        59, 61, 64, 67, 68, 69, 70, 72, 73, 75, 76, 77, 78, 83, 86, 88, 89,
        90, 92, 104, 114, 115, 128, 131, 157, 158, 186, 196, 197, 202]},
    # g11–g14: закрытие пробелов ретеста (34 ID без вердикта)
    **{n: "sweep_g11_form" for n in [97, 127, 174, 183, 185, 230, 231, 233, 234]},
    **{n: "sweep_g12_catalog" for n in [25, 66, 111, 200, 229, 235]},
    **{n: "sweep_g13_account" for n in [
        60, 62, 91, 113, 118, 122, 124, 175, 187, 201, 232]},
    **{n: "sweep_g14_social" for n in [82, 87, 93, 132, 162, 164, 191, 194]},
    # g15: дефекты #236–#245, добавлены заказчиком в реестр 02.12.2026
    # (заголовки безопасности, HTTPS, контракт каталога, заголовки H1–H6)
    **{n: "sweep_g15_secapi" for n in range(236, 246)},
}

# Some IDs appear in multiple groups; prefer the latest/most specific
OVERRIDES = {
    41: "sweep_g8_unblock",
    43: "sweep_g9_final",
}
GROUP_MAP.update(OVERRIDES)


def load_suite(name):
    rows = list(csv.DictReader(COV.open(encoding="utf-8-sig")))
    if name == "smoke":
        target = "P0-Smoke"
    elif name == "recheck":
        target = "P0-Recheck-after-fix"
    else:
        target = None
    nums = [int(r["num"]) for r in rows if target is None or r["regression_suite"] == target]
    # only those we have automated checks for
    return [n for n in nums if n in GROUP_MAP]


def run():
    argv = sys.argv[1:]
    mode = argv[0].strip().lower() if argv else "all"
    if mode in ("ids", "--ids") or mode.startswith("--ids="):
        raw = mode.split("=", 1)[1] if mode.startswith("--ids=") else (argv[1] if len(argv) > 1 else "")
        nums = [int(x) for x in re.split(r"[,\s]+", raw.strip()) if x]
        unknown = [n for n in nums if n not in GROUP_MAP]
        if unknown:
            print("Нет автоматической проверки для ID:", unknown)
        nums = [n for n in nums if n in GROUP_MAP]
        mode = "ids"
    else:
        nums = load_suite(mode)
    if not nums:
        print("No IDs to run for mode", mode)
        return 1

    # group by module
    by_mod = {}
    for n in nums:
        by_mod.setdefault(GROUP_MAP[n], []).append(n)
    for m in by_mod:
        by_mod[m] = sorted(set(by_mod[m]))

    print(f"Mode={mode} total={len(nums)} modules={len(by_mod)}")
    for m, ns in sorted(by_mod.items()):
        print(f"  {m}: {len(ns)} -> {ns[:12]}{'...' if len(ns)>12 else ''}")

    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8")) if RESULTS_PATH.exists() else {}
    new_results = {}

    def log(group):
        def _log(num, verdict, fact, shot=""):
            v = str(verdict).upper()
            v = {"PASSED": "PASS", "FAILED": "FAIL"}.get(v, v)
            rec = {
                "group": group,
                "verdict": v,
                "fact": str(fact)[:500],
                "shot": str(shot),
                "date": DATE,
            }
            new_results[str(num)] = rec
            results[str(num)] = rec
            print(f"  #{num:<4} {rec['verdict']:<8} {rec['fact'][:120]}")
        return _log

    p, browser = launch()
    try:
        for module, ids in sorted(by_mod.items()):
            print(f"\n=== {module} ({len(ids)}) ===")
            try:
                mod = __import__(module)
            except Exception as e:
                print("  import failed:", e)
                for n in ids:
                    log(module)(n, "ERROR", f"import failed: {e}")
                continue
            context = browser.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
            context.set_default_timeout(15000)
            page = context.new_page()
            try:
                # Most sweep modules run all their cases; we filter by monkeypatching log? Easier: run and capture, but that wastes time.
                # Better: if module has `CASES`/`run_selected`, use it; else run and only keep selected.
                captured = {}
                def filtered_log(num, verdict, fact, shot=""):
                    if int(num) in ids:
                        log(module)(num, verdict, fact, shot)
                    else:
                        captured[str(num)] = verdict  # ignore
                mod.run(page, filtered_log)
            except Exception as e:
                print("  group error:", e)
                traceback.print_exc()
                for n in ids:
                    if str(n) not in new_results:
                        log(module)(n, "ERROR", f"group error: {e}")
            finally:
                context.close()
    finally:
        browser.close()
        p.stop()

    RESULTS_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    cnt = Counter(v["verdict"] for v in new_results.values())
    print("\nSaved", RESULTS_PATH)
    print("Ran", len(new_results), dict(cnt))
    missing = [n for n in nums if str(n) not in new_results]
    if missing:
        print("Missing from run:", missing)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
