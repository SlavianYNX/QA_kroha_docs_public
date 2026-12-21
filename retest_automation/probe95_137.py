#!/usr/bin/env python3
"""Диагностика оставшихся BLOCKED #95 и #137."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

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
        goto(p, ADMIN + "?tab=sitereviews", 800)
        print("=== SITEREVIEWS ===")
        print(body_text(p, 6000)[:4000])
        print("=== LINKS ===")
        print(p.evaluate("""() => [...document.querySelectorAll('a,button')]
            .filter(e => e.getBoundingClientRect().width && (e.innerText||'').trim())
            .slice(0,60).map(e => ({t:(e.innerText||'').trim().slice(0,50),
                                    h:e.getAttribute('href')||'', c:(e.className||'').toString().slice(0,40)}))"""))
        for tab in ("items", "auctions", "lots"):
            goto(p, ADMIN + "?tab=" + tab, 800)
            print("\n=== ADMIN", tab, "===", p.url)
            print(body_text(p, 5000)[:2200])
            print("PAGER:", p.evaluate("""() => [...document.querySelectorAll('.pagination a,nav a')]
                .map(e => ({t:(e.innerText||'').trim(), h:e.getAttribute('href')||''})).slice(0,10)"""))
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
