#!/usr/bin/env python3
"""Отладка: выполняет SELECT и сохраняет сырой ответ phpMyAdmin."""
import sys

import pma_query as m

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

page = m.request(m.BASE + "index.php?route=/sql&db=" + m.DB)
tok = m.token(page)
print("token:", tok[:12], "| cookie:", list(m.COOKIES))
data = {"route": "/sql", "sql_query": sys.argv[1] if len(sys.argv) > 1
        else "SELECT COUNT(*) AS cnt FROM users",
        "db": m.DB, "server": "1", "token": tok,
        "ajax_request": "1", "no_form_const": "1"}
html = m.request(m.BASE + "index.php", data,
                 referer=m.BASE + "index.php?route=/sql&db=" + m.DB)
with open("results/pma_resp.html", "w", encoding="utf-8") as f:
    f.write(html)
print("байт:", len(html))
print(html[:1500])
