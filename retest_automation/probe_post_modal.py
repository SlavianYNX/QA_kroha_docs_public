#!/usr/bin/env python3
"""Проверка формы создания лота в модальном окне на главной."""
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
    p.wait_for_timeout(500)
    print("cards:", p.evaluate("""() => [...document.querySelectorAll('.post-kind-card')]
        .map(e => ({cls: e.className, text: e.innerText.trim().slice(0,40)}))"""), flush=True)
    p.locator(".post-kind-card").first.click()
    p.wait_for_timeout(700)
    print("url:", p.url, "form:", p.locator("#title").count(), flush=True)
    print("inputs:", p.evaluate("""() => [...document.querySelectorAll('input')]
        .filter(e => e.offsetParent !== null).slice(0,12)
        .map(e => ({name: e.name, id: e.id}))"""), flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
