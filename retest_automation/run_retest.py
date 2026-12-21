#!/usr/bin/env python3
"""Скрипт ручного запуска ретеста «Кроха».

Примеры запуска:
    python run_retest.py --stage 1          # только Этап 1 (фильтры)
    python run_retest.py --stage 2          # только Этап 2 (форма лота)
    python run_retest.py --stage 3          # только Этап 3 (уведомления)
    python run_retest.py --stage 4          # только Этап 4 (вёрстка/UI)
    python run_retest.py --stage 5          # только Этап 5 (возврат денег)
    python run_retest.py --all              # все этапы
    python run_retest.py --all --headed     # с окном браузера (slow_mo уже в config)
    python run_retest.py --all --alluredir  # с отчётом Allure
"""

import argparse
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TESTS_DIR = BASE_DIR / "tests"


def build_pytest_args(stage, all_stages, alluredir):
    args = ["-v", "--tb=short"]
    if alluredir:
        args += [f"--alluredir={alluredir}"]

    markers = {
        1: "filters",
        2: "lot",
        3: "notifications",
        4: "ui",
        5: "returns",
    }

    if all_stages:
        args.append(str(TESTS_DIR))
    elif stage in markers:
        args.append(f"-m {markers[stage]}")
        args.append(str(TESTS_DIR))
    else:
        print(f"Неизвестный этап: {stage}")
        sys.exit(1)

    return args


def main():
    parser = argparse.ArgumentParser(description="Ретест «Кроха» — ручной запуск")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stage", type=int, choices=[1, 2, 3, 4, 5],
                       help="Номер этапа ретеста (1–5)")
    group.add_argument("--all", action="store_true",
                       help="Запустить все этапы")
    parser.add_argument("--headed", action="store_true",
                        help="Запуск с окном браузера (переопределяет headless)")
    parser.add_argument("--alluredir", type=str,
                        help="Путь для Allure-отчёта")

    args = parser.parse_args()

    pytest_args = build_pytest_args(args.stage, args.all, args.alluredir)

    # Если просили headed — временно переключаем браузер в headed-режим
    if args.headed:
        import yaml
        config_path = BASE_DIR / "config.yaml"
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        cfg["headless"] = False
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
        print("[!] Режим headless отключён. Браузер будет открыт.")

    print(f"Запуск pytest: {' '.join(pytest_args)}")
    sys.exit(subprocess.call([sys.executable, "-m", "pytest"] + pytest_args, cwd=BASE_DIR))


if __name__ == "__main__":
    main()