#!/usr/bin/env python3
"""Четвёртый проход: promoted-карточки, админка page2, форма отзыва anna."""
import sys
import json

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = su.CFG["base_url"].split("/index.php")[0].rstrip("/")


def show(label, obj, limit=5000):
    print(f"\n=== {label} ===", flush=True)
    print(json.dumps(obj, ensure_ascii=False, indent=2)[:limit], flush=True)


def main():
    p, browser = su.launch()
    try:
        u = browser.new_context(ignore_https_errors=True,
                                viewport={"width": 1280, "height": 900})
        page = u.new_page()
        page.set_default_timeout(15000)
        su.login(page, "masha")
        su.goto(page, su.CFG["catalog_url"], 700)
        show("catalog cards", page.evaluate("""() => [...document.querySelectorAll('.card')].slice(0,10).map(c => ({
            title:(c.querySelector('.card-title')||{}).innerText||'',
            cls:c.className,
            htmlLen:c.outerHTML.length,
            hasPromo:/promo|boost|podnyat|is-pinned/i.test(c.outerHTML.slice(0,1200)),
            promoIdx:(c.outerHTML.search(/promo|boost|podnyat|is-pinned/i)),
            html:c.outerHTML.slice(0,1800)
        }))"""), 9000)

        su.goto(page, su.CFG["account_url"] + "?tab=reviews&sub=site", 600)
        show("masha review", su.body_text(page, 700), 900)
        su.login(page, "anna")
        su.goto(page, su.CFG["account_url"] + "?tab=reviews&sub=site", 600)
        show("anna review", {
            "text": su.body_text(page, 900),
            "forms": page.evaluate("""() => [...document.querySelectorAll('main form')]
                .map(f=>f.outerHTML.slice(0,900))"""),
        }, 2500)
        u.close()

        a = browser.new_context(ignore_https_errors=True,
                                viewport={"width": 1280, "height": 900})
        ap = a.new_page()
        ap.set_default_timeout(15000)
        print("admin login:", su.login(ap, "admin"), flush=True)
        su.goto(ap, BASE + "/admin.php?tab=items&page=2", 700)
        show("admin page2 cards", {
            "text": su.body_text(ap, 1400),
            "cards": ap.evaluate("""() => [...document.querySelectorAll('main .admin-card, main article, main tr')].slice(0,14).map(c => {
                const h = c.querySelector('h3');
                const l = c.querySelector('a');
                return {title:(h ? h.innerText : c.innerText).trim().slice(0,80),
                        href:l ? l.getAttribute('href') : '',
                        text:c.innerText.slice(0,140),
                        html:c.outerHTML.slice(0,260)};
            })"""),
        }, 6000)
        a.close()
    except Exception as exc:
        print("fatal:", type(exc).__name__, str(exc)[:400], flush=True)
    finally:
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
