#!/usr/bin/env python3
"""Проба 14: post.php (#108), уведомления (#126), покупки/возврат (#224)."""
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


def login(page, cfg):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("#email", cfg["accounts"]["authorized"]["login"])
    page.fill("#password", cfg["accounts"]["authorized"]["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2500)
    return "nav-user" in page.evaluate(
        "() => (document.querySelector('.nav-user')||{}).className || ''")


def main():
    cfg = load_config()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=cfg.get("browser_executable"),
        )
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg))

        # ---------- #108: форма лота ----------
        print("\n=== post.php (#108) ===")
        page.goto("https://kupi.ktsf.ru/post.php", wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("URL:", page.url)
        print(page.evaluate("""() => ({
            h: (document.querySelector('h1,h2')||{}).innerText||'',
            radios: [...document.querySelectorAll('input[type=radio]')].map(r=>({
                name:r.name, id:r.id, val:r.value, checked:r.checked,
                label:(document.querySelector(`label[for="${r.id}"]`)||{}).innerText||''})),
            visibleFields: [...document.querySelectorAll('input,textarea,select')]
                .filter(e=>e.getBoundingClientRect().width && e.type!=='hidden')
                .map(e=>({tag:e.tagName.toLowerCase(), type:e.type||'', id:e.id, name:e.name,
                          ph:e.placeholder||'', label:(document.querySelector(`label[for="${e.id}"]`)||{}).innerText||''})),
            buttons: [...document.querySelectorAll('button,a.btn')]
                .filter(b=>b.getBoundingClientRect().width)
                .map(b=>({t:(b.innerText||'').trim().slice(0,35), cls:(b.className||'').toString().slice(0,35)}))
        })"""))
        page.screenshot(path=str(OUT / "p14_post.png"), full_page=True)

        # заполнение объявления + переключение на аукцион
        try:
            page.fill("#title, input[name='title']", "Тестовый лот ретест 108")
            page.fill("#description, textarea[name='description']",
                      "Описание тестового лота для проверки дефекта 108")
            page.fill("#price, input[name='price']", "1000")
            print("\nзаполнили поля")
            # переключение типа
            print("кнопки смены типа:", page.evaluate("""() => [...document.querySelectorAll('button,a')]
                .filter(b=>b.getBoundingClientRect().width && /тип|аукцион|объявлен/i.test(b.innerText))
                .map(b=>({t:b.innerText.trim().slice(0,40), cls:(b.className||'').toString().slice(0,35)}))"""))
            other = page.locator("text=Выбрать другой тип")
            if other.count() and other.first.is_visible():
                other.first.click()
                page.wait_for_timeout(800)
                print("после «Выбрать другой тип»:", page.evaluate("""() => [...document.querySelectorAll('button,a,label')]
                    .filter(b=>b.getBoundingClientRect().width && /аукцион|объявлен/i.test(b.innerText))
                    .map(b=>({t:b.innerText.trim().slice(0,40), cls:(b.className||'').toString().slice(0,35)}))"""))
                page.screenshot(path=str(OUT / "p14_post_type.png"), full_page=True)
        except Exception as e:
            print("ошибка заполнения:", str(e)[:300])

        # ---------- #126: уведомления ----------
        print("\n=== Уведомления (#126) ===")
        page.goto("https://kupi.ktsf.ru/account.php?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        items = page.evaluate("""() => [...document.querySelectorAll(
                '.notification-item, [data-testid=notification], .notif-item, li, .n-item')]
            .filter(e=>e.getBoundingClientRect().width && e.innerText.trim().length>10)
            .map(e=>({cls:(e.className||'').toString().slice(0,40),
                      text:e.innerText.trim().slice(0,110),
                      href:e.getAttribute('href')||'',
                      onclick:e.getAttribute('onclick')||''}))
            .slice(0,45)""")
        for i in items:
            print("  ", i)
        # ищем именно «отклонён»
        hit = page.locator("text=отклон")
        print("совпадений 'отклон':", hit.count())
        if hit.count():
            hit.first.scroll_into_view_if_needed()
            page.wait_for_timeout(300)
            # куда ведёт ссылка-родитель
            print("родительская ссылка:", hit.first.evaluate(
                "e => {const a=e.closest('a'); return a?a.getAttribute('href'):null;}"))
            hit.first.click()
            page.wait_for_timeout(2000)
            print("после клика URL:", page.url)
        page.screenshot(path=str(OUT / "p14_notif.png"), full_page=True)

        # ---------- #224: покупки / возврат ----------
        print("\n=== Покупки/возврат (#224) ===")
        page.goto("https://kupi.ktsf.ru/account.php?tab=purchases",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("URL:", page.url)
        print(page.evaluate("""() => ({
            h:(document.querySelector('h1,h2')||{}).innerText||'',
            text:(document.querySelector('main')||document.body).innerText.slice(0,700),
            buttons:[...document.querySelectorAll('button,a.btn,a')]
                .filter(b=>b.getBoundingClientRect().width && /возврат|вернуть|заказ|оплачен/i.test(b.innerText))
                .map(b=>({t:b.innerText.trim().slice(0,45), href:b.getAttribute('href'),
                          cls:(b.className||'').toString().slice(0,30)})).slice(0,15)
        })"""))
        page.screenshot(path=str(OUT / "p14_purchases.png"), full_page=True)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
