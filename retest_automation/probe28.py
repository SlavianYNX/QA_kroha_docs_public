#!/usr/bin/env python3
"""Проба 28: завершение сделки — успешная оплата, передача, подтверждение.
Далее: #224 (заказ в окне возврата) и #126 (отзыв о площадке -> отклонение)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

A = {"email": "retest2026@kroha.test", "password": "Retest123!"}
B = {"email": "retestbuyer@kroha.test", "password": "Retest123!"}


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

        # ===== B: успешная оплата =====
        ctxB = browser.new_context(viewport={"width": 1280, "height": 900})
        pageB = ctxB.new_page()
        pageB.set_default_timeout(15000)
        print("B вход:", login(pageB, cfg, B))

        pageB.goto("https://cu890693.tw1.ru/payment_mock.php?pid=mock_50dc754f6167e65c9053"
                   "&sig=515602360f8f3db4d472d095c975590b3c844bbd5a1d24f2078c84e453931c7f"
                   "&return=payment_return.php%3Forder%3D2",
                   wait_until="domcontentloaded")
        pageB.wait_for_timeout(2000)
        if "Оплатить успешно" not in pageB.locator("body").inner_text():
            # заказ уже оплачен или ссылка протухла — идём через покупки
            print("муляж оплаты не открылся, ищем заказ")
        pageB.click("button:has-text('Оплатить успешно'), a:has-text('Оплатить успешно')")
        pageB.wait_for_timeout(4000)
        print("B URL после оплаты:", pageB.url)
        print("B текст:", pageB.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,900).replace(/\\n+/g,' | ')"))
        pageB.screenshot(path=str(OUT / "s28_B_paid.png"), full_page=True)

        # заказ B
        pageB.goto(cfg["account_url"] + "?tab=purchases", wait_until="domcontentloaded")
        pageB.wait_for_timeout(2000)
        rows = pageB.evaluate("""() => [...document.querySelectorAll('a.order-row')]
            .map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,130), h:a.getAttribute('href')}))""")
        print("покупки B:", rows)
        order_href = None
        for r in rows:
            if "Оплачен" in r["t"]:
                order_href = r["h"]
                break
        if not order_href and rows:
            order_href = rows[0]["h"]

        if order_href:
            pageB.goto("https://cu890693.tw1.ru/" + order_href,
                       wait_until="domcontentloaded")
            pageB.wait_for_timeout(1800)
            print("заказ:", order_href, pageB.evaluate("""() => ({
                status:(document.querySelector('.badge, .status')||{}).innerText||'',
                buttons:[...document.querySelectorAll('button,a')]
                    .filter(b=>b.getBoundingClientRect().width)
                    .map(b=>b.innerText.trim()).filter(Boolean)})"""))
            pageB.screenshot(path=str(OUT / "s28_B_order.png"), full_page=True)

        # ===== A: отмечает передачу =====
        ctxA = browser.new_context(viewport={"width": 1280, "height": 900})
        pageA = ctxA.new_page()
        pageA.set_default_timeout(15000)
        print("\nA вход:", login(pageA, cfg, A))
        pageA.goto(cfg["account_url"] + "?tab=purchases", wait_until="domcontentloaded")
        pageA.wait_for_timeout(1500)
        # у продавца заказ в «Мои продажи»
        sales = pageA.evaluate("""() => [...document.querySelectorAll('a.order-row')]
            .map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,130), h:a.getAttribute('href')}))""")
        print("покупки A:", sales)
        tab_sales = pageA.locator("text=Мои продажи")
        if tab_sales.count():
            tab_sales.first.click()
            pageA.wait_for_timeout(1800)
            sales = pageA.evaluate("""() => [...document.querySelectorAll('a.order-row')]
                .map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,130), h:a.getAttribute('href')}))""")
            print("продажи A:", sales)
        for r in sales:
            if "500" in r["t"] or "Тестовый лот" in r["t"] or "Оплачен" in r["t"]:
                pageA.goto("https://cu890693.tw1.ru/" + r["h"],
                           wait_until="domcontentloaded")
                pageA.wait_for_timeout(1500)
                print("A заказ:", r["h"], pageA.evaluate("""() => ({
                    buttons:[...document.querySelectorAll('button,a')]
                        .filter(b=>b.getBoundingClientRect().width)
                        .map(b=>b.innerText.trim()).filter(Boolean)})"""))
                hand = pageA.locator(
                    "button:has-text('передал'), button:has-text('Передал'), "
                    "button:has-text('Отметить передачу')")
                if hand.count():
                    hand.first.click()
                    pageA.wait_for_timeout(2500)
                    print("A после передачи:", pageA.evaluate(
                        "() => (document.querySelector('main')||document.body).innerText"
                        ".slice(0,600).replace(/\\n+/g,' | ')"))
                    pageA.screenshot(path=str(OUT / "s28_A_handed.png"), full_page=True)
                break

        # ===== B: подтверждает получение =====
        if order_href:
            pageB.goto("https://cu890693.tw1.ru/" + order_href,
                       wait_until="domcontentloaded")
            pageB.wait_for_timeout(1800)
            print("\nB заказ до подтверждения:", pageB.evaluate("""() => ({
                status:(document.querySelector('.badge, .status')||{}).innerText||'',
                buttons:[...document.querySelectorAll('button,a')]
                    .filter(b=>b.getBoundingClientRect().width)
                    .map(b=>b.innerText.trim()).filter(Boolean)})"""))
            conf = pageB.locator(
                "button:has-text('Подтвердить получение'), "
                "button:has-text('Подтвердить')")
            if conf.count():
                conf.first.click()
                pageB.wait_for_timeout(1500)
                # возможна модалка с подтверждением
                ok = pageB.locator(
                    "button:visible:has-text('Подтвердить'), "
                    "button:visible:has-text('Да')")
                if ok.count() > 1:
                    ok.last.click()
                elif ok.count() == 1 and conf.count() == 0:
                    ok.first.click()
                pageB.wait_for_timeout(2500)
                print("B после подтверждения:", pageB.evaluate(
                    "() => (document.querySelector('main')||document.body).innerText"
                    ".slice(0,700).replace(/\\n+/g,' | ')"))
                pageB.screenshot(path=str(OUT / "s28_B_confirmed.png"), full_page=True)

        ctxA.close()
        ctxB.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
