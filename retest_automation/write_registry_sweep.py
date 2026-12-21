#!/usr/bin/env python3
"""Переносит результаты широкого свита (142 дефекта) в реестр 23.11.26.

Колонка M обновляется только для однозначных FAIL; PASS уже стоит в реестре,
BLOCKED не меняет старый статус. Детали R–V перезаписываются для всех
142 проверенных позиций.
"""
import json
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from sweep_notes import IMPORTANT, uncovered_reason
from sweep_utils import BASE, OUT
from write_registry_results import make_cell, row_map, SHEET


def prefix(sheet_xml):
    return "s:" if "<s:worksheet" in sheet_xml else ""

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TARGETS = [
    BASE.parent / "Дефекты_Кроха_23.11.26.xlsx",
    BASE.parent / "Дефекты_Кроха_23.11.26_результаты.xlsx",
]
HEADERS = ["Вердикт свита 25.11.2026", "Факт по свиту", "Скриншот свита",
           "Дата свита", "Комментарий / источник"]
COLS = "RSTUV"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def set_cells(body, rnum, mapping, p):
    for col, value in mapping.items():
        ref = f"{col}{rnum}"
        pat = re.compile(r'<' + p + r'c\b[^>]*\br="' + re.escape(ref) +
                         r'"[^>]*?(?:/>|>.*?</' + p + r'c>)', re.S)
        m = pat.search(body)
        style = ""
        if m:
            sm = re.search(r'\bs="([^"]+)"', m.group(0))
            if sm:
                style = f' s="{sm.group(1)}"'
        new = make_cell(ref, value, p, style)
        if m:
            body = body[:m.start()] + new + body[m.end():]
        else:
            body += new
    return body


def process(path, results, defects):
    backup = path.with_name(path.stem + ".bak_25.11.26_sweep.xlsx")
    if not backup.exists():
        shutil.copy2(path, backup)
    tmp = path.with_name(path.stem + ".tmp_sweep.xlsx")
    with zipfile.ZipFile(path) as z:
        sheet = z.read(SHEET).decode("utf-8")
        p = prefix(sheet)
        sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        shared = ["".join(t.text or "" for t in si.iter(NS + "t"))
                  for si in sst_root.findall(NS + "si")]
        rmap = row_map(sheet, shared, p)
        missing = sorted(set(int(n) for n in results) - set(rmap))
        if missing:
            raise RuntimeError(f"нет в реестре: {missing}")

        summaries = {d["num"]: d["summary"] for d in defects}
        row_pat = re.compile(
            r'(<' + p + r'row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</' + p + r'row>)', re.S)

        def repl(m):
            n = int(m.group(2))
            if n == 1:
                body = set_cells(m.group(3), 1, dict(zip(COLS, HEADERS)), p)
            else:
                num = next((k for k, v in rmap.items() if v == n), None)
                if num is None or str(num) not in results:
                    return m.group(0)
                v = results[str(num)]
                note = IMPORTANT.get(num, "")
                comment = (f"Группа {v.get('group','')}; стенд cu890693.tw1.ru. "
                           + (note or ""))
                mapping = dict(zip(COLS, [
                    v.get("verdict", ""), v.get("fact", ""), v.get("shot", ""),
                    v.get("date", "25.11.2026"), comment]))
                if v.get("verdict") == "FAIL":
                    mapping["M"] = "FAILED"
                body = set_cells(m.group(3), n, mapping, p)
            return m.group(1) + body + m.group(4)

        sheet = row_pat.sub(repl, sheet)
        sheet = re.sub(r'(<' + p + r'dimension ref="A1:)[A-Z]+(\d+")',
                       lambda m: m.group(1) + "Z" + m.group(2), sheet, count=1)
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            for info in z.infolist():
                data = sheet.encode("utf-8") if info.filename == SHEET \
                    else z.read(info.filename)
                out.writestr(info, data)
    shutil.move(tmp, path)
    print("обновлён:", path.name, "| строк:", len(results), "| бэкап:", backup.name)


def main():
    results = json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8"))
    defects = json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))
    for p in TARGETS:
        process(p, results, defects)
    return 0


if __name__ == "__main__":
    sys.exit(main())
