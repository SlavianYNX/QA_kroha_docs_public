"""Дамп реестра Дефекты_Кроха_02.12.26.xlsx (shared strings + self-closing cells)."""
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
XLSX = BASE / "Дефекты_Кроха_02.12.26.xlsx"
SHEET = "xl/worksheets/sheet1.xml"
SHARED = "xl/sharedStrings.xml"
def detect_prefix(xml):
    # Яндекс Документы могут пересохранять файл с любым префиксом
    # (ns0:, s:) — определяем по фактическому тегу строк листа.
    m = re.search(r"<((?:[A-Za-z_][\w.-]*:)?row)\b", xml)
    if m and ":" in m.group(1):
        return m.group(1).split(":")[0] + ":"
    if "<s:sst" in xml or "<s:worksheet" in xml:
        return "s:"
    return ""


def load_shared(z, p):
    xml = z.read(SHARED).decode("utf-8")
    # sharedStrings может иметь ДРУГОЙ префикс, чем лист (обычно — без
    # префикса при default namespace). Определяем по фактическим тегам.
    m = re.search(r"<((?:[A-Za-z_][\w.-]*:)?si)\b", xml)
    sp = (m.group(1).split(":")[0] + ":") if m and ":" in m.group(1) else ""
    out = []
    for si in re.findall(r"<" + sp + r"si>(.*?)</" + sp + r"si>", xml, re.S):
        out.append("".join(re.findall(r"<" + sp + r"t[^>]*>(.*?)</" + sp + r"t>", si, re.S)))
    return out


def parse_row(body, shared, p):
    out = {}
    for m in re.finditer(r"<" + p + r"c\b([^>]*?)(?:/>|>(.*?)</" + p + r"c>)", body, re.S):
        attrs, inner = m.group(1), m.group(2) or ""
        ref = re.search(r'\br="([A-Z]+)(\d+)"', attrs)
        if not ref:
            continue
        t = re.search(r'\bt="([^"]+)"', attrs)
        ttype = t.group(1) if t else ""
        if ttype == "inlineStr":
            val = "".join(re.findall(r"<" + p + r"t[^>]*>(.*?)</" + p + r"t>", inner, re.S))
        else:
            v = re.search(r"<" + p + r"v>(.*?)</" + p + r"v>", inner, re.S)
            val = v.group(1) if v else ""
            if ttype == "s" and val.isdigit():
                val = shared[int(val)]
        out[ref.group(1)] = (
            val.replace("&#10;", "\n").replace("&lt;", "<").replace("&gt;", ">")
            .replace("&quot;", '"').replace("&amp;", "&").strip()
        )
    return out


def main():
    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
    p = detect_prefix(sheet)
    with zipfile.ZipFile(XLSX) as z:
        shared = load_shared(z, p)
    cell_pat = re.compile(r"<" + p + r"c\b([^>]*?)(?:/>|>(.*?)</" + p + r"c>)", re.S)
    row_pat = re.compile(r"<" + p + r"row\b[^>]*\br=\"(\d+)\"[^>]*>(.*?)</" + p + r"row>", re.S)
    rows = dict(row_pat.findall(sheet))
    header = parse_row(rows["1"], shared, p)
    print("HEADER M..V:")
    for col in "MNORSTUV":
        if header.get(col):
            print(f"  {col}: {header[col]}")

    recs = {}
    for rn, body in rows.items():
        if rn == "1":
            continue
        c = parse_row(body, shared, p)
        if c.get("A", "").isdigit():
            recs[int(c["A"])] = (int(rn), c)

    print("\nвсего дефектов:", len(recs))
    for col in ("M", "R"):
        cnt = Counter(c.get(col, "") for _, c in recs.values())
        print(f"{col} статусы:", dict(cnt))

    print("\nстроки с R (новый ретест):")
    for num, (rn, c) in sorted(recs.items()):
        if c.get("R"):
            print(f"  #{num} row {rn}: R={c['R']!r} S={c.get('S','')[:50]!r}")

    print("\nM != R там, где есть R:")
    for num, (rn, c) in sorted(recs.items()):
        if c.get("R") and c.get("M") != c.get("R"):
            print(f"  #{num}: M={c.get('M')!r} R={c.get('R')!r}")


if __name__ == "__main__":
    main()
