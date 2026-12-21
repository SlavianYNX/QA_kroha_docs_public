#!/usr/bin/env python3
"""Проба 22: новый стенд — подсказки демо-аккаунтов, test@test.ru, заказы, отзывы."""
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

        # --- страница входа: подсказки ---
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("=== login.php текст ===")
        print(page.locator("body").inner_text()[:1500].replace("\n", " | "))
        page.screenshot(path=str(OUT / "s22_login.png"), full_page=True)

        # --- пробуем test@test.ru с типичными паролями ---
        print("\n=== проба test@test.ru ===")
        tried = False
        for pwd in ("demo", "test", "test123", "password", "12345678",
                    "admin123AA!", "Test123!", "testtest"):
            page.goto(cfg["login_url"], wait_until="domcontentloaded")
            page.wait_for_timeout(1200)
            page.fill("#email", "test@test.ru")
            page.fill("#password", pwd)
            page.click("form.form-auth:has(#email) button[type='submit']")
            page.wait_for_timeout(2000)
            if page.locator("#email").count() == 0:
                print(f"  ПОДОШЁЛ пароль: {pwd}")
                tried = True
                break
            err = page.locator(".form-error, .field-error, [role=alert], .error")
            msg = (err.first.inner_text().strip()[:80] if err.count() else "")
            print(f"  {pwd} -> нет ({msg})")
        if not tried:
            print("  ни один пароль не подошёл")

        # --- после входа: покупки и уведомления ---
        if tried:
            print("\n-- покупки:")
            page.goto(cfg["account_url"] + "?tab=purchases",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            print("   ", page.evaluate("""() => {
                const rows=[...document.querySelectorAll('a.order-row')];
                return rows.length ? rows.map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,120),
                                                    h:a.getAttribute('href')}))
                                   : (document.querySelector('main')||document.body)
                                        .innerText.slice(0,500).replace(/\\n+/g,' | ');
            }"""))
            print("-- уведомления:")
            page.goto(cfg["account_url"] + "?tab=notifications",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            print("   ", page.evaluate("""() => {
                const items=[...document.querySelectorAll('main a')]
                    .filter(a=>a.innerText.trim().length>8);
                return items.length ? items.map(a=>({t:a.innerText.trim().slice(0,110),
                                                     h:a.getAttribute('href')})).slice(0,25)
                                    : (document.querySelector('main')||document.body)
                                        .innerText.slice(0,400).replace(/\\n+/g,' | ');
            }"""))
            print("-- вкладка Отзывы:")
            page.goto(cfg["account_url"] + "?tab=reviews",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(1800)
            print("   ", page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,700).replace(/\\n+/g,' | ')"))

        # --- каталог: работают ли фильтры на новом стенде ---
        print("\n=== каталог нового стенда ===")
        page.goto(cfg["catalog_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print(page.evaluate("""() => ({
            filtersToggle: !!document.querySelector('#filtersToggle'),
            filtersForm: !!document.querySelector('#filtersForm'),
            priceMin: !!document.querySelector('#f-price-min'),
            hint: (document.querySelector('.filters-hint')||{}).innerText||null,
            cards: document.querySelectorAll('.card-cta').length
        })"""))
        page.screenshot(path=str(OUT / "s22_catalog.png"), full_page=False)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
