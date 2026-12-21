import time
import urllib.request

import requests

url = "https://cu890693.tw1.ru/admin.php"
for name, fn in (
    ("urllib", lambda: urllib.request.urlopen(url, timeout=20)),
    ("requests", lambda: requests.get(url, timeout=20, allow_redirects=False)),
):
    t0 = time.time()
    try:
        r = fn()
        status = getattr(r, "status", None) or getattr(r, "code", None)
        loc = (r.headers.get("Location") if hasattr(r, "headers") else "") or ""
        print(name, status, round(time.time() - t0, 2), "s", loc)
    except Exception as exc:
        print(name, "ERR", round(time.time() - t0, 2), "s", repr(exc)[:200])

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(ignore_https_errors=True)
    p = ctx.new_page()
    t0 = time.time()
    try:
        r = ctx.request.get(url, max_redirects=0, timeout=15000)
        print("ctx.request", r.status, round(time.time() - t0, 2), "s",
              r.headers.get("location"))
    except Exception as exc:
        print("ctx.request ERR", round(time.time() - t0, 2), "s", repr(exc)[:200])
    t0 = time.time()
    r = p.goto(url, wait_until="domcontentloaded")
    print("goto", r.status, p.url, round(time.time() - t0, 2), "s")
    ctx.close()
    b.close()
