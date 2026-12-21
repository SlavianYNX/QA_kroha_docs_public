#!/usr/bin/env python3
"""Найти кнопку возврата скрытого лота в админке."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ADMIN = CFG["base_url"].replace("index.php", "admin.php")
TARGET = "Анна сравнение ретест 20261125174416-2"


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "admin")
        for pg in (1, 2, 3):
            goto(p, ADMIN + "?tab=items&page=" + str(pg), 600)
            html = p.evaluate("() => document.querySelector('main').innerHTML")
            i = html.find(TARGET)
            print("page", pg, "found:", i >= 0)
            if i >= 0:
                print(html[max(0, i - 300): i + 2600])
                break
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
