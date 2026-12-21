#!/usr/bin/env python3
"""Точная диагностика #95 и #137 в отдельных контекстах."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = CFG["base_url"]
ADMIN = BASE.replace("index.php", "admin.php")


def context(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
    p = ctx.new_page()
    p.set_default_timeout(12000)
    return ctx, p


def main():
    pw, br = launch()
    try:
        ctx_u, u = context(br)
        print("anna login:", login(u, "anna"))
        goto(u, CFG["account_url"] + "?tab=reviews&sub=site", 800)
        print("MAIN HTML (last 4000):")
        html = u.evaluate("() => document.querySelector('main').innerHTML")
        print(html[-4000:])
        print("FORMS:", u.evaluate("""() => [...document.querySelectorAll('form')]
            .map(f => ({action:f.getAttribute('action'), html:f.outerHTML.slice(0,400)}))
            .filter(x => /review|delete/i.test(x.action+' '+x.html))"""))
        ctx_u.close()

        ctx_a, a = context(br)
        print("\nadmin login:", login(a, "admin"))
        for url in (ADMIN + "?tab=items&p=2", ADMIN + "?tab=items&p=3"):
            goto(a, url, 800)
            print("\n===", a.url, "===")
            print(body_text(a, 6000)[:3000])
            print("LINKS P:", a.evaluate("""() => [...document.querySelectorAll('a')]
                .filter(e => /[?&]p=\\d/.test(e.getAttribute('href')||''))
                .map(e => ({t:(e.innerText||'').trim().slice(0,20), h:e.getAttribute('href')}))"""))
        ctx_a.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
