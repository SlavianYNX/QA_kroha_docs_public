#!/usr/bin/env python3
"""market_results.py — сводка последнего прогона «Маркет» из JUnit XML.

Читает results/qa/market_junit.xml (пишется `harness.py market`) и сопоставляет
тесты с ID кейсов по маркерам @case("<ID>") в market/cases/*.py.

Выход: results/qa/market_run.{json,md}
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
XML = BASE / "results" / "qa" / "market_junit.xml"
CASES_DIR = ROOT / "market" / "cases"
OUT = BASE / "results" / "qa"
DATE = "02.12.2026"

CASE_RE = re.compile(r"@case\(\s*[\"']([A-Z]{2,4}\d{2})[\"']\s*\)\s*(?:\n\s*@[^\n]*)*\n\s*def\s+(\w+)")
PLAIN_DEF = re.compile(r"def\s+(\w+)")


def map_functions() -> dict[str, str]:
    """{имя тестовой функции: ID кейса} по исходникам."""
    result: dict[str, str] = {}
    if not CASES_DIR.exists():
        return result
    for path in sorted(CASES_DIR.rglob("test_*.py")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for cid, fn in CASE_RE.findall(text):
            result[fn] = cid
    return result


def parse_junit(path: Path) -> list[dict]:
    tree = ET.parse(path)
    rows = []
    for tc in tree.iter("testcase"):
        name = tc.get("name", "")
        base = re.sub(r"\[.*\]$", "", name)
        status = "PASS"
        message = ""
        for tag, st in (("failure", "FAIL"), ("error", "ERROR"), ("skipped", "SKIP")):
            node = tc.find(tag)
            if node is not None:
                status = st
                message = (node.get("message") or (node.text or "")).strip()
                break
        rows.append({"test": base, "status": status, "time": tc.get("time", ""),
                     "message": message[:300]})
    return rows


def main() -> int:
    if not XML.exists():
        print(f"Нет {XML} — сначала `python harness.py market ...`")
        return 1
    fn_map = map_functions()
    tests = parse_junit(XML)
    for t in tests:
        t["case"] = fn_map.get(t["test"], "")

    counter = Counter(t["status"] for t in tests)
    by_case = {t["case"]: t["status"] for t in tests if t["case"]}

    data = {
        "date": DATE,
        "stand": "https://cu890693.tw1.ru/index.php",
        "summary": {
            "total": len(tests),
            "pass": counter.get("PASS", 0),
            "fail": counter.get("FAIL", 0),
            "error": counter.get("ERROR", 0),
            "skip": counter.get("SKIP", 0),
            "cases_covered": len(by_case),
        },
        "tests": tests,
        "cases": by_case,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "market_run.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Прогон «Маркет» — {DATE}",
        "",
        f"Стенд: `{data['stand']}`",
        "",
        "## Сводка",
        "",
        f"- Тестов: **{data['summary']['total']}**",
        f"- PASS: **{data['summary']['pass']}**",
        f"- FAIL: **{data['summary']['fail']}**",
        f"- ERROR: **{data['summary']['error']}**",
        f"- SKIP: **{data['summary']['skip']}**",
        f"- Кейсов покрыто: **{data['summary']['cases_covered']}**",
        "",
        "## Результаты",
        "",
        "| Кейс | Тест | Статус | Время, с | Комментарий |",
        "|---|---|---|---|---|",
    ]
    for t in tests:
        msg = t["message"].replace("|", "\\|").replace("\n", " ")[:200]
        lines.append(f"| {t['case'] or '—'} | {t['test']} | **{t['status']}** | "
                     f"{t['time']} | {msg} |")
    lines.append("")
    (OUT / "market_run.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"-> {OUT / 'market_run.json'}")
    print(f"-> {OUT / 'market_run.md'}")
    print(f"Тестов: {data['summary']['total']}, PASS: {data['summary']['pass']}, "
          f"FAIL: {data['summary']['fail']}, SKIP: {data['summary']['skip']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
