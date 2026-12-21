#!/usr/bin/env python3
"""Отладка _fresh: где именно срывается открытие формы."""
import sys

from sweep_g2_form import _fresh
from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(15000)
    print("login authorized:", login(p), flush=True)
    goto(p, CFG["base_url"], 400)
    print("cta:", p.locator("a.nav-cta").count(),
          p.locator("a.nav-cta").first.is_visible() if p.locator("a.nav-cta").count() else False,
          flush=True)
    try:
        _fresh(p)
        print("_fresh OK, title:", p.locator("#title").count(), "url:", p.url, flush=True)
    except Exception as e:
        print("_fresh FAIL:", type(e).__name__, str(e)[:200], flush=True)
        print("cards:", p.locator(".post-kind-card").count(),
              "title:", p.locator("#title").count(), "url:", p.url, flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
