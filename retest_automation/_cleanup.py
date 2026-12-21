"""Уборка тестовых данных со стенда (soft delete).

Режимы:
  python _cleanup.py            # dry-run: только отбор и сводка
  python _cleanup.py --apply    # применить soft delete

Soft delete (в рамках правил — DELETE запрещён):
  users / site_reviews / reviews -> deleted_at = NOW()
  items                          -> status = 'archived'
orders / payments / reports / order_disputes не трогаем: у них нет
deleted_at, а физический DELETE запрещён правилом проекта.

Внимание: phpMyAdmin обрезает вывод до 50 строк, поэтому выборки
пагинируются LIMIT/OFFSET.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pma_query import run          # noqa: E402
from pma_write import run_write    # noqa: E402

APPLY = "--apply" in sys.argv
PAGE = 50
OUT = Path(__file__).resolve().parent / "results" / "cleanup_08.12.2026.json"


def fetch(sql, page=PAGE):
    """Все строки SQL-выборки, обходя обрезку phpMyAdmin (50 строк)."""
    out, off = [], 0
    while True:
        try:
            heads, rr = run(f"{sql} LIMIT {page} OFFSET {off}")
        except RuntimeError:
            break
        n = len(heads) or 1
        got = []
        for r in rr:
            if not r or all(not str(c).strip() for c in r):
                continue  # служебная пустая строка phpMyAdmin
            got.append([str(c) for c in r[-n:]])
        out.extend(got)
        if len(got) < page:
            break
        off += page
    return out


# --- 1. Отбор (только тестовые) -------------------------------------------
# Явные id, не покрытые фильтрами email/названия, но очевидно тестовые.
USERS_EXTRA = [13, 14, 15, 16, 28, 43]        # Тест Email, test_long_name, Крха
ITEMS_EXTRA = [8]                              # спецсимволы (валидация)
REVIEWS_EXTRA = [1]                            # XSS-тест

users = fetch(
    "SELECT id, email FROM users "
    "WHERE email LIKE '%@kroha.test' OR email LIKE '%@example.test' "
    "OR email LIKE '%@example.com' OR email LIKE 'qa-%' "
    "OR email LIKE '%@test.ru' OR email LIKE '%@test.com' "
    "ORDER BY id")
have = {int(r[0]) for r in users}
for uid in USERS_EXTRA:
    if uid not in have:
        r = fetch(f"SELECT id, email FROM users WHERE id = {uid}")
        if r:
            users.append(r[0])
user_ids = sorted(int(r[0]) for r in users)
uid_set = set(user_ids)

# лоты: по названию ИЛИ от тестовых users ИЛИ явно тестовые
items = fetch(
    "SELECT id, user_id, status FROM items "
    "WHERE title LIKE '%тест%' OR title LIKE '%Тест%' OR title LIKE '%Г2%' "
    "OR title LIKE '%QA%' OR title LIKE '%qa-%' OR title LIKE '%ретест%' "
    "OR title LIKE '%Тестовый%' ORDER BY id")
seen = {int(r[0]) for r in items}
for r in fetch("SELECT id, user_id, status FROM items ORDER BY id"):
    iid = int(r[0])
    if iid in seen:
        continue
    if int(r[1]) in uid_set or iid in ITEMS_EXTRA:
        items.append(r)
        seen.add(iid)
items.sort(key=lambda r: int(r[0]))
item_ids = [int(r[0]) for r in items]
item_prev = {int(r[0]): r[2] for r in items}

# отзывы — от тестовых пользователers + явно тестовые
srev = fetch("SELECT id, user_id FROM site_reviews ORDER BY id")
srev_ids = [int(r[0]) for r in srev if int(r[1]) in uid_set]

revs = fetch("SELECT id, user_id FROM reviews ORDER BY id")
rev_ids = sorted({int(r[0]) for r in revs if int(r[1]) in uid_set}
                 | set(REVIEWS_EXTRA))

# аукционы / заявки «хочу купить» / переписки — от тестовых пользователers
auc_ids = [int(r[0]) for r in fetch("SELECT id, user_id FROM auctions ORDER BY id")
           if int(r[1]) in uid_set]
pi_ids = [int(r[0]) for r in
          fetch("SELECT id, user_id FROM purchase_intents ORDER BY id")
          if int(r[1]) in uid_set]
conv_ids = [int(r[0]) for r in
            fetch("SELECT id, buyer_id, seller_id FROM conversations ORDER BY id")
            if int(r[1]) in uid_set or int(r[2]) in uid_set]

print("=== ОТБОР (dry-run) ===")
print(f"users:           {len(user_ids):3d}  id={user_ids}")
print(f"items:           {len(item_ids):3d}  id={item_ids}")
print(f"site_reviews:    {len(srev_ids):3d}  id={srev_ids}")
print(f"reviews:         {len(rev_ids):3d}  id={rev_ids}")
print(f"auctions:        {len(auc_ids):3d}  id={auc_ids}")
print(f"purchase_intents:{len(pi_ids):3d}  id={pi_ids}")
print(f"conversations:   {len(conv_ids):3d}  id={conv_ids}")
print("Не трогаем (нет механизма скрытия / DELETE запрещён): "
      "orders, payments, reports, order_disputes, bids, messages, drafts, "
      "favorites, notifications, password_resets, points_transactions, "
      "promotions, saved_searches, view_history, admin_log, payment_events")

if not APPLY:
    print("\n[DRY-RUN] Ничего не изменено. Запусти с --apply для применения.")
    sys.exit(0)


# --- 2. Применение ---------------------------------------------------------
def upd(sql):
    print(f"  -> {sql[:120]}...")
    run_write(sql)
    print("     OK")


def upd_ids(table, set_clause, ids):
    if not ids:
        return
    upd(f"UPDATE {table} SET {set_clause} WHERE id IN ("
        + ",".join(str(i) for i in ids) + ")")


print("\n=== ПРИМЕНЕНИЕ ===")
NOW = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

upd_ids("users", f"deleted_at = '{NOW}'", user_ids)
upd_ids("items", "status = 'archived'", item_ids)
upd_ids("site_reviews", f"deleted_at = '{NOW}'", srev_ids)
upd_ids("reviews", f"deleted_at = '{NOW}'", rev_ids)
upd_ids("auctions", "status = 'finished'", auc_ids)
upd_ids("purchase_intents", "status = 'closed'", pi_ids)
upd_ids("conversations", f"archived_at = '{NOW}'", conv_ids)

# --- 3. Проверка -----------------------------------------------------------
print("\n=== ПРОВЕРКА ===")
n_active = fetch(
    "SELECT COUNT(*) FROM users WHERE (email LIKE '%@kroha.test' "
    "OR email LIKE '%@example.test' OR email LIKE '%@example.com' "
    "OR email LIKE 'qa-%' OR email LIKE '%@test.ru' "
    "OR email LIKE '%@test.com') AND deleted_at IS NULL")
n_arch = fetch("SELECT COUNT(*) FROM items WHERE status = 'archived'")
n_srev = fetch("SELECT COUNT(*) FROM site_reviews WHERE deleted_at IS NOT NULL")
n_rev = fetch("SELECT COUNT(*) FROM reviews WHERE deleted_at IS NOT NULL")
n_auc = fetch("SELECT COUNT(*) FROM auctions WHERE status = 'finished'")
n_pi = fetch("SELECT COUNT(*) FROM purchase_intents WHERE status = 'closed'")
n_conv = fetch("SELECT COUNT(*) FROM conversations WHERE archived_at IS NOT NULL")
print("тестовых users без deleted_at:", n_active[0][0] if n_active else "?")
print("items со статусом archived:", n_arch[0][0] if n_arch else "?")
print("site_reviews с deleted_at:", n_srev[0][0] if n_srev else "?")
print("reviews с deleted_at:", n_rev[0][0] if n_rev else "?")
print("auctions finished:", n_auc[0][0] if n_auc else "?")
print("purchase_intents closed:", n_pi[0][0] if n_pi else "?")
print("conversations с archived_at:", n_conv[0][0] if n_conv else "?")

# --- 4. Артефакт (для восстановления) -------------------------------------
OUT.parent.mkdir(parents=True, exist_ok=True)
prev_groups = {}
for iid, st in item_prev.items():
    prev_groups.setdefault(st, []).append(iid)
artifact = {
    "date": "2026-12-08",
    "method": ("soft delete (UPDATE): users/site_reviews/reviews -> "
               "deleted_at, items -> archived, auctions -> finished, "
               "purchase_intents -> closed, conversations -> archived_at"),
    "users": {
        "count": len(user_ids),
        "ids": user_ids,
        "emails": {str(r[0]): r[1] for r in users},
        "restore": "UPDATE users SET deleted_at = NULL WHERE id IN (...)",
    },
    "items": {
        "count": len(item_ids),
        "ids": item_ids,
        "prev_status_by_group": {k: v for k, v in prev_groups.items()},
        "restore": ("UPDATE items SET status = '<prev>' WHERE id IN (...); "
                    "группы: " + ", ".join(
                        f"{k}={len(v)}" for k, v in prev_groups.items())),
    },
    "site_reviews": {
        "count": len(srev_ids),
        "ids": srev_ids,
        "restore": "UPDATE site_reviews SET deleted_at = NULL WHERE id IN (...)",
    },
    "reviews": {
        "count": len(rev_ids),
        "ids": rev_ids,
        "restore": "UPDATE reviews SET deleted_at = NULL WHERE id IN (...)",
    },
    "auctions": {
        "count": len(auc_ids),
        "ids": auc_ids,
        "restore": "UPDATE auctions SET status = 'active' WHERE id IN (...)",
    },
    "purchase_intents": {
        "count": len(pi_ids),
        "ids": pi_ids,
        "restore": "UPDATE purchase_intents SET status = 'active' WHERE id IN (...)",
    },
    "conversations": {
        "count": len(conv_ids),
        "ids": conv_ids,
        "restore": "UPDATE conversations SET archived_at = NULL WHERE id IN (...)",
    },
    "not_touched": [
        "orders / payments / reports / order_disputes (нет deleted_at)",
        "bids / messages / drafts / favorites / notifications / "
        "password_resets / points_transactions / promotions / "
        "saved_searches / view_history (нет механизма скрытия)",
        "admin_log / payment_events (служебные)",
        "users id 11,12,26,47,57,59,60 — неоднозначные, оставлены",
        "items id 46 (Кукла Маша, user 11) — неоднозначный, оставлен",
        "users deleted-*@kroha.invalid — уже были deleted_at",
    ],
    "note": ("Пароли не менялись; восстановление учёток = снять deleted_at. "
             "Прогоны до восстановления работать не будут (нет входа)."),
}
OUT.write_text(json.dumps(artifact, ensure_ascii=False, indent=2),
               encoding="utf-8")
print(f"\nАртефакт восстановления: {OUT}")
