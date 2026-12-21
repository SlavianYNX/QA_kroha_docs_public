#!/usr/bin/env python3
"""
requirements_traceability.py — матрица прослеживаемости требований «Кроха».

Связывает requirements.yaml -> sweep_results.json -> regression_coverage.csv -> all_defects.json.

Выход: results/qa/requirements_traceability.{json,md}
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

BASE = Path(__file__).resolve().parent
OUT = BASE / "results"
REQ_FILE = BASE / "requirements" / "requirements.yaml"
SWEEP = OUT / "sweep_results.json"
ALL_DEFECTS = OUT / "all_defects.json"
COVERAGE = OUT / "regression_coverage.csv"
QA_DIR = OUT / "qa"
MARKET_CASES = BASE / "requirements" / "market_cases.yaml"
MARKET_TRACE = QA_DIR / "market_traceability.json"

DATE = "02.12.2026"

# Артефакты QA-слоёв для требований source=qa_layer
QA_LAYER_ARTIFACTS = {
    "security": QA_DIR / "security.json",
    "a11y": QA_DIR / "a11y.json",
    "perf": QA_DIR / "perf.json",
    "cross-browser": OUT / "cross_browser" / "summary.json",
}

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def load_requirements() -> list[dict]:
    if not REQ_FILE.exists():
        print(f"FAIL: не найден {REQ_FILE}")
        return []
    if yaml is None:
        print("FAIL: модуль PyYAML не установлен (pip install pyyaml)")
        return []
    data = yaml.safe_load(REQ_FILE.read_text(encoding="utf-8"))
    return data.get("requirements", []) if data else []
def load_json(path: Path) -> dict | list:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_coverage() -> dict[int, dict]:
    """Возвращает {num: coverage_row} из regression_coverage.csv."""
    result = {}
    if not COVERAGE.exists():
        return result
    with COVERAGE.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            try:
                result[int(row["num"])] = row
            except (KeyError, TypeError, ValueError):
                continue
    return result

def load_qa_layer(area: str) -> dict:
    """Метрики QA-слоя из results/qa/<area>.json или cross_browser/summary.json."""
    path = QA_LAYER_ARTIFACTS.get(area)
    if not path or not path.exists():
        return {}
    data = load_json(path)
    if not isinstance(data, dict):
        return {}

    if area == "cross-browser":
        results = []
        for browser, checks in (data.get("summary") or {}).items():
            for name, rec in (checks or {}).items():
                results.append({"id": f"{browser}.{name}",
                                "verdict": rec.get("verdict", ""),
                                "fact": rec.get("fact", "")})
        summary = Counter(r["verdict"] for r in results if r["verdict"])
        return {
            "artifact": str(path.relative_to(BASE)).replace("\\", "/"),
            "mode": "cross-browser",
            "summary": dict(summary),
            "checks": results,
            "diffs": data.get("diffs") or [],
        }

    checks = data.get("checks") or []
    return {
        "artifact": str(path.relative_to(BASE)).replace("\\", "/"),
        "mode": data.get("mode", area),
        "summary": data.get("summary") or {},
        "checks": [{"id": c.get("id", ""), "verdict": c.get("verdict", ""),
                    "fact": c.get("fact", "")} for c in checks],
        "diffs": [],
    }


def qa_layer_status(layer: dict) -> str:
    if not layer:
        return "NOT AUTOMATED"
    s = layer.get("summary") or {}
    if layer.get("diffs"):
        return "FAIL"
    if s.get("FAIL"):
        return "FAIL"
    if s.get("PASS"):
        return "PASS"
    if s.get("WARN"):
        return "WARN"
    return "NOT AUTOMATED"


def build_traceability(requirements: list[dict], sweep: dict, coverage: dict[int, dict], all_defects: list[dict]) -> dict:
    # Индекс дефектов по номеру
    defect_index = {}
    if isinstance(all_defects, list):
        for d in all_defects:
            try:
                defect_index[int(d["num"])] = d
            except (KeyError, TypeError, ValueError):
                continue

    # Какие дефекты покрыты требованиями
    req_defect_map: dict[str, list[int]] = {}
    for r in requirements:
        req_defect_map[r["id"]] = list(r.get("linked_defects", []))

    all_req_defects = set()
    for ids in req_defect_map.values():
        all_req_defects.update(ids)

    sweep_ids = {int(k) for k in sweep.keys()}

    # --- По требованиям ---
    req_details = []
    for r in requirements:
        rid = r["id"]
        linked = r.get("linked_defects", [])
        automatable = r.get("automatable", False)

        # Вердикты по связанным дефектам
        defect_verdicts = {}
        for did in linked:
            rec = sweep.get(str(did))
            if rec:
                defect_verdicts[did] = rec.get("verdict", "NOT CHECKED")

        verdict_counter = Counter(defect_verdicts.values())

        # Есть ли хоть один связанный дефект в sweep (автоматизировано)
        automated_count = sum(1 for did in linked if str(did) in sweep)

        # QA-слой (security/a11y/perf/cross-browser) — отдельный артефакт
        layer = load_qa_layer(r["area"]) if r.get("source") == "qa_layer" else {}
        layer_status = qa_layer_status(layer) if layer else ""

        # Evidence для FAIL/BLOCKED
        missing_evidence = []
        for did, v in defect_verdicts.items():
            if v in ("FAIL", "BLOCKED"):
                rec = sweep.get(str(did), {})
                if not rec.get("fact") and not rec.get("shot"):
                    missing_evidence.append(did)

        # Статус требования (агрегированный)
        if layer:
            req_status = layer_status
            automated_count = len(layer.get("checks") or [])
        elif verdict_counter.get("FAIL"):
            req_status = "FAIL"
        elif verdict_counter.get("BLOCKED"):
            req_status = "BLOCKED"
        elif verdict_counter.get("ERROR"):
            req_status = "ERROR"
        elif automated_count == len(linked) and automated_count > 0 and verdict_counter.get("NOT CHECKED", 0) == 0:
            req_status = "PASS"
        elif automated_count == 0:
            req_status = "NOT AUTOMATED"
        else:
            req_status = "PARTIAL"

        req_details.append({
            "id": rid,
            "title": r["title"],
            "area": r["area"],
            "priority": r["priority"],
            "source": r["source"],
            "automatable": automatable,
            "linked_defects": linked,
            "automated_defects": automated_count,
            "total_defects": len(linked),
            "verdicts": defect_verdicts,
            "verdict_counter": dict(verdict_counter),
            "req_status": req_status,
            "missing_evidence": missing_evidence,
            "qa_layer": {
                "artifact": layer.get("artifact", ""),
                "summary": layer.get("summary", {}),
                "checks": len(layer.get("checks") or []),
                "diffs": layer.get("diffs", []),
            } if layer else {},
        })

    # --- Дефекты без требований ---
    defects_without_req = sorted(sweep_ids - all_req_defects)
    defect_without_req_details = []
    for did in defects_without_req:
        rec = sweep.get(str(did), {})
        defect_without_req_details.append({
            "defect_id": did,
            "verdict": rec.get("verdict", "NOT CHECKED"),
            "group": rec.get("group", "—"),
            "fact": rec.get("fact", "")[:200],
        })

    # --- Требования без покрытия ---
    req_without_coverage = [
        r for r in req_details
        if r["automatable"] is True and r["automated_defects"] == 0
        and not r.get("qa_layer")
    ]

    # --- Статистика ---
    total_req = len(requirements)
    automated_req = sum(1 for r in req_details if r["automated_defects"] > 0)
    not_automated_req = sum(1 for r in req_details if r["automated_defects"] == 0 and r["automatable"] is True)
    partial_req = sum(1 for r in req_details if r["req_status"] == "PARTIAL")
    fail_req = sum(1 for r in req_details if r["req_status"] == "FAIL")
    blocked_req = sum(1 for r in req_details if r["req_status"] == "BLOCKED")

    priority_stats: dict[str, dict] = defaultdict(lambda: {"total": 0, "automated": 0, "fail": 0, "blocked": 0})
    for r in req_details:
        p = r["priority"]
        priority_stats[p]["total"] += 1
        if r["automated_defects"] > 0:
            priority_stats[p]["automated"] += 1
        if r["req_status"] == "FAIL":
            priority_stats[p]["fail"] += 1
        if r["req_status"] == "BLOCKED":
            priority_stats[p]["blocked"] += 1

    area_stats: dict[str, dict] = defaultdict(lambda: {"total": 0, "automated": 0, "fail": 0, "blocked": 0})
    for r in req_details:
        a = r["area"]
        area_stats[a]["total"] += 1
        if r["automated_defects"] > 0:
            area_stats[a]["automated"] += 1
        if r["req_status"] == "FAIL":
            area_stats[a]["fail"] += 1
        if r["req_status"] == "BLOCKED":
            area_stats[a]["blocked"] += 1

    # --- Кейсы «Маркет» (84 кейса из docx) ---
    market = {}
    if MARKET_CASES.exists() and yaml is not None:
        mc = yaml.safe_load(MARKET_CASES.read_text(encoding="utf-8")) or {}
        cases = mc.get("cases", [])
        trace = load_json(MARKET_TRACE)
        msum = (trace.get("summary") if isinstance(trace, dict) else {}) or {}
        market = {
            "source": mc.get("source", MARKET_CASES.name),
            "total": len(cases),
            "automated": msum.get("automated", 0),
            "planned": msum.get("planned", len(cases)),
            "manual": msum.get("manual", 0),
            "by_class": msum.get("by_class", {}),
            "artifact": "results/qa/market_traceability.md",
        }

    return {
        "date": DATE,
        "stand": "https://cu890693.tw1.ru/index.php",
        "summary": {
            "total_requirements": total_req,
            "automated_requirements": automated_req,
            "not_automated_requirements": not_automated_req,
            "partial_requirements": partial_req,
            "fail_requirements": fail_req,
            "blocked_requirements": blocked_req,
            "defects_without_requirements": len(defects_without_req),
            "requirements_without_coverage": len(req_without_coverage),
            "market_cases_total": market.get("total", 0),
            "market_cases_automated": market.get("automated", 0),
        },
        "priority_stats": dict(priority_stats),
        "area_stats": dict(area_stats),
        "requirements": req_details,
        "defects_without_requirements": defect_without_req_details,
        "requirements_without_coverage": req_without_coverage,
        "market": market,
    }


def save_traceability(data: dict) -> None:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    json_path = QA_DIR / "requirements_traceability.json"
    md_path = QA_DIR / "requirements_traceability.md"

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        f"# Матрица прослеживаемости требований — {data['date']}",
        "",
        f"Стенд: `{data['stand']}`",
        "",
        "## Сводка",
        "",
    ]
    s = data["summary"]
    lines.append(f"- Всего требований: **{s['total_requirements']}**")
    lines.append(f"- Автоматизировано: **{s['automated_requirements']}**")
    lines.append(f"- Не автоматизировано (automatable=true, нет проверок): **{s['not_automated_requirements']}**")
    lines.append(f"- Частично автоматизировано: **{s['partial_requirements']}**")
    lines.append(f"- Требования со статусом FAIL: **{s['fail_requirements']}**")
    lines.append(f"- Требования со статусом BLOCKED: **{s['blocked_requirements']}**")
    lines.append(f"- Дефектов без требований: **{s['defects_without_requirements']}**")
    lines.append(f"- Требований без покрытия: **{s['requirements_without_coverage']}**")
    if data.get("market"):
        m = data["market"]
        lines.append(f"- Кейсов «Маркет» (docx): **{m['total']}**, "
                     f"автоматизировано: **{m['automated']}**, "
                     f"запланировано: **{m['planned']}**, "
                     f"ручных: **{m['manual']}** — см. `{m['artifact']}`")
    lines.append("")

    lines.append("## По приоритетам")
    lines.append("")
    lines.append("| Приоритет | Всего | Автоматизировано | FAIL | BLOCKED |")
    lines.append("|---|---|---|---|---|")
    for prio in ("P0", "P1", "P2", "P3"):
        st = data["priority_stats"].get(prio, {})
        lines.append(
            f"| {prio} | {st.get('total', 0)} | {st.get('automated', 0)} | "
            f"{st.get('fail', 0)} | {st.get('blocked', 0)} |"
        )
    lines.append("")

    lines.append("## По областям")
    lines.append("")
    lines.append("| Область | Всего | Автоматизировано | FAIL | BLOCKED |")
    lines.append("|---|---|---|---|---|")
    for area in sorted(data["area_stats"]):
        st = data["area_stats"][area]
        lines.append(
            f"| {area} | {st['total']} | {st['automated']} | {st['fail']} | {st['blocked']} |"
        )
    lines.append("")

    lines.append("## Требования (подробно)")
    lines.append("")
    lines.append(
        "| ID | Название | Область | Приоритет | Автоматизировано | Статус | Вердикты дефектов |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for r in data["requirements"]:
        verdicts_str = "; ".join(f"#{d}={v}" for d, v in r["verdicts"].items()) or "—"
        auto_str = f"{r['automated_defects']}/{r['total_defects']}"
        if r.get("qa_layer"):
            qa = r["qa_layer"]
            summary = ", ".join(f"{k}={v}" for k, v in qa["summary"].items()) or "нет данных"
            verdicts_str = f"{qa['artifact'] or '—'} ({summary})"
            auto_str = f"{r['automated_defects']} пров."
        lines.append(
            f"| {r['id']} | {r['title']} | {r['area']} | {r['priority']} | "
            f"{auto_str} | {r['req_status']} | {verdicts_str} |"
        )
    lines.append("")

    lines.append("## Дефекты без требований (в sweep, но не покрыты)")
    lines.append("")
    if data["defects_without_requirements"]:
        lines.append("| Дефект | Вердикт | Группа | Факт |")
        lines.append("|---|---|---|---|")
        for d in data["defects_without_requirements"]:
            lines.append(f"| #{d['defect_id']} | {d['verdict']} | {d['group']} | {d['fact']} |")
    else:
        lines.append("Все дефекты в sweep покрыты требованиями.")
    lines.append("")

    lines.append("## Требования без покрытия (automatable=true, нет связанных дефектов в sweep)")
    lines.append("")
    if data["requirements_without_coverage"]:
        lines.append("| ID | Название | Область | Приоритет |")
        lines.append("|---|---|---|---|")
        for r in data["requirements_without_coverage"]:
            lines.append(f"| {r['id']} | {r['title']} | {r['area']} | {r['priority']} |")
    else:
        lines.append("Все automatable-требования имеют хотя бы один связанный дефект в sweep.")
    lines.append("")

    lines.append("## Кейсы «Маркет» (84 кейса из market-functional-testcases.docx)")
    lines.append("")
    if data.get("market"):
        m = data["market"]
        lines.append(f"- Всего: **{m['total']}**, автоматизировано: **{m['automated']}**, "
                     f"запланировано: **{m['planned']}**, только ручных: **{m['manual']}**")
        lines.append(f"- Классы A/B/C: " + ", ".join(
            f"{k}={v}" for k, v in sorted(m["by_class"].items())))
        lines.append(f"- Подробная матрица: `{m['artifact']}`")
        lines.append("- Генерация реестра кейсов: `python retest_automation/build_market_cases.py`")
        lines.append("- Пересчёт покрытия: `python retest_automation/market_traceability.py`")
    else:
        lines.append("Реестр кейсов не найден: запусти `build_market_cases.py`.")
    lines.append("")

    lines.append("## Требования с отсутствующим evidence (FAIL/BLOCKED без fact/shot)")
    lines.append("")
    missing_ev = [(r["id"], did) for r in data["requirements"] for did in r["missing_evidence"]]
    if missing_ev:
        lines.append("| Требование | Дефект |")
        lines.append("|---|---|")
        for rid, did in missing_ev:
            lines.append(f"| {rid} | #{did} |")
    else:
        lines.append("Нет требований с отсутствующим evidence.")
    lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"-> {json_path}")
    print(f"-> {md_path}")


def main(argv: list[str] | None = None) -> int:
    requirements = load_requirements()
    if not requirements:
        return 1
    sweep = load_json(SWEEP)
    coverage = load_coverage()
    all_defects = load_json(ALL_DEFECTS)
    if isinstance(all_defects, dict):
        all_defects = all_defects.get("defects", [])

    data = build_traceability(requirements, sweep, coverage, all_defects)
    save_traceability(data)

    s = data["summary"]
    print(f"\nТребований: {s['total_requirements']}, "
          f"автоматизировано: {s['automated_requirements']}, "
          f"не автоматизировано: {s['not_automated_requirements']}, "
          f"FAIL: {s['fail_requirements']}, BLOCKED: {s['blocked_requirements']}")
    print(f"Дефектов без требований: {s['defects_without_requirements']}")
    print(f"Требований без покрытия: {s['requirements_without_coverage']}")
    if data.get("market"):
        m = data["market"]
        print(f"Кейсов «Маркет»: {m['total']}, автоматизировано: {m['automated']}, "
              f"запланировано: {m['planned']}, ручных: {m['manual']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())