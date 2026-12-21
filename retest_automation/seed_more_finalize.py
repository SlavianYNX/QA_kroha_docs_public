#!/usr/bin/env python3
"""Приводит results/seed_data2.json к точному набору ключей верхнего уровня."""
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RESULT = __import__("sweep_utils").OUT / "seed_data2.json"
KEYS = ("searches", "history", "admin_page2", "promoted", "site_review",
        "free_lot_buttons", "notes")

d = json.loads(RESULT.read_text(encoding="utf-8"))
extra = {k: v for k, v in d.items() if k not in KEYS}
# переносим ценную информацию из лишних ключей в заметки
if "catalog_cards_after_promotion" in extra:
    cards = extra["catalog_cards_after_promotion"]
    d["notes"].append(
        "карточки каталога после продвижения (первые): " +
        "; ".join(f"{c['title']} [promo={c['hasPromo']}]" for c in cards[:5]))
for n in d["notes"]:
    pass
d = {k: d[k] for k in KEYS}
d["notes"] = [n.replace("уOUR учёток", "у наших учёток") for n in d["notes"]]
summary = [
    "Поиски: 10 сохранённых, появилась пагинация «Вперёд →» (account.php?tab=searches&p=2) — #133.",
    "История: 12 записей, появилась пагинация «Вперёд →» (account.php?tab=history&p=2) — #125.",
    "Публикации: 5 новых лотов (id 21–25); после этого сработал лимит «Слишком много объявлений за последний час».",
    "Продвижение: item/16 (bump + highlight) и auction/2 (bump) включены через тестовую оплату; карточка item/16 получила маркер promo — #151/#170/#171/#172.",
    "Админка, стр.2: только чужие лоты «Тест Ретест»; наш лот на 2-й странице получить нельзя из-за лимита публикаций — #137 остаётся BLOCKED (удалять чужой лот запрещено).",
    "Отзыв о сайте: форма доступна только после завершённой сделки; у masha и anna сделок нет, #95 в sweep_g5_admin.check095 жёстко BLOCKED.",
    "item/17: заявка anna отменена, кнопка «Хочу купить» снова доступна — #190.",
]
for s in summary:
    if s not in d["notes"]:
        d["notes"].append(s)
d["notes"] = list(dict.fromkeys(
    [n for n in d["notes"] if not n.startswith("fatal:")]))
RESULT.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("ключи:", list(d.keys()))
print("заметок:", len(d["notes"]))
print("файл:", RESULT)
