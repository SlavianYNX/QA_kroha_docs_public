#!/usr/bin/env python3
"""Проба 44: #17 (правильная кнопка), #18 (структура и смена пароля), #99 (явная публикация)."""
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

        # ===== #17 =====
        print("=== #17: восстановление пароля (точно) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["login_url"].replace("login.php", "forgot_password.php"),
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        seen = {}
        page.on("response", lambda r: seen.update(status=r.status, url=r.url)
                if "forgot" in r.url else None)
        page.fill("form.form-auth input[name=email]", USER["email"])
        page.click("form.form-auth button[type=submit]")
        page.wait_for_timeout(3500)
        print("ответ сервера:", seen)
        print("URL:", page.url)
        print("сообщения:", page.evaluate("""() => [...document.querySelectorAll(
                '[class*=flash],[class*=alert],[role=alert],[class*=notice],'
                + '[class*=message],[class*=toast],[class*=success]')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,180))"""))
        print("заголовок:", page.evaluate(
            "() => (document.querySelector('h1,h2')||{}).innerText||''"))
        print("текст:", page.evaluate(
            "() => document.body.innerText.slice(0,400).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s44_recover.png"), full_page=True)
        ctx.close()

        # ===== #18 =====
        print("\n=== #18: структура блока «Сменить пароль» ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate("""() => {
            const inp=document.querySelector('#pw_current');
            if(!inp) return 'нет #pw_current';
            const form=inp.closest('form')||inp.closest('details')||inp.parentElement;
            const head=[...document.querySelectorAll('main *')]
                .find(e=>e.children.length===0 && /Сменить пароль/.test(e.innerText||''));
            return {
                formTag: form.tagName, formCls: form.className,
                formHTML: form.outerHTML.slice(0,600),
                head: head?head.tagName+'.'+head.className:null,
                headHTML: head?head.parentElement.outerHTML.slice(0,400):null,
                details: [...document.querySelectorAll('main details')]
                    .map(d=>({open:d.open, summary:(d.querySelector('summary')||{}).innerText}))};
        }"""))
        # пробуем раскрыть: кликаем по заголовку/summary
        for sel in ("main summary:has-text('Сменить пароль')",
                    "main :text-is('Сменить пароль')",
                    "main h4:has-text('Сменить пароль')",
                    "main label:has-text('Сменить пароль')"):
            loc = page.locator(sel)
            if loc.count():
                try:
                    loc.first.click(timeout=3000)
                    page.wait_for_timeout(700)
                    vis = page.locator("#pw_current").is_visible()
                    print(f"клик {sel!r} -> видимость #pw_current: {vis}")
                    if vis:
                        break
                except Exception as e:
                    print(f"клик {sel!r} не удался: {str(e)[:80]}")
        print("видимость после:", page.locator("#pw_current").is_visible())
        page.screenshot(path=str(OUT / "s44_settings_open.png"), full_page=True)

        if page.locator("#pw_current").is_visible():
            new_pass = "Retest456!"
            page.fill("#pw_current", USER["password"])
            page.fill("#pw_new", new_pass)
            page.fill("#pw_new2", new_pass)
            page.click("form:has(#pw_new) button[type=submit], "
                       "button:has-text('Сменить пароль'):visible")
            page.wait_for_timeout(3000)
            print("после смены URL:", page.url)
            print("форма входа видна:",
                  page.locator("#email, #login-email").count() > 0,
                  "| nav-user:", page.locator(".nav-user").count())
            print("сообщения:", page.evaluate("""() => [...document.querySelectorAll(
                    '[class*=flash],[class*=alert],[role=alert],[class*=notice],'
                    + '[class*=message],[class*=success]')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,160))"""))
            page.screenshot(path=str(OUT / "s44_pw_changed.png"), full_page=True)
            ok = login(page, cfg, {"email": USER["email"], "password": new_pass})
            print("вход новым паролем:", ok)
            if ok:
                # возврат пароля
                page.goto(cfg["account_url"] + "?tab=settings",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(1800)
                for sel in ("main summary:has-text('Сменить пароль')",
                            "main :text-is('Сменить пароль')"):
                    loc = page.locator(sel)
                    if loc.count():
                        try:
                            loc.first.click(timeout=3000)
                            page.wait_for_timeout(600)
                            if page.locator("#pw_current").is_visible():
                                break
                        except Exception:
                            pass
                if page.locator("#pw_current").is_visible():
                    page.fill("#pw_current", new_pass)
                    page.fill("#pw_new", USER["password"])
                    page.fill("#pw_new2", USER["password"])
                    page.click("form:has(#pw_new) button[type=submit], "
                               "button:has-text('Сменить пароль'):visible")
                    page.wait_for_timeout(2500)
                    print("пароль возвращён; повторный вход:",
                          login(page, cfg, USER))
        ctx.close()

        # ===== #99 =====
        print("\n=== #99: публикация (явная кнопка) → счётчик ===")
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
        photo = OUT / "counter_photo3.jpg"
        Image.new("RGB", (400, 300), (150, 130, 110)).save(photo, "JPEG")
        pageB.goto(cfg["base_url"], wait_until="domcontentloaded")
        pageB.wait_for_timeout(1200)
        pageB.click("a.nav-cta")
        pageB.wait_for_timeout(800)
        pageB.click(".post-kind-card:has-text('Объявление')")
        pageB.wait_for_timeout(1500)
        if pageB.locator("button:has-text('Начать заново')").count():
            pageB.locator("button:has-text('Начать заново')").first.click()
            pageB.wait_for_timeout(1000)
        pageB.fill("#title", "Тест счётчика 99 третий")
        pageB.fill("#description", "Объявление для проверки счётчика админки.")
        pageB.fill("#price", "450")
        pageB.select_option("#category", index=1)
        pageB.select_option("#condition_label", index=1)
        if pageB.locator("#age_min").count():
            pageB.fill("#age_min", "0")
            pageB.fill("#age_max", "3")
        pageB.set_input_files("#photos", str(photo))
        pageB.wait_for_timeout(700)
        print("кнопки формы:", pageB.evaluate("""() => [...document.querySelectorAll(
                'button')].filter(b=>b.getBoundingClientRect().width)
            .map(b=>({t:b.innerText.trim().slice(0,30), cls:b.className,
                      type:b.type, name:b.name}))"""))
        pub = pageB.locator("button:has-text('Опубликовать')")
        print("кнопок «Опубликовать»:", pub.count())
        pub.first.click()
        pageB.wait_for_timeout(3500)
        print("URL после публикации:", pageB.url)
        print("ошибки:", pageB.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,140))"""))
        pageB.screenshot(path=str(OUT / "s44_published.png"), full_page=True)
        ctxB.close()

        pageA.reload(wait_until="domcontentloaded")
        pageA.wait_for_timeout(2500)
        after = pageA.evaluate("""() => {const t=(document.querySelector('main')
            ||document.body).innerText; const m=t.match(/(\\d+)\\s*ОБЪЯВЛЕНИ/i);
            return m?m[1]:null;}""")
        print("счётчик после:", after)
        print("ВЕРДИКТ #99:", "счётчик обновился" if (before and after
              and int(after) > int(before)) else "счётчик НЕ обновился")
        pageA.screenshot(path=str(OUT / "s44_admin_counter.png"), full_page=True)
        ctxA.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
