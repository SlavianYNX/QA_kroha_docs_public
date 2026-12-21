import re, zipfile
from collections import Counter
from pathlib import Path

p = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\Дефекты_Кроха_30.11.26.xlsx")
with zipfile.ZipFile(p) as z:
    s = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "replace")
ms = re.findall(r'<(?:\w+:)?c\b[^>]*\br="M\d+"[^>]*t="inlineStr"[^>]*><(?:\w+:)?is><(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>', s)
print("M", Counter(ms))
rs = re.findall(r'<(?:\w+:)?c\b[^>]*\br="R\d+"[^>]*t="inlineStr"[^>]*><(?:\w+:)?is><(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>', s)
print("R", Counter(rs))
