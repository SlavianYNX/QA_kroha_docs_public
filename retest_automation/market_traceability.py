#!/usr/bin/env python3
"""market_traceability.py — покрытие 84 кейсов «Маркет» автотестами.

Читает requirements/market_cases.yaml, сканирует market/cases/*.py на маркеры
@case("<ID>") и строит матрицу:

  results/qa/market_traceability.{json,md}

Статусы кейса:
  AUTOMATED  — есть тест с @case("<ID>")
  MANUAL     — класс C (внешняя интеграция/устройства) или явный ручной слой
  PLANNED    — класс A/B, тест ещё не написан
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
CASES_FILE = BASE / "requirements" / "market_cases.yaml"
RULES_FILE = BASE / "requirements" / "market_rules.yaml"
TESTS_DIR = ROOT / "market" / "cases"
OUT = BASE / "results" / "qa"
DATE = "02.12.2026"

CASE_MARK_RE = re.compile(r"@case\(\s*[\"']([A-Z]{2,4}\d{2})[\"']\s*\)")


def load_cases() -> list[dict]:
    if not CASES_FILE.exists():
        print(f"FAIL: не найден {CASES_FILE} (запусти build_market_cases.py)")
        return []
    data = yaml.safe_load(CASES_FILE.read_text(encoding="utf-8"))
    return data.get("cases", [])


def load_rules() -> list[dict]:
    if not RULES_FILE.exists():
        return []
    data = yaml.safe_load(RULES_FILE.read_text(encoding="utf-8"))
    return data.get("rules", [])


def rule_rows(rules: list[dict], cases: list[dict]) -> list[dict]:
    by_id = {c["id"]: c for c in cases}
    rows = []
    for r in rules:
        linked = [cid for cid in r.get("linked_cases", []) if cid in by_id]
        unknown = [cid for cid in r.get("linked_cases", []) if cid not in by_id]
        statuses = [by_id[cid]["status"] for cid in linked]
        automated = sum(1 for s in statuses if s == "AUTOMATED")
        if not r.get("automatable", True):
            status = "MANUAL"
        elif linked and automated == len(linked):
            status = "COVERED"
        elif automated:
            status = "PARTIAL"
        else:
            status = "PLANNED"
        rows.append({
            "id": r["id"],
            "title": r["title"],
            "area": r["area"],
            "priority": r["priority"],
            "automatable": r.get("automatable", True),
            "statement": r.get("statement", "").strip(),
            "linked_cases": linked,
            "unknown_cases": unknown,
            "automated_cases": automated,
            "status": status,
        })
    return rows


def scan_automation() -> dict[str, str]:
    """{case_id: относительный путь теста} по маркерам @case("<ID>")."""
    found: dict[str, str] = {}
    if not TESTS_DIR.exists():
        return found
    for path in sorted(TESTS_DIR.rglob("test_*.py")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for cid in CASE_MARK_RE.findall(text):
            found.setdefault(cid, str(path.relative_to(ROOT)).replace("\\", "/"))
    return found


def build(cases: list[dict], automated: dict[str, str], rules: list[dict]) -> dict:
    rows = []
    for c in cases:
        cid = c["id"]
        cls = c.get("automation_class", "C")
        if cid in automated:
            status = "AUTOMATED"
        elif cls == "C":
            status = "MANUAL"
        else:
            status = "PLANNED"
        rows.append({
            "id": cid,
            "title": c["title"],
            "area": c["area"],
            "priority": c["priority"],
            "class": cls,
            "roles": c.get("roles", ""),
            "status": status,
            "test_file": automated.get(cid, ""),
            "automation_note": c.get("automation_note", ""),
            "blocked_reason": (c.get("dependency") or "") if cls == "C" else "",
        })

    by_priority = defaultdict(lambda: Counter())
    by_area = defaultdict(lambda: Counter())
    by_class = Counter()
    for r in rows:
        by_priority[r["priority"]][r["status"]] += 1
        by_priority[r["priority"]]["total"] += 1
        by_area[r["area"]][r["status"]] += 1
        by_area[r["area"]]["total"] += 1
        by_class[r["class"]] += 1

    status_counter = Counter(r["status"] for r in rows)
    rule_details = rule_rows(rules, rows)
    rule_counter = Counter(r["status"] for r in rule_details)
    return {
        "date": DATE,
        "source": "market-functional-testcases.docx",
        "total": len(rows),
        "summary": {
            "total": len(rows),
            "automated": status_counter.get("AUTOMATED", 0),
            "planned": status_counter.get("PLANNED", 0),
            "manual": status_counter.get("MANUAL", 0),
            "by_priority": {k: dict(v) for k, v in sorted(by_priority.items())},
            "by_area": {k: dict(v) for k, v in sorted(by_area.items())},
            "by_class": dict(by_class),
            "coverage_pct": round(
                status_counter.get("AUTOMATED", 0) * 100 / len(rows), 1
            ) if rows else 0.0,
            "rules_total": len(rule_details),
            "rules_covered": rule_counter.get("COVERED", 0),
            "rules_partial": rule_counter.get("PARTIAL", 0),
            "rules_planned": rule_counter.get("PLANNED", 0),
            "rules_manual": rule_counter.get("MANUAL", 0),
        },
        "cases": rows,
        "rules": rule_details,
    }


def save(data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "market_traceability.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    s = data["summary"]
    lines = [
        f"# Покрытие кейсов «Маркет» — {data['date']}",
        "",
        f"Источник: `{data['source']}` (84 кейса).",
        f"Автотесты: `market/cases/*.py`, маркер `@case(\"<ID>\")`.",
        "",
        "## Сводка",
        "",
        f"- Всего кейсов: **{s['total']}**",
        f"- Автоматизировано: **{s['automated']}** ({s['coverage_pct']}%)",
        f"- Запланировано (класс A/B, теста ещё нет): **{s['planned']}**",
        f"- Только ручной слой (класс C): **{s['manual']}**",
        f"- Бизнес-правил: **{s.get('rules_total', 0)}**, покрыто: **{s.get('rules_covered', 0)}**, "
        f"частично: **{s.get('rules_partial', 0)}**, запланировано: **{s.get('rules_planned', 0)}**, "
        f"ручных: **{s.get('rules_manual', 0)}**",
        "",
        "| Класс | Кейсов |",
        "|---|---|",
    ]
    for cls in ("A", "B", "C"):
        lines.append(f"| {cls} | {s['by_class'].get(cls, 0)} |")
    lines.append("")

    lines.append("## По приоритетам")
    lines.append("")
    lines.append("| Приоритет | Всего | AUTOMATED | PLANNED | MANUAL |")
    lines.append("|---|---|---|---|---|")
    for prio in ("P0", "P1", "P2"):
        st = s["by_priority"].get(prio)
        if not st:
            continue
        lines.append(f"| {prio} | {st.get('total', 0)} | {st.get('AUTOMATED', 0)} | "
                     f"{st.get('PLANNED', 0)} | {st.get('MANUAL', 0)} |")
    lines.append("")

    lines.append("## По областям")
    lines.append("")
    lines.append("| Область | Всего | AUTOMATED | PLANNED | MANUAL |")
    lines.append("|---|---|---|---|---|")
    for area in sorted(s["by_area"]):
        st = s["by_area"][area]
        lines.append(f"| {area} | {st.get('total', 0)} | {st.get('AUTOMATED', 0)} | "
                     f"{st.get('PLANNED', 0)} | {st.get('MANUAL', 0)} |")
    lines.append("")

    lines.append("## Бизнес-правила (market_rules.yaml)")
    lines.append("")
    rules = data.get("rules") or []
    if rules:
        lines.append("| ID | Правило | Приоритет | Статус | Кейсы |")
        lines.append("|---|---|---|---|---|")
        for r in rules:
            cases_str = ", ".join(
                f"{cid}{'✓' if cid in (r['linked_cases'] or []) else ''}"
                for cid in r["linked_cases"]) or "—"
            lines.append(f"| {r['id']} | {r['title']} | {r['priority']} | "
                         f"{r['status']} | {cases_str} |")
        bad = [r for r in rules if r["unknown_cases"]]
        if bad:
            lines.append("")
            lines.append("Неизвестные ID кейсов в правилах: " + "; ".join(
                f"{r['id']}: {', '.join(r['unknown_cases'])}" for r in bad))
    else:
        lines.append("Файл правил не найден: `requirements/market_rules.yaml`.")
    lines.append("")

    lines.append("## Кейсы")
    lines.append("")
    lines.append("| ID | Название | Область | Приоритет | Класс | Статус | Тест |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in data["cases"]:
        lines.append(
            f"| {r['id']} | {r['title']} | {r['area']} | {r['priority']} | "
            f"{r['class']} | {r['status']} | {r['test_file'] or '—'} |")
    lines.append("")

    planned = [r for r in data["cases"] if r["status"] == "PLANNED"]
    lines.append(f"## Запланировано ({len(planned)})")
    lines.append("")
    if planned:
        lines.append("| ID | Приоритет | Класс | Что нужно |")
        lines.append("|---|---|---|---|")
        for r in planned:
            lines.append(f"| {r['id']} | {r['priority']} | {r['class']} | {r['automation_note']} |")
    else:
        lines.append("Все кейсы классов A/B автоматизированы.")
    lines.append("")

    manual = [r for r in data["cases"] if r["status"] == "MANUAL"]
    lines.append(f"## Ручной слой / внешние интеграции ({len(manual)})")
    lines.append("")
    if manual:
        lines.append("| ID | Приоритет | Причина |")
        lines.append("|---|---|---|")
        for r in manual:
            reason = r["blocked_reason"] or r["automation_note"]
            lines.append(f"| {r['id']} | {r['priority']} | {reason} |")
    else:
        lines.append("Нет.")
    lines.append("")

    (OUT / "market_traceability.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"-> {OUT / 'market_traceability.json'}")
    print(f"-> {OUT / 'market_traceability.md'}")


def main() -> int:
    cases = load_cases()
    if not cases:
        return 1
    data = build(cases, scan_automation(), load_rules())
    save(data)
    s = data["summary"]
    print(f"\nКейсов: {s['total']}, автоматизировано: {s['automated']} "
          f"({s['coverage_pct']}%), запланировано: {s['planned']}, ручных: {s['manual']}")
    print(f"Правил: {s['rules_total']}, покрыто: {s['rules_covered']}, "
          f"частично: {s['rules_partial']}, запланировано: {s['rules_planned']}, "
          f"ручных: {s['rules_manual']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
