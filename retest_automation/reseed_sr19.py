#!/usr/bin/env python3
"""Вернуть тестовый отзыв о сайте id=19 к длинному тексту перед проверкой #83."""
import pma_query
import pma_write

if hasattr(__import__("sys").stdout, "reconfigure"):
    __import__("sys").stdout.reconfigure(encoding="utf-8")

sql = "UPDATE site_reviews SET text='" + "А" * 2000 + "', status='pending' WHERE id=19"
print("WRITE:", pma_write.run_write(sql))
heads, rows = pma_query.run(
    "SELECT id, status, LENGTH(text) AS tlen FROM site_reviews WHERE id=19")
print("STATE:", dict(zip(heads, rows[-1][-len(heads):])))
