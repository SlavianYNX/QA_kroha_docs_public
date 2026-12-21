#!/usr/bin/env python3
"""Читовая инвентаризация тестовой БД cu890693_kroha2 (только SELECT).

Запуск: python bd_inventory.py
Вывод: results/bd_inventory_30.11.2026.log
"""
import re
import sys

import pma_query as m

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LOG = "results/bd_inventory_30.11.2026.log"
TABLES = ["account_hidden_items", "admin_log", "auctions", "auth_throttle",
          "bids", "conversations", "drafts", "faq_items", "favorites",
          "items", "messages", "notifications", "order_disputes", "orders",
          "payment_events", "payments", "points_transactions", "promotions",
          "purchase_intents", "reports", "reviews", "saved_searches",
          "site_reviews", "user_blocks", "users", "view_history"]

QUERIES = [
    ("Точные счётчики строк",
     "SELECT " + " UNION ALL ".join(
         f"SELECT '{t}' AS tbl, COUNT(*) AS rows_cnt FROM {t}" for t in TABLES)
     + " ORDER BY tbl"),
    ("Пользователи (37)",
     "SELECT id, name, email, city, is_admin, is_moderator, is_banned, "
     "deleted_at, points_balance FROM users ORDER BY id"),
    ("Квоты регистрации (auth_throttle)",
     "SELECT id, ip, bucket, attempt_at FROM auth_throttle "
     "ORDER BY attempt_at DESC"),
    ("Лоты по статусам",
     "SELECT status, COUNT(*) AS cnt, SUM(is_giveaway) AS giveaway "
     "FROM items GROUP BY status"),
    ("Лоты (все)",
     "SELECT id, user_id, LEFT(title, 45) AS title, price, status, "
     "is_giveaway, sold_at FROM items ORDER BY id"),
    ("Аукционы",
     "SELECT id, user_id, LEFT(title, 45) AS title, start_price, "
     "current_price, status, end_at FROM auctions ORDER BY id"),
    ("Ставки (bids)",
     "SELECT COUNT(*) AS cnt FROM bids"),
    ("Заказы",
     "SELECT id, subject_type, item_id, auction_id, buyer_id, seller_id, "
     "amount, status, payment_method FROM orders ORDER BY id"),
    ("Споры по заказам",
     "SELECT id, order_id, opened_by, status FROM order_disputes"),
    ("Заявки «Хочу купить»",
     "SELECT id, item_id, user_id, status, created_at FROM purchase_intents "
     "ORDER BY id"),
    ("Сохранённые поиски",
     "SELECT id, user_id, LEFT(label, 35) AS label, created_at "
     "FROM saved_searches ORDER BY id"),
    ("Диалоги",
     "SELECT id, buyer_id, seller_id, item_id, auction_id "
     "FROM conversations ORDER BY id"),
    ("Сообщения по диалогам",
     "SELECT conversation_id, COUNT(*) AS cnt, SUM(is_read=0) AS unread "
     "FROM messages GROUP BY conversation_id"),
    ("Отзывы о площадке",
     "SELECT id, user_id, author_name, rating, LEFT(text, 40) AS text, source "
     "FROM site_reviews ORDER BY id"),
    ("Жалобы (reports)",
     "SELECT * FROM reports"),
    ("Продвижения (promotions)",
     "SELECT id, subject_type, item_id, auction_id, user_id "
     "FROM promotions ORDER BY id"),
    ("Платежи и события",
     "SELECT (SELECT COUNT(*) FROM payments) AS payments, "
     "(SELECT COUNT(*) FROM payment_events) AS payment_events"),
    ("Баллы",
     "SELECT id, user_id, amount, reason FROM points_transactions "
     "ORDER BY id"),
    ("Уведомления по пользователям",
     "SELECT user_id, COUNT(*) AS cnt, SUM(is_read=0) AS unread "
     "FROM notifications GROUP BY user_id"),
    ("Черновики",
     "SELECT id, user_id, kind, updated_at FROM drafts"),
    ("Последние действия админки",
     "SELECT id, admin_id, action, target_type, target_id, created_at "
     "FROM admin_log ORDER BY id DESC LIMIT 15"),
]


def main():
    out = []
    for title, sql in QUERIES:
        if not re.match(r"\s*select\b", sql, re.I):
            raise SystemExit(f"НЕ SELECT: {sql[:60]}")
        line = f"\n### {title}\n$ {sql}"
        print(line)
        try:
            heads, rows = m.run(sql)
            text = (" | ".join(heads) if heads else "(нет данных)")
            for r in rows:
                text += "\n" + " | ".join(str(c) for c in r)
            text += f"\n-- строк: {len(rows)}"
        except Exception as e:
            text = f"ОШИБКА: {e}"
        print(text)
        out.append(line + "\n" + text)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"\nЛог: {LOG}")


if __name__ == "__main__":
    main()
