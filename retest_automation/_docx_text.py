#!/usr/bin/env python3
"""Извлечение текста из docx (zipfile + XML, без python-docx)."""
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml")
    root = ET.fromstring(xml)
    out = []
    for p in root.iter(W + "p"):
        parts = []
        for t in p.iter(W + "t"):
            parts.append(t.text or "")
        line = "".join(parts)
        out.append(line)
        # изображения внутри абзаца
        if p.find(".//" + W + "drawing") is not None or p.find(".//" + W + "pict") is not None:
            out.append("[IMAGE]")
    return "\n".join(out)


if __name__ == "__main__":
    p = Path(sys.argv[1])
    text = docx_text(p)
    print(text)
