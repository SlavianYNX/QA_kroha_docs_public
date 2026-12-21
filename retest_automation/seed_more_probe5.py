#!/usr/bin/env python3
"""Проверка HTML пагинации в «Поисках» и «Истории»."""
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
        for tab in ("searches", "history"):
            su.goto(page, su.CFG["account_url"] + "?tab=" + tab, 600)
            print("\n===", tab, "===", flush=True)
            print(page.evaluate("""() => {
                const main=document.querySelector('main')||document.body;
                return [...main.querySelectorAll('a,button,div,nav')].filter(e =>
                    /page-btn|pagination|pager|Вперёд/i.test(
                        (e.className||'')+' '+(e.getAttribute('href')||'')+' '+(e.innerText||'')))
                    .slice(-8).map(e=>e.outerHTML.slice(0,300));
            }"""), flush=True)
        ctx.close()
    finally:
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
