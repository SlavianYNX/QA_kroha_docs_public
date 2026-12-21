import re
import zipfile

path = "D:/ПРОЕКТЫ_АКАТОСФЕРА/Кроха/Ретест_всех_багов.xlsx"
with zipfile.ZipFile(path) as z:
    raw = z.read("xl/worksheets/sheet2.xml").decode("utf-8")
    for n in (2, 3, 4, 5, 19, 100, 218):
        m = re.search(r'<row\b[^>]*r="' + str(n) + r'"[^>]*>.*?</row>', raw, re.S)
        print("row", n, (m.group(0)[:800] if m else "нет"))
