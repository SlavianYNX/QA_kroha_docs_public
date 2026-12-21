import re
import zipfile

path = "D:/ПРОЕКТЫ_АКАТОСФЕРА/Кроха/Дефекты_Кроха_26_11_26.xlsx"
raw = zipfile.ZipFile(path).read("xl/worksheets/sheet1.xml").decode("utf-8")
m = re.search(r"<s:row[^>]*r=.2..*?</s:row>", raw, re.S)
print(m.group(0)[:600] if m else "нет строки 2")
