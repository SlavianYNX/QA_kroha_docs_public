# HTTP-заголовки и контент (проверка 18.12.2026)

Стенд: https://cu890693.tw1.ru/index.php

| URL | HTTP | Размер | X-Frame-Options | X-Content-Type-Options | CSP | HSTS | Referrer-Policy | Permissions-Policy | Server |
|---|---|---|---|---|---|---|---|---|---|
| `/index.php` | 200 | 121528 | SAMEORIGIN | nosniff | None | None | strict-origin-when-cross-origin | camera=(), microphone=(), geolocation=() | `nginx/1.30.9` |
| `/register.php` | 200 | 106317 | SAMEORIGIN | nosniff | None | None | strict-origin-when-cross-origin | camera=(), microphone=(), geolocation=() | `nginx/1.30.9` |
| `/item.php?id=1` | 200 | 120780 | SAMEORIGIN | nosniff | None | None | strict-origin-when-cross-origin | camera=(), microphone=(), geolocation=() | `nginx/1.30.9` |
| `/index.php?page=9999` | 200 | 109975 | SAMEORIGIN | nosniff | None | None | strict-origin-when-cross-origin | camera=(), microphone=(), geolocation=() | `nginx/1.30.9` |

**HTTP→HTTPS:** `http://cu890693.tw1.ru/index.php` → HTTP 200, URL http://cu890693.tw1.ru/index.php, редиректа на HTTPS нет.

## Выводы по ID

| ID | Проверка | Факт | Вердикт |
|---|---|---|---|
| 236 | Content-Security-Policy | заголовок отсутствует на всех страницах | FAIL |
| 237 | X-Frame-Options | `SAMEORIGIN` присутствует на всех страницах | PASS |
| 238 | X-Content-Type-Options | `nosniff` присутствует на всех страницах | PASS |
| 239 | Strict-Transport-Security (HSTS) | заголовок отсутствует | FAIL |
| 240 | HTTP→HTTPS | HTTP 200 без редиректа | FAIL |
| 241 | `/index.php?page=9999` | HTTP 200, полный контент вместо 404 | FAIL |
| 243 | H1 на `register.php` | H1 отсутствует, только H2 «Регистрация» (recheck_1218_b.json) | FAIL |
| 244 | Referrer-Policy, Permissions-Policy | `strict-origin-when-cross-origin`, `camera=(), microphone=(), geolocation=()` | PASS |
| 245 | Server | `nginx/1.30.9` раскрывается | FAIL |
