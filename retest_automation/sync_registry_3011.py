#!/usr/bin/env python3
"""Синхронизация статусов и деталей ретеста в Дефекты_Кроха_30.11.26.xlsx.

XML-безопасная правка: openpyxl не читает файл из-за styles.xml.
Обновляет только колонку M и добавляет R-V в строке, где A = номер дефекта.
Колонки A-L,N не трогаем.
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

BASE = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
XLSX = BASE / "Дефекты_Кроха_30.11.26.xlsx"
SWEEP = BASE / "retest_automation" / "results" / "sweep_results.json"
SHEET = "xl/worksheets/sheet1.xml"

HEADERS = [
    "Вердикт ретеста 30.11.2026",
    "Факт / доказательство",
    "Скриншот / артефакт",
    "Дата ретеста",
    "Комментарий / источник",
]
COLS = "RSTUV"


def escape_text(value):
    return (
        escape(str(value), quote=False)
        .replace("\r", "")
        .replace("\n", "&#10;")
    )


def make_cell(ref, value, p, style=""):
    return (
        f'<{p}c r="{ref}"{style} t="inlineStr"><{p}is>'
        f'<{p}t xml:space="preserve">{escape_text(value)}</{p}t>'
        f"</{p}is></{p}c>"
    )


def set_cells(body, rnum, mapping, p):
    for col, value in mapping.items():
        if value is None:
            continue
        ref = f"{col}{rnum}"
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
            body = body[: m.start()] + new + body[m.end() :]
        else:
            body += new
    return body


def prefix(sheet_xml):
    """Префикс пространства имён (`s:`, `ns0:` …) либо пустая строка.

    Реестр может быть пересохранён Яндекс Документами — тогда элементы идут
    с префиксом `ns0:`, а не с `s:` или без префикса.
    """
    m = re.search(r"<\?xml[^>]*\?>\s*<([A-Za-z_][\w.-]*:)?worksheet\b", sheet_xml)
    if m and m.group(1):
        return m.group(1)
    return "s:" if "<s:worksheet" in sheet_xml else ""


def row_map(sheet, p):
    """Map defect number (from col A) to row number."""
    out = {}
    row_pat = re.compile(
        r"<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>(.*?)</' + p + r"row>",
        re.S,
    )
    for m in row_pat.finditer(sheet):
        rnum = int(m.group(1))
        body = m.group(2)
        ca = re.search(
            r"<" + p + r'c\b[^>]*\br="A' + str(rnum) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
            body,
            re.S,
        )
        if not ca:
            continue
        if 't="s"' in ca.group(0):
            # заголовок/подпись в sharedStrings — это не номер дефекта
            continue
        v = re.search(r"<" + p + r"v>(.*?)</" + p + r"v>", ca.group(0), re.S)
        if not v:
            raw = "".join(re.findall(r"<" + p + r"t[^>]*>(.*?)</" + p + r"t>", ca.group(0), re.S)).strip()
        else:
            raw = v.group(1).strip()
        raw = raw.replace("&#10;", "").strip()
        if re.fullmatch(r"\d+", raw):
            out[int(raw)] = rnum
    return out


def verdict_to_m(verdict):
    if verdict == "PASS":
        return "PASSED"
    if verdict == "FAIL":
        return "FAILED"
    if verdict == "BLOCKED":
        return "BLOCKED"
    return verdict


def main():
    sweep = {
        int(k): v
        for k, v in json.loads(SWEEP.read_text(encoding="utf-8")).items()
    }

    backup = XLSX.with_name(XLSX.stem + ".bak_30.11.26_sync.xlsx")
    if not backup.exists():
        shutil.copy2(XLSX, backup)
        print("backup:", backup.name)

    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
        p = prefix(sheet)
        rmap = row_map(sheet, p)
        print("rows mapped:", len(rmap))

        # Verify all sweep IDs exist
        missing = sorted(set(sweep) - set(rmap))
        if missing:
            print("WARNING sweep ids not in doc:", missing)

        row_pat = re.compile(
            r"(<" + p + r'row\b[^>]*\br="(\d+)"[^>]*>)(.*?)(</' + p + r"row>)",
            re.S,
        )

        changed = 0

        def repl(m):
            nonlocal changed
            rn = int(m.group(2))
            body = m.group(3)
            if rn == 1:
                # добавляем заголовки R-V только в пустые ячейки,
                # не затирая шапку, если реестр пересохранён вручную
                heads = dict(zip(COLS, HEADERS))
                for col, title in list(heads.items()):
                    cell = re.search(
                        r"<" + p + r'c\b[^>]*\br="' + col + r'1"[^>]*?(?:/>|>(.*?)</'
                        + p + r"c>)",
                        body, re.S,
                    )
                    inner = cell.group(1) if cell and cell.group(1) else ""
                    has = False
                    if inner:
                        if 't="s"' in (cell.group(0) if cell else ""):
                            has = True  # shared string = есть значение
                        elif re.search(r"<" + p + r"t[^>]*>", inner):
                            has = bool(re.search(
                                r"<" + p + r"t[^>]*>(.*?)</" + p + r"t>", inner, re.S
                            ).group(1).strip())
                        else:
                            has = bool(re.search(
                                r"<" + p + r"v>(.*?)</" + p + r"v>", inner, re.S
                            ))
                    if has:
                        heads.pop(col)
                if heads:
                    body = set_cells(body, 1, heads, p)
                    changed += 1
                return m.group(1) + body + m.group(4)

            # find defect num for this row
            num = None
            for k, v in rmap.items():
                if v == rn:
                    num = k
                    break
            if num is None:
                return m.group(0)

            sv = sweep.get(num)
            if not sv:
                # not in sweep - mark R-V as not covered but do not touch M
                existing_m = ""
                mm = re.search(
                    r"<" + p + r'c\b[^>]*\br="M' + str(rn) + r'"[^>]*?(?:/>|>(.*?)</' + p + r"c>)",
                    body,
                    re.S,
                )
                mapping = dict(zip(COLS, [
                    "NOT CHECKED",
                    "Дефект не входил в автоматизированный свит 25-30.11.2026 (189 из 234).",
                    "",
                    "30.11.2026",
                    "Требуется ручная проверка по шагам реестра / подготовка данных.",
                ]))
                # Don't overwrite R-V if they already have meaningful content? No, better set.
                body = set_cells(body, rn, mapping, p)
                changed += 1
                return m.group(1) + body + m.group(4)

            verdict = sv.get("verdict", "")
            m_status = verdict_to_m(verdict)
            fact = sv.get("fact", "")
            shot = sv.get("shot", "")
            date = sv.get("date", "30.11.2026")
            group = sv.get("group", "")
            comment = f"Автосвит {group}; стенд cu890693.tw1.ru."
            if sv.get("comment"):
                comment += " " + str(sv["comment"])
            if num == 43:
                comment += " FAIL: повторная отправка подтверждённого номера сбрасывает phone_verified_at/создаёт OTP. Состояние БД восстановлено после проверки."
            if num == 73:
                comment += " FAIL: compare-title выходит за правую границу на 375x812."
            if num == 181:
                comment += " BLOCKED: нет UI-механики повторного открытия спора по resolved сделке #7."
            if num == 7:
                comment += " BLOCKED: нативный datalist, нужна ручная проверка в Яндекс Браузере."

            mapping = {"M": m_status}
            mapping.update(dict(zip(COLS, [m_status, fact, shot, date, comment])))
            body = set_cells(body, rn, mapping, p)
            changed += 1
            return m.group(1) + body + m.group(4)

        sheet2 = row_pat.sub(repl, sheet)
        # dimension: только расширяем, никогда не сужаем (в пересохранённых
        # реестрах строки разрежены объединёнными ячейками)
        need = max(rmap.values()) if rmap else 0

        def _dim(mm):
            last = int(re.search(r"(\d+)$", mm.group(2)).group(1))
            return mm.group(1) + (f"A1:V{need}" if need > last else mm.group(2)) \
                + mm.group(3)

        sheet2 = re.sub(
            r"(<" + p + r'dimension\s+ref=")(A1:[A-Z]+\d+)(")',
            _dim, sheet2, count=1,
        )
        sheet2 = re.sub(
            r"(<" + p + r'dimension\s+ref=")A1(")',
            lambda mm: mm.group(1) + (f"A1:V{need}" if need else "A1") + mm.group(2),
            sheet2, count=1,
        )

        tmp = XLSX.with_name(XLSX.stem + ".tmp_sync.xlsx")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            for info in z.infolist():
                data = sheet2.encode("utf-8") if info.filename == SHEET else z.read(info.filename)
                out.writestr(info, data)
    shutil.move(tmp, XLSX)
    print("updated rows:", changed)
    print("file:", XLSX)


if __name__ == "__main__":
    main()
