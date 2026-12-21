#!/usr/bin/env python3
"""Формирует markdown-отчёт по свиту всех 228 дефектов."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from sweep_notes import IMPORTANT, uncovered_reason
from sweep_utils import BASE, OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

results = {int(k): v for k, v in json.loads(
    (OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
defects = json.loads((OUT / "all_defects.json").read_text(encoding="utf-8"))
summaries = {d["num"]: d["summary"] for d in defects}

groups = defaultdict(list)
for n, v in results.items():
    groups[v["verdict"]].append(n)
for ns in groups.values():
    ns.sort()
missing = sorted(set(summaries) - set(results))
missing_by_reason = defaultdict(list)
for n in missing:
    d = next(d for d in defects if d["num"] == n)
    missing_by_reason[uncovered_reason(d)].append(n)

lines = [
    "# Отчёт по широкому ретесту всех дефектов «Кроха» (25.11.2026)",
    "",
    "## 1. Условия",
    "",
    "| Параметр | Значение |",
    "|---|---|",
    "| Стенд | `https://cu890693.tw1.ru/index.php` |",
    "| Браузер | Яндекс Браузер (Chromium), Playwright, headless |",
    "| Источник дефектов | `Дефекты_Кроха_23.11.26.xlsx` — 228 записей |",
    "| Дата прогона | 25.11.2026 |",
    "",
    "## 1.1. Подготовка стенда для повторной проверки",
    "",
    "- Предоставленные учётки на `cu890693.tw1.ru` отсутствовали (работают только на "
    "`kupi.ktsf.ru`), поэтому на тестовом стенде созданы заново:",
    "  - `olesya@kroha.test` / `ENx-VfT-85D-Li6` — обычный пользователь; роль модератора "
    "не назначена: в админке 0 модераторов и нет механики назначения роли;",
    "  - `masha@kroha.test`, `anna@kroha.test` / `Demo123!` — исходный пароль `demo` "
    "отвергнут политикой стенда (требуется 8–64 символа).",
    "- Через UI созданы: лоты `item/16`, `item/19`, `item/20`, бесплатный лот `item/17`, "
    "аукцион `auction/2`, 3 сохранённых поиска, диалог masha ↔ anna с 3 сообщениями, "
    "жалоба на лот `item/16`; тестовый лот для #65 удалён (HTTP 200).",
    "- Вторая порция данных (`results/seed_data2.json`): сохранённые поиски с пагинацией "
    "`?p=2`, 12 записей истории, лоты `21`–`25`, продвижение `item/16` и `auction/2` "
    "через тестовую оплату.",
    "- Для проверки #95 создана завершённая сделка `order.php?id=5` (anna → item/16) "
    "с подтверждённой передачей и получением (`results/seed_order.json`).",
    "- Для проверки #137 созданы дополнительные лоты, переместившие собственные карточки "
    "на 2-ю страницу админки (`results/seed_page2.json`); новый активный лот продвинут для #151/#170–#172 "
    "(`results/seed_promo_item24.json`).",
    "- Подробности — `retest_automation/results/seed_data.json`.",
    "",
    "## 2. Покрытие",
    "",
    f"Проверено автоматически: **{len(results)} из 228**. Вердикты: "
    f"**{len(groups['PASS'])} PASS**, **{len(groups['FAIL'])} FAIL**, "
    f"**{len(groups['BLOCKED'])} BLOCKED**, 0 ERROR. "
    f"Не проверено: **{len(missing)}**.",
    "",
    "PASS = дефект не воспроизводится; FAIL = воспроизводится; "
    "BLOCKED = сценарий недоступен на стенде (нет данных, нужны изменения "
    "или ручная проверка).",
    "",
    "## 3. Воспроизводимые дефекты (FAIL)",
    "",
    "| № | Кратко | Наблюдение |",
    "|---|---|---|",
]
for n in groups["FAIL"]:
    fact = results[n]["fact"].replace("|", "/").replace("\n", " ")
    lines.append(f"| #{n} | {summaries[n][:90]} | {fact[:230]} |")

lines += [
    "",
    "## 4. Заблокированные проверки (BLOCKED)",
    "",
]
reason_groups = defaultdict(list)
for n in groups["BLOCKED"]:
    fact = results[n]["fact"]
    if "нет" in fact.lower() or "недостаточно" in fact.lower():
        key = "Нет подготовленных данных на стенде"
    elif "разрушитель" in fact.lower() or "изменен" in fact.lower() or "отправка" in fact.lower():
        key = "Проверка изменила бы данные стенда"
    else:
        key = "Требуется ручная проверка / особые условия"
    reason_groups[key].append(n)
for key, ns in reason_groups.items():
    lines.append(f"- **{key}** ({len(ns)}): " + ", ".join(f"#{n}" for n in sorted(ns)))

lines += [
    "",
    "## 5. Не вошли в автоматический свит",
    "",
]
for reason, ns in sorted(missing_by_reason.items(), key=lambda kv: -len(kv[1])):
    lines.append(f"- **{reason}** ({len(ns)}): " +
                 ", ".join(f"#{n}" for n in sorted(ns)))

lines += [
    "",
    "## 6. Расхождения с предыдущим прогоном и вопросы ТЗ",
    "",
]
for n in (5, 13, 14, 56, 198, 206, 210, 211, 216, 219, 221, 228):
    if n in IMPORTANT:
        lines.append(f"- **#{n}**: {IMPORTANT[n]}")
lines += [
    "- **#13**: пароль из 8 одинаковых символов принимается без требования сложности "
    "(в предыдущем прогоне дефект был PASSED — уточнить формулировку требования).",
    "- **#56**: кнопка «Разместить объявление» открывает модальное окно, но остаётся на `account.php`; "
    "требуется сверить ожидаемый переход с ТЗ.",
    "- **#198**: аватар меняется в настройках и в шапке; ожидаемое поведение нужно уточнить.",
    "",
    "## 7. Артефакты",
    "",
    "- `Ретест_всех_багов.xlsx` — листы «Сводка» и «Ретест 228» (все 228 позиций с вердиктами и причинами).",
    "- `Дефекты_Кроха_23.11.26.xlsx` и `Дефекты_Кроха_23.11.26_результаты.xlsx` — "
    "колонка M обновлена для однозначных FAIL, детали свита в колонках R–V.",
    "- `retest_automation/results/sweep_results.json` — машинные результаты.",
    "- `retest_automation/results/sweep_run.log`, `rerun_selected.log` — логи прогонов.",
    "- `retest_automation/results/sweep/g1_*…g6_*.png` — скриншоты.",
]

target = BASE.parent / "Отчёт_по_ретесту_всех_багов.md"
target.write_text("\n".join(lines), encoding="utf-8")
print("отчёт:", target)
print("FAIL:", len(groups["FAIL"]), "BLOCKED:", len(groups["BLOCKED"]),
      "PASS:", len(groups["PASS"]), "НЕ ПРОВЕРЕНО:", len(missing))
