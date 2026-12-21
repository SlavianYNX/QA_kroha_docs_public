#!/usr/bin/env python3
"""Чтение docx-документа БД маркет-тестовая.docx."""
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path("D:/ПРОЕКТЫ_АКАТОСФЕРА/Кроха")
FILES = ["БД маркет-тестовая.docx", "market-functional-testcases.docx"]

try:
    import docx  # noqa
    HAVE = True
except ImportError:
    HAVE = False

for name in FILES:
    path = BASE / name
    print(f"\n===== {name} | {path.stat().st_size} байт =====")
    if HAVE:
        d = docx.Document(path)
        paras = [p.text.strip() for p in d.paragraphs if p.text.strip()]
        print("абзацев:", len(paras), "| таблиц:", len(d.tables))
        for p in paras[:60]:
            print(" ", p[:160])
        for ti, t in enumerate(d.tables[:5]):
            print(f"-- таблица {ti}: {len(t.rows)}x{len(t.columns)}")
            for row in t.rows[:8]:
                print("   |", " | ".join(c.text.strip()[:40] for c in row.cells))
    else:
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml")
        root = ET.fromstring(xml)
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        paras = []
        for p in root.iter(ns + "p"):
            text = "".join(t.text or "" for t in p.iter(ns + "t")).strip()
            if text:
                paras.append(text)
        print("абзацев:", len(paras))
        for p in paras[:80]:
            print(" ", p[:160])
