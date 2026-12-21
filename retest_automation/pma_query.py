#!/usr/bin/env python3
"""Читовый доступ к тестовой БД через phpMyAdmin: только SELECT.

Использование:
  python pma_query.py "SELECT COUNT(*) FROM users"
"""
import base64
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


def run(sql):
    """Выполняет SQL-запрос, возвращает (заголовки, строки)."""
    page = request(BASE + "index.php?route=/sql&db=" + DB)
    tok = token(page)
    data = {"route": "/sql", "sql_query": sql, "db": DB, "server": "1",
            "token": tok, "ajax_request": "1", "no_form_const": "1"}
    resp = request(BASE + "index.php", data,
                   referer=BASE + "index.php?route=/sql&db=" + DB)
    import json
    try:
        payload = json.loads(resp)
        html = payload.get("message", "") or payload.get("sqlQueryResults", "")
        if not html:
            html = str(payload)[:2000]
    except (ValueError, AttributeError):
        html = resp
    if re.search(r'class="[^"]*(?:alert-danger|sql-error|error)[^"]*"', html) \
            or "SQL query" in html and "failed" in html.lower():
        err = re.sub(r"<[^>]+>", " ", html)
        err = re.sub(r"\s+", " ", err)
        raise RuntimeError(f"SQL ошибка: {err[:400]}")
    block_m = re.search(
        r'<table[^>]*\btable_results\b[^>]*>(.*?)</table>', html, re.S)
    if not block_m:
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"\s+", " ", text).strip()
        if "пуст" in text.lower() or "not returned" in text.lower():
            return [], []
        raise RuntimeError(f"нет таблицы результата: {text[:300]}")
    block = block_m.group(1)
    heads = [re.sub(r"<[^>]+>", "", h).strip()
             for h in re.findall(r"<th[^>]*>(.*?)</th>", block, re.S)]
    heads = [h for h in heads if h]
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", block, re.S):
        cells = [re.sub(r"<[^>]+>", "", c).replace("&nbsp;", " ").strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if cells:
            rows.append(cells)
    return heads, rows


def main():
    sql = sys.argv[1]
    if not re.match(r"\s*(select|show|describe|explain|with)\b", sql, re.I):
        raise SystemExit("ЗАПРЕЩЕНО: разрешены только SELECT/SHOW/DESCRIBE")
    heads, rows = run(sql)
    print(" | ".join(heads) if heads else "")
    for r in rows:
        print(" | ".join(str(c)[:400] for c in r))
    print(f"-- строк: {len(rows)}")


if __name__ == "__main__":
    main()
