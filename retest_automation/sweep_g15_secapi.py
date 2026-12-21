#!/usr/bin/env python3
"""Покрытие дефектов #236–#245 (добавлены заказчиком в реестр 02.12.2026):
заголовки безопасности, HTTPS-редирект, контракт каталога, структура
заголовков.

Вызов: run(page, log), где log(num, verdict, fact, shot="").

HTTP-проверки (#236–#241, #244, #245) идут через run_qa_checks.http_get;
структурные (#242, #243) — через браузер (page).
"""
import os
import re

from sweep_utils import CFG, goto, shot  # noqa: F401
from run_qa_checks import http_get  # noqa: E402

_SHOT = "g15"
ORIGIN = CFG["base_url"].rsplit("/", 1)[0]


def _headers():
    """Заголовки ответа главной + финальный URL."""
    status, final, headers, html = http_get(CFG["base_url"])
    return status, final, headers, html


def check_236(page, log):
    """Отсутствует Content-Security-Policy."""
    status, _, headers, _ = _headers()
    csp = headers.get("content-security-policy")
    if csp:
        log(236, "PASS", f"HTTP {status}: Content-Security-Policy: {csp[:120]}")
    else:
        log(236, "FAIL",
            f"HTTP {status}: заголовка Content-Security-Policy нет "
            f"(ключи ответа: {sorted(headers)[:12]})")


def check_237(page, log):
    """Отсутствует X-Frame-Options — страницы можно встроить в iframe."""
    status, _, headers, _ = _headers()
    xfo = headers.get("x-frame-options")
    csp = headers.get("content-security-policy", "")
    if xfo:
        log(237, "PASS", f"HTTP {status}: X-Frame-Options: {xfo}")
    elif "frame-ancestors" in csp:
        log(237, "PASS",
            f"HTTP {status}: X-Frame-Options нет, но в CSP есть frame-ancestors")
    else:
        log(237, "FAIL",
            f"HTTP {status}: X-Frame-Options отсутствует, "
            f"frame-ancestors в CSP нет — страницы можно встроить в iframe")


def check_238(page, log):
    """Отсутствует X-Content-Type-Options: nosniff."""
    status, _, headers, _ = _headers()
    val = headers.get("x-content-type-options")
    if val:
        log(238, "PASS", f"HTTP {status}: X-Content-Type-Options: {val}")
    else:
        log(238, "FAIL", f"HTTP {status}: X-Content-Type-Options отсутствует")


def check_239(page, log):
    """Отсутствует Strict-Transport-Security (HSTS)."""
    status, _, headers, _ = _headers()
    val = headers.get("strict-transport-security")
    if val:
        log(239, "PASS", f"HTTP {status}: Strict-Transport-Security: {val}")
    else:
        log(239, "FAIL",
            f"HTTP {status}: Strict-Transport-Security отсутствует "
            f"(HTTPS не принудителен)")


def check_240(page, log):
    """HTTP-версия не перенаправляется на HTTPS."""
    host = ORIGIN.replace("https://", "")
    status, loc, _, _ = http_get("http://" + host + "/", redirect=False)
    if status in (301, 302, 307, 308) and "https://" in loc:
        log(240, "PASS", f"http://{host}/ -> HTTP {status}, Location={loc}")
    else:
        log(240, "FAIL",
            f"http://{host}/ отдаёт HTTP {status} без редиректа на HTTPS "
            f"(Location={loc or '—'})")


def check_241(page, log):
    """Каталог ?page=9999 отдаёт 200 и полный контент вместо 404."""
    status, _, _, html = http_get(CFG["catalog_url"] + "&page=9999")
    big = len(html) > 50000
    if status == 404:
        log(241, "PASS", f"HTTP {status} — корректный 404")
    elif status == 200 and not big:
        log(241, "PASS",
            f"HTTP 200, но контента мало (bytes={len(html)}) — пустая страница")
    else:
        log(241, "FAIL",
            f"HTTP {status}, bytes={len(html)} — отдаёт полный контент "
            f"вместо 404")


def check_242(page, log):
    """На каталоге пропущен уровень заголовков: H1 → H3."""
    goto(page, CFG["catalog_url"], 1200)
    info = page.evaluate("""() => {
        const hs = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')]
            .filter(e => e.offsetParent !== null)
            .map(e => e.tagName);
        return {hs, h1: hs.filter(t => t === 'H1').length};
    }""")
    hs = info["hs"]
    skip = None
    for i in range(len(hs) - 1):
        a, b = hs[i], hs[i + 1]
        if a[1:].isdigit() and b[1:].isdigit() and int(b[1:]) - int(a[1:]) > 1:
            skip = (a, b)
            break
    if info["h1"] != 1:
        log(242, "BLOCKED",
            f"неоднозначная структура: H1={info['h1']}, "
            f"последовательность={hs[:12]}")
    elif skip:
        log(242, "FAIL",
            f"пропуск уровня: {skip[0]} → {skip[1]} "
            f"(последовательность={hs[:12]})",
            shot(page, _SHOT + "_242"))
    else:
        log(242, "PASS",
            f"уровни заголовков идут без пропусков: {hs[:12]}",
            shot(page, _SHOT + "_242"))


def check_243(page, log):
    """На странице регистрации нет H1."""
    goto(page, CFG["register_url"], 1200)
    info = page.evaluate("""() => {
        const h1 = [...document.querySelectorAll('h1')]
            .filter(e => e.offsetParent !== null)
            .map(e => (e.innerText||'').trim().slice(0, 60));
        return {h1, url: location.href};
    }""")
    if info["h1"]:
        log(243, "PASS", f"H1 на регистрации: {info['h1']} ({info['url']})")
    else:
        log(243, "FAIL",
            f"H1 на странице регистрации отсутствует ({info['url']})",
            shot(page, _SHOT + "_243"))


def check_244(page, log):
    """Отсутствуют Referrer-Policy и Permissions-Policy."""
    status, _, headers, _ = _headers()
    ref = headers.get("referrer-policy")
    perm = headers.get("permissions-policy")
    if ref and perm:
        log(244, "PASS",
            f"Referrer-Policy: {ref}; Permissions-Policy: {perm[:80]}")
    else:
        log(244, "FAIL",
            f"HTTP {status}: "
            f"Referrer-Policy={ref or 'отсутствует'}, "
            f"Permissions-Policy={perm or 'отсутствует'}")


def check_245(page, log):
    """Раскрывается версия веб-сервера (Server: nginx/...)."""
    status, _, headers, _ = _headers()
    srv = headers.get("server")
    powered = headers.get("x-powered-by")
    if not srv and not powered:
        log(245, "PASS", "версия сервера не раскрывается (Server/X-Powered-by нет)")
    else:
        log(245, "FAIL",
            f"раскрывается: Server={srv or '—'}, X-Powered-by={powered or '—'} "
            f"(HTTP {status})")


CHECKS = {
    236: check_236,
    237: check_237,
    238: check_238,
    239: check_239,
    240: check_240,
    241: check_241,
    242: check_242,
    243: check_243,
    244: check_244,
    245: check_245,
}


def run(page, log):
    only = os.environ.get("KROHA_ONLY")
    ids = [int(x) for x in only.split(",")] if only else sorted(CHECKS)
    for n in ids:
        if n in CHECKS:
            try:
                CHECKS[n](page, log)
            except Exception as e:  # noqa: BLE001
                log(n, "ERROR", f"{type(e).__name__}: {e}"[:400])
