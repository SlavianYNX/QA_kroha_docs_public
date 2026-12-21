#!/usr/bin/env python3
"""Разведка 3: аукцион, поиски, удаление, диалог (только чтение DOM)."""
import json
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
D = {}
BASE = su.CFG["base_url"].split("index.php")[0].rstrip("/")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(10000)
        su.login(page, "masha")

        su.goto(page, su.CFG["catalog_url"], 600)
        D["auction_links"] = page.evaluate("""() => [...document.querySelectorAll('a')]
            .filter(a => /Тест аукцион ретест/i.test(a.innerText || ''))
            .map(a => ({t:a.innerText.trim().slice(0,80), href:a.getAttribute('href')}))""")

        su.goto(page, su.CFG["account_url"] + "?tab=searches", 600)
        D["searches_text"] = su.body_text(page, 4000)
        D["searches_rows"] = page.evaluate("""() => [...document.querySelectorAll('main a,main button,main tr,main li')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => ({tag:e.tagName.toLowerCase(), t:(e.innerText||'').trim().slice(0,90),
                        href:e.getAttribute('href')||'', cls:String(e.className||'').slice(0,60)}))
            .slice(0,60)""")

        su.goto(page, su.CFG["account_url"] + "?tab=items", 600)
        D["items_html"] = page.evaluate("""() => {
            const t='Удалить тест 65';
            const leaf=[...document.querySelectorAll('main *')].find(e =>
                !e.children.length && (e.innerText||'').includes(t));
            if (!leaf) return null;
            let el=leaf;
            for (let i=0;i<7 && el && el!==document.body;i++) {
                if (el.querySelectorAll('button,form,a').length>1) break;
                el=el.parentElement;
            }
            return {tag:el.tagName, cls:String(el.className), html:el.outerHTML.slice(0,3500),
                    parent:el.parentElement ? el.parentElement.outerHTML.slice(0,3500) : ''};
        }""")
        D["items_text"] = su.body_text(page, 3000)

        url = "https://cu890693.tw1.ru/item/18-udalit-test-65-20261125174416"
        su.goto(page, url, 600)
        D["item_controls"] = page.evaluate("""() => [...document.querySelectorAll('main button,main a,main form')]
            .map(e => ({tag:e.tagName.toLowerCase(), t:(e.innerText||'').trim().slice(0,60),
                        href:e.getAttribute('href')||'', action:e.getAttribute('action')||'',
                        cls:String(e.className||'').slice(0,60)}))
            .filter(e => /удал|скрыт|delete|hide|измен|редакт/i.test(JSON.stringify(e)))
            .slice(0,30)""")
        D["item_text"] = su.body_text(page, 2500)
        ctx.close()

        # anna: диалог
        ctx = browser.new_context(ignore_https_errors=True)
        page = ctx.new_page()
        su.login(page, "anna")
        url = "https://cu890693.tw1.ru/message.php?to=21&item=16"
        su.goto(page, url, 700)
        D["dialog_text"] = su.body_text(page, 3000)
        D["dialog_controls"] = page.evaluate("""() => [...document.querySelectorAll('main form,main textarea,main button')]
            .map(e => ({tag:e.tagName.toLowerCase(), id:e.id, name:e.name||'',
                        action:e.getAttribute('action')||'', cls:String(e.className||'').slice(0,60),
                        t:(e.innerText||'').trim().slice(0,50)}))""")
        ctx.close()
    except Exception as exc:
        D["fatal"] = str(exc)[:500]
        print("fatal:", str(exc)[:300])
    finally:
        try:
            browser.close()
        finally:
            p.stop()
        (OUT / "seed_probe3_dump.json").write_text(
            json.dumps(D, ensure_ascii=False, indent=2), encoding="utf-8")
        print("dump:", OUT / "seed_probe3_dump.json")


if __name__ == "__main__":
    main()
