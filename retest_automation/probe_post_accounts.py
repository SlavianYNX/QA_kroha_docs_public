#!/usr/bin/env python3
"""Проверка post.php для разных аккаунтов в свежих контекстах."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
try:
    for who in ("authorized", "seller", "buyer", "masha", "admin"):
        c = br.new_context(viewport={"width": 1280, "height": 720},
                           ignore_https_errors=True)
        p = c.new_page()
        p.set_default_timeout(12000)
        ok = login(p, who)
        goto(p, CFG["post_url"], 400)
        print(who, "login:", ok, "url:", p.url,
              "form:", p.locator("#title").count(), flush=True)
        c.close()
finally:
    br.close()
    pw.stop()
