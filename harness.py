#!/usr/bin/env python3
"""Единый harness ретеста «Кроха».

Точка входа для любого агента/разработчика. Все команды запускаются из
корня проекта; рабочий каталог retest_automation подставляется автоматически.

Команды:
  doctor                 проверить окружение, браузеры, стенд, доступность БД
  status                 текущие вердикты из results/sweep_results.json
  defect <ID>            карточка дефекта: шаги, вердикт, группа, скриншот
  smoke                  P0-Smoke (run_p0_regression.py smoke)
  recheck                P0-Recheck-after-fix (run_p0_regression.py recheck)
  cross-browser [b...]   кросс-браузерный smoke (по умолчанию chromium firefox)
  regression             P0-регресс «Маркет» + регресс отчёта 01.12 (market p0 + test_regress_0212)
  api                    HTTP-контракты страниц
  security               заголовки, cookie, HTTPS, CSRF, XSS
  a11y                   доступность страниц и формы лота
  perf                   TTFB/DCL/load/вес ресурсов
  audit                  целостность реестра и результатов
  db "<SQL>"             read-only SELECT через phpMyAdmin
  qa                     api + security + a11y + perf + audit (+ requirements)
  market [smoke|p0|p1|all|regress|area]
                         pytest-набор «Маркет» (market/cases)
  sync                   синхронизировать реестр XLSX и отчёты
  report                 пересобрать матрицу покрытия регресса
  all                    recheck + cross-browser + qa + sync + report

Примеры:
  python harness.py doctor
  python harness.py smoke
  python harness.py cross-browser chromium firefox
  python harness.py status

Коды возврата: 0 — успех; 1 — ошибка/недоступность; 2 — есть FAIL/BLOCKED
(для smoke/recheck/cross-browser), чтобы удобно использовать в CI.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "retest_automation"
RESULTS = WORK / "results"
SWEEP = RESULTS / "sweep_results.json"
REGISTRY = ROOT / "Дефекты_Кроха_30.11.26.xlsx"

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_FINDINGS = 2


def _env() -> dict:
    env = os.environ.copy()
    env.setdefault("TEMP", r"D:\temp")
    env.setdefault("TMP", r"D:\temp")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run(script: str, *args: str) -> int:
    """Запустить python-скрипт в retest_automation, стримя вывод."""
    cmd = [sys.executable, str(WORK / script), *args]
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(WORK), env=_env())


def run_module(module: str, *args: str) -> int:
    cmd = [sys.executable, "-m", module, *args]
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=str(WORK), env=_env())


# ------------------------------------------------------------------ status --
def load_sweep() -> dict:
    if not SWEEP.exists():
        return {}
    return json.loads(SWEEP.read_text(encoding="utf-8"))


def registry_r_counts() -> Counter:
    """Счётчики колонки R (вердикт прогона) из реестра 30.11 без openpyxl."""
    import re
    import zipfile

    if not REGISTRY.exists():
        return Counter()
    with zipfile.ZipFile(REGISTRY) as z:
        sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "replace")
    vals = re.findall(
        r'<(?:\w+:)?c\b[^>]*\br="R(\d+)"[^>]*t="inlineStr"[^>]*>'
        r"<(?:\w+:)?is><(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>",
        sheet,
    )
    return Counter(v for row, v in vals if int(row) > 1)


def ids_by(sweep: dict, verdict: str) -> list[int]:
    return sorted(int(k) for k, v in sweep.items() if v.get("verdict") == verdict)


def cmd_status(_args: list[str]) -> int:
    sweep = load_sweep()
    if not sweep:
        print("Нет results/sweep_results.json — сначала выполните прогон.")
        return EXIT_ERROR
    cnt = Counter(v.get("verdict") for v in sweep.values())
    print(f"Источник: {SWEEP}")
    print(f"Проверено: {len(sweep)}")
    for key in ("PASS", "FAIL", "BLOCKED", "ERROR"):
        print(f"  {key:<8} {cnt.get(key, 0)}")
    for key in ("FAIL", "BLOCKED"):
        ids = ids_by(sweep, key)
        if ids:
            print(f"{key}: {', '.join(f'#{n}' for n in ids)}")
    rcnt = registry_r_counts()
    if rcnt:
        print("\nРеестр 30.11.26, колонка R:")
        for key, val in rcnt.most_common():
            print(f"  {key:<12} {val}")
    return EXIT_FINDINGS if cnt.get("FAIL") or cnt.get("BLOCKED") else EXIT_OK


# ------------------------------------------------------------------ defect --
def cmd_defect(args: list[str]) -> int:
    """Карточка дефекта: описание, шаги, вердикт и как перезапустить проверку."""
    if not args:
        print("Использование: python harness.py defect <ID>")
        return EXIT_ERROR
    raw = args[0].lstrip("#")
    try:
        num = int(raw)
    except ValueError:
        print(f"Некорректный ID: {args[0]!r}")
        return EXIT_ERROR

    defects = {}
    path = RESULTS / "all_defects.json"
    if path.exists():
        defects = {int(d["num"]): d for d in json.loads(path.read_text(encoding="utf-8"))}
    d = defects.get(num)
    if not d:
        print(f"Дефект #{num} не найден в results/all_defects.json")
        return EXIT_ERROR

    sweep = load_sweep().get(str(num), {})
    suite = {}
    cov = RESULTS / "regression_coverage.csv"
    if cov.exists():
        import csv

        with cov.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if int(row["num"]) == num:
                    suite = row
                    break

    print(f"#{num} — {d.get('summary', '')}")
    print(f"Приоритет: {d.get('priority', '—')} | Серьёзность: {d.get('severity', '—')}")
    print(f"Окружение: {(d.get('environment') or '—').strip()}")
    if d.get("preconditions"):
        print(f"\nПредусловия:\n{d['preconditions']}")
    if d.get("steps"):
        print(f"\nШаги:\n{d['steps']}")
    if d.get("actual"):
        print(f"\nФакт (из реестра):\n{d['actual']}")
    if d.get("expected"):
        print(f"\nОжидание:\n{d['expected']}")
    print(f"\nВердикт ретеста: {sweep.get('verdict', 'NOT CHECKED')} "
          f"({sweep.get('date', '—')})")
    if sweep.get("fact"):
        print(f"Факт прогона: {sweep['fact']}")
    if sweep.get("shot"):
        print(f"Скриншот: {sweep['shot']}")
    if suite:
        print(f"Набор регресса: {suite.get('regression_suite', '—')} | "
              f"Группа: {suite.get('source_group', '—')} | "
              f"Автоматизация: {suite.get('automation_status', '—')}")
    print("\nПерезапуск: python harness.py recheck  "
          "(или точечно: python retest_automation/run_p0_regression.py recheck)")
    return EXIT_OK


# ------------------------------------------------------------------ doctor --
def cmd_doctor(_args: list[str]) -> int:
    ok = True
    print("== Harness doctor ==")
    print("python:", sys.version.split()[0], sys.executable)
    print("project:", ROOT)

    cfg_path = WORK / "config.yaml"
    cfg = {}
    if not cfg_path.exists():
        print("FAIL: нет retest_automation/config.yaml")
        ok = False
    else:
        import yaml

        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        print("OK  : config.yaml")
        print("      stand:", cfg.get("base_url"))

    # Required scripts
    required = [
        "run_p0_regression.py",
        "run_cross_browser.py",
        "sync_registry_3011.py",
        "sync_reports_3011.py",
        "build_regression_coverage.py",
        "sweep_utils.py",
    ]
    for name in required:
        exists = (WORK / name).exists()
        print(("OK  : " if exists else "FAIL: ") + name)
        ok = ok and exists

    # Python deps
    for mod in ("playwright", "yaml", "PIL", "openpyxl"):
        try:
            __import__(mod)
            print(f"OK  : python module {mod}")
        except Exception as e:
            print(f"FAIL: python module {mod}: {e}")
            ok = False

    # Browsers from config
    try:
        from playwright.sync_api import sync_playwright

        pw = sync_playwright().start()
        for key, bc in (cfg.get("browsers") or {}).items():
            engine = bc.get("engine") or key
            exe = (bc.get("executable") or "").strip()
            try:
                if exe and not Path(exe).exists():
                    print(f"FAIL: {key}: executable не найден: {exe}")
                    ok = False
                    continue
                launcher = getattr(pw, "chromium" if engine == "yandex" else engine)
                browser = launcher.launch(**({"executable_path": exe} if exe else {}))
                version = browser.version
                browser.close()
                print(f"OK  : browser {key} ({engine}) {version}")
            except Exception as e:
                msg = str(e)
                if "Executable doesn't exist" in msg:
                    print(f"WARN: browser {key} ({engine}) не установлен — "
                          f"запустите: playwright install {engine}")
                else:
                    print(f"FAIL: browser {key} ({engine}): {msg.splitlines()[0]}")
                    ok = False
        pw.stop()
    except Exception as e:
        print("FAIL: playwright:", e)
        ok = False

    # Stand reachability
    try:
        import urllib.request

        url = cfg.get("base_url")
        if url:
            with urllib.request.urlopen(url, timeout=20) as r:
                print(f"OK  : stand HTTP {r.status} {url}")
    except Exception as e:
        print(f"WARN: стенд недоступен: {e}")

    # DB helpers presence
    for name in ("pma_query.py", "pma_write.py"):
        print(("OK  : " if (WORK / name).exists() else "FAIL: ") + name)

    print("\nRESULT:", "OK" if ok else "ERRORS")
    return EXIT_OK if ok else EXIT_ERROR


# ----------------------------------------------------------------- commands --
def cmd_smoke(_args: list[str]) -> int:
    code = run("run_p0_regression.py", "smoke")
    return code or _findings_exit()


def cmd_recheck(_args: list[str]) -> int:
    code = run("run_p0_regression.py", "recheck")
    return code or _findings_exit()


def cmd_cross_browser(args: list[str]) -> int:
    browsers = args or []
    code = run("run_cross_browser.py", *browsers)
    if code:
        return code
    summary = RESULTS / "cross_browser" / "summary.json"
    if summary.exists():
        data = json.loads(summary.read_text(encoding="utf-8"))
        diffs = data.get("diffs") or []
        print("Cross-browser diffs:", diffs or "none")
        return EXIT_FINDINGS if diffs else EXIT_OK
    return EXIT_OK


def cmd_regression(_args: list[str]) -> int:
    """P0-регресс: legacy smoke (retest_automation/tests) + market p0 + отчёт 01.12."""
    rc = EXIT_OK
    legacy = WORK / "tests" / "test_regression_smoke.py"
    if legacy.exists():
        cmd = [sys.executable, "-m", "pytest", str(legacy), "-q"]
        print("$", " ".join(cmd), flush=True)
        code = subprocess.call(cmd, cwd=str(WORK), env=_env())
        if code == 1:
            rc = EXIT_FINDINGS
        elif code:
            return code
    market = ROOT / "market"
    cases = market / "cases"
    if not cases.exists():
        print("Нет каталога market/cases для регресса")
        return rc or EXIT_ERROR
    junit = RESULTS / "qa" / "market_junit.xml"
    junit.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", "cases", "-m", "p0",
           "cases/test_regress_0212.py", "-q", f"--junitxml={junit}"]
    print("$", " ".join(cmd), flush=True)
    code = subprocess.call(cmd, cwd=str(market), env=_env())
    run("market_results.py")
    if code == 1:
        rc = EXIT_FINDINGS
    elif code and rc == EXIT_OK:
        rc = code
    return rc


QA_MODES = {"qa": "all", "api": "api", "security": "security",
            "a11y": "a11y", "perf": "perf", "audit": "audit", "db": "db",
            "requirements": "requirements"}


def qa_runner(mode: str):
    """Возвращает команду harness для конкретного QA-режима."""
    def _cmd(args: list[str]) -> int:
        return run("run_qa_checks.py", mode, *args)
    return _cmd


def cmd_sync(_args: list[str]) -> int:
    code = run("sync_registry_3011.py")
    if code:
        return code
    # реестр 02.12.26: наши вердикты в R–V, статус заказчика в M не трогаем
    if (ROOT / "Дефекты_Кроха_02.12.26.xlsx").exists():
        code = run("sync_registry_0212_RV.py")
        if code:
            return code
        run("reconcile_doc_0212.py")
    code = run("sync_reports_3011.py")
    return code or EXIT_OK


def cmd_report(_args: list[str]) -> int:
    return run("build_regression_coverage.py")


def cmd_all(args: list[str]) -> int:
    rc = cmd_recheck(args)
    rc = cmd_cross_browser(args) or rc
    rc = run("run_qa_checks.py", "all") or rc
    rc = cmd_sync(args) or rc
    rc = cmd_report(args) or rc
    return rc


MARKET_MODES = {"smoke": ["-m", "p0"], "p0": ["-m", "p0"], "p1": ["-m", "p1"],
                "all": []}


def cmd_market(args: list[str]) -> int:
    """pytest-набор «Маркет»: smoke/p0/p1/all или ID области (auth, catalog...)."""
    mode = (args[0] if args else "all").lower()
    market = ROOT / "market"
    if not (market / "cases").exists():
        print("Нет каталога market/cases")
        return EXIT_ERROR
    if mode in MARKET_MODES:
        extra = MARKET_MODES[mode]
        target = ["cases"]
    elif mode == "regress":
        extra = []
        target = ["cases/test_regress_0212.py"]
    elif (market / "cases" / f"test_{mode}.py").exists():
        extra = []
        target = [f"cases/test_{mode}.py"]
    else:
        print(f"Неизвестный режим {mode!r}. Доступно: "
              f"{', '.join(MARKET_MODES)} или имя области (auth, catalog, post, account).")
        return EXIT_ERROR
    junit = RESULTS / "qa" / "market_junit.xml"
    junit.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", *target, *extra, "-q",
           f"--junitxml={junit}"]
    print("$", " ".join(cmd), flush=True)
    code = subprocess.call(cmd, cwd=str(market), env=_env())
    run("market_results.py")
    if code == 1:
        return EXIT_FINDINGS
    return code


def _findings_exit() -> int:
    sweep = load_sweep()
    cnt = Counter(v.get("verdict") for v in sweep.values())
    return EXIT_FINDINGS if cnt.get("FAIL") or cnt.get("BLOCKED") else EXIT_OK


COMMANDS = {
    "doctor": cmd_doctor,
    "status": cmd_status,
    "defect": cmd_defect,
    "smoke": cmd_smoke,
    "recheck": cmd_recheck,
    "cross-browser": cmd_cross_browser,
    "regression": cmd_regression,
    "api": qa_runner("api"),
    "security": qa_runner("security"),
    "a11y": qa_runner("a11y"),
    "perf": qa_runner("perf"),
    "audit": qa_runner("audit"),
    "db": qa_runner("db"),
    "requirements": qa_runner("requirements"),
    "market": cmd_market,
    "qa": qa_runner("all"),
    "sync": cmd_sync,
    "report": cmd_report,
    "all": cmd_all,
}


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        print("Команды:", ", ".join(COMMANDS))
        return EXIT_OK
    cmd = argv[0]
    if cmd not in COMMANDS:
        print(f"Неизвестная команда: {cmd}")
        print("Команды:", ", ".join(COMMANDS))
        return EXIT_ERROR
    return COMMANDS[cmd](argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
