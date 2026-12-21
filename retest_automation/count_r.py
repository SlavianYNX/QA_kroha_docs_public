import re, zipfile
from collections import Counter
from pathlib import Path
base = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
with zipfile.ZipFile(base / "Дефекты_Кроха_30.11.26.xlsx") as z:
    s = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "replace")
rs = re.findall(r'<(?:\w+:)?c\b[^>]*\br="R\d+"[^>]*t="inlineStr"[^>]*><(?:\w+:)?is><(?:\w+:)?t[^>]*>(.*?)</(?:\w+:)?t>', s)
print(Counter(rs))
