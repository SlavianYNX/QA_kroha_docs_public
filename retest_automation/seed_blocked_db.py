#!/usr/bin/env python3
"""Подготовка данных под BLOCKED-кейсы — часть A (записи в БД, только тестовые).

Создаёт:
  1. Лот masha с длинным названием (150 'А')  — #46 (поиск), #69/#77 (отзывы).
  2. Лот masha в статусе 'pending'            — #41 (очередь модерации).
  3. 3 отзыва на лоты masha                   — #53 (автор с длинным именем),
                                                #69/#77 (длинное название),
                                                #78 (длинный текст).
  4. Отзыв о площадке (anna, 1000 'А')        — #83 (после публикации в probe).
  5. Жалобу на отзыв (reports.review_id)      — #88/#89/#90 (разбор спора).
  6. Спор order/7 -> resolved                 — #181.
  7. Подтверждённый телефон retest2026 (id 6)  — #43.
  8. 15 платежей (failed)                     — #131 (пагинация).
"""
import sys

import pma_query
import pma_write

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LONG150 = "А" * 150
LONG900 = "А" * 900
LONG1000 = "А" * 1000

STATEMENTS = [
    # 1. лот с длинным названием (#46/#69/#77)
    "INSERT INTO items (user_id, title, category, price, city, description, "
    "status, search_lc, created_at) VALUES "
    "(21, '" + LONG150 + "', 'Игрушки', 550, 'Москва', "
    "'Тестовый лот с длинным названием для ретеста #46/#69/#77.', "
    "active, LOWER('" + LONG150 + "'), NOW())",

    # 2. лот на модерации (#41)
    "INSERT INTO items (user_id, title, category, price, city, description, "
    "status, search_lc, created_at) VALUES "
    "(21, 'Лот на модерации ретест 30.11.2026', 'Игрушки', 350, 'Москва', "
    "'Тестовый лот для проверки статуса модерации #41.', "
    "pending, LOWER('Лот на модерации ретест 30.11.2026'), NOW())",

    # 3. отзывы на лоты masha (user_id=21 — владелец)
    "INSERT INTO reviews (user_id, author_id, item_id, rating, text, created_at) "
    "VALUES (21, 28, 16, 5, "
    "'Отличный продавец, товар как на фото, рекомендую!', NOW())",
    "INSERT INTO reviews (user_id, author_id, item_id, rating, text, created_at) "
    "VALUES (21, 22, (SELECT id FROM (SELECT id FROM items WHERE user_id=21 "
    "AND title LIKE 'ААА%') t LIMIT 1), 5, "
    "'Хороший лот, всё быстро и понятно.', NOW())",
    "INSERT INTO reviews (user_id, author_id, item_id, rating, text, created_at) "
    "VALUES (21, 34, 17, 4, '" + LONG900 + "', NOW())",

    # 4. отзыв о площадке для anna (#83) — статус pending, публикация в probe
    "INSERT INTO site_reviews (user_id, rating, text, source, status, created_at) "
    "VALUES (22, 5, '" + LONG1000 + "', 'site', 'pending', NOW())",

    # 6. спор order/7 -> разобран (#181)
    "UPDATE order_disputes SET status='resolved', resolution='resolved', "
    "resolved_by=3, resolved_at=NOW() WHERE id = 1",

    # 7. подтверждённый телефон retest2026 (#43)
    "UPDATE users SET phone='+79991234567', phone_verified_at=NOW() WHERE id = 6",

    # 8. платежи для пагинации в админке (#131)
    ("INSERT INTO payments (order_id, provider, method, amount, status, "
     "idempotency_key, created_at, updated_at) VALUES "
     + ",".join(
         f"(1,'sbp','sbp',100,'failed','seed-pager-{i:02d}',NOW(),NOW())"
         for i in range(1, 16))),
]


def main():
    ok, fail = 0, 0
    for sql in STATEMENTS:
        head = sql[:70].replace("\n", " ")
        try:
            msg = pma_write.run_write(sql)
            ok += 1
            print(f"OK   {head}... -> {msg[:90]}")
        except Exception as e:
            fail += 1
            print(f"FAIL {head}... -> {e}")

    # id лота с длинным названием и последнего отзыва — для жалобы (#88-90)
    _, rows = pma_query.run(
        "SELECT id FROM items WHERE user_id=21 AND title LIKE 'ААА%' "
        "ORDER BY id DESC LIMIT 1")
    long_item = rows[0][0] if rows else None
    _, rows = pma_query.run(
        "SELECT id FROM reviews WHERE item_id=16 AND author_id=28 "
        "ORDER BY id DESC LIMIT 1")
    rev_id = rows[0][0] if rows else None
    print("длинный лот id:", long_item, "| отзыв id:", rev_id)

    if rev_id:
        sql = ("INSERT INTO reports (review_id, user_id, item_id, reason, "
               "comment, status, created_at) VALUES "
               f"({rev_id}, 22, 16, 'fraud', "
               "'Тестовая жалоба на отзыв для ретеста #88-#90.', 'new', NOW())")
        try:
            print("OK   жалоба на отзыв ->", pma_write.run_write(sql)[:90])
            ok += 1
        except Exception as e:
            fail += 1
            print("FAIL жалоба на отзыв ->", e)

    # контроль
    for q in ("SELECT COUNT(*) FROM items WHERE title LIKE 'ААА%'",
              "SELECT COUNT(*) FROM reviews WHERE text LIKE 'ААА%'",
              "SELECT COUNT(*) FROM site_reviews WHERE text LIKE 'ААА%'",
              "SELECT COUNT(*) FROM reports WHERE review_id IS NOT NULL",
              "SELECT status, resolution FROM order_disputes WHERE id=1",
              "SELECT phone, phone_verified_at IS NOT NULL FROM users WHERE id=6",
              "SELECT COUNT(*) FROM payments WHERE idempotency_key LIKE 'seed-pager-%'"):
        try:
            heads, rws = pma_query.run(q)
            print("CHECK", q[:60], "->", rws)
        except Exception as e:
            print("CHECK FAIL", q[:60], e)
    print(f"\nИТОГ: ok={ok} fail={fail}")


if __name__ == "__main__":
    main()
