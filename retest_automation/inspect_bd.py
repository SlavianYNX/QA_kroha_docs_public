#!/usr/bin/env python3
"""Инвентаризация таблиц в тестовой БД через phpMyAdmin (только чтение)."""
import re
import sys
import ssl
import urllib.request
import base64

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

URL = "https://vh464.timeweb.ru/pma/?&db=cu890693_kroha2"
auth = base64.b64encode(b"cu890693_kroha2:c5c4N8Mx").decode()
req = urllib.request.Request(URL, headers={
    "Authorization": f"Basic {auth}",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
    html = r.read().decode("utf-8", errors="replace")
    print("HTTP", r.status, "| байт:", len(html))

# имена таблиц: ссылки route=/sql c параметром table=
tables = sorted(set(re.findall(r"table=([A-Za-z0-9_]+)", html)))
tables = [t for t in tables if t not in ("database",)]
print("таблиц найдено:", len(tables))
for t in tables:
    print(" -", t)
if not tables:
    # запасной путь: data-language или ярлыки
    print("пример ссылок:", re.findall(r'href="([^"]*table=[^"]*)"', html)[:5])
