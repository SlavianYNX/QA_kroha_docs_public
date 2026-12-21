#!/usr/bin/env python3
"""Обогащение колонок S (факт) и V (комментарий) реестра 30.11.26.

Правим только S и V (остальные колонки R–V не трогаем), XML-safe,
с бэкапом `.bak_enrich_02.12.xlsx`. Данные — из
`results/qa/new_bugs.json` (перепроверка 02.12.2026).
"""
import json
import re
import shutil
import sys
import zipfile
from html import escape
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
XLSX = BASE / "Дефекты_Кроха_30.11.26.xlsx"
SHEET = "xl/worksheets/sheet1.xml"
NEW_BUGS = BASE / "retest_automation" / "results" / "qa" / "new_bugs.json"

FACTS = {
    4: "02.12.2026 повторно: латиница в имени проходит и в профиле — "
       "account.php?tab=settings сохраняет 'Test User' без ошибки (ACC01). "
       "При регистрации поле «Имя» латиницу также принимает (ошибка='').",
    68: "02.12.2026 повторно: 375x812, H1 scrollWidth=2166 > clientWidth=245, "
        "горизонтальный скролл 365 -> 2270.",
    72: "02.12.2026 повторно: 375x812, H1 scrollWidth=2166 > clientWidth=245, "
        "горизонтальный скролл 365 -> 2270.",
    75: "02.12.2026 повторно: 375x812, H1 scrollWidth=2166 > clientWidth=245, "
        "горизонтальный скролл 365 -> 2270.",
    205: "02.12.2026 повторно: при превышении лимита поле не подсвечивается — "
         "border=rgb(234, 217, 192), подсказка 'Осталось: 100 из 100'.",
}

COMMENTS = {
    4: "Подтверждён в двух местах: регистрация и настройки профиля. "
       "Связан с BR-02 (Баг_репорты_02.12.2026.md).",
    68: "Подтверждён recheck 02.12.2026 после фикса login(); "
        "см. Баг_репорты_02.12.2026.md.",
    72: "Подтверждён recheck 02.12.2026 после фикса login(); "
        "см. Баг_репорты_02.12.2026.md.",
    75: "Подтверждён recheck 02.12.2026 после фикса login(); "
        "см. Баг_репорты_02.12.2026.md.",
    205: "Подтверждён recheck 02.12.2026; красной рамки нет. "
         "См. Баг_репорты_02.12.2026.md.",
}


def escape_text(value):
    return escape(str(value), quote=False).replace("\r", "").replace("\n", "&#10;")


def make_cell(ref, value, p, style=""):
    return (
        f'<{p}c r="{ref}"{style} t="inlineStr"><{p}is>'
        f'<{p}t xml:space="preserve">{escape_text(value)}</{p}t>'
        f"</{p}is></{p}c>"
    )


def get_cell_text(body, ref, p):
    m = re.search(
        r"<" + p + r'c\b[^>]*\br="' + re.escape(ref) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
        body,
        re.S,
    )
    if not m or not m.group(1):
        return ""
    inner = m.group(1)
    texts = re.findall(r"<" + p + r"t[^>]*>(.*?)</" + p + r"t>", inner, re.S)
    if texts:
        raw = "".join(texts)
    else:
        v = re.search(r"<" + p + r"v>(.*?)</" + p + r"v>", inner, re.S)
        raw = v.group(1) if v else ""
    return (
        raw.replace("&#10;", "\n")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&amp;", "&")
        .strip()
    )


def set_cell(body, ref, value, p):
    pat = re.compile(
        r"<" + p + r'c\b[^>]*\br="' + re.escape(ref) + r'"[^>]*?'
        r"(?:" + r"/>" + r"|>.*?</" + p + r"c>)",
        re.S,
    )
    m = pat.search(body)
    style = ""
    if m:
        sm = re.search(r'\bs="([^"]+)"', m.group(0))
        if sm:
            style = f' s="{sm.group(1)}"'
    new = make_cell(ref, value, p, style)
    if m:
        return body[: m.start()] + new + body[m.end():]
    return body + new


def prefix(sheet_xml):
    return "s:" if "<s:worksheet" in sheet_xml else ""


def row_map(sheet, p):
    out = {}
    row_pat = re.compile(
        r"<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>(.*?)</' + p + r"row>", re.S
    )
    for m in row_pat.finditer(sheet):
        rnum = int(m.group(1))
        ca = re.search(
            r"<" + p + r'c\b[^>]*\br="A' + str(rnum) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
            m.group(2),
            re.S,
        )
        if not ca:
            continue
        raw = get_cell_text(m.group(2), f"A{rnum}", p)
        raw = raw.replace("&#10;", "").strip()
        if re.fullmatch(r"\d+", raw):
            out[int(raw)] = rnum
    return out


def main():
    if not XLSX.exists():
        raise SystemExit(f"нет файла: {XLSX}")

    backup = XLSX.with_name(XLSX.stem + ".bak_enrich_02.12.xlsx")
    if not backup.exists():
        shutil.copy2(XLSX, backup)
        print("backup:", backup.name)

    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
    p = prefix(sheet)
    rmap = row_map(sheet, p)

    row_pat = re.compile(
        r"(<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</' + p + r"row>)", re.S
    )
    changed = []

    def repl(m):
        rn = int(m.group(2))
        body = m.group(3)
        num = next((k for k, v in rmap.items() if v == rn), None)
        if num not in FACTS:
            return m.group(0)

        fact = FACTS[num]
        old_s = get_cell_text(body, f"S{rn}", p)
        if fact not in old_s:
            new_s = (old_s + "\n" + fact).strip() if old_s else fact
            body = set_cell(body, f"S{rn}", new_s, p)

        comment = COMMENTS[num]
        old_v = get_cell_text(body, f"V{rn}", p)
        if comment not in old_v:
            new_v = (old_v + " " + comment).strip() if old_v else comment
            body = set_cell(body, f"V{rn}", new_v, p)

        body = set_cell(body, f"U{rn}", "02.12.2026", p)

        changed.append((num, rn))
        return m.group(1) + body + m.group(4)

    new_sheet = row_pat.sub(repl, sheet)
    if not changed:
        print("нечего менять")
        return

    tmp = XLSX.with_suffix(".tmp.xlsx")
    with zipfile.ZipFile(XLSX) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == SHEET:
                data = new_sheet.encode("utf-8")
            dst.writestr(item, data)
    tmp.replace(XLSX)
    for num, rn in sorted(changed):
        print(f"#{num}: строка {rn} — S/V обновлены")
    print(f"обновлено строк: {len(changed)}")


if __name__ == "__main__":
    main()
