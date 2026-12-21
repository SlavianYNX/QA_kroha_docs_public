#!/usr/bin/env python3
"""Куда ведёт кнопка «Разместить» на сайте."""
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
    print(p.evaluate("""() => [...document.querySelectorAll('a')]
        .filter(a => /Разместить/i.test(a.innerText))
        .map(a => ({text: a.innerText.trim().slice(0,40), href: a.getAttribute('href')}))"""))
    c.close()
finally:
    br.close()
    pw.stop()
