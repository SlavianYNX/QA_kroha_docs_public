import json, re, zipfile, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

base = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
xlsx = base / "Дефекты_Кроха_30.11.26.xlsx"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

with zipfile.ZipFile(xlsx) as z:
    names = z.namelist()
    print("FILES", [n for n in names if "sheet" in n or "workbook" in n])
    wb = z.read("xl/workbook.xml").decode("utf-8", "replace")
    print("SHEETS", re.findall(r"<sheet[^>]*>", wb))
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "replace")
    print("PREFIX", "s:" if "<s:worksheet" in sheet else "none")
    print("DIMENSION", re.findall(r"<[^>]*dimension[^>]*>", sheet)[:2])
    print("SHEET_HEAD", sheet[:400])
    sst = []
    if "xl/sharedStrings.xml" in names:
        rt = ET.fromstring(z.read("xl/sharedStrings.xml"))
        sst = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in rt.findall(NS + "si")]
    print("SST_COUNT", len(sst))

rows = {}
for row in re.finditer(r'<(?:\w+:)?row\b[^>]*\br="(\d+)"[^>]*>(.*?)</(?:\w+:)?row>', sheet, re.S):
    rn = int(row.group(1))
    cells = {}
    for c in re.finditer(r'<(?:\w+:)?c\b[^>]*\br="([A-Z]+)\d+"[^>]*?(?:/>|>(.*?)</(?:\w+:)?c>)', row.group(2), re.S):
        col = c.group(1)
        body = c.group(0)
        t = re.search(r'\bt="([^"]+)"', body)
        v = re.search(r"<(?:\w+:)?v>(.*?)</(?:\w+:)?v>", body, re.S)
        if v:
            val = v.group(1)
            if t and t.group(1) == "s" and val.isdigit():
                idx = int(val)
                val = sst[idx] if idx < len(sst) else ""
        else:
            txt = re.findall(r"<(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>", body, re.S)
            val = "".join(txt)
        cells[col] = val
    rows[rn] = cells

print("ROW_COUNT", len(rows), "MAX", max(rows))
for rn in [1, 2, 3, min(rows)]:
    print("ROW", rn, {k: (v[:60] if isinstance(v, str) else v) for k, v in rows.get(rn, {}).items()})

# Count populated cells per column in data rows
counts = Counter()
for rn, cells in rows.items():
    if rn == 1:
        continue
    for col, val in cells.items():
        if str(val).strip():
            counts[col] += 1
print("POPULATED", dict(sorted(counts.items())))

# check R-V specifically
for col in "RSTUV":
    samples = [(rn, rows[rn].get(col, "")) for rn in sorted(rows) if rn > 1 and str(rows[rn].get(col, "")).strip()]
    print("COL", col, "populated", len(samples), "sample", samples[:3])

# M status of #7 and blocked #181
for rn, cells in rows.items():
    a = str(cells.get("A", "")).strip()
    if a in ("7", "181", "43", "73"):
        print("TARGET", a, "row", rn, "M=", cells.get("M", ""))
