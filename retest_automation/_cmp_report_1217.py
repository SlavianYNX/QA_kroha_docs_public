#!/usr/bin/env python3
"""Сверка отчёта заказчика 17.12.2026 с вердиктами sweep_results.json.

Читает results/market-tester-report-2026-12-17.txt, разбирает секции,
печатает таблицу: ID | секция отчёта | наш вердикт | наш факт (урезанно).
"""
import json
import re
from pathlib import Path

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
REP = ROOT / "retest_automation" / "results" / "market-tester-report-2026-12-17.txt"
SWEEP = ROOT / "retest_automation" / "results" / "sweep_results.json"

# секции отчёта (заголовки-маркеры в порядке появления)
SECTIONS = [
    ("Исправлено в коде", "Исправлено в коде."),
    ("Не воспроизвелось", "Не воспроизвелось при повторной проверке"),
    ("Не является багом", "Не является багом"),
    ("Расхождения", "Расхождения в результатах"),
    ("Вёрстка не подтверждена", "Замечания по вёрстке не подтверждены присланными примерами"),
    ("Не подтверждено", "Не подтверждено по имеющимся материалам"),
    ("Пропущено", "Пропущено по результату отчёта тестировщиков"),
    ("Отложено", "Отложено и требует уточнения"),
    ("Не завершено", "Проверки не завершены"),
    ("Прочее", "Регистрация и смена email"),
    ("Приложения", "№147. Скриншоты"),
]

lines = REP.read_text(encoding="utf-8").splitlines()

# позиции заголовков секций
marks = []
for name, marker in SECTIONS:
    for i, l in enumerate(lines):
        if l.strip().startswith(marker[:25]):
            marks.append((i, name))
            break
marks.sort()

def section_of(i):
    cur = "(до секций)"
    for pos, name in marks:
        if pos <= i:
            cur = name
        else:
            break
    return cur

# id -> (секция, описание)
items = {}
for i, l in enumerate(lines):
    m = re.fullmatch(r"(\d{1,3})", l.strip())
    if m:
        num = int(m.group(1))
        if 1 <= num <= 245 and i + 1 < len(lines):
            desc = lines[i + 1].strip()
            sec = section_of(i)
            if num not in items or items[num][0] not in ("Исправлено в коде", "Не воспроизвелось"):
                items.setdefault(num, (sec, desc))

sw = json.loads(SWEEP.read_text(encoding="utf-8"))
results = sw.get("results", sw)

def verdict_of(num):
    for key in (str(num), num):
        if key in results:
            r = results[key]
            if isinstance(r, dict):
                return r.get("verdict", "?"), str(r.get("fact", ""))[:220]
            return str(r), ""
    return "нет записи", ""

print("%-5s %-24s %-12s %s" % ("№", "Секция отчёта", "Наш вердикт", "Описание / наш факт"))
print("-" * 150)
conflicts = []
for num in sorted(items):
    sec, desc = items[num]
    v, fact = verdict_of(num)
    mark = ""
    if sec in ("Исправлено в коде",) and v == "FAIL":
        mark = " <-- МЫ ГОВОРИМ FAIL, ОНИ: исправлено"
    elif sec == "Не воспроизвелось" and v not in ("PASS", "нет записи"):
        mark = " <-- РАСХОЖДЕНИЕ"
    elif sec == "Не является багом" and v == "FAIL":
        mark = " <-- КОНФЛИКТ: не баг vs FAIL"
    elif sec in ("Расхождения", "Вёрстка не подтверждена", "Не подтверждено") and v == "FAIL":
        mark = " <-- КОНФЛИКТ: не подтверждено vs FAIL"
    elif sec == "Отложено" and v == "FAIL":
        mark = " <-- отложено, мы FAIL"
    print("%-5s %-24s %-12s %s%s" % (num, sec, v, desc[:60], mark))
    if mark:
        conflicts.append((num, sec, v, desc, fact))

print()
print("Всего ID в отчёте: %d; конфликтов/спорных: %d" % (len(items), len(conflicts)))
print()
print("=== СПОРНЫЕ ПОДРОБНО (наш факт) ===")
for num, sec, v, desc, fact in conflicts:
    print("#%d [%s] вердикт=%s" % (num, sec, v))
    print("   отчёт: %s" % desc)
    print("   наш факт: %s" % fact)
    print()

# также: какие наши FAIL/БЛОК НЕ упомянуты в отчёте
mentioned = set(items)
all_fail = {int(k) for k, r in results.items()
            if isinstance(r, dict) and r.get("verdict") == "FAIL"}
all_blk = {int(k) for k, r in results.items()
           if isinstance(r, dict) and r.get("verdict") == "BLOCKED"}
print("Наши FAIL без упоминания в отчёте:", sorted(all_fail - mentioned))
print("Наши BLOCKED без упоминания:", sorted(all_blk - mentioned))
print("ID отчёта без у нас:", sorted(mentioned - set(int(k) for k in results)))
