#!/usr/bin/env python3
"""Доказательства по отчёту 12.12 — HTTP-часть (без браузера).

Папка: results/evidence_claims_1512/
Снимает: заголовки (nosniff/Referrer-Policy/Permissions-Policy/CSP/XFO/HSTS),
http->https, page=9999, city=%%, Server, iframe-встраивание (#237).
Каждый факт — отдельный JSON + текст ответа (headers_*.txt).
"""
import json
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = "https://cu890693.tw1.ru"
HTTP = "http://cu890693.tw1.ru"
OUT = Path(__file__).resolve().parent / "results" / "evidence_claims_1512" / "http"
OUT.mkdir(parents=True, exist_ok=True)
NOW = datetime.now().strftime("%d.%m.%Y %H:%M:%S")

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def get(url, tries=5, timeout=25, method="GET", data=None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(
                url, data=data, method=method,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64)",
                         "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                body = r.read()
                return r.status, dict(r.headers), body, r.geturl()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read(), url
        except Exception as e:
            last = e
            time.sleep(4)
    raise last


def save(name, rec):
    (OUT / name).write_text(json.dumps(rec, ensure_ascii=False, indent=1),
                            encoding="utf-8")
    print("%-28s %s" % (name, rec.get("summary", "")))


def main():
    results = {}

    # --- #238 nosniff: страница, JSON, 404 ---
    for label, url in (("page", BASE + "/index.php"),
                       ("json", BASE + "/api.php?page=1"),
                       ("404", BASE + "/definitely-missing-page.php")):
        st, hdrs, body, final = get(url)
        rec = {"at": NOW, "url": url, "status": st, "final": final,
               "xcto": hdrs.get("X-Content-Type-Options"),
               "keys": sorted(k.lower() for k in hdrs),
               "bytes": len(body),
               "summary": "status=%s xcto=%s" % (st, hdrs.get("X-Content-Type-Options"))}
        save("238_xcto_%s.json" % label, rec)
        (OUT / ("238_xcto_%s.txt" % label)).write_text(
            "\n".join("%s: %s" % (k, v) for k, v in sorted(hdrs.items())),
            encoding="utf-8")
        results["238_" + label] = rec

    # --- #244 Referrer-Policy + Permissions-Policy ---
    st, hdrs, body, final = get(BASE + "/index.php")
    rec = {"at": NOW, "url": BASE + "/index.php", "status": st,
           "referrer_policy": hdrs.get("Referrer-Policy"),
           "permissions_policy": hdrs.get("Permissions-Policy"),
           "summary": "ref=%s | perm=%s" % (hdrs.get("Referrer-Policy"),
                                            hdrs.get("Permissions-Policy"))}
    save("244_policies.json", rec)
    (OUT / "244_policies.txt").write_text(
        "\n".join("%s: %s" % (k, v) for k, v in sorted(hdrs.items())),
        encoding="utf-8")

    # --- #236 CSP / #237 XFO / #239 HSTS / #245 Server (тот же ответ) ---
    rec = {"at": NOW, "url": BASE + "/index.php", "status": st,
           "csp": hdrs.get("Content-Security-Policy"),
           "xfo": hdrs.get("X-Frame-Options"),
           "hsts": hdrs.get("Strict-Transport-Security"),
           "server": hdrs.get("Server"),
           "summary": "csp=%s xfo=%s hsts=%s server=%s" % (
               hdrs.get("Content-Security-Policy"),
               hdrs.get("X-Frame-Options"),
               hdrs.get("Strict-Transport-Security"), hdrs.get("Server"))}
    save("236_237_239_245_headers.json", rec)

    # --- #239/#240: http без редиректа ---
    st, hdrs, body, final = get(HTTP + "/", timeout=20)
    rec = {"at": NOW, "url": HTTP + "/", "status": st, "final": final,
           "location": hdrs.get("Location"),
           "hsts": hdrs.get("Strict-Transport-Security"),
           "bytes": len(body),
           "summary": "status=%s final=%s (без редиректа на https)" % (st, final)}
    save("240_http_no_redirect.json", rec)

    # --- #241 page=9999 ---
    st, hdrs, body, final = get(BASE + "/index.php?page=9999")
    text = body.decode("utf-8", "replace")
    rec = {"at": NOW, "url": BASE + "/index.php?page=9999", "status": st,
           "bytes": len(body), "final": final,
           "has_404_text": ("404" in text[:3000] or "не найдена" in text[:3000]),
           "summary": "status=%s bytes=%s" % (st, len(body))}
    save("241_page9999.json", rec)
    (OUT / "241_page9999_head.html").write_text(text[:4000], encoding="utf-8")

    # --- #147: city=%% в каталоге ---
    st, hdrs, body, final = get(BASE + "/index.php?type=all&city=%%")
    text = body.decode("utf-8", "replace")
    cards = text.count('class="card"') + text.count("class='card'")
    rec = {"at": NOW, "url": BASE + "/index.php?type=all&city=%%",
           "status": st, "bytes": len(body), "card_blocks": cards,
           "summary": "status=%s cards=%s (0 = спецсимвол не даёт выдачи)"
                      % (st, cards)}
    save("147_city_percent.json", rec)

    # --- #85: лот в каталоге активен (публичная выдача) ---
    st, hdrs, body, final = get(BASE + "/index.php?type=all")
    text = body.decode("utf-8", "replace")
    rec = {"at": NOW, "url": BASE + "/index.php?type=all", "status": st,
           "bytes": len(body),
           "items_visible": text.count("item.php?id="),
           "summary": "status=%s ссылок на лоты=%s" % (st, text.count("item.php?id="))}
    save("85_catalog_visible.json", rec)

    print("\nHTTP-часть готова:", OUT)


if __name__ == "__main__":
    main()
