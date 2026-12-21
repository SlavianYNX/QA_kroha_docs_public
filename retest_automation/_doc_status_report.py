#!/usr/bin/env python3
"""Статусы всех дефектов из `Дефекты_Кроха_02.12.26.xlsx` (колонка M)
с перекрёстной сверкой с нашим ретестом (sweep_results.json).

Только чтение, ничего не меняет. Отчёт: results/qa/doc_status_02.12.md
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import detect_prefix, load_shared, parse_row, XLSX, SHEET  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
SWEEP = BASE / "retest_automation" / "results" / "sweep_results.json"
OUT = BASE / "retest_automation" / "results" / "qa" / "doc_status_02.12.md"

VERDICT = {"PASSED": "PASS", "FAILED": "FAIL", "BLOCKED": "BLOCKED",
           "NOT CHECKED": "NOT CHECKED", "NOT APPLICABLE": "PASS"}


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
    ours = {int(k): v for k, v in
            json.loads(SWEEP.read_text(encoding="utf-8")).items()}

    groups: dict[str, list] = {"PASSED": [], "FAILED": [], "BLOCKED": [],
                               "NOT CHECKED": [], "": []}
    for num, c in sorted(doc.items()):
        st = (c.get("M") or "").strip()
        entry = ours.get(num)
        groups[st if st in groups else ""].append({
            "id": num,
            "summary": " ".join((c.get("B") or "").split()),
            "severity": (c.get("C") or "").strip(),
            "doc_status": st,
            "sweep": entry.get("verdict", "") if entry else "",
            "sweep_fact": (entry.get("fact", "") if entry else ""),
        })

    agree = Counter()
    conflicts = []
    for rows in groups.values():
        for r in rows:
            dv = VERDICT.get(r["doc_status"], r["doc_status"]) if r["doc_status"] else ""
            if not r["sweep"]:
                continue
            if dv == r["sweep"]:
                agree[dv] += 1
            else:
                conflicts.append((r, dv))

    L: list[str] = []
    a = L.append
    a("# Статусы дефектов из документа `Дефекты_Кроха_02.12.26.xlsx`")
    a("")
    a("Колонка **M** — статус заказчика; **«наш»** — вердикт полного")
    a("регресса 08.12.2026 (`sweep_results.json`).")
    a("")
    a("## Сводка")
    a("")
    a(f"- Всего дефектов в документе: **{len(doc)}**")
    for k, label in (("PASSED", "Исправлено (M=PASSED)"),
                     ("FAILED", "Не исправлено (M=FAILED)"),
                     ("BLOCKED", "Заблокировано (M=BLOCKED)"),
                     ("NOT CHECKED", "Не проверено заказчиком (M=NOT CHECKED)"),
                     ("", "Без статуса (M пусто)")):
        a(f"- {label}: **{len(groups[k])}**")
    a(f"- Согласовано с нашим ретестом: **{dict(agree)}**; "
      f"расхождений: **{len(conflicts)}**")
    a("")

    def table(title, rows, mark=True):
        a(f"## {title} ({len(rows)})")
        a("")
        a("| ID | Severity | Наш ретест | Кратко |")
        a("|---|---|---|---|")
        for r in rows:
            ours_v = r["sweep"] or "— (не в наборе)"
            short = r["summary"][:80].replace("|", "/")
            a(f"| #{r['id']} | {r['severity'][:18]} | {ours_v} | {short} |")
        a("")

    table("НЕ ИСПРАВЛЕНО (M=FAILED)", groups["FAILED"])
    table("ЗАБЛОКИРОВАНО (M=BLOCKED)", groups["BLOCKED"])
    table("НЕ ПРОВЕРЕНО заказчиком (M=NOT CHECKED)", groups["NOT CHECKED"])

    a("## РАСХОЖДЕНИЯ: документ vs наш ретест (19)")
    a("")
    a("| ID | Документ M | Наш вердикт | Кратко |")
    a("|---|---|---|---|")
    for r, dv in conflicts:
        a(f"| #{r['id']} | {r['doc_status']} | {r['sweep']} | "
          f"{r['summary'][:70].replace('|', '/')} |")
    a("")

    # исправлено: компактный список ID с пометкой не-PASS у нас
    a(f"## ИСПРАВЛЕНО (M=PASSED) ({len(groups['PASSED'])}) — ID")
    a("")
    ok, bad = [], []
    for r in groups["PASSED"]:
        (ok if r["sweep"] == "PASS" else bad).append(r)
    a(f"Наш ретест тоже PASS: **{len(ok)}**")
    a("")
    a(", ".join(f"#{r['id']}" for r in ok))
    a("")
    a(f"Наш ретест НЕ PASS: **{len(bad)}**")
    a("")
    a("| ID | Наш ретест | Кратко |")
    a("|---|---|---|")
    for r in bad:
        a(f"| #{r['id']} | {r['sweep'] or '— (не в наборе)'} | "
          f"{r['summary'][:70].replace('|', '/')} |")
    a("")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"doc={len(doc)} PASSED={len(groups['PASSED'])} "
          f"FAILED={len(groups['FAILED'])} BLOCKED={len(groups['BLOCKED'])} "
          f"NOT_CHECKED={len(groups['NOT CHECKED'])} "
          f"agree={dict(agree)} conflicts={len(conflicts)}")
    print("->", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
