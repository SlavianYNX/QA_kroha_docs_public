#!/usr/bin/env python3
"""Инвентаризация данных новых учёток на cu890693.tw1.ru."""
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ACCOUNTS = [
    ("olesya", "olesya@kroha.test", "ENx-VfT-85D-Li6"),
    ("masha", "masha@kroha.test", "Demo123!"),
    ("anna", "anna@kroha.test", "Demo123!"),
]
TABS = ("", "?tab=purchases", "?tab=reviews", "?tab=notifications",
        "?tab=points", "?tab=history", "?tab=settings")


def main():
    p, browser = su.launch()
    try:
        for name, email, password in ACCOUNTS:
            ctx = browser.new_context(ignore_https_errors=True,
                                      viewport={"width": 1280, "height": 720})
            page = ctx.new_page()
            page.set_default_timeout(10000)
            su.goto(page, su.CFG["login_url"], 300)
            page.fill("#email", email)
            page.fill("#password", password)
            page.click("form.form-auth:has(#email) button[type='submit']")
            page.wait_for_timeout(800)
            print(f"\n=== {name} ({email}) ===")
            print("админка видна:", "Админ-панель" in su.body_text(page, 3000))
            for tab in TABS:
                su.goto(page, su.CFG["account_url"] + tab, 350)
                text = su.body_text(page, 4000).replace("\n", " ")
                key = tab.replace("?tab=", "") or "обзор"
                print(f"  {key:<15} {text[:230]}")
            ctx.close()
    finally:
        browser.close()
        p.stop()


if __name__ == "__main__":
    main()
