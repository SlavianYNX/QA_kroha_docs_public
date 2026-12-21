#!/usr/bin/env python3
"""Проверка точных локаторов проверок #125/#133 на текущих пагинациях."""
import sys
import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(15000)
        su.login(page, "masha")
        for tab, locs in (
            ("history", ["main button:has-text('Вперед')",
                         "main a:has-text('Вперед')",
                         "main a:has-text('Вперёд')"]),
            ("searches", ["main a:has-text('2')", "main .pagination a"]),
        ):
            su.goto(page, su.CFG["account_url"] + "?tab=" + tab, 600)
            print("\n===", tab, "===", flush=True)
            for loc in locs:
                print(loc, "->", page.locator(loc).count(), flush=True)
            st = page.evaluate("""() => {
                const main=document.querySelector('main')||document.body;
                return [...main.querySelectorAll('a,button')].filter(e =>
                    e.getBoundingClientRect().width &&
                    /pagination|pager|page=/i.test((e.className||'')+' '+(e.getAttribute('href')||'')))
                    .map(e=>({text:e.innerText.trim(),href:e.getAttribute('href'),cls:String(e.className)}));
            }""")
            print("sweep pager:", st, flush=True)
        ctx.close()
    finally:
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
