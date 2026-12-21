#!/usr/bin/env python3
"""Проба 30: #126 — отправка отзыва о площадке из form-card, отклонение админом, клик по уведомлению."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

A = {"email": "retest2026@kroha.test", "password": "Retest123!"}
ADMIN = {"email": "admin@kroha.test", "password": "admin123AA!"}


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def login(page, cfg, acc):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    if page.locator("input[name=email]:visible").count() == 0:
        return True
    page.fill("#email", acc["email"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2200)
    return page.locator("#email").count() == 0


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ===== 1. A отправляет отзыв о площадке =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("A вход:", login(page, cfg, A))
        page.goto(cfg["account_url"] + "?tab=reviews&sub=site",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        form = page.locator("form.form-card")
        print("form-card:", form.count())
        if form.count():
            form.locator("input[name=rating][value='5']").check(force=True)
            form.locator("textarea[name=text]").fill(
                "Площадка понятная, оплата работает. Тест ретеста #126.")
            form.locator("button[type=submit]").click()
            page.wait_for_timeout(3000)
        print("после отправки:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,800).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s30_submitted.png"), full_page=True)
        ctx.close()

        # ===== 2. админ отклоняет =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("\nADMIN вход:", login(page, cfg, ADMIN))
        page.goto("https://cu890693.tw1.ru/admin.php?tab=sitereviews",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("sitereviews:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,1100).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s30_admin.png"), full_page=True)
        reject = page.locator(
            "button:has-text('Отклонить'), a:has-text('Отклонить'), "
            "button:has-text('Отклон'), [data-action=reject], "
            "button:has-text('Скрыть'), button:has-text('Отклонен')")
        print("кнопок отклонения:", reject.count())
        if reject.count():
            reject.first.click()
            page.wait_for_timeout(2000)
            modal_ta = page.locator("textarea:visible, input[name*=reason]:visible")
            if modal_ta.count():
                modal_ta.first.fill("Тест: отзыв отклонён при ретесте #126.")
                page.locator(
                    "button:visible:has-text('Отклонить'), "
                    "button:visible:has-text('Подтвердить'), "
                    "button:visible:has-text('Да')").first.click()
                page.wait_for_timeout(2500)
            print("после отклонения:", page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,700).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s30_admin_rejected.png"), full_page=True)
        ctx.close()

        # ===== 3. A кликает по уведомлению =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("\nA вход:", login(page, cfg, A))
        page.goto(cfg["account_url"] + "?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2200)
        items = page.evaluate("""() => [...document.querySelectorAll('main a')]
            .filter(a=>a.innerText.trim().length>8 && !a.closest('nav'))
            .map(a=>({t:a.innerText.trim().slice(0,150), h:a.getAttribute('href')}))""")
        print("уведомления:")
        for it in items:
            if "Мой " not in it["t"] and "Уведомления" not in it["t"]:
                print("   ", it)
        target = None
        for it in items:
            tl = it["t"].lower()
            if "отзыв" in tl and ("отклон" in tl or "отклонён" in tl
                                  or "отклонен" in tl):
                target = it
                break
        if target:
            print("ЦЕЛЬ:", target)
            page.click(f"a[href='{target['h']}']")
            page.wait_for_timeout(2500)
            print("URL после клика:", page.url)
            print("заголовок:", page.evaluate(
                "() => (document.querySelector('h1,h2')||{}).innerText||''"))
            print("текст:", page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,400).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s30_notif_click.png"), full_page=True)
        else:
            print("уведомление об отклонении не найдено")
            page.screenshot(path=str(OUT / "s30_notifications.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
