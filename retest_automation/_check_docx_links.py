#!/usr/bin/env python3
"""Проверка index.docx: все относительные ссылки должны разрешаться в файлы."""
import re
from pathlib import Path

from docx import Document

QA = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\QA_16_12_26")
doc = Document(str(QA / "index.docx"))

rels = doc.part.rels
links = []
for rid, rel in rels.items():
    if rel.reltype.endswith("/hyperlink"):
        links.append(rel.target_ref)

# также пройтись по всем абзацам/таблицам (на случай пропущенных)
print("гиперссылок в docx:", len(links))
missing = sorted({l for l in links if l.startswith("./") and not (QA / l[2:]).exists()})
print("уникальных:", len(set(links)), "| не найдено:", len(missing))
for m in missing[:20]:
    print("  MISSING", m)

ext = sorted({l for l in links if not l.startswith("./")})
print("внешние:", ext[:10])

print("таблиц:", len(doc.tables), "| абзацев:", len(doc.paragraphs))
print("index.md существует:", (QA / "index.md").exists())
print("index.json существует:", (QA / "index.json").exists())

# ---------- index.html ----------
html = (QA / "index.html").read_text(encoding="utf-8")
h_links = sorted(set(re.findall(r'href="([^"#]+)"', html)))
h_missing = [l for l in h_links
             if not l.startswith(("http://", "https://"))
             and not (QA / l.rstrip("/")).exists()]
print("index.html: ссылок %d, уникальных %d, не найдено %d"
      % (len(re.findall(r'href="([^"#]+)"', html)), len(h_links),
         len(h_missing)))
for m in h_missing:
    print("  MISSING", m)
print("index.html существует:", (QA / "index.html").exists())
