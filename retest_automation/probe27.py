#!/usr/bin/env python3
"""Проба 27: полный цикл сделки на новом стенде (A продаёт, B покупает).

Цель: получить завершённую сделку -> доступен отзыв о площадке (#126)
и свежий оплаченный заказ в окне возврата (#224).
"""
import sys
from pathlib import Path

import yaml
from PIL import Image
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

A = {"name": "Тест Ретест", "email": "retest2026@kroha.test", "password": "Retest123!"}
B = {"name": "Тест Покуп", "email": "retestbuyer@kroha.test", "password": "Retest123!"}


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def login(page, cfg, acc):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    if page.locator("input[name=email]:visible").count() == 0:
        return True  # уже залогинены
    page.fill("#email", acc["email"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2200)
    return page.locator("#email").count() == 0


def register(page, cfg, acc):
    page.goto(cfg["register_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("input[name=name]:visible", acc["name"], timeout=8000)
    page.fill("input[name=email]:visible", acc["email"], timeout=8000)
    if page.locator("input[name=city]:visible").count():
        page.fill("input[name=city]:visible", "Москва")
    page.fill("input[name=password]:visible", acc["password"], timeout=8000)
    page.fill("input[name=password2]:visible", acc["password"], timeout=8000)
    if page.locator("input[name=agree]:visible").count():
        page.check("input[name=agree]:visible")
    page.click("form:has(input[name=password2]) button[type='submit']")
    page.wait_for_timeout(2500)
    return page.locator("input[name=email]:visible").count() == 0


def make_photo():
    path = OUT / "test_lot_photo.jpg"
    img = Image.new("RGB", (640, 480), (120, 160, 110))
    for x in range(0, 640, 40):
        for y in range(0, 480, 40):
            if (x // 40 + y // 40) % 2 == 0:
                for i in range(x, min(x + 40, 640)):
                    for j in range(y, min(y + 40, 480)):
                        img.putpixel((i, j), (200, 170, 120))
    img.save(path, "JPEG")
    return str(path)


def main():
    cfg = load_config()
    photo = make_photo()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ===== A: публикует объявление =====
        ctxA = browser.new_context(viewport={"width": 1280, "height": 900})
        pageA = ctxA.new_page()
        pageA.set_default_timeout(15000)
        print("A вход:", login(pageA, cfg, A))

        pageA.goto(cfg["base_url"], wait_until="domcontentloaded")
        pageA.wait_for_timeout(1500)
        pageA.click("a.nav-cta")
        pageA.wait_for_timeout(900)
        pageA.click(".post-kind-card:has-text('Объявление')")
        pageA.wait_for_timeout(1800)
        pageA.fill("#title", "Тестовый лот для ретеста сделки")
        pageA.fill("#description", "Описание тестового лота: хорошее состояние, "
                                   "самовывоз. Создан для ретеста.")
        pageA.fill("#price", "500")
        pageA.select_option("#category", index=1)
        pageA.select_option("#condition_label", index=1)
        if pageA.locator("#city").count():
            pageA.fill("#city", "Москва")
        pageA.fill("#age_min", "0")
        pageA.fill("#age_max", "3")
        pageA.set_input_files("#photos", photo)
        pageA.wait_for_timeout(800)
        pageA.click("button.post-submit, button:has-text('Опубликовать')")
        pageA.wait_for_timeout(3000)
        print("A после публикации URL:", pageA.url)
        errs = pageA.locator(".form-error, .field-error, [role=alert], .error")
        print("A ошибки:", [errs.nth(i).inner_text().strip()[:120]
                            for i in range(min(errs.count(), 3))])
        pageA.screenshot(path=str(OUT / "s27_A_published.png"), full_page=True)
        lot_url = pageA.url
        if "/item/" not in lot_url:
            # ищем лот в «Мои объявления»
            pageA.goto(cfg["account_url"] + "?tab=items", wait_until="domcontentloaded")
            pageA.wait_for_timeout(1800)
            link = pageA.evaluate("""() => [...document.querySelectorAll('main a')]
                .find(a=>/Тестовый лот для ретеста/.test(a.innerText))""")
            hrefs = pageA.evaluate("""() => [...document.querySelectorAll('main a')]
                .filter(a=>/Тестовый лот для ретеста/.test(a.innerText))
                .map(a=>a.getAttribute('href'))""")
            print("A ссылки на лот:", hrefs)
            if hrefs:
                lot_url = "https://cu890693.tw1.ru/" + hrefs[0]
        print("URL лота:", lot_url)

        # ===== B: регистрация + покупка =====
        ctxB = browser.new_context(viewport={"width": 1280, "height": 900})
        pageB = ctxB.new_page()
        pageB.set_default_timeout(15000)
        okB = login(pageB, cfg, B)
        if not okB:
            okB = register(pageB, cfg, B)
        print("B вход/регистрация:", okB)

        pageB.goto(lot_url, wait_until="domcontentloaded")
        pageB.wait_for_timeout(2000)
        print("B на лоте:", pageB.evaluate("""() => ({
            h:(document.querySelector('h1')||{}).innerText||'',
            buttons:[...document.querySelectorAll('button,a.btn')]
                .filter(b=>b.getBoundingClientRect().width)
                .map(b=>b.innerText.trim()).filter(Boolean).slice(0,20)})"""))
        pageB.screenshot(path=str(OUT / "s27_B_lot.png"), full_page=True)

        buy = pageB.locator(
            "button:has-text('Купить'), a:has-text('Купить'), "
            "button:has-text('Оформить'), a:has-text('Оформить'), "
            "button:has-text('В корзину'), button.checkout-submit")
        print("кнопок покупки:", buy.count())
        if buy.count():
            buy.first.click()
            pageB.wait_for_timeout(2500)
            print("B после покупки URL:", pageB.url)
            print("B текст:", pageB.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,900).replace(/\\n+/g,' | ')"))
            pageB.screenshot(path=str(OUT / "s27_B_checkout.png"), full_page=True)
            # оплата, если есть кнопка
            pay = pageB.locator(
                "button:has-text('Оплатить'), a:has-text('Оплатить'), "
                "button:has-text('Перейти к оплате'), button:has-text('Подтвердить оплату')")
            print("кнопок оплаты:", pay.count())
            if pay.count():
                pay.first.click()
                pageB.wait_for_timeout(4000)
                print("B после оплаты URL:", pageB.url)
                print("B текст:", pageB.evaluate(
                    "() => document.body.innerText.slice(0,800).replace(/\\n+/g,' | ')"))
                pageB.screenshot(path=str(OUT / "s27_B_paid.png"), full_page=True)

        ctxA.close()
        ctxB.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
