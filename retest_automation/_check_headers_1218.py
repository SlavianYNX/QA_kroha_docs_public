#!/usr/bin/env python3
"""Быстрая проверка HTTP-заголовков и API-утверждений отчёта 17.12 на стенде.

#237 X-Frame-Options (утв. «добавлен»), #238 nosniff, #244 Referrer/Permissions,
#236 CSP, #239 HSTS, #240 http->https, #245 Server, #241 page=9999.
"""
import json
import ssl
import urllib.request
from pathlib import Path

STAND = "https://cu890693.tw1.ru"
CTX = ssl.create_default_context()

def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return dict(r.headers), r.status, len(r.read())
    except urllib.error.HTTPError as e:
        return dict(e.headers), e.code, 0
    except Exception as e:
        return {}, -1, str(e)

out = {}
pages = ["/index.php", "/register.php", "/item.php?id=1", "/index.php?page=9999"]
for p in pages:
    h, code, size = fetch(STAND + p)
    out[p] = {"status": code, "size": size,
              "xfo": h.get("X-Frame-Options"), "nosniff": h.get("X-Content-Type-Options"),
              "csp": h.get("Content-Security-Policy"), "hsts": h.get("Strict-Transport-Security"),
              "referrer": h.get("Referrer-Policy"), "perms": h.get("Permissions-Policy"),
              "server": h.get("Server")}
    print(p, "->", code, "size=", size)
    for k in ("xfo", "nosniff", "csp", "hsts", "referrer", "perms", "server"):
        print("   %-9s %s" % (k, out[p][k]))

# http -> https
try:
    req = urllib.request.Request("http://cu890693.tw1.ru/index.php",
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        print("http:// ->", r.status, r.geturl())
        out["http_redirect"] = {"status": r.status, "url": r.geturl()}
except urllib.error.HTTPError as e:
    print("http:// HTTPError", e.code, e.headers.get("Location"))
    out["http_redirect"] = {"status": e.code, "loc": e.headers.get("Location")}
except Exception as e:
    print("http:// error:", e)
    out["http_redirect"] = {"error": str(e)}

dst = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\results\headers_check_18.12.json")
dst.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", dst)
