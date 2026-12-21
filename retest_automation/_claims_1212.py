#!/usr/bin/env python3
"""Проверка утверждений отчёта заказчика 12.12.2026 (market-tester-report).

Исправлено в обновлении (нужен ретест):
  #242 — уровни заголовков в каталоге (H1 -> H2 вместо H1 -> H3)
  #238 — X-Content-Type-Options: nosniff
  #244 — Referrer-Policy + Permissions-Policy
  email — единый предел 254 (форма/схема БД)
Отложено: #236 (CSP), #237 (iframe), #239 (HSTS), #240 (http->https), #245 (Server).
Плюс #241 (page=9999 -> 200/106KB).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_qa_checks import http_get  # noqa: E402
from sweep_utils import CFG  # noqa: E402

ORIGIN = CFG["base_url"].rsplit("/", 1)[0]
RESULTS = {}


def headers_of(url):
    st, final, h, html = http_get(url)
    return st, final, h, html


def main():
    # --- заголовки безопасности на главной -----------------------------
    st, final, h, html = headers_of(CFG["base_url"])
    RESULTS["main"] = {
        "status": st,
        "xcto": h.get("x-content-type-options"),
        "referrer": h.get("referrer-policy"),
        "permissions": h.get("permissions-policy"),
        "csp": h.get("content-security-policy"),
        "xfo": h.get("x-frame-options"),
        "hsts": h.get("strict-transport-security"),
        "server": h.get("server"),
        "keys": sorted(h),
    }

    # --- 404 и json (для #238) ----------------------------------------
    for name, url in (("notfound", ORIGIN + "/definitely-missing-1212.php"),
                      ("json", ORIGIN + "/api.php")):
        try:
            st2, f2, h2, _ = headers_of(url)
            RESULTS[name] = {"status": st2, "final": f2,
                             "xcto": h2.get("x-content-type-options")}
        except Exception as e:  # noqa: BLE001
            RESULTS[name] = {"error": f"{type(e).__name__}: {e}"}

    # --- #240 http -> https --------------------------------------------
    try:
        host = ORIGIN.replace("https://", "")
        st3, loc, _, _ = http_get("http://" + host + "/", redirect=False)
        RESULTS["240"] = {"status": st3, "location": loc}
    except Exception as e:  # noqa: BLE001
        RESULTS["240"] = {"error": str(e)}

    # --- #241 page=9999 --------------------------------------------------
    try:
        st4, _, _, html4 = http_get(CFG["catalog_url"] + "&page=9999")
        RESULTS["241"] = {"status": st4, "bytes": len(html4)}
    except Exception as e:  # noqa: BLE001
        RESULTS["241"] = {"error": str(e)}

    # --- email-лимиты: атрибуты формы регистрации ------------------------
    try:
        _, _, _, reg = http_get(CFG["register_url"])
        inputs = re.findall(r"<input[^>]*name=[\"']email[\"'][^>]*>", reg, re.I)
        RESULTS["register_email"] = inputs[:3]
    except Exception as e:  # noqa: BLE001
        RESULTS["register_email"] = {"error": str(e)}

    out = Path(__file__).resolve().parent / "results" / "qa" / "claims_12.12.2026.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(json.dumps(RESULTS, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
