#!/usr/bin/env python3
"""Извлечение текста из отчёта заказчика (docx) -> results/<name>.txt + консоль."""
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
src = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    ROOT / "market-tester-report-2026-12-17.docx")
out = ROOT / "retest_automation" / "results" / (src.stem + ".txt")

ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
z = zipfile.ZipFile(src)
root = ET.fromstring(z.read("word/document.xml"))

lines = []
for p in root.iter(ns + "p"):
    t = "".join(n.text or "" for n in p.iter(ns + "t"))
    if t.strip():
        lines.append(t.strip())

# таблицы тоже (идут как p внутри tbl — уже попали)
text = "\n".join(lines)
out.write_text(text, encoding="utf-8")
print("строк: %d -> %s" % (len(lines), out))
print(text)
