#!/usr/bin/env python3
"""Проба 42: перепроверка NA — #17 (восстановление пароля), #18 (смена пароля),
#99 (счётчик объявлений в админке), #204 (404-фото в /uploads/)."""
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

        # ===== #17: восстановление пароля =====
        print("=== #17: восстановление пароля ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        link = page.locator("a:has-text('Забыли пароль'), "
                            "button:has-text('Забыли пароль')")
        print("ссылка «Забыли пароль»:", link.count())
        if link.count():
            with page.expect_navigation(timeout=15000) as nav:
                link.first.click()
            resp = nav.value
            page.wait_for_timeout(1500)
            print("статус:", resp.status if resp else "?", "| URL:", page.url)
            print("заголовок:", page.evaluate(
                "() => (document.querySelector('h1,h2')||{}).innerText||''"))
            print("текст:", page.evaluate(
                "() => document.body.innerText.slice(0,500).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s42_recover_page.png"), full_page=True)
            # вводим email и отправляем
            if page.locator("input[type=email], input[name=email]").count():
                page.fill("input[type=email], input[name=email]", USER["email"])
                page.click("button[type=submit]")
                page.wait_for_timeout(3000)
                print("после отправки URL:", page.url)
                print("статус/текст:", page.evaluate(
                    "() => document.body.innerText.slice(0,500).replace(/\\n+/g,' | ')"))
                print("ошибки:", page.evaluate("""() => [...document.querySelectorAll(
                        '[role=alert],.form-error,.error,.kr-alert')]
                    .filter(e=>e.getBoundingClientRect().width)
                    .map(e=>e.innerText.trim().slice(0,140))"""))
                page.screenshot(path=str(OUT / "s42_recover_sent.png"),
                                full_page=True)
        ctx.close()

        # ===== #18: смена пароля =====
        print("\n=== #18: смена пароля ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("Настройки:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,700).replace(/\\n+/g,' | ')"))
        # блок «Сменить пароль»
        exp = page.locator("button:has-text('Сменить пароль'), "
                           "summary:has-text('Сменить пароль'), "
                           "a:has-text('Сменить пароль')")
        if exp.count():
            exp.first.click()
            page.wait_for_timeout(800)
        fields = page.evaluate("""() => [...document.querySelectorAll('input')]
            .filter(e=>e.getBoundingClientRect().width && e.type==='password')
            .map(e=>({name:e.name, id:e.id, ph:e.placeholder}))""")
        print("поля пароля:", fields)
        new_pass = "Retest456!"
        cur = fields[0] if fields else None
        if cur:
            sel_cur = f"#{cur['id']}" if cur["id"] else f"input[name={cur['name']}]"
            page.fill(sel_cur, USER["password"])
            if len(fields) >= 2:
                f1 = fields[1]
                s1 = f"#{f1['id']}" if f1["id"] else f"input[name={f1['name']}]"
                page.fill(s1, new_pass)
            if len(fields) >= 3:
                f2 = fields[2]
                s2 = f"#{f2['id']}" if f2["id"] else f"input[name={f2['name']}]"
                page.fill(s2, new_pass)
            btn = page.locator("button[type=submit]:visible").last
            print("кнопка:", btn.inner_text().strip()[:40] if btn.count() else "-")
            if btn.count():
                btn.click()
                page.wait_for_timeout(3000)
            print("URL после смены:", page.url)
            print("залогинен ещё:", page.locator(".nav-user").count() > 0,
                  "| есть форма входа:", page.locator("#email, #login-email").count())
            print("текст:", page.evaluate(
                "() => document.body.innerText.slice(0,400).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s42_password_changed.png"),
                            full_page=True)
            # повторный вход новым паролем
            ok = login(page, cfg, {"email": USER["email"], "password": new_pass})
            print("вход новым паролем:", ok)
            if ok:
                # возвращаем исходный пароль, чтобы набор тестов работал
                page.goto(cfg["account_url"] + "?tab=settings",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(1800)
                exp = page.locator("button:has-text('Сменить пароль'), "
                                   "summary:has-text('Сменить пароль')")
                if exp.count():
                    exp.first.click()
                    page.wait_for_timeout(700)
                fields = page.evaluate("""() => [...document.querySelectorAll('input')]
                    .filter(e=>e.getBoundingClientRect().width && e.type==='password')
                    .map(e=>({name:e.name, id:e.id}))""")
                if len(fields) >= 3:
                    def sel(f):
                        return f"#{f['id']}" if f["id"] else f"input[name={f['name']}]"
                    page.fill(sel(fields[0]), new_pass)
                    page.fill(sel(fields[1]), USER["password"])
                    page.fill(sel(fields[2]), USER["password"])
                    btn = page.locator("button[type=submit]:visible").last
                    btn.click()
                    page.wait_for_timeout(2500)
                    print("пароль возвращён, URL:", page.url)
                    print("повторный вход:", login(page, cfg, USER))
        else:
            print("блок «Сменить пароль» не найден")
        ctx.close()

        # ===== #99: счётчик объявлений в админке =====
        print("\n=== #99: счётчик «Объявления» в админке ===")
        ctxA = browser.new_context(viewport={"width": 1280, "height": 900})
        pageA = ctxA.new_page()
        pageA.set_default_timeout(15000)
        print("вход admin:", login(pageA, cfg, ADMIN))
        pageA.goto("https://cu890693.tw1.ru/admin.php",
                   wait_until="domcontentloaded")
        pageA.wait_for_timeout(2200)
        counter_before = pageA.evaluate("""() => {
            const t=(document.querySelector('main')||document.body).innerText;
            const m=t.match(/(\\d+)\\s*ОБЪЯВЛЕНИ/i);
            return m?m[1]:null; }""")
        print("счётчик до:", counter_before)

        # публикуем новый лот участником
        ctxB = browser.new_context(viewport={"width": 1280, "height": 900})
        pageB = ctxB.new_page()
        pageB.set_default_timeout(15000)
        print("вход участник:", login(pageB, cfg, USER))
        photo = OUT / "counter_photo.jpg"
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
        pageB.fill("#title", "Тест счётчика 99")
        pageB.fill("#description", "Объявление для проверки счётчика админки.")
        pageB.fill("#price", "450")
        pageB.select_option("#category", index=1)
        pageB.select_option("#condition_label", index=1)
        pageB.set_input_files("#photos", str(photo))
        pageB.wait_for_timeout(600)
        pageB.click("button.post-submit, button:has-text('Опубликовать')")
        pageB.wait_for_timeout(3000)
        print("URL после публикации:", pageB.url)
        pageB.screenshot(path=str(OUT / "s42_published99.png"), full_page=True)
        ctxB.close()

        pageA.reload(wait_until="domcontentloaded")
        pageA.wait_for_timeout(2500)
        counter_after = pageA.evaluate("""() => {
            const t=(document.querySelector('main')||document.body).innerText;
            const m=t.match(/(\\d+)\\s*ОБЪЯВЛЕНИ/i);
            return m?m[1]:null; }""")
        print("счётчик после:", counter_after)
        print("ВЕРДИКТ #99:", "счётчик обновился" if (counter_before and counter_after
              and int(counter_after) > int(counter_before))
              else "счётчик НЕ обновился")
        pageA.screenshot(path=str(OUT / "s42_admin_counter.png"), full_page=True)
        ctxA.close()

        # ===== #204: 404-фото =====
        print("\n=== #204: битые фото в /uploads/ ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        bad = []
        page.on("response", lambda r: bad.append((r.status, r.url))
                if r.status >= 400 and "/uploads/" in r.url else None)
        for url in (cfg["base_url"], cfg["catalog_url"]):
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(2500)
        # карточки лотов
        links = page.evaluate("""() => [...document.querySelectorAll('a[href*="item"]')]
            .map(a=>a.getAttribute('href')).slice(0,6)""")
        for href in links:
            page.goto(page.evaluate("() => location.origin") + "/" + href,
                      wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
        broken_imgs = page.evaluate("""() => [...document.querySelectorAll('img')]
            .filter(i=>i.complete && i.naturalWidth===0 && i.src.includes('/uploads/'))
            .map(i=>i.src)""")
        print("404-ответы /uploads/:", len(set(bad)))
        for s, u in sorted(set(bad))[:10]:
            print("   ", s, u)
        print("недогруженные img на последней странице:", broken_imgs[:5])
        page.screenshot(path=str(OUT / "s42_404.png"), full_page=True)
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
