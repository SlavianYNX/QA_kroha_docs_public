#!/usr/bin/env python3
"""Проба 43: #18 (блок смены пароля в настройках), #99 (повтор с валидной публикацией),
#17 (детали отправки восстановления)."""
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

        # ===== #17: детали восстановления =====
        print("=== #17: восстановление пароля (детали) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["login_url"].replace("login.php", "forgot_password.php"),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        print("форма:", page.evaluate("""() => [...document.querySelectorAll('form')]
            .filter(f=>f.getBoundingClientRect().width)
            .map(f=>({action:f.getAttribute('action'), cls:f.className,
                      fields:[...f.querySelectorAll('input,button')]
                        .map(e=>({tag:e.tagName.toLowerCase(), type:e.type||'',
                                  name:e.name, id:e.id,
                                  text:(e.innerText||'').trim().slice(0,30)}))}))"""))
        # перехват ответа
        resp_box = {}
        def on_resp(r):
            if "forgot" in r.url or "reset" in r.url:
                resp_box["status"] = r.status
                resp_box["url"] = r.url
        page.on("response", on_resp)
        page.fill("form input[type=email], form input[name=email]", USER["email"])
        page.click("form button[type=submit]")
        page.wait_for_timeout(3500)
        print("ответ:", resp_box)
        print("URL:", page.url)
        print("flash/сообщения:", page.evaluate("""() => [...document.querySelectorAll(
                '[class*=flash],[class*=alert],[role=alert],[class*=notice],'
                + '[class*=message],[class*=toast]')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,180))"""))
        print("заголовок страницы:", page.evaluate(
            "() => (document.querySelector('h1,h2')||{}).innerText||''"))
        page.screenshot(path=str(OUT / "s43_recover.png"), full_page=True)
        ctx.close()

        # ===== #18: настройки, блок смены пароля =====
        print("\n=== #18: настройки (полный текст) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".replace(/\\n+/g,' | ')")[:2500])
        print("\nкнопки/заголовки:", page.evaluate("""() => [...document.querySelectorAll(
                'main button, main summary, main h3, main h4, main label, main a')]
            .map(e=>e.innerText.trim().slice(0,50)).filter(Boolean)"""))
        page.screenshot(path=str(OUT / "s43_settings.png"), full_page=True)
        # ищем поле текущего пароля (может быть скрыто до раскрытия)
        print("парольные поля (все):", page.evaluate("""() => [...document.querySelectorAll(
                'input[type=password]')]
            .map(e=>({name:e.name, id:e.id, vis:!!e.getBoundingClientRect().width}))"""))
        ctx.close()

        # ===== #99: публикация и счётчик =====
        print("\n=== #99: публикация → счётчик админки ===")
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
        photo = OUT / "counter_photo2.jpg"
        Image.new("RGB", (400, 300), (120, 170, 120)).save(photo, "JPEG")
        pageB.goto(cfg["base_url"], wait_until="domcontentloaded")
        pageB.wait_for_timeout(1200)
        pageB.click("a.nav-cta")
        pageB.wait_for_timeout(800)
        pageB.click(".post-kind-card:has-text('Объявление')")
        pageB.wait_for_timeout(1500)
        if pageB.locator("button:has-text('Начать заново')").count():
            pageB.locator("button:has-text('Начать заново')").first.click()
            pageB.wait_for_timeout(1000)
        pageB.fill("#title", "Тест счётчика 99 второй")
        pageB.fill("#description", "Объявление для проверки счётчика админки.")
        pageB.fill("#price", "450")
        pageB.select_option("#category", index=1)
        pageB.select_option("#condition_label", index=1)
        if pageB.locator("#age_min").count():
            pageB.fill("#age_min", "0")
            pageB.fill("#age_max", "3")
        pageB.set_input_files("#photos", str(photo))
        pageB.wait_for_timeout(700)
        pageB.click("button.post-submit, button:has-text('Опубликовать')")
        pageB.wait_for_timeout(3500)
        print("URL после публикации:", pageB.url)
        print("ошибки:", pageB.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,140))"""))
        pageB.screenshot(path=str(OUT / "s43_published.png"), full_page=True)
        ctxB.close()

        pageA.reload(wait_until="domcontentloaded")
        pageA.wait_for_timeout(2500)
        after = pageA.evaluate("""() => {const t=(document.querySelector('main')
            ||document.body).innerText; const m=t.match(/(\\d+)\\s*ОБЪЯВЛЕНИ/i);
            return m?m[1]:null;}""")
        print("счётчик после:", after)
        print("ВЕРДИКТ #99:", "счётчик обновился" if (before and after
              and int(after) > int(before)) else "счётчик НЕ обновился")
        pageA.screenshot(path=str(OUT / "s43_admin_counter.png"), full_page=True)
        ctxA.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
