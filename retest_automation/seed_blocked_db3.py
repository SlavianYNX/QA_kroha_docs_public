#!/usr/bin/env python3
"""Третья порция тестовых данных: споры, длинные сообщения, пагинация платежей.

Всё — только новые строки в тестовых таблицах; существующие данные не удаляются.
"""
import sys

import pma_query
import pma_write

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LONG900 = "А" * 900


def rows(sql):
    heads, raw = pma_query.run(sql)
    n = len(heads)
    return [r[-n:] for r in raw if len(r) >= n and any(r[-n:])]


def insert(sql, label):
    try:
        print("OK  ", label, "->", pma_write.run_write(sql)[:90])
        return True
    except Exception as e:
        print("FAIL", label, "->", str(e)[:200])
        return False


def main():
    # 1) жалобы на отзывы с длинным названием лота (#88) и длинным текстом (#89)
    for rid, uid, iid, label in (
        (3, 22, 53, "жалоба на отзыв с длинным названием лота"),
        (4, 21, 17, "жалоба на отзыв с длинным текстом"),
    ):
        exists = rows(f"SELECT id FROM reports WHERE review_id={rid}")
        if not exists:
            insert("INSERT INTO reports (review_id, user_id, item_id, reason, "
                   "comment, status, created_at) VALUES "
                   f"({rid}, {uid}, {iid}, 'fraud', "
                   f"'Тестовая жалоба для ретеста layout #{88 if rid == 3 else 89}.', "
                   "'new', NOW())", label)

    # 2) диалог между автором отзыва и продавцом + длинное сообщение (#90)
    conv = rows("SELECT id FROM conversations WHERE buyer_id=28 AND seller_id=21 "
                "AND item_id=16")
    cid = conv[0][0] if conv else None
    if not cid:
        insert("INSERT INTO conversations (buyer_id, seller_id, item_id, subject, "
               "item_url, created_at, updated_at) VALUES "
               "(28, 21, 16, 'Ретест спора об отзыве', '', NOW(), NOW())",
               "диалог для #90")
        conv = rows("SELECT id FROM conversations WHERE buyer_id=28 AND seller_id=21 "
                    "AND item_id=16")
        cid = conv[0][0] if conv else None
    if cid:
        msgs = rows(f"SELECT id FROM messages WHERE conversation_id={cid} AND "
                    f"text LIKE '{LONG900[:40]}%'")
        if not msgs:
            insert("INSERT INTO messages (conversation_id, sender_id, text, is_read, "
                   "created_at) VALUES "
                   f"({cid}, 28, '{LONG900}', 1, NOW())", "длинное сообщение #90")

    # 3) ещё заказы, чтобы появилась пагинация «Вперед/Назад» (#131)
    count = rows("SELECT COUNT(*) FROM orders")
    n = int(count[0][0]) if count else 0
    if n < 20:
        vals = ",".join(
            "('item', 16, 22, 21, 50000, 2500, 47500, '5.00', 'sbp', 'completed', "
            "NOW(), NOW(), NOW(), NOW())"
            for _ in range(20 - n))
        insert("INSERT INTO orders (subject_type, item_id, buyer_id, seller_id, "
               "amount, commission_amount, seller_amount, commission_percent, "
               "payment_method, status, paid_at, completed_at, created_at, updated_at) "
               "VALUES " + vals, f"дозаполнение заказов до 20 (было {n})")

    print("\nИТОГ:")
    for q in ("SELECT id, review_id, item_id FROM reports ORDER BY id",
              "SELECT id, buyer_id, seller_id, item_id FROM conversations",
              "SELECT id, conversation_id, LENGTH(text) FROM messages ORDER BY id DESC",
              "SELECT COUNT(*) FROM orders"):
        print(" ", q, "->", [r for r in rows(q)][:8])


if __name__ == "__main__":
    main()
