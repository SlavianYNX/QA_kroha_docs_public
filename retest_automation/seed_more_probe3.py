#!/usr/bin/env python3
"""Третий проход: точные формы продвижения, отзыва о сайте, история, админка."""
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
        ctx = browser.new_context(ignore_https_errors=True,
                                  viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("masha login:", su.login(page, "masha"), flush=True)

        for kind, ident in (("item", "16"), ("auction", "2")):
            su.goto(page, f"{BASE}/promote.php?type={kind}&id={ident}", 700)
            show(f"promote {kind}/{ident}", {
                "url": page.url,
                "text": su.body_text(page, 1800),
                "forms_html": page.evaluate("""() => [...document.querySelectorAll('main form')]
                    .map(f=>f.outerHTML.slice(0,1600))"""),
                "buttons": page.evaluate("""() => [...document.querySelectorAll('main button,main a')]
                    .filter(e=>e.getBoundingClientRect().width)
                    .map(e=>({tag:e.tagName.toLowerCase(),text:(e.innerText||'').trim().slice(0,50),
                              href:e.getAttribute('href')||'',name:e.getAttribute('name')||'',
                              value:e.getAttribute('value')||'',html:e.outerHTML.slice(0,180)})).slice(0,30)"""),
            }, 7000)

        su.goto(page, su.CFG["account_url"] + "?tab=reviews&sub=site", 700)
        show("site review form", {
            "url": page.url,
            "text": su.body_text(page, 1800),
            "forms_html": page.evaluate("""() => [...document.querySelectorAll('main form')]
                .map(f=>f.outerHTML.slice(0,1800))"""),
            "links": page.evaluate("""() => [...document.querySelectorAll('main a,main button')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>({text:(e.innerText||'').trim().slice(0,50),
                          href:e.getAttribute('href')||''})).slice(0,30)"""),
        }, 7000)

        su.goto(page, su.CFG["account_url"] + "?tab=history", 700)
        show("history pager", {
            "text": su.body_text(page, 2200),
            "pager": page.evaluate("""() => [...document.querySelectorAll('main a,main button')]
                .filter(e=>/Вперед|Вперёд|next|page=|pagination/i.test((e.innerText||'')+' '+
                    (e.getAttribute('href')||'')+' '+(e.className||'')))
                .map(e=>({text:(e.innerText||'').trim().slice(0,30),
                          href:e.getAttribute('href')||'',cls:String(e.className||''),
                          html:e.outerHTML.slice(0,260)}))"""),
        }, 4000)

        # admin page2
        su.login(page, "admin")
        su.goto(page, BASE + "/admin.php?tab=items&page=2", 700)
        show("admin page2", {
            "text": su.body_text(page, 1800),
            "cards": page.evaluate("""() => [...document.querySelectorAll('main .admin-card,main article,main tr')]
                .slice(0,12).map(e=>({cls:String(e.className||'').slice(0,40),
                    text:e.innerText.replace(/\\s+/g,' ').slice(0,120),
                    html:e.outerHTML.slice(0,300)}))"""),
        }, 5000)
        ctx.close()
    except Exception as exc:
        print("fatal:", type(exc).__name__, str(exc)[:400], flush=True)
    finally:
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
