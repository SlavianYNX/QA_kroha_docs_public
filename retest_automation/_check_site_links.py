#!/usr/bin/env python3
"""Проверка ссылок индекса в папке публикации: все должны быть абсолютными base+path и разрешаться в файлы."""
import re
import sys
from pathlib import Path

from docx import Document

site = Path(sys.argv[1])
base = sys.argv[2]

html = (site / "index.html").read_text(encoding="utf-8")
links = sorted(set(re.findall(r'href="([^"#]+)"', html)))
ext = [l for l in links if l.startswith(base)]
other = [l for l in links if not l.startswith(base)]
rel = [l for l in other if not l.startswith("http")]
other = [l for l in other if l.startswith("http")]
print("html: ссылок %d, под base %d, внешних http %d, относительных %d"
      % (len(links), len(ext), len(other), len(rel)))
for l in other + rel:
    print("  NOT-BASE:", l)
missing = [l for l in ext if not (site / l[len(base):].rstrip("/")).exists()]
print("не найдено файлов:", len(missing))
for m in missing[:20]:
    print("  MISSING", m)

doc = Document(str(site / "index.docx"))
hl = sorted({r.target_ref for r in doc.part.rels.values()
             if r.reltype.endswith("/hyperlink")})
d_ext = [l for l in hl if l.startswith(base)]
d_other = [l for l in hl if not l.startswith(base)]
d_rel = [l for l in d_other if not l.startswith("http")]
d_other = [l for l in d_other if l.startswith("http")]
print("docx: ссылок %d, под base %d, внешних http %d, относительных %d"
      % (len(hl), len(d_ext), len(d_other), len(d_rel)))
for l in d_other + d_rel[:10]:
    print("  NOT-BASE:", l)
d_missing = [l for l in d_ext if not (site / l[len(base):]).exists()]
print("docx не найдено файлов:", len(d_missing))
for m in d_missing[:20]:
    print("  MISSING", m)
