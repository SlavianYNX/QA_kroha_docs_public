#!/usr/bin/env python3
"""Build regression coverage matrix for Kroha defects.

Outputs:
- retest_automation/results/regression_coverage.csv
- retest_automation/results/regression_coverage.md
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
OUT = BASE / "retest_automation" / "results"
ALL = json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))
SWEEP = {int(k): v for k, v in json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}

LAYOUT_KW = (
    "выходит за предел", "перекрыва", "ломает верст", "накладывается", "съезжает",
    "обрез", "скруглен", "горизонтальн", "вертикальн", "планшет", "смартфон",
    "адаптив", "масштабирован", "выделяется введенная строк", "перегораживается",
    "смещается", "растягивает контейнер", "viewport", "экране",
)
SMOKE_KW = (
    "регистрац", "авторизац", "войти", "логин", "разместить объяв", "создани", "опубликов",
    "аукцион", "купить", "ставк", "оплат", "500", "не открывается", "невозможно",
    "не отправляется", "восстановить пароль", "удален", "модерац",
)
MANUAL_ONLY = {7}  # native datalist popup UX
BLOCKED_PRODUCT = {181}


def norm(s):
    return (s or "").lower().replace("\xa0", " ")


def has_any(text, kws):
    t = norm(text)
    return any(k in t for k in kws)


def classify(num, defect, sweep_row):
    summary = defect.get("summary", "")
    sev = norm(defect.get("severity", ""))
    prio = norm(defect.get("priority", ""))
    verdict = sweep_row["verdict"] if sweep_row else "NOT_CHECKED"
    text = " ".join([
        summary,
        defect.get("description", ""),
        defect.get("steps", ""),
        defect.get("actual", ""),
    ])

    is_layout = has_any(summary, LAYOUT_KW)
    is_smoke = has_any(summary, SMOKE_KW) or "blocker" in sev or "critical" in sev

    # Automation status
    if num in MANUAL_ONLY:
        auto = "Manual-only"
        auto_note = "Нативный попап datalist не проверяется Playwright; DOM/опции можно проверить частично, UX — вручную в Яндекс Браузере."
    elif num in BLOCKED_PRODUCT and verdict == "BLOCKED":
        auto = "Blocked-product"
        auto_note = "Нужен подтверждённый продуктовый сценарий/механика; после уточнения можно автоматизировать."
    elif sweep_row:
        auto = "Automated-existing"
        auto_note = f"Есть проверка в свите ({sweep_row.get('group','')}, {sweep_row.get('date','')})."
    else:
        # not checked
        if has_any(summary, ("дата размещения", "реальной дата")):
            auto = "Automated-with-data-prep"
            auto_note = "Сравнение UI с БД/эталонным форматом; нужна фиксация TZ/формата."
        elif has_any(summary, ("другом браузере", "блокировке входа")):
            auto = "Automated-feasible"
            auto_note = "Два browser context/сессии, проверка блокировки по таймеру."
        elif has_any(summary, ("видео длиннее 20 секунд", "4-го фото в отзыв")):
            auto = "Automated-with-fixture"
            auto_note = "Нужны тестовые медиа-файлы/фикстуры и стабильный upload-поток."
        elif has_any(summary, ("500", "без css", "необработанный html")):
            auto = "Automated-feasible"
            auto_note = "HTTP status/DOM/CSS-проверка; воспроизведение на throwaway-данных."
        elif is_layout:
            auto = "Automated-feasible"
            auto_note = "Playwright viewport + getBoundingClientRect + скриншот."
        elif has_any(summary, ("уведомлен", "сохраненному поиску", "модератор", "спор", "жалоб", "заказ", "продавц", "покупател", "отзыв")):
            auto = "Automated-with-data-prep"
            auto_note = "Нужна подготовка ролей/данных через UI или pma_write (whitelist)."
        else:
            auto = "Automated-feasible"
            auto_note = "Playwright UI-проверка по шагам дефекта."

    # Regression suite
    if num in MANUAL_ONLY or (num in BLOCKED_PRODUCT and verdict == "BLOCKED"):
        suite = "P3-Manual/Blocked"
    elif verdict == "FAIL":
        suite = "P0-Recheck-after-fix" if is_smoke else ("P2-Extended" if is_layout else "P1-Core")
    elif is_smoke:
        suite = "P0-Smoke"
    elif is_layout:
        suite = "P2-Extended"
    else:
        suite = "P1-Core"

    # Priority within regression
    if verdict == "FAIL" and ("critical" in sev or "blocker" in sev or "high" in prio):
        reg_priority = "High"
    elif verdict == "FAIL":
        reg_priority = "High"
    elif suite == "P0-Smoke":
        reg_priority = "High"
    elif suite == "P1-Core":
        reg_priority = "Medium"
    elif suite == "P2-Extended":
        reg_priority = "Medium"
    else:
        reg_priority = "Low"

    return {
        "num": num,
        "summary": summary,
        "severity": defect.get("severity", ""),
        "priority": defect.get("priority", ""),
        "current_verdict": verdict,
        "regression_suite": suite,
        "regression_priority": reg_priority,
        "automation_status": auto,
        "automation_note": auto_note,
        "source_group": sweep_row.get("group", "") if sweep_row else "",
        "last_date": sweep_row.get("date", "") if sweep_row else "",
    }


rows = []
for d in sorted(ALL, key=lambda x: int(x["num"])):
    num = int(d["num"])
    rows.append(classify(num, d, SWEEP.get(num)))

# CSV
csv_path = OUT / "regression_coverage.csv"
with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

# Markdown
suite_counts = Counter(r["regression_suite"] for r in rows)
auto_counts = Counter(r["automation_status"] for r in rows)
ver_counts = Counter(r["current_verdict"] for r in rows)

def ids(pred):
    return ", ".join(f"#{r['num']}" for r in rows if pred(r))

md = []
md.append("# Покрытие регресса — Кроха")
md.append("")
md.append(f"Стенд: `https://cu890693.tw1.ru/index.php`. Источник: `all_defects.json` + `sweep_results.json` (30.11.2026).")
md.append("")
md.append("## Сводка")
md.append("")
md.append("| Метрика | Значение |")
md.append("|---|---:|")
md.append(f"| Всего дефектов в реестре | {len(rows)} |")
for k in ["PASS","FAIL","BLOCKED","NOT_CHECKED"]:
    md.append(f"| Текущий verdict {k} | {ver_counts.get(k,0)} |")
md.append("")
md.append("## Регрессионные наборы")
md.append("")
md.append("| Набор | Кол-во | Назначение |")
md.append("|---|---:|---|")
md.append(f"| P0-Smoke | {suite_counts.get('P0-Smoke',0)} | Критический smoke после каждого деплоя/хотфикса |")
md.append(f"| P0-Recheck-after-fix | {suite_counts.get('P0-Recheck-after-fix',0)} | Открытые дефекты, обязательная перепроверка после фикса |")
md.append(f"| P1-Core | {suite_counts.get('P1-Core',0)} | Основной регресс продуктовых сценариев |")
md.append(f"| P2-Extended | {suite_counts.get('P2-Extended',0)} | Вёрстка, длинные строки, viewport, edge cases |")
md.append(f"| P3-Manual/Blocked | {suite_counts.get('P3-Manual/Blocked',0)} | Ручная проверка или продуктовый блокер |")
md.append("")
md.append("## Статус автоматизации")
md.append("")
md.append("| Статус | Кол-во |")
md.append("|---|---:|")
for k,v in auto_counts.most_common():
    md.append(f"| {k} | {v} |")
md.append("")

md.append("## P0 Smoke (авто, каждый прогон)")
md.append("")
for r in rows:
    if r["regression_suite"] == "P0-Smoke":
        md.append(f"- #{r['num']} [{r['current_verdict']}/{r['automation_status']}] {r['summary']}")
md.append("")

md.append("## P0 Recheck after fix (открытые дефекты)")
md.append("")
for r in rows:
    if r["regression_suite"] == "P0-Recheck-after-fix":
        md.append(f"- #{r['num']} [{r['current_verdict']}/{r['automation_status']}] {r['summary']}")
md.append("")

md.append("## P1 Core")
md.append("")
for r in rows:
    if r["regression_suite"] == "P1-Core":
        md.append(f"- #{r['num']} [{r['current_verdict']}/{r['automation_status']}] {r['summary']}")
md.append("")

md.append("## P2 Extended")
md.append("")
for r in rows:
    if r["regression_suite"] == "P2-Extended":
        md.append(f"- #{r['num']} [{r['current_verdict']}/{r['automation_status']}] {r['summary']}")
md.append("")

md.append("## P3 Manual / Blocked")
md.append("")
for r in rows:
    if r["regression_suite"] == "P3-Manual/Blocked":
        md.append(f"- #{r['num']} [{r['current_verdict']}/{r['automation_status']}] {r['summary']} — {r['automation_note']}")
md.append("")

md.append("## Не проверенные, рекомендуемые в автопокрытие первыми")
md.append("")
first_nc = [23,79,100,139,148,184,185,192,195,218,225,60,91,111,113,118,122,124,132,175,187,201,227]
for n in first_nc:
    r = next(x for x in rows if x["num"] == n)
    md.append(f"- #{n} [{r['regression_suite']}/{r['automation_status']}] {r['summary']}")
md.append("")
md.append("## Артефакты")
md.append("")
md.append("- Матрица CSV: `retest_automation/results/regression_coverage.csv`")
md.append("- Этот отчёт: `retest_automation/results/regression_coverage.md`")
md.append("")
md.append("## Правила использования")
md.append("")
md.append("- После каждого фикса: прогонять `P0-Recheck-after-fix` по затронутым дефектам + `P0-Smoke`. ")
md.append("- Перед релизом: `P0-Smoke` + `P1-Core` + затронутые `P2-Extended`. ")
md.append("- FAIL в регрессе не закрывать без повторного прогона и обновления `sweep_results.json`/реестров. ")
md.append("- Тесты, меняющие данные, выполнять только throwaway-пользователями/данными; БД-правки — только whitelist через `pma_write.py`. ")

md_path = OUT / "regression_coverage.md"
md_path.write_text("\n".join(md), encoding="utf-8")

print("csv", csv_path)
print("md", md_path)
for k in ["P0-Smoke","P0-Recheck-after-fix","P1-Core","P2-Extended","P3-Manual/Blocked"]:
    print(k, suite_counts.get(k,0))
for k,v in auto_counts.most_common():
    print("auto", k, v)
