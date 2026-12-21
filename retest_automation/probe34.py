#!/usr/bin/env python3
"""Проба 34: публикация лота с диагностикой ошибок + покупка/оплата + #224."""
import sys
from pathlib import Path

import yaml
from PIL import Image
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


def form_errors(page):
    return page.evaluate("""() => [...document.querySelectorAll(
            '.form-error,.field-error,[role=alert],.error,.kr-alert,.form-warning')]
        .filter(e=>e.getBoundingClientRect().width)
        .map(e=>e.innerText.trim().slice(0,150))""")


def main():
    cfg = load_config()
    photo = OUT / "test_lot_photo3.jpg"
    Image.new("RGB", (480, 360), (150, 120, 160)).save(photo, "JPEG")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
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
        pageA.fill("#title", "Лот для ретеста 224")
        pageA.fill("#description", "Описание лота для проверки дефекта 224.")
        pageA.fill("#price", "300")
        pageA.select_option("#category", index=1)
        pageA.select_option("#condition_label", index=1)
        if pageA.locator("#city").count():
            pageA.fill("#city", "Москва")
        if pageA.locator("#age_min").count():
            pageA.fill("#age_min", "0")
        if pageA.locator("#age_max").count():
            pageA.fill("#age_max", "3")
        pageA.set_input_files("#photos", str(photo))
        pageA.wait_for_timeout(800)
        print("ошибки до отправки:", form_errors(pageA))
        pageA.click("button.post-submit, button:has-text('Опубликовать')")
        pageA.wait_for_timeout(3500)
        print("URL:", pageA.url)
        print("ошибки:", form_errors(pageA))
        pageA.screenshot(path=str(OUT / "s34_post.png"), full_page=True)

        lot_url = pageA.url
        if "/item/" not in lot_url:
            # ищем в «Мои объявления»
            pageA.goto(cfg["account_url"] + "?tab=items",
                       wait_until="domcontentloaded")
            pageA.wait_for_timeout(1800)
            hrefs = pageA.evaluate("""() => [...document.querySelectorAll('main a')]
                .filter(a=>/Лот для ретеста 224/.test(a.innerText))
                .map(a=>a.getAttribute('href'))""")
            print("ссылки в мои объявления:", hrefs)
            if hrefs:
                lot_url = "https://cu890693.tw1.ru/" + hrefs[0]
        print("URL лота:", lot_url)
        if "/item/" not in lot_url:
            print("ЛОТ НЕ СОЗДАН")
            ctxA.close(); browser.close(); return 1
        ctxA.close()

        # ===== B: покупка и оплата =====
        ctxB = browser.new_context(viewport={"width": 1280, "height": 900})
        pageB = ctxB.new_page()
        pageB.set_default_timeout(15000)
        print("\nB вход:", login(pageB, cfg, B))
        pageB.goto(lot_url, wait_until="domcontentloaded")
        pageB.wait_for_timeout(1800)
        buy = pageB.locator("button:has-text('Купить'), a:has-text('Купить')")
        print("кнопка покупки:", buy.count())
        if not buy.count():
            print(pageB.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,500).replace(/\\n+/g,' | ')"))
            ctxB.close(); browser.close(); return 1
        buy.first.click()
        pageB.wait_for_timeout(2500)
        print("checkout:", pageB.url)
        pay_btn = pageB.locator(
            "button:has-text('Оплатить'), button.checkout-submit, "
            "button:has-text('Перейти к оплате')")
        if pay_btn.count():
            pay_btn.first.click()
            pageB.wait_for_timeout(4500)
        if "payment_mock" in pageB.url:
            pageB.click("button:has-text('Оплатить успешно'), "
                        "a:has-text('Оплатить успешно')")
            pageB.wait_for_timeout(4500)
        print("финальный URL:", pageB.url)
        pageB.screenshot(path=str(OUT / "s34_paid.png"), full_page=True)

        order_url = pageB.url
        if "order.php" not in order_url:
            pageB.goto(cfg["account_url"] + "?tab=purchases",
                       wait_until="domcontentloaded")
            pageB.wait_for_timeout(2000)
            hrefs = pageB.evaluate("""() => [...document.querySelectorAll('a.order-row')]
                .map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,110),
                          h:a.getAttribute('href')}))""")
            print("покупки:", hrefs)
            for r in hrefs:
                if "Оплачен" in r["t"]:
                    order_url = "https://cu890693.tw1.ru/" + r["h"]
                    break
        pageB.goto(order_url, wait_until="domcontentloaded")
        pageB.wait_for_timeout(2000)
        btn = pageB.locator("button:has-text('Вернуть деньги'), "
                            "a:has-text('Вернуть деньги')")
        print("\nзаказ:", order_url, "| кнопка возврата:", btn.count())
        if not btn.count():
            print("КНОПКИ ВОЗВРАТА НЕТ:", pageB.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,600).replace(/\\n+/g,' | ')"))
            ctxB.close(); browser.close(); return 1

        btn.first.click()
        pageB.wait_for_timeout(2000)
        pageB.screenshot(path=str(OUT / "s34_refund_form.png"), full_page=True)

        def state(pg):
            return pg.evaluate("""() => {
                const ta=[...document.querySelectorAll('textarea')]
                    .find(e=>e.getBoundingClientRect().width);
                const btn=[...document.querySelectorAll('button,a')]
                    .find(b=>/Запросить возврат/i.test(b.innerText||''));
                const cands=[...document.querySelectorAll('*')].filter(e=>{
                    if(e.children.length) return false;
                    const t=(e.innerText||'').trim();
                    return /\\d+\\s*\\/\\s*\\d+/.test(t) || /осталось/i.test(t)
                        || /символ/i.test(t) || /Достигнут лимит/i.test(t);
                });
                const info = e => { const r=e.getBoundingClientRect(); return {
                    tag:e.tagName, cls:(e.className||'').toString().slice(0,60),
                    text:(e.innerText||'').trim().slice(0,70),
                    top:Math.round(r.top+scrollY),
                    w:Math.round(r.width), h:Math.round(r.height),
                    vis:!!(r.width&&r.height)}; };
                return {textarea: ta?info(ta):null, button: btn?info(btn):null,
                        counters: cands.map(info)};
            }""")

        st = state(pageB)
        print("до ввода:", st)
        ta = pageB.locator("textarea:visible").first
        print("textarea count:", pageB.locator("textarea").count())
        ta.fill("А" * 300)
        pageB.wait_for_timeout(800)
        st = state(pageB)
        print("\n=== 300 символов ===")
        print("textarea:", st["textarea"])
        print("button:", st["button"])
        print("counters:", st["counters"])
        if st["textarea"] and st["button"]:
            under = [c for c in st["counters"] if c["vis"]
                     and st["textarea"]["top"] <= c["top"] < st["button"]["top"]]
            below = [c for c in st["counters"] if c["vis"]
                     and c["top"] >= st["button"]["top"]]
            print("ПОД ПОЛЕМ:", under)
            print("ПОД КНОПКОЙ/НИЖЕ:", below)
        pageB.screenshot(path=str(OUT / "s34_300.png"), full_page=True)

        ta.fill("Б" * 450)
        pageB.wait_for_timeout(800)
        st = state(pageB)
        print("\n=== 450 символов, длина:", len(ta.input_value()), "===")
        print("counters:", st["counters"])
        pageB.screenshot(path=str(OUT / "s34_limit.png"), full_page=True)

        pageB.set_viewport_size({"width": 412, "height": 915})
        pageB.wait_for_timeout(800)
        ta.fill("В" * 300)
        pageB.wait_for_timeout(800)
        st = state(pageB)
        print("\n=== мобильный 412x915, 300 символов ===")
        print("textarea:", st["textarea"])
        print("button:", st["button"])
        print("counters:", st["counters"])
        if st["textarea"] and st["button"]:
            under = [c for c in st["counters"] if c["vis"]
                     and st["textarea"]["top"] <= c["top"] < st["button"]["top"]]
            below = [c for c in st["counters"] if c["vis"]
                     and c["top"] >= st["button"]["top"]]
            print("ПОД ПОЛЕМ:", under)
            print("ПОД КНОПКОЙ/НИЖЕ:", below)
        pageB.screenshot(path=str(OUT / "s34_mobile.png"), full_page=True)

        ctxB.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
