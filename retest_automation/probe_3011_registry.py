#!/usr/bin/env python3
"""Проверка покрытия и статусов в Дефекты_Кроха_30.11.26.xlsx без openpyxl styles."""
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
XLSX = BASE / "Дефекты_Кроха_30.11.26.xlsx"
RESULTS = BASE / "retest_automation" / "results" / "sweep_results.json"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def col_letters(ref):
    m = re.match(r"([A-Z]+)", ref)
    return m.group(1) if m else ""


def read_xlsx(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        sheet_name = "xl/worksheets/sheet1.xml"
        if sheet_name not in names:
            sheets = [n for n in names if n.startswith("xl/worksheets/sheet")]
            sheet_name = sheets[0] if sheets else None
        raw = z.read(sheet_name).decode("utf-8", errors="replace")
        sst = []
        if "xl/sharedStrings.xml" in names:
            sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            sst = ["".join(t.text or "" for t in si.iter(NS + "t"))
                   for si in sst_root.findall(NS + "si")]
        root = ET.fromstring(raw)
    rows = {}
    for row in root.iter(NS + "row"):
        rn = int(row.attrib.get("r", "0"))
        cells = {}
        for c in row.findall(NS + "c"):
            ref = c.attrib.get("r", "")
            col = col_letters(ref)
            t = c.attrib.get("t")
            v = c.find(NS + "v")
            if t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(NS + "t"))
            elif t == "s" and v is not None and v.text is not None:
                idx = int(v.text)
                val = sst[idx] if idx < len(sst) else f"#sst{idx}"
            elif v is not None and v.text is not None:
                val = v.text
            else:
                val = "".join(x.text or "" for x in c.iter(NS + "t"))
            cells[col] = val
        rows[rn] = cells
    return rows


def main():
    rows = read_xlsx(XLSX)
    # Find header row
    header_row = None
    for rn in sorted(rows):
        vals = rows[rn]
        if "A" in vals and str(vals.get("A", "")).strip() in ("№", "No", "N", "#"):
            header_row = rn
            break
    if header_row is None:
        # fallback: look for known headers
        for rn in sorted(rows):
            vals = list(rows[rn].values())
            if any("Summary" in str(v) for v in vals) or any("Статус" in str(v) for v in vals):
                header_row = rn
                break
    print("header_row", header_row)
    headers = rows.get(header_row, {})
    print("headers", headers)

    # Collect data rows
    data = []
    for rn in sorted(rows):
        if rn <= (header_row or 0):
            continue
        r = rows[rn]
        num_raw = str(r.get("A", "")).strip()
        if not num_raw:
            continue
        m = re.match(r"(\d+)", num_raw)
        if not m:
            continue
        num = int(m.group(1))
        data.append({"row": rn, "num": num, **r})

    print("data_rows", len(data))
    nums = [d["num"] for d in data]
    print("min_max", min(nums), max(nums))
    print("unique", len(set(nums)), "dupes", [n for n,c in Counter(nums).items() if c>1])

    # Status column candidates - M is common in this project
    status_cols = []
    for col, h in headers.items():
        hs = str(h).strip().lower()
        if "статус" in hs or "status" in hs or "вердикт" in hs or "result" in hs:
            status_cols.append((col, h))
    print("status_like_cols", status_cols)

    # Show distribution for each status-like col
    for col, h in status_cols:
        c = Counter()
        for d in data:
            v = str(d.get(col, "")).strip()
            c[v or "<empty>"] += 1
        print(f"== {col} {h}")
        for k, v in c.most_common():
            print(f"  {v:4d}  {k}")

    # Coverage vs sweep_results
    sweep = {}
    if RESULTS.exists():
        sweep = {int(k): v for k, v in json.loads(RESULTS.read_text(encoding="utf-8")).items()}
    print("sweep_results", len(sweep))
    in_sweep = [d["num"] for d in data if d["num"] in sweep]
    not_in_sweep = [d["num"] for d in data if d["num"] not in sweep]
    print("covered_by_sweep", len(in_sweep))
    print("not_in_sweep", len(not_in_sweep), not_in_sweep[:60])

    # Compare M/status against sweep verdict where both exist
    # Try to identify main status col (M or with 'Статус в реестре')
    main_status_col = None
    for col, h in status_cols:
        if col == "M" or "статус в реестре" in str(h).lower():
            main_status_col = col
            break
    if not main_status_col and status_cols:
        main_status_col = status_cols[0][0]
    print("main_status_col", main_status_col)

    mismatches = []
    for d in data:
        n = d["num"]
        sv = sweep.get(n)
        if not sv:
            continue
        doc_status = str(d.get(main_status_col, "")).strip() if main_status_col else ""
        sweep_verdict = sv.get("verdict", "")
        mismatches.append((n, doc_status, sweep_verdict))
    # summarize mismatches
    mismatch_counts = Counter((ds, sv) for _,ds,sv in mismatches)
    print("status_vs_sweep")
    for (ds, sv), c in mismatch_counts.most_common():
        print(f"  {c:4d}  doc={ds!r}  sweep={sv!r}")

    # Show rows where sweep says PASS/FAIL/BLOCKED but doc differs notably
    interesting = []
    for n, ds, sv in mismatches:
        ds_n = ds.upper()
        if sv == "PASS" and ds_n not in ("PASSED", "PASS", "CLOSED", "FIXED", ""):
            interesting.append((n, ds, sv))
        elif sv == "FAIL" and ds_n not in ("FAILED", "FAIL", "OPEN", "REOPENED", ""):
            interesting.append((n, ds, sv))
        elif sv == "BLOCKED" and ds_n not in ("BLOCKED", "NA", "N/A", ""):
            interesting.append((n, ds, sv))
    print("interesting_mismatches", len(interesting))
    for x in interesting[:80]:
        print(" ", x)

    # Per-row detail for all data rows - compact
    print("\nDETAIL")
    for d in data:
        n = d["num"]
        parts = [f"#{n}"]
        for col, h in status_cols:
            v = str(d.get(col, "")).strip().replace("\n", " ")[:60]
            parts.append(f"{col}={v!r}")
        sv = sweep.get(n)
        if sv:
            parts.append(f"sweep={sv['verdict']}")
        else:
            parts.append("sweep=NONE")
        print(" | ".join(parts))


if __name__ == "__main__":
    main()
