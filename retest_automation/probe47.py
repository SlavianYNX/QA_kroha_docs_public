#!/usr/bin/env python3
"""Проба 47: #99 (публикация с городом → счётчик), #18 (переключатель блока пароля)."""
import sys
from pathlib import Path

import yaml
from PIL import Image
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

USER = {"email": "retest2026@kroha.test", "password": "Retest123!"}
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

        # ===== #18: переключатель =====
        print("=== #18: переключатель блока пароля ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        def state():
            return page.evaluate("""() => {
                const b=document.querySelector('button.pass-toggle-card');
                const f=document.querySelector('form.pass-card');
                return {btnAria: b?b.getAttribute('aria-expanded'):null,
                        btnCls: b?b.className:null,
                        formStyle: f?f.getAttribute('style'):null,
                        formCls: f?f.className:null,
                        formDisplay: f?getComputedStyle(f).display:null,
                        inputVisible: !!document.querySelector('#pw_current')
                            && document.querySelector('#pw_current')
                                .getBoundingClientRect().width>0};}""")

        print("до клика:", state())
        page.locator("button.pass-toggle-card").first.click()
        page.wait_for_timeout(900)
        print("после клика:", state())
        # пробуем JS-клик
        page.evaluate("() => document.querySelector('button.pass-toggle-card').click()")
        page.wait_for_timeout(900)
        print("после JS-клика:", state())
        # может, раскрывается по двойному клику/наведению?
        page.locator("button.pass-toggle-card").first.hover()
        page.wait_for_timeout(500)
        print("после hover:", state())
        page.screenshot(path=str(OUT / "s47_pass_toggle.png"), full_page=True)

        if state()["inputVisible"]:
            new_pass = "Retest456!"
            page.fill("#pw_current", USER["password"])
            page.fill("#pw_new", new_pass)
            page.fill("#pw_new2", new_pass)
            page.click("form.pass-card button[type=submit]")
            page.wait_for_timeout(3000)
            print("после смены URL:", page.url,
                  "| форма входа:", page.locator("#email, #login-email").count() > 0)
            ok = login(page, cfg, {"email": USER["email"], "password": new_pass})
            print("вход новым паролем:", ok)
            if ok:
                page.goto(cfg["account_url"] + "?tab=settings",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                page.locator("button.pass-toggle-card").first.click()
                page.wait_for_timeout(700)
                if page.locator("#pw_current").is_visible():
                    page.fill("#pw_current", new_pass)
                    page.fill("#pw_new", USER["password"])
                    page.fill("#pw_new2", USER["password"])
                    page.click("form.pass-card button[type=submit]")
                    page.wait_for_timeout(2500)
                    print("пароль возвращён:", login(page, cfg, USER))
        ctx.close()

        # ===== #99 =====
        print("\n=== #99: публикация с городом → счётчик админки ===")
        ctxA = browser.new_context(viewport={"width": 1280, "height": 900})
        pageA = ctxA.new_page()
        pageA.set_default_timeout(15000)
        print("вход admin:", login(pageA, cfg, ADMIN))
        pageA.goto("https://cu890693.tw1.ru/admin.php",
                   wait_until="domcontentloaded")
        pageA.wait_for_timeout(2200)
        before = pageA.evaluate("""() => {const t=(document.querySelector('main')
            ||document.body).innerText; const m=t.match(/(\\d+)\\s*ОБЪЯВЛЕНИ/i);
            return m?m[1]:null;}""")
        print("счётчик до:", before)

        ctxB = browser.new_context(viewport={"width": 1280, "height": 900})
        pageB = ctxB.new_page()
        pageB.set_default_timeout(15000)
        print("вход участник:", login(pageB, cfg, USER))
        photo = OUT / "counter_photo6.jpg"
        Image.new("RGB", (400, 300), (130, 150, 120)).save(photo, "JPEG")
        pageB.goto(cfg["base_url"], wait_until="domcontentloaded")
        pageB.wait_for_timeout(1200)
        pageB.click("a.nav-cta")
        pageB.wait_for_timeout(800)
        pageB.click(".post-kind-card:has-text('Объявление')")
        pageB.wait_for_timeout(1500)
        if pageB.locator("button:has-text('Начать заново')").count():
            pageB.locator("button:has-text('Начать заново')").first.click()
            pageB.wait_for_timeout(1000)
        pageB.fill("#title", "Тест счётчика 99 шестой")
        pageB.fill("#description", "Объявление для проверки счётчика админки.")
        pageB.fill("#price", "450")
        if pageB.locator("#city").count():
            pageB.fill("#city", "Москва")
        pageB.select_option("#category", index=1)
        pageB.select_option("#condition_label", index=1)
        if pageB.locator("#age_min").count():
            pageB.fill("#age_min", "0")
            pageB.fill("#age_max", "3")
        pageB.set_input_files("#photos", str(photo))
        pageB.wait_for_timeout(700)
        print("валидация:", pageB.evaluate("""() => {const f=document.querySelector(
                'button.post-submit').form;
            return {valid:f.checkValidity(),
                    invalid:[...f.querySelectorAll(':invalid')]
                        .map(e=>e.name||e.id||e.tagName)};}"""))
        posts = []
        pageB.on("response", lambda r: posts.append((r.status, r.url))
                 if r.request.method == "POST" else None)
        pageB.click("button.post-submit")
        pageB.wait_for_timeout(4000)
        print("POST:", posts)
        print("URL:", pageB.url)
        print("ошибки:", pageB.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,160))"""))
        pageB.screenshot(path=str(OUT / "s47_published.png"), full_page=True)
        ctxB.close()

        pageA.reload(wait_until="domcontentloaded")
        pageA.wait_for_timeout(2500)
        after = pageA.evaluate("""() => {const t=(document.querySelector('main')
            ||document.body).innerText; const m=t.match(/(\\d+)\\s*ОБЪЯВЛЕНИ/i);
            return m?m[1]:null;}""")
        print("счётчик после:", after)
        print("ВЕРДИКТ #99:", "счётчик обновился" if (before and after
              and int(after) > int(before)) else "счётчик НЕ обновился")
        pageA.screenshot(path=str(OUT / "s47_admin_counter.png"), full_page=True)
        ctxA.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
