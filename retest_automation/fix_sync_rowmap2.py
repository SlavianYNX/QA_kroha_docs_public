import re
from pathlib import Path

p = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\sync_registry_3011.py")
text = p.read_text(encoding="utf-8")
new_fn = r'''def row_map(sheet, p):
    """Map defect number (from col A) to row number."""
    out = {}
    row_pat = re.compile(
        r"<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>(.*?)</' + p + r"row>",
        re.S,
    )
    for m in row_pat.finditer(sheet):
        rnum = int(m.group(1))
        body = m.group(2)
        ca = re.search(
            r"<" + p + r'c\b[^>]*\br="A' + str(rnum) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
            body,
            re.S,
        )
        if not ca:
            continue
        v = re.search(r"<" + p + r"v>(.*?)</" + p + r"v>", ca.group(0), re.S)
        if not v:
            raw = "".join(re.findall(r"<" + p + r"t[^>]*>(.*?)</" + p + r"t>", ca.group(0), re.S)).strip()
        else:
            raw = v.group(1).strip()
        raw = raw.replace("&#10;", "").strip()
        if re.fullmatch(r"\d+", raw):
            out[int(raw)] = rnum
    return out
'''
pattern = re.compile(r"def row_map\(sheet, p\):.*?return out\n", re.S)
m = pattern.search(text)
if not m:
    raise SystemExit("no match")
p.write_text(text[:m.start()] + new_fn + text[m.end():], encoding="utf-8")
print("ok")
