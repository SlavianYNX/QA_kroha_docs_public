#!/usr/bin/env python3
"""Запись наших вердиктов в `Дефекты_Кроха_02.12.26.xlsx` (M + R–V).

Колонка M («Ретест (Retest)») — перезаписывается нашими вердиктами.
Колонки R–V — статус, факт, дата, скриншот, комментарий.

Для ID вне нашего sweep: M = NOT CHECKED, R–V = пояснение.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_registry_3011 import prefix, row_map, set_cells  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
XLSX = BASE / "Дефекты_Кроха_02.12.26.xlsx"
SWEEP = BASE / "retest_automation" / "results" / "sweep_results.json"
SHEET = "xl/worksheets/sheet1.xml"
COLS = "MRSTUV"

VERDICT_M = {"PASS": "PASSED", "FAIL": "FAILED", "BLOCKED": "BLOCKED",
             "NOT CHECKED": "NOT CHECKED"}


def main() -> int:
    sweep = {int(k): v for k, v in
             json.loads(SWEEP.read_text(encoding="utf-8")).items()}

    backup = XLSX.with_name(XLSX.stem + ".bak_before_M_RV_03.12.xlsx")
    if not backup.exists():
        shutil.copy2(XLSX, backup)
        print("backup:", backup.name)

    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
        p = prefix(sheet)
        rmap = row_map(sheet, p)
        print("prefix:", repr(p), "rows mapped:", len(rmap))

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
                return m.group(0)
            num = None
            for k, v in rmap.items():
                if v == rn:
                    num = k
                    break
            if num is None:
                return m.group(0)
            sv = sweep.get(num)
            if not sv:
                # вне нашего набора
                has_r = re.search(
                    r"<" + p + r'c\b[^>]*\br="R' + str(rn) + r'"[^>]*?(?:/>|>.*?</'
                    + p + r"c>)", body, re.S)
                if has_r and not re.search(r'<[^>]*\br="R' + str(rn) + r'"[^>]*/>',
                                           has_r.group(0)):
                    return m.group(0)
                mapping = dict(zip(COLS, [
                    "NOT CHECKED",          # M
                    "NOT CHECKED",          # R
                    "Вне набора 228 дефектов, проверявшихся 25–30.11.2026; "
                    "в автоматизированный ретест не входил.",  # S
                    "",                     # T
                    "",                     # U
                    "Не проверено: нужна отдельная подготовка данных/роли.",  # V
                ]))
            else:
                verdict = sv.get("verdict", "")
                fact = sv.get("fact", "")
                shot = sv.get("shot", "")
                date = sv.get("date", "")
                source = sv.get("group", "")
                comment = f"Источник: {source}; стенд cu890693.tw1.ru."
                if sv.get("comment"):
                    comment += " " + str(sv["comment"])
                mapping = dict(zip(COLS, [
                    VERDICT_M.get(verdict, verdict),  # M
                    VERDICT_M.get(verdict, verdict),  # R
                    fact,                             # S
                    date,                             # T
                    shot,                             # U
                    comment,                          # V
                ]))
            body = set_cells(body, rn, mapping, p)
            changed += 1
            return m.group(1) + body + m.group(4)

        sheet2 = row_pat.sub(repl, sheet)

        tmp = XLSX.with_name(XLSX.stem + ".tmp_MR.xlsx")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            for info in z.infolist():
                data = (sheet2.encode("utf-8") if info.filename == SHEET
                        else z.read(info.filename))
                out.writestr(info, data)
    # Windows: can't rename over existing file, use copy2
    shutil.copy2(tmp, XLSX)
    tmp.unlink()
    print("updated rows:", changed, "| file:", XLSX.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
