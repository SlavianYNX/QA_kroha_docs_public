#!/usr/bin/env python3
"""Обновление вердиктов в sweep_results.json по итогам перепроверок 18.12.2026.

#237 — уже обновлён официальным прогоном run_p0_regression --ids=237,242,243.
Здесь:
  #56          FAIL -> PASS  (форма открывается сразу, окна выбора нет)
  #205, #206, #210, #211, #216  FAIL -> BLOCKED
               (критерий карточки — выделение/замена; на десктопе не
               воспроизводится, env дефекта — Android; прежний чекер мерил
               красную рамку через page.fill, что давало сброшенное поле)
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
SW = ROOT / "retest_automation" / "results" / "sweep_results.json"
bak = SW.with_name("sweep_results.bak_18.12.2026_pre_report1712.json")
if not bak.exists():
    shutil.copy2(SW, bak)
    print("бэкап:", bak.name)

data = json.loads(SW.read_text(encoding="utf-8"))
res = data.get("results", data)
DATE = "18.12.2026"

updates = {
    "56": ("PASS", "sweep_g4_account", "recheck1218_056.png",
           "18.12.2026: клик «Разместить объявление» (Быстрые действия) "
           "открывает форму создания лота сразу в модальном окне "
           "(Заголовок/Категория/Цена/Состояние…), окно выбора Объявление/"
           "Аукцион НЕ появляется, URL остаётся account.php — дефект из "
           "карточки («открывается окно с выбором») не воспроизводится. "
           "Остаток против буквы ожидания: модальное окно вместо перехода "
           "на отдельную страницу — вопрос к заказчику."),
    "205": ("BLOCKED", "sweep_g2_form", "recheck1218_205.png",
            "18.12.2026, набор с клавиатуры (критерий карточки — выделение/"
            "замена строки): лимит 200 — после 201-го символа значение "
            "остаётся 200, selectionStart=selectionEnd=200 (выделения нет), "
            "лишние символы не вставляются и ничего не заменяют — на "
            "десктопе Chromium не воспроизводится. Env дефекта — Android 16, "
            "Chrome 156 (исходная клавиатура): нужен реальный Android или "
            "запись заказчика. Прежний FAIL по «красной рамке» был неверным "
            "критерием: page.fill('X'*201) сбрасывал поле в 0 (правило "
            "«не повторяйте один символ»), замер приходился на пустое поле."),
    "206": ("BLOCKED", "sweep_g2_form", "recheck1218b_limits.png",
            "18.12.2026, набор с клавиатуры: размер — лимит 20, после 21-го "
            "символа значение 20, ss=se=20 (выделения нет), лишние символы "
            "игнорируются — на десктопе не воспроизводится; env — Android "
            "(нужен реальный Android/запись). Критерий карточки — "
            "выделение/замена, не красная рамка."),
    "210": ("BLOCKED", "sweep_g2_form", "recheck1218c_limits.png",
            "18.12.2026, набор с клавиатуры: описание — лимит 5000, после "
            "набора ~5400 символов значение 5000, ss=se=5000 (выделения "
            "нет), ABC не вставляется и ничего не заменяет — на десктопе не "
            "воспроизводится; env — Android (нужен реальный Android/запись)."),
    "211": ("BLOCKED", "sweep_g2_form", "recheck1218b_limits.png",
            "18.12.2026, набор с клавиатуры: город — лимит 100, после 101-го "
            "символа значение 100, ss=se=100 (выделения нет), XYZ "
            "игнорируются — на десктопе не воспроизводится; env — Android "
            "(нужен реальный Android/запись)."),
    "216": ("BLOCKED", "sweep_g2_form", "recheck1218c_limits.png",
            "18.12.2026, набор с клавиатуры: имя ребёнка — лимит 60, после "
            "61-го символа значение 60, ss=se=60 (выделения нет), XYZ "
            "игнорируются (доп. прогон recheck_1218_d.json) — на десктопе не "
            "воспроизводится; env — Android (нужен реальный Android/запись)."),
}

for num, (v, group, shot, fact) in updates.items():
    old = res.get(num, {})
    print("#%s: %s -> %s" % (num, old.get("verdict"), v))
    res[num] = {"group": group, "verdict": v, "fact": fact[:500],
                "shot": shot, "date": DATE}

if "results" in data:
    data["results"] = res
SW.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

from collections import Counter
c = Counter(r["verdict"] for r in res.values() if isinstance(r, dict))
print("Итог:", dict(c), "всего:", len(res))
