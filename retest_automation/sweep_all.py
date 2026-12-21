#!/usr/bin/env python3
"""Широкий свит по всем 228 дефектам «Крохи».

Каждая группа — отдельный модуль sweep_gN_*.py с функцией run(page, log).
Результаты: results/sweep_results.json и Ретест_всех_багов.xlsx.
"""
import importlib
import json
import sys
import traceback
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from sweep_notes import IMPORTANT, uncovered_reason
from sweep_utils import BASE, OUT, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DATE = "25.11.2026"
GROUPS = [
    ("sweep_g1_auth", "Регистрация и вход",
     [1, 2, 3, 4, 5, 6, 13, 31, 44, 55, 156, 159, 168, 208, 209, 212, 213, 214, 215]),
    ("sweep_g2_form", "Форма лота",
     [9, 10, 14, 15, 16, 119, 152, 153, 154, 155, 179, 180, 205, 206, 207, 210, 211, 216, 226, 228]),
    ("sweep_g3_catalog", "Каталог, поиск, фильтры, сравнение",
     [26, 27, 28, 29, 45, 57, 58, 71, 74, 80, 81, 98, 107, 121, 133, 140, 145, 146, 147,
      150, 151, 161, 163, 167, 170, 171, 172, 173, 176, 177, 182, 199, 203, 219, 220, 221, 222]),
    ("sweep_g4_account", "Кабинет, настройки, баллы, заказы",
     [19, 20, 21, 22, 30, 38, 39, 43, 51, 56, 63, 109, 110, 112, 117, 123, 125, 165, 188, 189, 198, 223, 224]),
    ("sweep_g5_admin", "Админка и модерация",
     [41, 65, 94, 95, 96, 129, 130, 134, 135, 136, 137, 138, 141, 142, 143, 144, 149]),
    ("sweep_g6_social", "Отзывы, сообщения, сделки",
     [84, 101, 102, 103, 105, 106, 116, 120, 166, 181, 190, 217]),
    ("sweep_g7_carry", "Перенос проверок 24–25.11.2026",
     [7, 8, 17, 18, 24, 52, 85, 99, 108, 126, 160, 169, 178, 193, 204]),
    ("sweep_g11_form", "Формы: публикация, лимиты, медиа (пробелы)",
     [97, 127, 174, 183, 185, 230, 231, 233, 234]),
    ("sweep_g12_catalog", "Каталог и фильтры (пробелы)",
     [25, 66, 111, 200, 229, 235]),
    ("sweep_g13_account", "Кабинет: покупки, продажа, поиски (пробелы)",
     [60, 62, 91, 113, 118, 122, 124, 175, 187, 201, 232]),
    ("sweep_g14_social", "Отзывы, сообщения, адаптив (пробелы)",
     [82, 87, 93, 132, 162, 164, 191, 194]),
    ("sweep_g15_secapi", "Безопасность, API, заголовки (реестр 02.12)",
     [236, 237, 238, 239, 240, 241, 242, 243, 244, 245]),
]

verdicts = {}


def log(group):
    def _log(num, verdict, fact, shot=""):
        verdicts[int(num)] = {
            "group": group,
            "verdict": str(verdict).upper(),
            "fact": str(fact),
            "shot": str(shot),
            "date": DATE,
        }
        print(f"  #{num:<3} {str(verdict):<8} {str(fact)[:110]}")
    return _log


def run_groups(only=None):
    p, browser = launch()
    try:
        for module, title, nums in GROUPS:
            if only and module not in only:
                continue
            print(f"\n=== {module}: {title} ({len(nums)}) ===")
            try:
                mod = importlib.import_module(module)
            except Exception as e:
                print("  модуль не загружен:", e)
                for n in nums:
                    log(module)(n, "ERROR", f"модуль не загружен: {e}")
                continue
            context = browser.new_context(viewport={"width": 1280, "height": 720})
            context.set_default_timeout(15000)
            page = context.new_page()
            try:
                mod.run(page, log(module))
            except Exception as e:
                print("  СБОЙ ГРУППЫ:", e)
                traceback.print_exc()
                for n in nums:
                    if n not in verdicts:
                        log(module)(n, "ERROR", f"сбой группы: {e}")
            finally:
                context.close()
    finally:
        browser.close()
        p.stop()


def load_defects():
    return json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))


def write_reports():
    defects = load_defects()
    (OUT / "sweep_results.json").write_text(
        json.dumps(verdicts, ensure_ascii=False, indent=1), encoding="utf-8")

    wb = Workbook()
    ws = wb.active
    ws.title = "Ретест 228"
    headers = ["№", "Summary", "Статус в реестре", "Вердикт свита",
               "Факт / наблюдение", "Скриншот", "Дата", "Группа", "Комментарий"]
    ws.append(headers)
    for d in defects:
        v = verdicts.get(d["num"], {})
        note = IMPORTANT.get(d["num"], "")
        if not v:
            note = note or uncovered_reason(d)
        ws.append([d["num"], d["summary"], d["status"],
                   v.get("verdict", "НЕ ПРОВЕРЕНО"), v.get("fact", ""),
                   v.get("shot", ""), v.get("date", ""), v.get("group", ""), note])

    s = wb.create_sheet("Сводка", 0)
    s.append(["Широкий ретест всех дефектов «Кроха»", DATE])
    s.append(["Стенд", "https://cu890693.tw1.ru/index.php"])
    s.append(["Браузер", "Яндекс Браузер (Chromium), Playwright, headless"])
    s.append(["Всего дефектов", len(defects)])
    covered = [d["num"] for d in defects if d["num"] in verdicts]
    s.append(["Покрыто автоматически", len(covered)])
    s.append(["Не проверено", len(defects) - len(covered)])
    from collections import Counter
    cnt = Counter(v["verdict"] for v in verdicts.values())
    for name in ("PASS", "FAIL", "BLOCKED", "ERROR"):
        s.append([f"  {name}", cnt.get(name, 0)])
    s.append([])
    s.append(["Группа", "Покрыто", "PASS", "FAIL", "BLOCKED", "ERROR"])
    for module, title, nums in GROUPS:
        c = Counter(verdicts.get(n, {}).get("verdict") for n in nums)
        s.append([title, sum(1 for n in nums if n in verdicts),
                  c.get("PASS", 0), c.get("FAIL", 0),
                  c.get("BLOCKED", 0), c.get("ERROR", 0)])

    # оформление
    for sheet in wb.worksheets:
        sheet.freeze_panes = "A2"
        for col in range(1, sheet.max_column + 1):
            sheet.column_dimensions[get_column_letter(col)].width = \
                60 if col in (2, 9) else (45 if col == 5 else 18)
        for c in sheet[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="305496")
            c.alignment = Alignment(vertical="center")
    ws.auto_filter.ref = f"A1:I{ws.max_row}"

    target = BASE.parent / "Ретест_всех_багов.xlsx"
    wb.save(target)
    print("\nОтчёт:", target)
    print("Вердикты:", dict(Counter(v["verdict"] for v in verdicts.values())))
    return target


def main():
    only = sys.argv[1:] or None
    run_groups(only)
    write_reports()
    return 0


if __name__ == "__main__":
    sys.exit(main())
