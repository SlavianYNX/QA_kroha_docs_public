#!/usr/bin/env python3
"""Диагностика состояния админки для #136/#137."""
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
    for pg in (1, 2, 3):
        goto(p, ADMIN + "?tab=items&page=" + str(pg), 500)
        rows = p.evaluate("""() => [...document.querySelectorAll('article.admin-card')]
            .map(e => ({title: e.querySelector('h3.ac-title')?.getAttribute('title') || '',
                        cls: e.className,
                        status: e.querySelector('.manage-status')?.innerText.trim() || '',
                        hide: !!e.querySelector("button[value='hide_item']"),
                        restore: !!e.querySelector("button[value='restore_item']")}))""")
        print("=== page", pg, "cards:", len(rows))
        for r in rows:
            print("  ", r["cls"], "|", r["status"], "| hide", r["hide"],
                  "| restore", r["restore"], "|", r["title"][:60])
    c.close()
finally:
    br.close()
    pw.stop()
