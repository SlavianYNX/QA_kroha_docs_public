#!/usr/bin/env python3
"""Инвентаризация пробелов покрытия ретеста.

Считает дефекты из `Дефекты_Кроха_02.12.26.xlsx` (235), которых нет
в `sweep_results.json`, плюс дефекты со статусом NOT CHECKED.

Только чтение. Отчёт: results/qa/coverage_gaps_02.12.json + .md
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import detect_prefix, load_shared, parse_row, XLSX, SHEET  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
RT = BASE / "retest_automation"
SWEEP = RT / "results" / "sweep_results.json"
ALLD = RT / "results" / "all_defects.json"
OUT_JSON = RT / "results" / "qa" / "coverage_gaps_02.12.json"
OUT_MD = RT / "results" / "qa" / "coverage_gaps_02.12.md"


def load_doc():
    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
        shared = load_shared(z, detect_prefix(sheet))
    p = detect_prefix(sheet)
    row_pat = re.compile(
        r"<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>(.*?)</' + p + r"row>", re.S)
    rows = dict(row_pat.findall(sheet))
    doc = {}
    for rn, body in rows.items():
        if rn == "1":
            continue
        c = parse_row(body, shared, p)
        if c.get("A", "").isdigit():
            doc[int(c["A"])] = c
    return doc


def main() -> int:
    doc = load_doc()
    sweep = {int(k): v for k, v in json.loads(SWEEP.read_text(encoding="utf-8")).items()}
    alld = json.loads(ALLD.read_text(encoding="utf-8"))
    alld_ids = set()
    if isinstance(alld, list):
        for e in alld:
            alld_ids.add(int(e.get("id") or e.get("num") or e.get("ID")))
    elif isinstance(alld, dict):
        alld_ids = {int(k) for k in alld.keys()}

    not_checked = sorted(i for i, v in sweep.items()
                         if v.get("verdict") == "NOT CHECKED")
    doc_only = sorted(i for i in doc if i not in sweep)

    rows = []
    for i in doc_only:
        c = doc[i]
        rows.append({
            "id": i,
            "summary": " ".join((c.get("B") or "").split()),
            "severity": " ".join((c.get("C") or "").split()),
            "priority": " ".join((c.get("D") or "").split()),
            "doc_status": (c.get("M") or "").strip(),
            "kind": "doc_only",
            "in_228": i in alld_ids,
        })
    for i in not_checked:
        v = sweep[i]
        d = doc.get(i, {})
        rows.append({
            "id": i,
            "summary": " ".join((d.get("B") or "").split()) or v.get("fact", "")[:80],
            "severity": " ".join((d.get("C") or "").split()),
            "priority": " ".join((d.get("D") or "").split()),
            "doc_status": (d.get("M") or "").strip(),
            "kind": "not_checked",
            "in_228": True,
        })
    rows.sort(key=lambda r: r["id"])

    OUT_JSON.write_text(json.dumps({
        "date": "08.12.2026",
        "doc_total": len(doc),
        "sweep_total": len(sweep),
        "alld_228": len(alld_ids),
        "doc_only": len(doc_only),
        "not_checked": len(not_checked),
        "gaps": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    L = [f"# Пробелы покрытия ретеста (на 08.12.2026)", "",
         f"- Дефектов в документе 02.12.26: **{len(doc)}**",
         f"- Проверено (sweep): **{len(sweep)}**",
         f"- Нет в sweep (doc_only): **{len(doc_only)}**",
         f"- NOT CHECKED в sweep: **{len(not_checked)}**",
         f"- Итого пробелов: **{len(rows)}**", "",
         "| ID | Kind | Severity | Doc M | In228 | Кратко |",
         "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| #{r['id']} | {r['kind']} | {r['severity'][:16]} | "
                 f"{r['doc_status'] or '—'} | {'да' if r['in_228'] else 'нет'} | "
                 f"{r['summary'][:90].replace('|', '/')} |")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"doc={len(doc)} sweep={len(sweep)} alld228={len(alld_ids)}")
    print(f"doc_only={len(doc_only)} not_checked={len(not_checked)} "
          f"total_gaps={len(rows)}")
    print("doc_only:", doc_only)
    print("not_checked:", not_checked)
    print("->", OUT_MD)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
