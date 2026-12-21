#!/usr/bin/env python3
"""Детальная диагностика #95 (счётчик «Ждут проверки») и #137 (страница 2 админки)."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = CFG["base_url"]
ADMIN = BASE.replace("index.php", "admin.php")


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "anna")
        goto(p, CFG["account_url"] + "?tab=reviews&sub=site", 800)
        print("=== USER REVIEWS ===")
        print(body_text(p, 5000)[:3500])
        print("VISIBLE CONTROLS:", p.evaluate("""() => [...document.querySelectorAll('button,a,input')]
            .filter(e => e.getBoundingClientRect().width && (e.innerText||e.value||'').trim())
            .map(e => ({tag:e.tagName, t:(e.innerText||e.value||'').trim().slice(0,60),
                        h:e.getAttribute('href')||'', c:(e.className||'').toString().slice(0,40)})).slice(-35)"""))

        login(p, "admin")
        goto(p, ADMIN + "?tab=items&p=2", 800)
        print("\n=== ADMIN ITEMS PAGE2 ===", p.url)
        print(body_text(p, 6000)[:3500])
        print("PAGINATION HTML:", p.evaluate("""() => [...document.querySelectorAll('a,button')]
            .filter(e => /p=|Стр\.|Вперёд|Вперед|Назад|2/.test((e.getAttribute('href')||'')+' '+(e.innerText||'')))
            .slice(-20).map(e => ({tag:e.tagName, t:(e.innerText||'').trim().slice(0,40),
                                   h:e.getAttribute('href')||'', c:(e.className||'').toString().slice(0,40)}))"""))
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
