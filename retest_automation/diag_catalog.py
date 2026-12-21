#!/usr/bin/env python3
"""Диагностика: разметка поднятых лотов и поведение сравнения."""
import json
import os

os.environ.setdefault("TEMP", r"D:\temp")
os.environ.setdefault("TMP", r"D:\temp")

from sweep_utils import CFG, launch, login, goto

CATALOG = CFG["catalog_url"]


def main():
    p, browser = launch()
    try:
        ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(10000)
        login(page, "authorized")

        goto(page, CATALOG, 800)
        info = page.evaluate("""() => [...document.querySelectorAll('.card')].slice(0, 12).map(c => ({
            title: (c.querySelector('.card-title')||{}).innerText||'',
            price: (c.querySelector('.card-price')||{}).innerText||'',
            cls: c.className,
            badges: [...c.querySelectorAll('.badge,.card-badges *')].map(b => b.className + '|' + (b.innerText||'').trim()).slice(0,6),
            html: c.outerHTML.slice(0, 500)
        }))""")
        print(json.dumps(info, ensure_ascii=False, indent=1)[:6000])

        print("\n--- compare ---")
        for i in range(4):
            bar = page.evaluate("""() => {const b=document.querySelector('.compare-bar');
                return b ? b.innerText.replace(/\\s+/g,' ').trim() : null}""")
            print("bar before", i, bar)
            btns = page.locator(".card-compare")
            if i < btns.count():
                btns.nth(i).click(force=True, timeout=3000)
                page.wait_for_timeout(400)
        bar = page.evaluate("""() => {const b=document.querySelector('.compare-bar');
            return b ? b.innerText.replace(/\\s+/g,' ').trim() : null}""")
        print("bar after", bar)
        print("is-on", page.locator(".card-compare.is-on").count())
    finally:
        browser.close()
        p.stop()


if __name__ == "__main__":
    main()
