#!/usr/bin/env python3
"""Добавить в базу вердикт #169, полученный отдельной пробой s40.

Проба запускалась до широкого свита и попала в реестр, но не в
sweep_results.json. Вносим её как перенесённый (carry) вердикт, чтобы
отчёты, реестр и регрессия считали одинаковое покрытие.
"""
import json
import sys

import sweep_all
from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PATH = OUT / "sweep_results.json"
data = json.loads(PATH.read_text(encoding="utf-8"))
data["169"] = {
    "group": "sweep_g7_carry",
    "verdict": "FAIL",
    "fact": ("Повторяется — ожидает решения ТЗ. Регистрация с городом "
             "«Moscow» прошла без ошибок валидации (s40_latin_register.png). "
             "Аналогично #4: нужно решение ТЗ о допустимости латиницы в "
             "поле «Город»."),
    "shot": "s40_latin_register.png",
    "date": "25.11.2026",
}
data = {k: data[k] for k in sorted(data, key=int)}
sweep_all.verdicts = {int(k): v for k, v in data.items()}
sweep_all.write_reports()
print("вердиктов в базе:", len(json.loads(PATH.read_text(encoding="utf-8"))))
