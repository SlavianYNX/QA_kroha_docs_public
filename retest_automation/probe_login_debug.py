#!/usr/bin/env python3
"""Отладка входа: что происходит после отправки формы."""
import sys

from sweep_utils import CFG, body_text, goto, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

acc = CFG["accounts"]["authorized"]
pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout=12000 if hasattr(p, "set_default_timeout") else None
    goto(p, CFG["login_url"], 500)
    print("before url:", p.url)
    print("email inputs:", p.locator("input[name=email]:visible").count())
    p.fill("#email", acc["login"])
    p.fill("#password", acc["password"])
    p.click("form.form-auth:has(#email) button[type='submit']")
    p.wait_for_timeout(1500)
    print("after url:", p.url)
    print("email inputs:", p.locator("input[name=email]:visible").count())
    print("nav-auth:", p.locator("a.nav-auth").count())
    print("nav-cta:", p.locator("a.nav-cta").count())
    print("text:", body_text(p, 1500).replace("\n", " ")[:900])
    c.close()
finally:
    br.close()
    pw.stop()
