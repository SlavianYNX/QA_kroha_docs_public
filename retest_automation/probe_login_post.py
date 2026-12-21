#!/usr/bin/env python3
"""Быстрая проверка входа и доступности формы создания лота."""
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
    print("login:", login(p, "authorized"), flush=True)
    goto(p, CFG["post_url"], 700)
    print("url:", p.url, flush=True)
    print("form:", p.locator("#title").count(), flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
