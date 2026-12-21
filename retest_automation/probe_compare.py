#!/usr/bin/env python3
"""Проверка кнопок сравнения на карточках."""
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
    print("card-compare:", p.locator(".card-compare").count())
    print("buttons:", p.evaluate("""() => [...document.querySelectorAll('.card button,.card a')]
        .slice(0,12).map(e => ({cls: e.className, text: e.innerText.trim().slice(0,40)}))"""))
    c.close()
finally:
    br.close()
    pw.stop()
