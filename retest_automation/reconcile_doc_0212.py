#!/usr/bin/env python3
"""Сверка реестра `Дефекты_Кроха_02.12.26.xlsx` с нашим `sweep_results.json`.

Скрипт НЕ меняет вердикты нашего ретеста: `sweep_results.json` остаётся
источником истины по доказанным вердиктам, а статусы из нового реестра
(колонка M) фиксируются рядом как `doc_status` в отдельном отчёте.

Почему не перезаписываем: в новом реестре M — статус со слов заказчика
(202 PASSED), у нас — 151 PASS по фактам перепроверки на стенде. Автоматическая
перезапись уничтожила бы доказательства и рассогласовала `harness.py audit`
(реестр 30.11.26 ↔ sweep ↔ матрица). Расхождения выносятся на решение.

Выход:
  results/qa/doc_sync_02.12.json
  results/qa/doc_sync_02.12.md
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import detect_prefix, load_shared, parse_row, XLSX, SHEET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
SWEEP = BASE / "retest_automation" / "results" / "sweep_results.json"
OUT_DIR = BASE / "retest_automation" / "results" / "qa"
DATE = "02.12.2026"

VERDICT = {
    "PASSED": "PASS",
    "FAILED": "FAIL",
    "BLOCKED": "BLOCKED",
    "NOT CHECKED": "NOT CHECKED",
    "NOT APPLICABLE": "PASS",
}


def load_doc() -> dict[int, dict]:
    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
    p = detect_prefix(sheet)
    with zipfile.ZipFile(XLSX) as z:
        shared = load_shared(z, p)
    row_pat = re.compile(r"<" + p + r"row\b[^>]*\br=\"(\d+)\"[^>]*>(.*?)</" + p + r"row>", re.S)
    rows = dict(row_pat.findall(sheet))
    doc: dict[int, dict] = {}
    for rn, body in rows.items():
        if rn == "1":
            continue
        c = parse_row(body, shared, p)
        if c.get("A", "").isdigit():
            doc[int(c["A"])] = c
    return doc


def main() -> int:
    doc = load_doc()
    sweep = json.loads(SWEEP.read_text(encoding="utf-8"))
    ours = {int(k): v for k, v in sweep.items()}

    doc_only: list[dict] = []
    conflicts: list[dict] = []
    stats: dict[str, Counter] = {"agree": Counter(), "conflict": Counter()}

    for num, c in sorted(doc.items()):
        raw = (c.get("M") or "").strip()
        if not raw:
            continue
        doc_verdict = VERDICT.get(raw, raw)
        entry = ours.get(num)
        row = {
            "id": num,
            "summary": c.get("B", ""),
            "severity": c.get("C", ""),
            "priority": c.get("D", ""),
            "doc_status": raw,
            "doc_verdict": doc_verdict,
            "doc_retest": c.get("R", ""),
            "doc_fact": c.get("S", ""),
            "doc_date": c.get("T", ""),
            "doc_evidence": c.get("U", ""),
            "doc_comment": c.get("V", ""),
        }
        if entry is None:
            doc_only.append(row)
            continue
        row["sweep_verdict"] = entry.get("verdict", "")
        row["sweep_fact"] = entry.get("fact", "")
        row["sweep_date"] = entry.get("date", "")
        if entry.get("verdict", "") == doc_verdict:
            stats["agree"][doc_verdict] += 1
        else:
            stats["conflict"][f'{entry.get("verdict", "")}->{doc_verdict}'] += 1
            conflicts.append(row)

    # только ID, которые есть у нас, но отсутствуют в новом реестре
    sweep_only = [n for n in sorted(ours) if n not in doc]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "date": DATE,
        "doc": "Дефекты_Кроха_02.12.26.xlsx (колонка M = статус заказчика)",
        "sweep": "retest_automation/results/sweep_results.json",
        "doc_defects": len(doc),
        "sweep_defects": len(ours),
        "doc_only": doc_only,
        "sweep_only": sweep_only,
        "conflicts": conflicts,
        "counts": {
            "doc_statuses": dict(Counter((c.get("M") or "").strip()
                                         for c in doc.values())),
            "sweep_verdicts": dict(Counter(v.get("verdict", "")
                                           for v in ours.values())),
            "agree": dict(stats["agree"]),
            "conflicts": len(conflicts),
            "conflict_kinds": dict(stats["conflict"]),
        },
    }
    (OUT_DIR / "doc_sync_02.12.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# Сверка реестра 02.12.26 и нашего ретеста",
        "",
        f"**Дата:** {DATE}",
        f"**Источник статусов заказчика:** `{XLSX.name}`, колонка M.",
        "**Источник наших вердиктов:** `results/sweep_results.json`.",
        "",
        "Вердикты нашего ретеста **не перезаписаны**: они подтверждены прогонами,",
        "а M нового реестра — статус со слов заказчика. Расхождения ниже.",
        "",
        "## Сводка",
        "",
        f"- Дефектов в новом реестре: **{len(doc)}**",
        f"- Записей в нашем sweep: **{len(ours)}**",
        f"- Совпало вердиктов: **{dict(stats['agree'])}**",
        f"- Расхождений: **{len(conflicts)}**",
        f"- Только в новом реестре (нет в нашем наборе): **{len(doc_only)}**",
        f"- Только в нашем наборе: **{len(sweep_only)}**",
        "",
        "## Расхождения (наш вердикт → статус заказчика)",
        "",
        "| ID | Severity | Наш вердикт | Статус M | Кратко |",
        "|---|---|---|---|---|",
    ]
    for r in conflicts:
        lines.append(
            f"| #{r['id']} | {r['severity']} | {r['sweep_verdict']} | "
            f"{r['doc_status']} | {r['summary'][:70]} |"
        )
    lines += [
        "",
        "## Только в новом реестре",
        "",
        "| ID | Severity | Статус M | Ретест 02.12 | Кратко |",
        "|---|---|---|---|---|",
    ]
    for r in doc_only:
        lines.append(
            f"| #{r['id']} | {r['severity']} | {r['doc_status']} | "
            f"{r['doc_retest'] or '-'} | {r['summary'][:70]} |"
        )
    (OUT_DIR / "doc_sync_02.12.md").write_text("\n".join(lines) + "\n",
                                               encoding="utf-8")

    print(f"doc={len(doc)} sweep={len(ours)} agree={dict(stats['agree'])} "
          f"conflicts={len(conflicts)} doc_only={len(doc_only)} "
          f"sweep_only={len(sweep_only)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
