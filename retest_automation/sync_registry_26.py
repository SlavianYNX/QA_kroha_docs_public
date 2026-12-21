#!/usr/bin/env python3
"""Синхронизировать результаты ретеста в Дефекты_Кроха_26_11_26.xlsx.

Правятся только колонка M и детали R–V (плюс заголовки R1:V1).
Колонки A–L и N, а также дефекты 229–234 и непроверенные позиции не трогаются.
Файл правится напрямую через zip/XML: openpyxl не читает его стили.
"""
import json
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from sweep_notes import IMPORTANT
from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
PATH = BASE / "Дефекты_Кроха_26_11_26.xlsx"
BACKUP = PATH.with_name(PATH.stem + ".bak_before_sync.xlsx")
TMP = PATH.with_name(PATH.stem + ".tmp_sync.xlsx")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SHEET = "xl/worksheets/sheet1.xml"
HEADERS = ["Вердикт ретеста 25.11.2026", "Факт по ретесту",
           "Скриншот ретеста", "Дата ретеста", "Комментарий / источник"]
DETAIL_COLS = "RSTUV"
STATUS = {"PASS": "PASSED", "FAIL": "FAILED", "BLOCKED": "BLOCKED"}


def parse_sheet(raw):
    """Возвращает (префикс, XML-корень, словарь row -> {col: value})."""
    p = "s:" if "<s:worksheet" in raw else ""
    root = ET.fromstring(raw)
    return p, root


def cell_values(root, sst=None):
    rows = {}
    for row in root.iter(NS + "row"):
        cells = {}
        for c in row.findall(NS + "c"):
            v = c.find(NS + "v")
            col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
            if c.attrib.get("t") == "inlineStr":
                val = "".join(t.text or "" for t in c.iter(NS + "t"))
            elif v is not None:
                val = v.text or ""
                if c.attrib.get("t") == "s" and val.isdigit() and sst:
                    val = sst[int(val)]
            else:
                val = ""
            cells[col] = val
        rows[int(row.attrib["r"])] = cells
    return rows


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
        from html import escape
        new = (f'<{p}c r="{ref}"{style} t="inlineStr"><{p}is>'
               f'<{p}t xml:space="preserve">{escape(str(value))}</{p}t>'
               f'</{p}is></{p}c>')
        if m:
            body = body[:m.start()] + new + body[m.end():]
        else:
            body += new
    return body


def main():
    results = {int(k): v for k, v in json.loads(
        (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
    defects = json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))
    known = {d["num"] for d in defects}

    if not BACKUP.exists():
        shutil.copy2(PATH, BACKUP)

    with zipfile.ZipFile(PATH) as z:
        raw = z.read(SHEET).decode("utf-8")
        infos = z.infolist()
        parts = {i.filename: z.read(i.filename) for i in infos}
    sst_root = ET.fromstring(parts["xl/sharedStrings.xml"])
    sst = ["".join(t.text or "" for t in si.iter(NS + "t"))
           for si in sst_root.findall(NS + "si")]

    p, root = parse_sheet(raw)
    before = cell_values(root, sst)
    rownum = {}
    for r, cells in before.items():
        num = cells.get("A", "").strip()
        if r > 1 and num.isdigit() and int(num) in known:
            rownum[int(num)] = r
    missing = sorted(set(results) - set(rownum))
    if missing:
        raise RuntimeError(f"нет строк для: {missing}")

    row_pat = re.compile(
        r'(<' + p + r'row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</' + p + r'row>)', re.S)

    def repl(m):
        r = int(m.group(2))
        if r == 1:
            return (m.group(1) + set_cells(m.group(3), 1,
                    dict(zip(DETAIL_COLS, HEADERS)), p) + m.group(4))
        num = next((n for n, rr in rownum.items() if rr == r), None)
        if num is None or num not in results:
            return m.group(0)
        v = results[num]
        note = IMPORTANT.get(num, "")
        comment = (f"Группа {v.get('group','')}; стенд cu890693.tw1.ru. "
                   + note)
        mapping = dict(zip(DETAIL_COLS, [
            v.get("verdict", ""), v.get("fact", ""), v.get("shot", ""),
            v.get("date", "25.11.2026"), comment]))
        mapping["M"] = STATUS.get(v.get("verdict", ""), v.get("verdict", ""))
        return m.group(1) + set_cells(m.group(3), r, mapping, p) + m.group(4)

    updated = row_pat.sub(repl, raw)
    with zipfile.ZipFile(TMP, "w", zipfile.ZIP_DEFLATED) as out:
        for info in infos:
            out.writestr(info, updated.encode("utf-8") if info.filename == SHEET
                         else parts[info.filename])
    shutil.move(TMP, PATH)

    # Проверка: A–L и N не изменились, детали записаны для всех 189 вердиктов.
    with zipfile.ZipFile(PATH) as z:
        after = cell_values(ET.fromstring(z.read(SHEET).decode("utf-8")), sst)
    keep = [chr(c) for c in range(ord("A"), ord("L") + 1)] + ["N"]
    changed = [(r, col) for r in before for col in keep
               if before[r].get(col, "") != after.get(r, {}).get(col, "")]
    filled = {r for r, c in after.items() if r > 1 and c.get("R", "").strip()}
    print("обновлён:", PATH.name)
    print("строк с деталями:", len(filled), "| ожидалось:", len(results))
    print("M статусы:", Counter(c.get("M", "") for r, c in after.items()
                                if r > 1).most_common())
    print("изменения в A–L/N:", changed[:10], "| всего:", len(changed))
    return 0 if not changed and len(filled) == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
