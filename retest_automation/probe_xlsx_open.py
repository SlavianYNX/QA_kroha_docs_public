import openpyxl, sys
from pathlib import Path
base = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
files = [
    "Ретест_Кроха.xlsx",
    "Ретест_всех_багов.xlsx",
    "Дефекты_Кроха_23.11.26.xlsx",
    "Дефекты_Кроха_23.11.26_результаты.xlsx",
    "Дефекты_Кроха_26_11_26.xlsx",
    "Дефекты_Кроха_30.11.26.xlsx",
]
for f in files:
    p = base / f
    try:
        wb = openpyxl.load_workbook(p)
        print("OK", f, wb.sheetnames[:5])
        wb.close()
    except Exception as e:
        print("BAD", f, str(e)[:180])
