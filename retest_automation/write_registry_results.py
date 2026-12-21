#!/usr/bin/env python3
"""Заносит результаты ретеста 24–25.11.2026 в реестр Дефекты_Кроха_23.11.26.

Исходный файл содержит некорректный styles.xml (openpyxl его не читает) и
префикс s: в XML, поэтому редактируется напрямую через zip + regex.

Что делаем:
  * колонка M «Ретест (Retest)» — обновляем статусы у 12 проверенных дефектов
    и у 15 позиций, ранее помеченных NOT APPLICABLE;
  * новые колонки R–V — детали этого прогона (статус, факт, скриншот, дата,
    решение). Колонка N у части дефектов уже занята — не трогаем;
  * колонки A–L и чужие ячейки не изменяются.
"""
import re
import shutil
import sys
import zipfile
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET

from update_results import RESULTS
from update_na import NA

BASE = Path(__file__).resolve().parent.parent
TARGETS = [
    BASE / "Дефекты_Кроха_23.11.26.xlsx",
    BASE / "Дефекты_Кроха_23.11.26_результаты.xlsx",
]
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SHEET = "xl/worksheets/sheet1.xml"

DETAIL_HEADERS = [
    "Статус ретеста 25.11.2026",
    "Факт по ретесту",
    "Скриншот ретеста",
    "Дата ретеста",
    "Решение / комментарий ретеста",
]
DETAIL_COLS = "RSTUV"

# Итоговый статус колонки M для NA-позиций
NA_STATUS = {
    4: "FAILED", 5: "PASSED", 7: "NOT APPLICABLE", 8: "FAILED",
    10: "PASSED", 14: "FAILED", 15: "PASSED", 17: "FAILED",
    18: "FAILED", 24: "FAILED", 52: "NOT APPLICABLE", 85: "FAILED",
    99: "PASSED", 169: "FAILED", 204: "PASSED",
}

NA_SHOTS = {
    4: "s40_latin_register.png",
    5: "s52_253.png, s52_254.png, s52_255.png, s52_320.png",
    7: "s49_city.png, s55_city.png",
    8: "s49_city.png, s55_city.png",
    10: "s40_desc_limit.png",
    14: "s41_jfif_only.png, s41_txt_only.png",
    15: "s41_draft_saved.png, s41_drafts.png",
    17: "s44_recover.png",
    18: "s47_pass_toggle.png, s51_settings.png",
    24: "s44_recover.png",
    52: "s47_pass_toggle.png",
    85: "s48_catalog.png",
    99: "s47_admin_counter.png",
    169: "s40_latin_register.png",
    204: "s53_uploads.png",
}


def escape_text(value):
    return (escape(str(value), quote=False)
            .replace("\r", "").replace("\n", "&#10;"))


def make_cell(ref, value, p, style=""):
    return (f'<{p}c r="{ref}"{style} t="inlineStr"><{p}is>'
            f'<{p}t xml:space="preserve">{escape_text(value)}</{p}t>'
            f'</{p}is></{p}c>')


def set_cells(body, rnum, mapping, p):
    """Заменяет/добавляет ячейки в теле строки, не создавая дублей."""
    for col, value in mapping.items():
        ref = f"{col}{rnum}"
        pat = re.compile(
            r'<' + p + r'c\b[^>]*\br="' + re.escape(ref) + r'"[^>]*?'
            r'(?:/>|>.*?</' + p + r'c>)', re.S)
        m = pat.search(body)
        style = ""
        if m:
            sm = re.search(r'\bs="([^"]+)"', m.group(0))
            if sm:
                style = f' s="{sm.group(1)}"'
        new = make_cell(ref, value, p, style)
        if m:
            body = body[:m.start()] + new + body[m.end():]
        else:
            body += new
    return body


