#!/usr/bin/env python3
"""Инспектор реестра 02.12.26: сколько строк, что в колонках A/B/M/R."""
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
XLSX = BASE / "Дефекты_Кроха_02.12.26.xlsx"

import xml.etree.ElementTree as ET  # noqa: E402

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def col_letters(ref):
    return "".join(ch for ch in ref if ch.isalpha())


def main():
    with zipfile.ZipFile(XLSX) as z:
        names = z.namelist()
        print("parts:", [n for n in names if "sheet" in n or "shared" in n][:8])
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in
                                     si.iter("{%s}t" % NS["m"])))
        sheet_name = next(n for n in names
                          if n.startswith("xl/worksheets/sheet"))
        root = ET.fromstring(z.read(sheet_name))
        rows = root.findall(".//m:sheetData/m:row", NS)
        print("rows:", len(rows))
        shown = 0
        for row in rows:
            cells = {}
            for c in row.findall("m:c", NS):
                ref = c.get("r", "")
                t = c.get("t")
                v = c.find("m:v", NS)
                if t == "s" and v is not None:
                    val = shared[int(v.text)]
                elif t == "inlineStr":
                    is_el = c.find("m:is", NS)
                    val = "".join(x.text or "" for x in
                                  is_el.iter("{%s}t" % NS["m"])) if is_el is not None else ""
                else:
                    val = v.text if v is not None else ""
                cells[col_letters(ref)] = val
            a = cells.get("A", "")
            if a and a not in ("№", "ID", "id") and shown < 6:
                print(f"row {row.get('r')}: A={a[:20]!r} B={cells.get('B','')[:30]!r} "
                      f"M={cells.get('M','')[:30]!r} R={cells.get('R','')[:20]!r}")
                shown += 1
        # сколько M непустых среди строк с числом в A
        m_filled = 0
        total = 0
        for row in rows:
            cells = {}
            for c in row.findall("m:c", NS):
                ref = c.get("r", "")
                t = c.get("t")
                v = c.find("m:v", NS)
                if t == "s" and v is not None:
                    val = shared[int(v.text)]
                else:
                    val = v.text if v is not None else ""
                cells[col_letters(ref)] = val
            a = cells.get("A", "")
            if a.isdigit():
                total += 1
                if cells.get("M", "").strip():
                    m_filled += 1
        print(f"строк с ID: {total}, с непустым M: {m_filled}")


if __name__ == "__main__":
    main()
