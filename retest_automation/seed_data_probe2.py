#!/usr/bin/env python3
"""Разведка 2: аукцион, жалоба, сообщения, удаление лота (данные не отправляет)."""
import json
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
D = {}


def controls(page):
    return page.evaluate("""() => ({
        inputs: [...document.querySelectorAll('input,select,textarea,button')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => ({tag:e.tagName.toLowerCase(), type:e.type||'', id:e.id,
                        name:e.name||'', ph:e.placeholder||'',
                        text:(e.innerText||'').trim().slice(0,45),
                        cls:String(e.className||'').slice(0,50),
                        href:e.getAttribute('href')||''})).slice(0,70),
        links: [...document.querySelectorAll('a')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => ({t:(e.innerText||'').trim().slice(0,50),
                        href:(e.getAttribute('href')||'').slice(0,100),
                        cls:String(e.className||'').slice(0,40)})).slice(0,60),
        text: (document.querySelector('main')||document.body).innerText.slice(0,1300)
    })""")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True,
                                  viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(10000)
        print("anna login:", su.login(page, "anna"))

        su.goto(page, su.CFG["base_url"], 400)
        page.click("a.nav-cta")
        page.wait_for_timeout(400)
        card = page.locator(".post-kind-card:has-text('Аукцион')")
        D["auction_cards"] = card.count()
        if card.count():
            card.first.click()
        page.wait_for_timeout(700)
        D["auction"] = controls(page)
        D["auction_url"] = page.url

        su.goto(page, su.CFG["catalog_url"], 400)
        hrefs = page.evaluate("""() => [...document.querySelectorAll('a[href*="/item/"]')]
            .map(a => a.getAttribute('href')).filter(Boolean).slice(0, 5)""")
        D["item_hrefs"] = hrefs
        if hrefs:
            base = su.CFG["base_url"].split("index.php")[0].rstrip("/")
            su.goto(page, base + hrefs[0], 600)
            D["item_links"] = controls(page)["links"]
            complaint = page.locator("button:has-text('Пожаловаться'), a:has-text('Пожаловаться')")
            D["complaint_count"] = complaint.count()
            if complaint.count():
                try:
                    complaint.first.click(timeout=3000)
                    page.wait_for_timeout(500)
                    D["complaint_modal"] = controls(page)
                except Exception as exc:
                    D["complaint_error"] = str(exc)[:200]

            msg = page.locator("a[href*='message.php']").first
            if msg.count():
                D["message_href"] = msg.get_attribute("href")
                su.goto(page, base + "/" + D["message_href"].lstrip("/"), 600)
                D["message_page"] = controls(page)

        su.goto(page, su.CFG["account_url"] + "?tab=items", 600)
        D["items_tab"] = controls(page)
        ctx.close()
    except Exception as exc:
        D["fatal"] = str(exc)[:500]
        print("fatal:", str(exc)[:300])
    finally:
        try:
            browser.close()
        finally:
            p.stop()
        (OUT / "seed_probe2_dump.json").write_text(
            json.dumps(D, ensure_ascii=False, indent=2), encoding="utf-8")
        print("dump:", OUT / "seed_probe2_dump.json")


if __name__ == "__main__":
    main()
