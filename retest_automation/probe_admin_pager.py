#!/usr/bin/env python3
"""Найти разметку пагинации админки."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ADMIN = CFG["base_url"].replace("index.php", "admin.php")


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "admin")
        goto(p, ADMIN + "?tab=items", 800)
        html = p.evaluate("() => document.querySelector('main').innerHTML")
        print("TAIL:", html[-3500:])
        print("ALL HREFS WITH PAGE:", p.evaluate("""() => [...document.querySelectorAll('a')]
            .map(e => e.getAttribute('href')||'').filter(h => /page|p=|offset/i.test(h)).slice(0,30)"""))
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
