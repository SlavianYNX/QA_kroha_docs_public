#!/usr/bin/env python3
"""Проба 23: админка нового стенда — список всех пользователей, поиск anna/masha."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.fill("#email", cfg["accounts"]["admin"]["login"])
        page.fill("#password", cfg["accounts"]["admin"]["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2200)
        print("вход admin:", page.locator("#email").count() == 0)

        page.goto("https://cu890693.tw1.ru/admin.php?tab=users",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("\n=== пользователи (полный текст) ===")
        print(page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,2500).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s23_users.png"), full_page=True)

        # поиск по email
        print("\n=== поиск anna ===")
        try:
            page.fill("input[type=search], input[name=q], input[name=search]",
                      "anna")
            page.keyboard.press("Enter")
            page.wait_for_timeout(2000)
            print(page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,1200).replace(/\\n+/g,' | ')"))
        except Exception as e:
            print("поиск не удался:", str(e)[:150])

        # обзор: счётчики
        page.goto("https://cu890693.tw1.ru/admin.php", wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print("\n=== обзор ===")
        print(page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,1500).replace(/\\n+/g,' | ')"))

        # объявления/заказы: есть ли заказы вообще
        page.goto("https://cu890693.tw1.ru/admin.php?tab=payments",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print("\n=== платежи ===")
        print(page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,1500).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s23_payments.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
