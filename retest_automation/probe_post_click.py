#!/usr/bin/env python3
"""Открытие формы создания лота кликом по навигации."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(12000)
    login(p, "authorized")
    goto(p, CFG["base_url"], 400)
    p.click("a.nav-cta", timeout=5000)
    p.wait_for_timeout(700)
    print("url:", p.url, "form:", p.locator("#title").count(), flush=True)
    print("cards:", p.locator(".post-kind-card").count(), flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
