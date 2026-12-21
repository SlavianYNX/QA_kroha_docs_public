#!/usr/bin/env python3
"""Диагностика поповера удаления у неактивных карточек админки."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ADMIN = CFG["base_url"].replace("index.php", "admin.php")

pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 900},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(10000)
    login(p, "admin")
    goto(p, ADMIN + "?tab=items&page=2", 500)
    cards = p.locator("article.admin-card.is-closed")
    print("closed cards:", cards.count())
    for i in range(min(3, cards.count())):
        card = cards.nth(i)
        print("---", card.locator("h3.ac-title").first.inner_text())
        print(card.evaluate("e => e.outerHTML").replace("\n", " ")[:900])
    c.close()
finally:
    br.close()
    pw.stop()
