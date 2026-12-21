#!/usr/bin/env python3
"""Проверка навигации в админку под разными ролями."""
import sys

import sweep_utils as su
from sweep_utils import goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"


def probe(who):
    pw, br = su.launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        print(who, "login:", su.login(p, who))
        goto(p, ADMIN, 500)
        print("URL:", p.url)
        print("BODY:", su.body_text(p, 900).replace("\n", " | ")[:900])
        links = p.evaluate("""() => [...document.querySelectorAll('a')]
          .filter(a => /Отзывы о сайте|Платежи|Жалобы/i.test(a.innerText||''))
          .map(a => ({t:(a.innerText||'').trim().replace(/\\s+/g,' '), h:a.getAttribute('href')}))""")
        print("LINKS:", links)
        for label in ("Отзывы о сайте", "Платежи", "Жалобы"):
            loc = p.locator(f"a:has-text('{label}')").first
            if loc.count():
                try:
                    loc.click(timeout=4000)
                    p.wait_for_timeout(600)
                    txt = su.body_text(p, 1200).replace("\n", " | ")
                    print(f"AFTER {label}:", p.url, "|", txt[:700])
                except Exception as e:
                    print("CLICK FAIL", label, str(e)[:120])
                goto(p, ADMIN, 350)
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    for who in ("qa_moderator", "admin"):
        print("\n===", who, "===")
        probe(who)
