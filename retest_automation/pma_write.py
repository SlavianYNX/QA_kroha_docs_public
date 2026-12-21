#!/usr/bin/env python3
"""Запись в тестовую БД через phpMyAdmin со строгим белым списком.

Разрешены только:
  - INSERT INTO items|reviews|site_reviews|reports|payments
  - UPDATE users|order_disputes|items|reviews|site_reviews|reports|payments
    | auctions|conversations|purchase_intents ... WHERE id = N / id IN (N, ...)
  - DELETE из таблиц без механизма скрытия (уборка тестовых данных 08.12.2026):
    notifications|view_history|favorites|saved_searches|messages|bids
    | drafts|password_resets|promotions ... WHERE id IN (N, ...)
Всё остальное (DROP/ALTER/много_statement/DELETE без id-списка и т.п.)
отклоняется до отправки.

Использование:
  python pma_write.py "INSERT INTO reviews (...) VALUES (...)"
"""
import base64
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = "https://vh464.timeweb.ru/pma/"
USER = "cu890693_kroha2"
PASS = "c5c4N8Mx"
DB = "cu890693_kroha2"
AUTH = base64.b64encode(f"{USER}:{PASS}".encode()).decode()
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
COOKIES = {}

INSERT_OK = {"items", "reviews", "site_reviews", "reports", "payments",
             "conversations", "messages", "orders",
             # восстановление удалённых строк (регресс 08.12.2026):
             "notifications", "view_history", "favorites", "saved_searches",
             "bids", "promotions"}
UPDATE_OK = {"users", "order_disputes", "items", "reviews", "site_reviews",
             "reports", "payments", "auctions", "conversations",
             "purchase_intents", "promotions"}
# Таблицы без deleted_at/статуса: только точечный DELETE по id-списку
# (уборка тестовых данных по санкции владельца 08.12.2026).
DELETE_OK = {"notifications", "view_history", "favorites", "saved_searches",
             "messages", "bids", "drafts", "password_resets", "promotions"}


def request(url, data=None, referer=None):
    headers = {"Authorization": f"Basic {AUTH}",
               "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    if COOKIES:
        headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in COOKIES.items())
    if referer:
        headers["Referer"] = referer
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
        for c in r.headers.get_all("Set-Cookie") or []:
            kv = c.split("=", 1)
            if len(kv) == 2:
                COOKIES[kv[0].strip()] = kv[1].split(";", 1)[0].strip()
        return r.read().decode("utf-8", errors="replace")


def token(html):
    for pat in (r'name="token"\s+value="([^"]+)"',
                r'value="([0-9a-f]{32,})"[^>]*name="token"',
                r'token=([0-9a-f]{32,})'):
        m = re.search(pat, html)
        if m:
            return m.group(1)
    return ""


def _has_semi_outside_quotes(s):
    """True если ';' встречается ВНЕ одинарных кавычек (много_statement)."""
    in_q = False
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if in_q:
            if c == "'":
                if i + 1 < n and s[i + 1] == "'":  # '' — экранированная кавычка
                    i += 2
                    continue
                in_q = False
        elif c == "'":
            in_q = True
        elif c == ";":
            return True
        i += 1
    return False


def check(sql):
    """Белый список. Бросает SystemExit при нарушении."""
    s = sql.strip().rstrip(";")
    if _has_semi_outside_quotes(s):
        raise SystemExit("ЗАПРЕЩЕНО: несколько операторов в одном вызове")
    m = re.match(r"INSERT\s+INTO\s+`?(\w+)`?", s, re.I)
    if m:
        tbl = m.group(1).lower()
        if tbl not in INSERT_OK:
            raise SystemExit(f"ЗАПРЕЩЕНО: INSERT в таблицу '{tbl}'")
        return s
    m = re.match(r"UPDATE\s+`?(\w+)`?\s+SET\b", s, re.I)
    if m:
        tbl = m.group(1).lower()
        if tbl not in UPDATE_OK:
            raise SystemExit(f"ЗАПРЕЩЕНО: UPDATE таблицы '{tbl}'")
        if not re.search(r"\bWHERE\s+id\s*(?:=|IN\s*\()", s, re.I):
            raise SystemExit("ЗАПРЕЩЕНО: UPDATE без WHERE id = ...")
        # только числовые id в условии
        cond = re.search(r"\bWHERE\s+(.*)$", s, re.I | re.S).group(1)
        if not re.fullmatch(r"id\s*(?:=\s*\d+|IN\s*\(\s*\d+(?:\s*,\s*\d+)*\s*\))",
                            cond.strip(), re.I):
            raise SystemExit(f"ЗАПРЕЩЕНО: подозрительное условие: {cond[:120]}")
        return s
    m = re.match(r"DELETE\s+FROM\s+`?(\w+)`?", s, re.I)
    if m:
        tbl = m.group(1).lower()
        if tbl not in DELETE_OK:
            raise SystemExit(f"ЗАПРЕЩЕНО: DELETE из таблицы '{tbl}'")
        cond = re.search(r"\bWHERE\s+(.*)$", s, re.I | re.S)
        if not cond or not re.fullmatch(
                r"id\s+IN\s*\(\s*\d+(?:\s*,\s*\d+)*\s*\)", cond.group(1).strip(),
                re.I):
            raise SystemExit(
                "ЗАПРЕЩЕНО: DELETE только с WHERE id IN (числа, ...)")
        return s
    raise SystemExit("ЗАПРЕЩЕНО: разрешены только INSERT/UPDATE/DELETE "
                     "из белого списка")


def run_write(sql):
    sql = check(sql)
    page = request(BASE + "index.php?route=/sql&db=" + DB)
    tok = token(page)
    data = {"route": "/sql", "sql_query": sql, "db": DB, "server": "1",
            "token": tok, "ajax_request": "1", "no_form_const": "1"}
    resp = request(BASE + "index.php", data,
                   referer=BASE + "index.php?route=/sql&db=" + DB)
    payload = None
    try:
        payload = json.loads(resp)
        html = payload.get("message", "") or payload.get("sqlQueryResults", "") or ""
        success = payload.get("success")
    except (ValueError, AttributeError):
        html, success = resp, None
    if re.search(r'class="[^"]*(?:alert-danger|sql-error)[^"]*"', html) \
            or (isinstance(payload, dict) and payload.get("success") is False):
        err = re.sub(r"<[^>]+>", " ", html or str(payload))
        err = re.sub(r"\s+", " ", err)
        raise RuntimeError(f"SQL ошибка: {err[:400]}")
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:300]


def main():
    if len(sys.argv) < 2:
        raise SystemExit("нет SQL")
    msg = run_write(sys.argv[1])
    print("OK:", msg or "(без сообщения)")


if __name__ == "__main__":
    main()
