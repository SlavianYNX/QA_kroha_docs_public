#!/usr/bin/env python3
"""Диагностика расхождений регрессии: состояние заказов, каталога и диалогов."""
import sys

from sweep_utils import CFG, goto, launch, login, body_text

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = CFG["base_url"]
ORIGIN = BASE.split("/index.php")[0]
CATALOG = BASE.replace("index.php", "index.php?type=all")
ACCOUNT = CFG["account_url"]
PURCHASES = ACCOUNT + "?tab=purchases"
PAYMENTS = ORIGIN + "/admin.php?tab=payments"
MESSAGES = ACCOUNT + "?tab=messages"


def new_page(br, who):
    ctx = br.new_context(viewport={"width": 1280, "height": 900},
                         ignore_https_errors=True)
    ctx.set_default_timeout(10000)
    p = ctx.new_page()
    login(p, who)
    return ctx, p


def main():
    pw, br = launch()
    owned = []
    try:
        print("=== каталог: чекбоксы и кнопка ===")
        c, p = new_page(br, "buyer")
        owned.append(c)
        goto(p, CATALOG, 400)
        if p.locator("#filtersToggle").count() and not p.locator("#filtersPanel").is_visible():
            p.click("#filtersToggle", timeout=3000)
            p.wait_for_timeout(200)
        print(p.evaluate("""() => [...document.querySelectorAll('#filtersForm input[type=checkbox]')]
            .map(e => ({name: e.name, value: e.value, checked: e.checked,
                        label: e.closest('label')?.innerText.trim().slice(0,60)}))"""))
        print("submit count:", p.locator("#filtersForm button[type=submit]").count())

        print("\n=== заказы buyer ===")
        goto(p, PURCHASES, 500)
        print("url:", p.url)
        print("text:", body_text(p, 2500).replace("\n", " ")[:1200])
        print("orders:", p.evaluate("""() => [...document.querySelectorAll('a.order-row')]
            .map(a => ({href: a.getAttribute('href'), text: a.innerText.trim().slice(0,80)}))"""))

        print("\n=== payments admin ===")
        c2, ap = new_page(br, "admin")
        owned.append(c2)
        goto(ap, PAYMENTS, 500)
        print("url:", ap.url)
        print("text:", body_text(ap, 2500).replace("\n", " ")[:1200])

        print("\n=== диалоги buyer ===")
        goto(p, MESSAGES, 500)
        print("url:", p.url)
        print("text:", body_text(p, 2500).replace("\n", " ")[:1000])
        print("dialogs:", p.evaluate("""() => [...document.querySelectorAll('[class*=dialog-item],a[href*=dialog]')]
            .map(e => ({cls: e.className, text: e.innerText.trim().slice(0,50)}))"""))
        for c in owned:
            c.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
