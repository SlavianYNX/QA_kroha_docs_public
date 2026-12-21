#!/usr/bin/env python3
"""Поиск рабочего варианта URL формы создания лота."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
VARIANTS = [
    ORIGIN + "/post.php",
    ORIGIN + "/post.php?type=advert",
    ORIGIN + "/post.php?kind=advert",
    ORIGIN + "/index.php?page=post",
    ORIGIN + "/index.php?do=post",
]

pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(12000)
    login(p, "authorized")
    for url in VARIANTS:
        try:
            goto(p, url, 300)
            print(url, "->", p.url, "form:", p.locator("#title").count(), flush=True)
        except Exception as e:
            print(url, "->", type(e).__name__, str(e)[:80], flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
