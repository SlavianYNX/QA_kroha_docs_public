#!/usr/bin/env python3
"""Проба 17: #224 (поиск кнопки возврата/спор), #126 (уведомления masha),
#108 (сохранение цены при смене типа)."""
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


def login(page, cfg, who):
    # сначала выход, если уже залогинены
    page.goto(cfg["base_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    if page.locator("#logout-form").count():
        try:
            page.locator("#logout-form button, #logout-form input").first.click()
            page.wait_for_timeout(1500)
        except Exception:
            page.goto("https://kupi.ktsf.ru/logout.php", wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("#email", cfg["accounts"][who]["login"])
    page.fill("#password", cfg["accounts"][who]["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2500)
    ok = page.locator("#email").count() == 0
    return ok


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)

        # ---------- #224: полный текст заказа 3 + поиск «спор/вернуть» ----------
        print("вход anna:", login(page, cfg, "authorized"))
        print("\n=== #224 заказ 3: все ссылки/кнопки/скрытые ===")
        page.goto("https://kupi.ktsf.ru/order.php?id=3", wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print(page.evaluate("""() => ({
            allButtons:[...document.querySelectorAll('button,a')].map(b=>({
                t:(b.innerText||b.value||'').trim().slice(0,50),
                cls:(b.className||'').toString().slice(0,35),
                href:b.getAttribute('href'), vis:!!b.getBoundingClientRect().width})),
            mentions:[...document.querySelectorAll('*')].filter(e=>
                e.children.length===0 && /спор|вернуть|возврат/i.test(e.textContent||''))
                .map(e=>({tag:e.tagName, cls:(e.className||'').toString().slice(0,30),
                          t:e.textContent.trim().slice(0,90)})).slice(0,12)
        })"""))

        # ---------- #108: сохранение цены при смене типа ----------
        print("\n=== #108 детально: цена до/после ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.click("a.nav-cta")
        page.wait_for_timeout(1000)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(2000)
        page.fill("#title", "Тестовый лот ретест 108")
        page.fill("#description", "Описание тестового лота для проверки дефекта 108")
        page.fill("#price", "1000")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        page.fill("#city", "Санкт-Петербург")
        page.fill("#age_min", "0")
        page.fill("#age_max", "3")
        before = page.evaluate("""() => {
            const g = s => { const e=document.querySelector(s); return e?e.value:null; };
            return {title:g('#title'), desc:g('#description'), price:g('#price'),
                    cat:g('#category'), cond:g('#condition_label'), city:g('#city'),
                    age_min:g('#age_min'), age_max:g('#age_max')};
        }""")
        print("до:", before)
        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Аукцион')")
        page.wait_for_timeout(1500)
        after = page.evaluate("""() => {
            const g = s => { const e=document.querySelector(s); return e?e.value:null; };
            return {title:g('#title'), desc:g('#description'), price:g('#price'),
                    start_price:g('#start_price'), cat:g('#category'),
                    cond:g('#condition_label'), city:g('#city'),
                    age_min:g('#age_min'), age_max:g('#age_max'),
                    fields:[...document.querySelectorAll('input,textarea,select')]
                        .filter(e=>e.getBoundingClientRect().width && e.type!=='hidden')
                        .map(e=>({name:e.name, id:e.id, val:(e.value||'').slice(0,40)}))};
        }""")
        print("после:", after)
        page.screenshot(path=str(OUT / "p17_108_after.png"), full_page=True)

        # ---------- #126: уведомления masha ----------
        print("\n=== #126 уведомления masha ===")
        print("вход masha:", login(page, cfg, "seller"))
        page.goto("https://kupi.ktsf.ru/account.php?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("всего уведомлений-ссылок:", page.evaluate(
            "() => [...document.querySelectorAll('main a')].filter(a=>a.innerText.trim().length>8).length"))
        print("'отклон':", page.locator("text=отклон").count())
        print("'отзыв о площадке':", page.evaluate("""() => [...document.querySelectorAll('a')]
            .filter(a=>/отзыв о площадке|отзыв/i.test(a.innerText))
            .map(a=>({t:a.innerText.trim().slice(0,110), h:a.getAttribute('href')}))"""))
        print("поиск по всем уведомлениям на 'площадк':", page.evaluate(
            """() => [...document.querySelectorAll('main a')]
            .filter(a=>/площадк/i.test(a.innerText))
            .map(a=>({t:a.innerText.trim().slice(0,110), h:a.getAttribute('href')}))"""))

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
