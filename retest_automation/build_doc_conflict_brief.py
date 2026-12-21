#!/usr/bin/env python3
"""Краткий документ на согласование расхождений с заказчиком.

Читает `results/qa/doc_sync_02.12.json` (результат `reconcile_doc_0212.py`)
и собирает `artifacts/doc_sync_02.12_for_customer.md`:

1. «Заказчик FAILED → у нас PASS» — мы утверждаем, что дефект не
   воспроизводится; приложены факт и дата перепроверки.
2. «У нас FAIL → заказчик PASSED / NOT APPLICABLE» — просим решение:
   либо подтвердить исправление (тогда нужен повторный прогон на их сборке),
   либо принять наши доказательства.
3. ID только в новом реестре (вне набора 228) — просим приоритизировать.

Ничего не изменяет в реестрах и sweep.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
SRC = BASE / "retest_automation" / "results" / "qa" / "doc_sync_02.12.json"
OUT = BASE / "artifacts" / "doc_sync_02.12_for_customer.md"

KIND_TITLES = {
    "FAIL->PASS": "Заказчик: FAILED — у нас PASS (не воспроизводится)",
    "BLOCKED->PASS": "Заказчик: BLOCKED — у нас PASS",
    "PASS->FAIL": "Заказчик: PASSED — у нас FAIL (воспроизводится)",
    "BLOCKED->FAIL": "Заказчик: BLOCKED — у нас FAIL",
    "FAIL->BLOCKED": "Заказчик: FAILED — у нас BLOCKED",
    "PASS->BLOCKED": "Заказчик: PASSED — у нас BLOCKED (нужны данные)",
    "BLOCKED->NOT CHECKED": "Заказчик: BLOCKED — у нас NOT CHECKED",
    "NOT CHECKED->BLOCKED": "Заказчик: NOT CHECKED — у нас BLOCKED",
}


def kind(c: dict) -> str:
    doc = {
        "PASSED": "PASS",
        "FAILED": "FAIL",
        "BLOCKED": "BLOCKED",
        "NOT APPLICABLE": "PASS",
        "NOT CHECKED": "NOT CHECKED",
    }.get(c["doc_status"], c["doc_status"])
    return f"{doc}->{c['sweep_verdict']}"


def esc(text: str, limit: int = 180) -> str:
    text = " ".join((text or "").split())
    text = text.replace("|", "\\|")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def main() -> int:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    conflicts = data["conflicts"]
    counts = data["counts"]

    groups: dict[str, list[dict]] = {}
    for c in conflicts:
        groups.setdefault(kind(c), []).append(c)

    lines: list[str] = []
    add = lines.append
    add("# Расхождения статусов: реестр 02.12.26 ↔ наш ретест")
    add("")
    add(f"**Дата:** {data['date']}")
    add("**Источник:** `retest_automation/results/qa/doc_sync_02.12.json`")
    add("**Реестр:** `Дефекты_Кроха_02.12.26.xlsx`, колонка M (статус заказчика)")
    add("**Наш источник истины:** `retest_automation/results/sweep_results.json`")
    add("")
    add("Документ не меняет ни реестр, ни наши вердикты. Нужно решение по каждой")
    add("группе: принять наши доказательства или назначить повторный прогон на")
    add("сборке заказчика.")
    add("")
    add("## Сводка")
    add("")
    add("| Показатель | Значение |")
    add("|---|---|")
    add(f"| Дефектов в реестре 02.12.26 | {data['doc_defects']} |")
    add(f"| Проверено нашим sweep | {data['sweep_defects']} |")
    add(f"| Совпало (PASS/PASS) | {counts['agree']['PASS']} |")
    add(f"| Совпало (FAIL/FAIL) | {counts['agree']['FAIL']} |")
    add(f"| Расхождений всего | {counts['conflicts']} |")
    add(f"| ID только в новом реестре | {len(data['doc_only'])} |")
    add(f"| ID только у нас | {len(data['sweep_only'])} |")
    add("")
    add("| Тип расхождения | Кол-во |")
    add("|---|---|")
    for k in sorted(groups, key=lambda x: -len(groups[x])):
        add(f"| {KIND_TITLES.get(k, k)} | {len(groups[k])} |")
    add("")

    order = ["PASS->FAIL", "FAIL->BLOCKED", "BLOCKED->FAIL", "BLOCKED->NOT CHECKED",
             "FAIL->PASS", "BLOCKED->PASS"]
    for k in [k for k in order if k in groups] + [k for k in groups if k not in order]:
        items = sorted(groups[k], key=lambda c: c["id"])
        add(f"## {KIND_TITLES.get(k, k)} — {len(items)}")
        add("")
        add("| ID | Severity | Наш факт | Статус M |")
        add("|---|---|---|---|")
        for c in items:
            add(f"| #{c['id']} | {esc(c['severity'], 40)} | "
                f"{esc(c['sweep_fact'], 190)} | {c['doc_status']} |")
        add("")

    if data["doc_only"]:
        add(f"## ID только в новом реестре — {len(data['doc_only'])}")
        add("")
        add("Этих дефектов нет в наборе 228, который мы ретестировали 25.11–03.12.")
        add("Нужна приоритизация: какие из них критичны и требуют прогона.")
        add("")
        add("| ID | Severity | Статус M | Кратко |")
        add("|---|---|---|---|")
        for d in sorted(data["doc_only"], key=lambda x: x["id"]):
            add(f"| #{d['id']} | {esc(d.get('severity', ''), 34)} | "
                f"{d.get('status', '')} | {esc(d.get('summary', ''), 150)} |")
        add("")

    add("## Что нужно от заказчика")
    add("")
    add("1. По группе «наш FAIL → PASSED/NOT APPLICABLE»: подтвердить, что фикс")
    add("   попал в проверяемую сборку, либо принять наши факты и скриншоты.")
    add("2. По группе «заказчик FAILED → у нас PASS»: сверить сборку/данные —")
    add("   мы перепроверили 03.12.2026, дефект не воспроизводится.")
    add("3. По ID только в новом реестре: выделить те, что входят в текущий релиз.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written:", OUT.relative_to(BASE))
    print("conflicts:", counts["conflicts"], "groups:", {k: len(v) for k, v in groups.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
