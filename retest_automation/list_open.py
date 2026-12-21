import json
from pathlib import Path
base = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
d = json.loads((base/"retest_automation/results/sweep_results.json").read_text(encoding="utf-8"))
failed = sorted(int(k) for k,v in d.items() if v["verdict"]=="FAIL")
blocked = sorted(int(k) for k,v in d.items() if v["verdict"]=="BLOCKED")
passed = sorted(int(k) for k,v in d.items() if v["verdict"]=="PASS")
print("FAILED", len(failed), failed)
print("BLOCKED", len(blocked), blocked)
print("PASS", len(passed))
# not checked from registry R
import re, zipfile
p = base/"Дефекты_Кроха_30.11.26.xlsx"
with zipfile.ZipFile(p) as z:
    s = z.read("xl/worksheets/sheet1.xml").decode("utf-8","replace")
# find rows where R is NOT CHECKED
row_pat = re.compile(r'<(?:\w+:)?row\b[^>]*\br="(\d+)"[^>]*>(.*?)</(?:\w+:)?row>', re.S)
nc=[]
for m in row_pat.finditer(s):
    body=m.group(2)
    def cell(col):
        cm=re.search(r'<(?:\w+:)?c\b[^>]*\br="'+col+r'\d+"[^>]*t="inlineStr"[^>]*><(?:\w+:)?is><(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>', body)
        if cm: return cm.group(1)
        cv=re.search(r'<(?:\w+:)?c\b[^>]*\br="'+col+r'\d+"[^>]*><(?:\w+:)?v>(.*?)</(?:\w+:)?v>', body)
        return cv.group(1) if cv else ''
    a=cell('A'); r=cell('R')
    if r=='NOT CHECKED' and re.fullmatch(r'\d+',a.strip()):
        nc.append(int(a))
print("NOT_CHECKED", len(nc), sorted(nc))
