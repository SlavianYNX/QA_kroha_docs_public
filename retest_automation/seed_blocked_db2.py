#!/usr/bin/env python3
"""Подготовка данных — часть B (идемпотентно): лоты, item_id отзыва, жалоба.

phpMyAdmin отдаёт первые 4 ячейки как служебные («Изменить/Копировать/Удалить
DELETE FROM ...»), поэтому реальные значения начинаются с индекса 4.
"""
import sys

import pma_query
import pma_write

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LONG150 = "А" * 150


def rows(sql):
    heads, raw = pma_query.run(sql)
    n = len(heads)
    out = []
    for r in raw:
        if n and len(r) >= n:
            last = r[-n:]
            if any(c for c in last):
                out.append(last)
    return out


def insert(sql, label):
    try:
        print("OK  ", label, "->", pma_write.run_write(sql)[:100])
        return True
    except Exception as e:
        print("FAIL", label, "->", e)
        return False


def main():
    longs = rows("SELECT id FROM items WHERE user_id=21 AND title LIKE 'ААА%'")
    pending = rows("SELECT id FROM items WHERE status='pending' AND user_id=21")

    if not longs:
        insert("INSERT INTO items (user_id, title, category, price, city, "
               "description, status, search_lc, created_at) VALUES "
               f"(21, '{LONG150}', 'Игрушки', 550, 'Москва', "
               "'Тестовый лот с длинным названием для ретеста #46/#69/#77.', "
               f"'active', LOWER('{LONG150}'), NOW())", "лот #46")
        longs = rows("SELECT id FROM items WHERE user_id=21 AND title LIKE 'ААА%'")

    if not pending:
        insert("INSERT INTO items (user_id, title, category, price, city, "
               "description, status, search_lc, created_at) VALUES "
               "(21, 'Лот на модерации ретест 30.11.2026', 'Игрушки', 350, "
               "'Москва', 'Тестовый лот для проверки статуса модерации #41.', "
               "'pending', LOWER('Лот на модерации ретест 30.11.2026'), NOW())",
               "лот #41")
        pending = rows("SELECT id FROM items WHERE status='pending' AND user_id=21")

    print("длинный лот:", longs, "| лот на модерации:", pending)
    lid = longs[0][0] if longs else None

    if lid:
        cur = rows("SELECT item_id FROM reviews WHERE id=3")
        if cur and cur[0][0] != lid:
            insert(f"UPDATE reviews SET item_id={lid} WHERE id = 3",
                   "item_id отзыва #3 -> длинный лот")

    revs = rows("SELECT id FROM reviews WHERE author_id=28 AND item_id=16")
    print("отзыв #53:", revs)
    reports = rows("SELECT review_id FROM reports WHERE review_id IS NOT NULL")
    if revs and not reports:
        rid = revs[0][0]
        insert("INSERT INTO reports (review_id, user_id, item_id, reason, "
               "comment, status, created_at) VALUES "
               f"({rid}, 34, 16, 'fraud', "
               "'Тестовая жалоба на отзыв для ретеста #88-#90.', 'new', NOW())",
               "жалоба на отзыв")

    print("\nИТОГ:")
    for q in ("SELECT id, item_id, author_id FROM reviews ORDER BY id",
              "SELECT id, status, LEFT(title,40) FROM items WHERE id>=53",
              "SELECT id, review_id, status FROM reports"):
        for r in rows(q):
            print(" ", r)


if __name__ == "__main__":
    import traceback
    try:
        main()
    except Exception:
        traceback.print_exc()
