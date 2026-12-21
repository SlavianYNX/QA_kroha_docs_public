#!/usr/bin/env python3
"""Проверка QA_21_12_26: ссылки index.html / index.docx / index.json ведут на файлы."""
import json
import re
import zipfile
from pathlib import Path

QA = Path(__file__).parent.parent / "QA_21_12_26"

html = (QA / "index.html").read_text(encoding="utf-8")
hrefs = re.findall(r"href='([^']+)'", html)
bad_html = []
for h in hrefs:
    if h.startswith(("http://", "https://", "#")):
        continue
    if not (QA / h).exists():
        bad_html.append(h)

with zipfile.ZipFile(QA / "index.docx") as z:
    rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
targets = re.findall(r'<Relationship[^>]*Target="([^"]+)"[^>]*/?>', rels)
# оставляем только внешние гиперссылки (TargetMode="External" или type hyperlink)
hyper = []
for m in re.finditer(r'<Relationship\s+([^>]+)/?>', rels):
    attrs = m.group(1)
    if 'TargetMode="External"' in attrs or 'hyperlink' in attrs:
        tm = re.search(r'Target="([^"]+)"', attrs)
        if tm:
            hyper.append(tm.group(1))
targets = hyper
bad_docx = []
for t in targets:
    if t.startswith("http"):
        continue
    p = (QA / t) if not t.startswith("/") else (QA / t.lstrip("/"))
    if not p.exists():
        bad_docx.append(t)

idx = json.loads((QA / "index.json").read_text(encoding="utf-8"))
bad_json = [f for f in idx["files"] if not (QA / f).exists()]

print("html links:", len(hrefs), "bad:", len(bad_html), bad_html[:10])
print("docx links:", len(targets), "bad:", len(bad_docx), bad_docx[:10])
print("json files:", len(idx["files"]), "bad:", len(bad_json), bad_json[:10])
print("counts:", idx["counts"], "report_counts:", idx["report_counts"],
      "not_in_report_counts:", idx.get("not_in_report_counts"))
print("not_in_report_blocked:", idx.get("not_in_report_blocked"))
