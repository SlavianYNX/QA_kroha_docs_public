"""Извлекает текст из docx (без python-docx, через zip+xml)."""
import re
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
DOCX = BASE / "маркет_отчет_для_тестировщиков_01_12.docx"


def text_of(z):
    xml = z.read("word/document.xml").decode("utf-8")
    xml = xml.replace("</w:p>", "\n</w:p>")
    xml = xml.replace("<w:tab/>", "\t").replace("<w:br/>", "\n")
    xml = re.sub(r"<w:tbl>", "\n[TABLE]\n", xml)
    xml = re.sub(r"</w:tr>", "\n", xml)
    xml = re.sub(r"</w:tc>", " | ", xml)
    parts = []
    for m in re.finditer(r"<w:t[^>]*>(.*?)</w:t>|(\n)", xml, re.S):
        parts.append(m.group(1) if m.group(1) is not None else "\n")
    text = "".join(parts)
    return (
        text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        .replace("&quot;", '"')
    )


def main():
    with zipfile.ZipFile(DOCX) as z:
        print("files:", z.namelist()[:10])
        text = text_of(z)
    lines = [ln.strip() for ln in text.splitlines()]
    print("lines:", len(lines))
    for i, ln in enumerate(lines):
        if ln:
            print(f"{i:04d}| {ln}")


if __name__ == "__main__":
    main()
