#!/usr/bin/env python3
"""Проба 18: masha — покупки (#224) и уведомления (#126); отзывы о площадке."""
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
        # свежий контекст — чистые куки
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)

        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.fill("#email", cfg["accounts"]["seller"]["login"])
        page.fill("#password", cfg["accounts"]["seller"]["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2500)
        print("masha залогинена:", page.locator("#email").count() == 0)

        print("\n=== masha: мои покупки ===")
        page.goto("https://kupi.ktsf.ru/account.php?tab=purchases",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate("""() => {
            const rows=[...document.querySelectorAll('.order-row')];
            if(rows.length) return rows.map(r=>({t:r.innerText.replace(/\\n/g,' | ').slice(0,140),
                                                 href:r.getAttribute('href')}));
            return (document.querySelector('main')||document.body).innerText.slice(0,1200);
        }"""))
        # открываем каждый заказ и ищем кнопку возврата
        orders = page.evaluate(
            "() => [...document.querySelectorAll('a.order-row')].map(a=>a.getAttribute('href'))")
        for h in orders:
            page.goto("https://kupi.ktsf.ru/" + h, wait_until="domcontentloaded")
            page.wait_for_timeout(1200)
            info = page.evaluate("""() => ({
                h:(document.querySelector('h1')||{}).innerText||'',
                status:(document.querySelector('.badge')||{}).innerText||'',
                ret:[...document.querySelectorAll('button,a')]
                    .filter(b=>b.getBoundingClientRect().width && /вернуть|возврат|спор/i.test(b.innerText))
                    .map(b=>b.innerText.trim().slice(0,50))
            })""")
            print(" ", h, info)

        print("\n=== masha: уведомления (отклон/площадк) ===")
        page.goto("https://kupi.ktsf.ru/account.php?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("'отклон':", page.evaluate("""() => [...document.querySelectorAll('main a')]
            .filter(a=>/отклон/i.test(a.innerText))
            .map(a=>({t:a.innerText.trim().slice(0,120), h:a.getAttribute('href')}))"""))
        print("'площадк':", page.evaluate("""() => [...document.querySelectorAll('main a')]
            .filter(a=>/площадк/i.test(a.innerText))
            .map(a=>({t:a.innerText.trim().slice(0,120), h:a.getAttribute('href')}))"""))

        print("\n=== masha: вкладка Отзывы (о площадке) ===")
        page.goto("https://kupi.ktsf.ru/account.php?tab=reviews",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print(page.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            return main.innerText.slice(0,900);
        }"""))

        print("\n=== anna: вкладка Отзывы (о площадке) ===")
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        # выход masha
        page.goto("https://kupi.ktsf.ru/logout.php", wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        if page.locator("#email").count():
            page.fill("#email", cfg["accounts"]["authorized"]["login"])
            page.fill("#password", cfg["accounts"]["authorized"]["password"])
            page.click("form.form-auth:has(#email) button[type='submit']")
            page.wait_for_timeout(2500)
        page.goto("https://kupi.ktsf.ru/account.php?tab=reviews",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print(page.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            return main.innerText.slice(0,1200);
        }"""))
        page.screenshot(path=str(OUT / "p18_reviews.png"), full_page=True)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
