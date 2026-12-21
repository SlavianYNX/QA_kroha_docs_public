#!/usr/bin/env python3
"""Второй разведывательный проход: форма новых поисков, история, отзыв, заявка."""
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = su.CFG["base_url"].split("/index.php")[0].rstrip("/")


def show(label, obj, limit=4000):
    print(f"\n=== {label} ===", flush=True)
    import json
    print(json.dumps(obj, ensure_ascii=False, indent=2)[:limit], flush=True)


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True,
                                  viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(12000)
        print("masha login:", su.login(page, "masha"), flush=True)

        su.goto(page, su.CFG["account_url"] + "?tab=searches", 500)
        link = page.locator("main a:has-text('Новый поиск')")
        print("новый поиск:", link.count(), flush=True)
        if link.count():
            link.first.click(timeout=3000)
            page.wait_for_timeout(600)
        show("new search page", {
            "url": page.url,
            "text": su.body_text(page, 2200),
            "forms": page.evaluate("""() => [...document.querySelectorAll('main form')].map(f=>({
                action:f.getAttribute('action'),method:f.getAttribute('method'),
                fields:[...f.querySelectorAll('input,select,textarea,button')].map(e=>({
                    tag:e.tagName.toLowerCase(),type:e.getAttribute('type'),
                    name:e.getAttribute('name'),id:e.id,value:(e.value||'').slice(0,50),
                    placeholder:e.getAttribute('placeholder'),
                    text:(e.innerText||'').trim().slice(0,50)}))}))""")
        }, 5000)

        for sub in ("pending", "given", "about", "site"):
            su.goto(page, su.CFG["account_url"] + f"?tab=reviews&sub={sub}", 450)
            show(f"reviews {sub}", {
                "text": su.body_text(page, 1300),
                "forms": page.evaluate("""() => [...document.querySelectorAll('main form')].map(f=>({
                    action:f.getAttribute('action'),fields:[...f.querySelectorAll('input,textarea,select,button')]
                        .map(e=>({tag:e.tagName.toLowerCase(),name:e.getAttribute('name'),
                                  value:(e.value||'').slice(0,30),text:(e.innerText||'').trim().slice(0,30)}))}))""")
            }, 2200)

        for tab in ("purchases", "overview"):
            su.goto(page, su.CFG["account_url"] + "?tab=" + tab, 500)
            show("masha " + tab, su.body_text(page, 2000), 2200)

        # генерация события истории: открыть чужой/свой лот
        su.goto(page, BASE + "/item/19-anna-sravnenie-retest-20261125174416-1", 900)
        su.goto(page, su.CFG["account_url"] + "?tab=history", 600)
        show("history after view", su.body_text(page, 2500), 2800)

        # форма заявки на бесплатный лот: залогинимся anna и посмотрим HTML формы
        su.login(page, "anna")
        su.goto(page, BASE + "/item/17-test-darom-retest-20261125174416", 600)
        show("free lot forms html", page.evaluate("""() => [...document.querySelectorAll('main form')]
            .map(f=>({action:f.getAttribute('action'),method:f.getAttribute('method'),
                      html:f.outerHTML.slice(0,1400)}))"""), 6000)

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
