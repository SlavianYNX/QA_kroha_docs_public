#!/usr/bin/env python3
"""Серверная валидация #13 напрямую: POST register.php со слабым паролем.

Валидный POST требует CSRF-токен и куки сессии (GET -> parse -> POST).
Отличаем состояния:
  - квота:      200 + «Слишком много регистраций» (аккаунт не создаётся);
  - валидация:  303 -> register.php (+ сообщение об ошибке пароля);
  - ПСС:        303 -> account/kabinet (аккаунт создан — плохо!).
Слабый пароль НЕ должен создать аккаунт; email делаем одноразовым
(удалить аккаунт нельзя — DELETE запрещён).
"""
import http.cookiejar
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = "https://cu890693.tw1.ru"
OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"


def make_opener():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cj))


def fetch(op, path, data=None, tries=5):
    url = BASE + path
    body = urllib.parse.urlencode(data).encode() if data else None
    last = None
    for i in range(tries):
        try:
            r = urllib.request.Request(
                url, data=body,
                headers={"User-Agent": "Mozilla/5.0",
                         "Content-Type": "application/x-www-form-urlencoded"})
            with op.open(r, timeout=25) as resp:
                return resp.status, resp.geturl(), resp.read().decode(
                    "utf-8", "replace")
        except Exception as e:
            last = e
            time.sleep(4)
    raise last


def main():
    op = make_opener()
    st0, _u0, page = fetch(op, "/register.php")
    m = re.search(r'name="csrf" value="([0-9a-f]+)"', page)
    csrf = m.group(1) if m else ""
    email = f"srv13{int(time.time())}@kroha.test"
    payload = {
        "csrf": csrf,
        "next": "index.php",
        "name": "Сервер Проба",
        "email": email,
        "city": "Москва",
        "password": "tttttttt",
        "password2": "tttttttt",
        "agree": "1",
    }
    st, final, html = fetch(op, "/register.php", payload)
    (OUT / "p13_server_15.12.html").write_text(html, encoding="utf-8")
    rec = {
        "at": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
        "email": email,
        "get_status": st0,
        "csrf_used": bool(csrf),
        "status": st,
        "final_url": final,
        "rate_limit": "Слишком много регистраций" in html,
        "created": ("account" in final or "kabinet" in final),
        "pwd_error": False,
        "pwd_error_snippet": "",
    }
    m2 = re.search(r"(Пароль — от 8[^<]{0,250})", html)
    if m2:
        rec["pwd_error_snippet"] = m2.group(1).strip()
        rec["pwd_error"] = True
    else:
        m3 = re.search(r'field-error[^>]*>([^<]{10,300})', html)
        if m3 and "Пароль" in m3.group(1):
            rec["pwd_error_snippet"] = m3.group(1).strip()[:300]
            rec["pwd_error"] = True
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    (OUT / "p13_server_15.12.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
