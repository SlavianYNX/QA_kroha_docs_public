import json
import re
import zipfile
import xml.etree.ElementTree as ET

from sweep_utils import OUT

PATH = "D:/ПРОЕКТЫ_АКАТОСФЕРА/Кроха/Дефекты_Кроха_26_11_26.xlsx"
SHEET = "xl/worksheets/sheet1.xml"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

with zipfile.ZipFile(PATH) as z:
    raw = z.read(SHEET).decode("utf-8")
    sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
sst = ["".join(t.text or "" for t in si.iter(NS + "t"))
       for si in sst_root.findall(NS + "si")]
root = ET.fromstring(raw)
rows = {}
for row in root.iter(NS + "row"):
    cells = {}
    for c in row.findall(NS + "c"):
        v = c.find(NS + "v")
        col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
        val = v.text or "" if v is not None else ""
        if c.attrib.get("t") == "s" and val.isdigit():
            val = sst[int(val)]
        cells[col] = val
    rows[int(row.attrib["r"])] = cells
known = {d["num"] for d in json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))}
rownum = {}
for r, c in rows.items():
    a = c.get("A", "").strip()
    if r > 1 and a.isdigit() and int(a) in known:
        rownum[int(a)] = r
print("rownum:", len(rownum), list(rownum.items())[:5], list(rownum.items())[-3:])
pat = re.compile(r'(<s:row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</s:row>)', re.S)
ms = list(pat.finditer(raw))
print("row matches:", len(ms), [int(m.group(2)) for m in ms[:8]])
