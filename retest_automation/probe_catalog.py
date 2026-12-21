#!/usr/bin/env python3
"""Проверка доступности карточек и плашки сравнения в каталоге."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
try:
    c = br.new_context(ignore_https_errors=True,
                       viewport={"width": 1280, "height": 720})
    p = c.new_page()
    p.set_default_timeout(10000)
    login(p, "admin")
    goto(p, CFG["catalog_url"], 400)
    print("url:", p.url)
    print("cards:", p.locator(".card").count(),
          "compare:", p.locator(".compare-bar").count())
    print("titles:", p.evaluate(
        "() => [...document.querySelectorAll('.card-title a')].slice(0,5)"
        ".map(a => a.getAttribute('href'))"))
    c.close()
finally:
    br.close()
    pw.stop()
