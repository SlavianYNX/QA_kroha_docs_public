#!/usr/bin/env python3
"""Синхронизация вердиктов после снятия BLOCKED.

Дата берётся из текущей даты прогона (today), если не передана аргументом.
"""
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import openpyxl

BASE = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
OUT = BASE / "retest_automation" / "results"
# Дата прогона: аргумент > текущая дата
if len(sys.argv) > 1:
    DATE = sys.argv[1]
else:
    DATE = datetime.now().strftime("%d.%m.%Y")

# Cases retested in this session
UPDATED = {
    41:  {"verdict": "PASS", "group": "targeted_unblock_30.11.2026",
          "fact": "item.php?id=54 (pending, подготовлен в БД): страница показывает статус «На проверке модератора»; сообщения о снятии с публикации нет.",
          "shot": "retest_automation/results/u41.png",
          "comment": "Данные подготовлены: items.id=54 status=pending. Ретест 30.11.2026."},
    43:  {"verdict": "FAIL", "group": "targeted_fix_30.11.2026",
          "fact": "Под авторизованным пользователем (retest2026@kroha.test, телефон уже подтверждён) повторная отправка того же номера через Настройки → Телефон привела к сбросу подтверждения: phone_verified_at стал NULL, создан phone_otp, UI не показал «номер уже подтверждён». После фиксации доказательства состояние БД восстановлено.",
          "shot": "retest_automation/results/fix43e.png",
          "comment": "Дефект воспроизводится. После проверки состояние телефона восстановлено в БД."},
    46:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: чип фильтра поиска по 120 символам без пробелов (прямой GET ?type=all&q=А*120) укладывается в область, scrollWidth==clientWidth, overflow-wrap:anywhere.",
          "shot": "retest_automation/results/g10_046_search_long_375x812.png",
          "comment": "Проверка через прямой GET: #header-q имеет maxlength=100."},
    53:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинное имя автора отзыва (90 'А') в article.review-row .review-who strong укладывается в карточку, перенос/обрезка корректны.",
          "shot": "retest_automation/results/g10_053_profile_reviews_375x812.png",
          "comment": "Данные: пользователь с длинным именем, отзыв на профиле продавца."},
    69:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинное название лота (150 'А', item 53) в отзыве на профиле продавца укладывается в карточку.",
          "shot": "retest_automation/results/g10_069_profile_reviews_375x812.png",
          "comment": "Данные: item.id=53, title 150 символов."},
    73:  {"verdict": "FAIL", "group": "sweep_g10_layout",
          "fact": "375×812: в таблице сравнения длинное название лота (a.compare-title, item 53) выходит за правую границу окна — right=643 > 375. На 768×1024 и выше горизонтальный скролл/укладка в пределах области.",
          "shot": "retest_automation/results/g10_073_compare_375x812.png",
          "comment": "Воспроизводится на 375×812. Перед compare.php добавлены 4 товара через [data-compare-toggle]."},
    77:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинное название лота в отзыве на вкладке «Обо мне» профиля продавца укладывается в карточку.",
          "shot": "retest_automation/results/g10_077_profile_reviews_375x812.png",
          "comment": "Данные: item.id=53, профиль продавца."},
    78:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинный текст отзыва (900 'А') в article.review-row p.review-text.is-clamped укладывается, обрезка/clamp работает.",
          "shot": "retest_automation/results/g10_078_profile_reviews_375x812.png",
          "comment": "Данные: review id=4 text 900 символов."},
    83:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинный текст отзыва о площадке (site_reviews id=19, 2000 'А') в p.review-text.longtext укладывается без горизонтального переполнения.",
          "shot": "retest_automation/results/g10_083_site_reviews_375x812.png",
          "comment": "Данные: site_reviews.id=19, длинный текст, просмотр под anna."},
    88:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинное название лота в разборе спора (review_dispute.php?review=3, p.dispute-meta a) укладывается в область.",
          "shot": "retest_automation/results/g10_088_dispute_375x812.png",
          "comment": "Данные: report/review_dispute review=3, item 53."},
    89:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинный текст отзыва в разборе спора (review_dispute.php?review=4, p.dispute-quote) укладывается без переполнения.",
          "shot": "retest_automation/results/g10_089_dispute_375x812.png",
          "comment": "Данные: review id=4, 900 'А'."},
    90:  {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812: длинный текст сообщения в разборе спора (review_dispute.php?review=2, div.dispute-msg p) укладывается без переполнения.",
          "shot": "retest_automation/results/g10_090_dispute_375x812.png",
          "comment": "Данные: message id=30, 1800 символов."},
    131: {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812/768×1024: кнопки пагинации «Назад»/«Вперёд» в admin.php?tab=payments находятся внутри видимой области, клиппинга нет. Пейджер: «Страница 1 из 2 · всего 20».",
          "shot": "retest_automation/results/g10_131_admin_payments_375x812.png",
          "comment": "Данные: 20 платежей, вкладка открыта по ссылке «Платежи»."},
    142: {"verdict": "PASS", "group": "targeted_unblock_30.11.2026",
          "fact": "Под admin на вкладке «Отзывы о сайте» изменён текст и рейтинг site_reviews id=19 (sr_update): status=published, rating=4, текст обновлён, moderated_by=3. Форма sr_update открывалась через <details>.",
          "shot": "retest_automation/results/u142.png",
          "comment": "Данные подготовлены: site_reviews.id=19. Модерация выполнена под admin."},
    143: {"verdict": "PASS", "group": "targeted_unblock_30.11.2026",
          "fact": "Под admin опубликован site_reviews id=19 (sr_publish): status=published, published_at=2026-11-30 15:22:52, moderated_by=3.",
          "shot": "retest_automation/results/u143.png",
          "comment": "Данные подготовлены: site_reviews.id=19 pending перед проверкой."},
    144: {"verdict": "PASS", "group": "targeted_fix_30.11.2026",
          "fact": "Под admin снят с публикации site_reviews id=19 (sr_reject): status=rejected, reject_reason заполнен, moderated_by=3.",
          "shot": "retest_automation/results/fix144b.png",
          "comment": "Перед проверкой отзыв возвращён в published. Форма sr_reject использует button name=action value=sr_reject."},
    181: {"verdict": "BLOCKED", "group": "targeted_unblock_30.11.2026",
          "fact": "Сделка #7 (order_disputes id=1 resolved, resolution=resolved) доступна buyer/seller; на странице заказа нет кнопки/формы повторного открытия спора. В админке «Платежи» отображается только «Решено: возврат отклонён». Воспроизвести сценарий «повторный спор отображается в Платежах» на текущем стенде нельзя.",
          "shot": "retest_automation/results/probe_order181_ui.json",
          "comment": "Нужен подтверждённый UI-сценарий открытия повторного спора или доступ к участникам сделки #7 с известным сценарием."},
    186: {"verdict": "PASS", "group": "sweep_g10_layout",
          "fact": "375×812/768×1024/1024×768: аватар .user-avatar.has-photo в открытом бургер-меню имеет соотношение сторон 1.00 и не искажается при имени длиной 90 символов. На 1920×1080 бургер не раскрывает мобильное меню (ожидаемо).",
          "shot": "retest_automation/results/g10_186_home_375x812.png",
          "comment": "Данные: qa-avatar@kroha.test, имя 90 символов, avatar uploads/bc2f62d2a7789f98.jpg."},
}

