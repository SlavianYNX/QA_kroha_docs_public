#!/usr/bin/env python3
"""Проверка, есть ли заданные email реально в списке пользователей админки."""
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EMAILS = ("olesya@kroha.test", "masha@kroha.test", "anna@kroha.test",
          "test@test.ru", "retest2026@kroha.test")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(viewport={"width": 1440, "height": 900},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        su.login(page, "admin")
        admin = su.CFG["base_url"].replace("index.php", "admin.php")
        for email in EMAILS:
            su.goto(page, admin + "?tab=users&q=" + email, 400)
            text = su.body_text(page, 8000)
            print(f"{email:<25} в тексте страницы: {email in text}")
            if email in text:
                i = text.find(email)
                print("   ", text[max(0, i - 120):i + 200].replace("\n", " | "))
        su.goto(page, admin + "?tab=users", 400)
        text = su.body_text(page, 8000)
        print("\nпример списка пользователей:")
        print(text[text.find("ПОЛЬЗОВАТЕЛИ"):][:1200].replace("\n", " | "))
        ctx.close()
    finally:
        browser.close()
        p.stop()


if __name__ == "__main__":
    main()