def row_map(sheet, shared, p):
    """№ дефекта -> номер строки (только где колонка A — число)."""
    out = {}
    row_pat = re.compile(
        r'<' + p + r'row\b[^>]*\br="(\d+)"[^>]*>(.*?)</' + p + r'row>', re.S)
    cell_pat = re.compile(
        r'<' + p + r'c\b[^>]*\br="A\d+"[^>]*?(?:/>|>(.*?)</' + p + r'c>)', re.S)
    v_pat = re.compile(r'<' + p + r'v>(.*?)</' + p + r'v>', re.S)
    for m in row_pat.finditer(sheet):
        rnum, body = int(m.group(1)), m.group(2)
        c = cell_pat.search(body)
        if not c:
            continue
        raw = ""
        v = v_pat.search(c.group(0))
        if v:
            raw = v.group(1)
            if 't="s"' in c.group(0) and raw.isdigit():
                raw = shared[int(raw)]
        raw = escape(raw).replace("&#x27;", "'")
        if raw.strip().isdigit():
            out[int(raw.strip())] = rnum
    return out


def details(num):
    """Содержимое колонок R–V для одного дефекта."""
    if num in RESULTS:
        r = RESULTS[num]
        return [r["status"], r["fact"], r["shot"], "24.11.2026", r["comment"]]
    decision, status, result, comment = NA[num]
    label = {
        "PASSED": "PASSED — не воспроизводится / исправлено",
        "FAILED": "FAILED — подтверждено",
        "NOT APPLICABLE": "NOT APPLICABLE — требуется ручная проверка / ТЗ",
    }[NA_STATUS[num]]
    return [label, f"{result}. {comment}", NA_SHOTS.get(num, ""),
            "25.11.2026", f"{decision}. {comment}"]


def process(path):
    backup = path.with_name(path.stem + ".bak_25.11.26.xlsx")
    if not backup.exists():
        raise RuntimeError(f"нет бэкапа: {backup.name}")
    shutil.copy2(backup, path)  # откат возможной предыдущей неудачной записи

    tmp = path.with_name(path.stem + ".tmp.xlsx")
    with zipfile.ZipFile(path) as z:
        sheet = z.read(SHEET).decode("utf-8")
        p = "s:" if "<s:worksheet" in sheet else ""
        sst_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        shared = ["".join(t.text or "" for t in si.iter(NS + "t"))
                  for si in sst_root.findall(NS + "si")]
        rmap = row_map(sheet, shared, p)
        targets = set(RESULTS) | set(NA)
        missing = sorted(targets - set(rmap))
        if missing:
            raise RuntimeError(f"номера не найдены в реестре: {missing}")

        row_pat = re.compile(
            r'(<' + p + r'row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</' + p + r'row>)', re.S)

        def repl(m):
            n = int(m.group(2))
            if n == 1:
                body = set_cells(m.group(3), 1,
                                 dict(zip(DETAIL_COLS, DETAIL_HEADERS)), p)
            elif n in rmap.values():
                num = next(k for k, v in rmap.items() if v == n)
                if num not in targets:
                    return m.group(0)
                status = RESULTS[num]["status"] if num in RESULTS else NA_STATUS[num]
                mapping = {"M": status}
                mapping.update(dict(zip(DETAIL_COLS, details(num))))
                body = set_cells(m.group(3), n, mapping, p)
            else:
                return m.group(0)
            return m.group(1) + body + m.group(3 + 1)

        sheet = row_pat.sub(repl, sheet)
        # гарантируем, что dimension покрывает новые колонки
        sheet = re.sub(r'(<' + p + r'dimension ref="A1:)[A-Z]+(\d+")',
                       lambda m: m.group(1) + "Z" + m.group(2), sheet, count=1)

        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            for info in z.infolist():
                data = sheet.encode("utf-8") if info.filename == SHEET \
                    else z.read(info.filename)
                out.writestr(info, data)
    shutil.move(tmp, path)
    print(f"обновлён: {path.name} | строк: {len(targets)} | бэкап: {backup.name}")


def main():
    for p in TARGETS:
        process(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