# Load full results
results = {int(k): v for k, v in json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8")).items()}
# sweep_results.json — источник истины: исторические записи UPDATED из
# целевых прогонов 30.11.2026 добавляются ТОЛЬКО для ID, которых нет в
# sweep. Существующие вердикты/факты/даты не перезаписываем (раньше этот
# блок затирал свежие результаты прогона, из-за чего audit находил
# расхождение реестра R со sweep).
for n, info in UPDATED.items():
    if n not in results:
        results[n] = {
            "verdict": info["verdict"],
            "group": info["group"],
            "fact": info["fact"],
            "shot": info["shot"],
            "date": DATE,
            "comment": info.get("comment", ""),
        }
        print(f"  добавлена историческая запись #{n} ({info['verdict']})")
(OUT / "sweep_results.json").write_text(json.dumps({str(k): v for k, v in results.items()}, ensure_ascii=False, indent=1), encoding="utf-8")

# --- Update Retest_всех_багов.xlsx ---
p_all = BASE / "Ретест_всех_багов.xlsx"
wb = openpyxl.load_workbook(p_all)
ws = wb["Ретест 228"]
headers = [c.value for c in ws[1]]
col = {h: i + 1 for i, h in enumerate(headers)}
for row in ws.iter_rows(min_row=2):
    num = row[col["№"] - 1].value
    if num in UPDATED:
        u = UPDATED[num]
        row[col["Вердикт свита"] - 1].value = u["verdict"]
        row[col["Факт / наблюдение"] - 1].value = u["fact"]
        row[col["Скриншот"] - 1].value = u["shot"]
        row[col["Дата"] - 1].value = DATE
        row[col["Группа"] - 1].value = u["group"]
        row[col["Комментарий"] - 1].value = u["comment"]
# Summary sheet
ws_s = wb["Сводка"]
# rebuild simple summary: find key rows by label in col A
counts = Counter(v["verdict"] for v in results.values())
blocked = sorted([n for n, v in results.items() if v["verdict"] == "BLOCKED"])
failed = sorted([n for n, v in results.items() if v["verdict"] == "FAIL"])
for row in ws_s.iter_rows(min_row=1, max_row=60, max_col=6):
    label = str(row[0].value or "").strip().lower()
    if "всего дефектов" in label:
        row[1].value = len(results)
    elif "покрыто" in label:
        row[1].value = len(results)
    elif label.startswith("pass") or "пройден" in label:
        row[1].value = counts.get("PASS", 0)
    elif label.startswith("fail") or "не пройден" in label:
        row[1].value = counts.get("FAIL", 0)
    elif label.startswith("block") or "заблок" in label:
        row[1].value = counts.get("BLOCKED", 0)
        row[2].value = ", ".join(f"#{n}" for n in blocked)
    elif "дата" in label:
        row[1].value = DATE
wb.save(p_all)
wb.close()
print("updated", p_all)

# --- Update markdown report ---
p_md = BASE / "Отчёт_по_ретесту_всех_багов.md"
md = p_md.read_text(encoding="utf-8")
# Replace summary numbers
md = re.sub(r"\*\*189 проверено — 131 PASS / 39 FAIL / 19 BLOCKED, 39 не проверено\*\*",
            f"**{len(results)} проверено — {counts.get('PASS',0)} PASS / {counts.get('FAIL',0)} FAIL / {counts.get('BLOCKED',0)} BLOCKED, {228-len(results)} не проверено**", md)
md = re.sub(r"189 проверено — 131 PASS / 39 FAIL / 19 BLOCKED, 39 не проверено",
            f"{len(results)} проверено — {counts.get('PASS',0)} PASS / {counts.get('FAIL',0)} FAIL / {counts.get('BLOCKED',0)} BLOCKED, {228-len(results)} не проверено", md)
md = re.sub(r"\| Проверено автоматически \| 189 \|", f"| Проверено автоматически | {len(results)} |", md)
md = re.sub(r"\| PASS \| 131 \|", f"| PASS | {counts.get('PASS',0)} |", md)
md = re.sub(r"\| FAIL \| 39 \|", f"| FAIL | {counts.get('FAIL',0)} |", md)
md = re.sub(r"\| BLOCKED \| 19 \|", f"| BLOCKED | {counts.get('BLOCKED',0)} |", md)
# Replace blocked section - be careful to only replace the block
blocked_lines = []
for n in blocked:
    u = UPDATED.get(n, {})
    fact = u.get("fact") or results[n].get("fact", "")
    blocked_lines.append(f"- **#{n}** — {fact}")
blocked_block = "### BLOCKED (" + str(len(blocked)) + ")\n" + "\n".join(blocked_lines)
md = re.sub(r"### BLOCKED \(19\).*?(?=\n### |\n## |\Z)", blocked_block + "\n", md, flags=re.S)
# Also replace "19 BLOCKED" text mentions in prose
md = md.replace("19 BLOCKED", f"{counts.get('BLOCKED',0)} BLOCKED")
md = md.replace("131 PASS", f"{counts.get('PASS',0)} PASS")
md = md.replace("39 FAIL", f"{counts.get('FAIL',0)} FAIL")
md = md.replace("189 проверено", f"{len(results)} проверено")
# Update date stamp if present
md = md.replace("25.11.2026", f"25.11.2026 / обновлено {DATE}", 1)
p_md.write_text(md, encoding="utf-8")
print("updated", p_md)

# --- Update Retest_Кроха.xlsx summary only ---
p_kroha = BASE / "Ретест_Кроха.xlsx"
wb = openpyxl.load_workbook(p_kroha)
ws = wb["Сводка"]
for row in ws.iter_rows(min_row=1, max_row=80, max_col=6):
    label = str(row[0].value or "")
    if f"Итоги ретеста {DATE}" in label:
        break
else:
    # append a small block
    r = ws.max_row + 2
    ws.cell(row=r, column=1, value=f"Итоги ретеста {DATE} (снятие BLOCKED)")
    ws.cell(row=r+1, column=1, value="Проверено автоматически")
    ws.cell(row=r+1, column=2, value=len(results))
    ws.cell(row=r+1, column=3, value=f"{counts.get('PASS',0)} PASS / {counts.get('FAIL',0)} FAIL / {counts.get('BLOCKED',0)} BLOCKED")
    ws.cell(row=r+2, column=1, value="BLOCKED оставшиеся")
    ws.cell(row=r+2, column=2, value=len(blocked))
    ws.cell(row=r+2, column=3, value=", ".join(f"#{n}" for n in blocked))
    ws.cell(row=r+3, column=1, value="Новые FAIL из бывших BLOCKED")
    ws.cell(row=r+3, column=2, value=2)
    ws.cell(row=r+3, column=3, value="#43 повторное подтверждение телефона; #73 compare title overflow 375px")
wb.save(p_kroha)
wb.close()
print("updated", p_kroha)

print("counts", dict(counts), "blocked", blocked)
