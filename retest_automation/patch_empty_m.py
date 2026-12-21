import re, shutil, zipfile
from pathlib import Path

base = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
xlsx = base / "Дефекты_Кроха_30.11.26.xlsx"
SHEET = "xl/worksheets/sheet1.xml"
targets = {225,229,230,231,232,233,234}

with zipfile.ZipFile(xlsx) as z:
    sheet = z.read(SHEET).decode("utf-8")
p = "s:" if "<s:worksheet" in sheet else ""

# build row map for A
row_pat = re.compile(r'(<'+p+r'row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</'+p+r'row>)', re.S)
rmap = {}
for m in row_pat.finditer(sheet):
    rn = int(m.group(2)); body=m.group(3)
    ca = re.search(r'<'+p+r'c\b[^>]*\br="A'+str(rn)+r'"[^>]*?(?:/>|>(.*?)</'+p+r'c>)', body, re.S)
    if not ca: continue
    v = re.search(r'<'+p+r'v>(.*?)</'+p+r'v>', ca.group(0), re.S)
    raw = v.group(1).strip() if v else "".join(re.findall(r'<'+p+r't[^>]*>(.*?)</'+p+r't>', ca.group(0), re.S)).strip()
    if re.fullmatch(r"\d+", raw): rmap[int(raw)] = rn

def set_m(body, rn, value):
    ref = f"M{rn}"
    pat = re.compile(r'<'+p+r'c\b[^>]*\br="'+re.escape(ref)+r'"[^>]*?(?:/>|>.*?</'+p+r'c>)', re.S)
    m = pat.search(body)
    style = ""
    if m:
        sm = re.search(r'\bs="([^"]+)"', m.group(0))
        if sm: style = f' s="{sm.group(1)}"'
    new = f'<{p}c r="{ref}"{style} t="inlineStr"><{p}is><{p}t xml:space="preserve">{value}</{p}t></{p}is></{p}c>'
    if m: return body[:m.start()] + new + body[m.end():]
    return body + new

def repl(m):
    rn=int(m.group(2)); body=m.group(3)
    num = next((k for k,v in rmap.items() if v==rn), None)
    if num in targets:
        body = set_m(body, rn, "NOT CHECKED")
    return m.group(1)+body+m.group(4)

sheet2 = row_pat.sub(repl, sheet)
tmp = xlsx.with_name(xlsx.stem+".tmp_m.xlsx")
with zipfile.ZipFile(xlsx) as z, zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as out:
    for info in z.infolist():
        data = sheet2.encode('utf-8') if info.filename==SHEET else z.read(info.filename)
        out.writestr(info,data)
shutil.move(tmp, xlsx)
print('ok')
