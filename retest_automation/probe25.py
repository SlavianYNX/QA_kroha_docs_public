#!/usr/bin/env python3
"""Проба 25: новый стенд — регистрация участника + проверка #108 (смена типа лота)."""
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


NEW_USER = {"name": "Тест Ретест", "email": "retest2026@kroha.test",
            "city": "Москва", "password": "Retest123!"}


def login(page, cfg, email, password):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2200)
    return page.locator("#email").count() == 0


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        # --- уже залогинены? пробуем вход ---
        logged = login(page, cfg, NEW_USER["email"], NEW_USER["password"])
        print("вход существующего retest-аккаунта:", logged)

        if not logged:
            print("\n=== регистрация ===")
            page.goto(cfg["register_url"], wait_until="domcontentloaded")
            page.wait_for_timeout(1800)
            print("поля:", page.evaluate("""() => [...document.querySelectorAll(
                    'input,textarea,select')].filter(e=>e.getBoundingClientRect().width)
                    .map(e=>({id:e.id, name:e.name, type:e.type||e.tagName}))"""))
            page.fill("form#registerForm input[name=name], input[name=name]:visible",
                      NEW_USER["name"], timeout=8000)
            page.fill("input[name=email]:visible", NEW_USER["email"], timeout=8000)
            if page.locator("input[name=city]:visible").count():
                page.fill("input[name=city]:visible", NEW_USER["city"])
            page.fill("input[name=password]:visible", NEW_USER["password"], timeout=8000)
            page.fill("input[name=password2]:visible", NEW_USER["password"], timeout=8000)
            if page.locator("input[name=agree]:visible").count():
                page.check("input[name=agree]:visible")
            page.click("form:has(input[name=password2]) button[type='submit']")
            page.wait_for_timeout(3000)
            print("URL после регистрации:", page.url)
            errs = page.locator(".form-error, .field-error, [role=alert], .error")
            print("ошибки:", [errs.nth(i).inner_text().strip()[:100]
                              for i in range(min(errs.count(), 3))])
            page.screenshot(path=str(OUT / "s25_register.png"), full_page=True)
            logged = page.locator("input[name=email]:visible").count() == 0
            print("авто-вход после регистрации:", logged)

        if not logged:
            logged = login(page, cfg, NEW_USER["email"], NEW_USER["password"])
            print("повторный вход:", logged)
        if not logged:
            print("НЕ УДАЛОСЬ ВОЙТИ — стоп")
            ctx.close()
            browser.close()
            return 1

        # ---------- #108 ----------
        print("\n=== #108: форма лота, смена типа ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.click("a.nav-cta")
        page.wait_for_timeout(1000)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(2000)
        print("URL:", page.url)

        page.fill("#title", "Тестовый лот ретест 108")
        page.fill("#description", "Описание тестового лота для проверки дефекта 108")
        page.fill("#price", "1000")
        if page.locator("#city").count():
            page.fill("#city", "Москва")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        page.fill("#age_min", "0")
        page.fill("#age_max", "3")
        before = page.evaluate("""() => { const g=s=>{const e=document.querySelector(s);return e?e.value:null;};
            return {title:g('#title'), desc:g('#description'), price:g('#price'),
                    city:g('#city'), cat:g('#category'), cond:g('#condition_label'),
                    age_min:g('#age_min'), age_max:g('#age_max')}; }""")
        print("до:", before)

        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / "s25_kinds.png"), full_page=True)
        page.click(".post-kind-card:has-text('Аукцион')")
        page.wait_for_timeout(1500)
        mid = page.evaluate("""() => ({url:location.href,
            fields:[...document.querySelectorAll('input,textarea,select')]
                .filter(e=>e.getBoundingClientRect().width && e.type!=='hidden')
                .map(e=>({name:e.name, id:e.id, val:(e.value||'').slice(0,50)})),
            warnings:[...document.querySelectorAll('[class*=warn],[class*=alert],'
                + '[role=alert],[class*=notice]')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,180))})""")
        print("в аукционе warnings:", mid["warnings"])
        print("поля:", [(f["name"], f["val"]) for f in mid["fields"]
                        if f["name"] not in ("q", "csrf", "hp_field")])
        page.screenshot(path=str(OUT / "s25_auction.png"), full_page=True)

        # обратно в объявление
        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        back = page.evaluate("""() => { const g=s=>{const e=document.querySelector(s);return e?e.value:null;};
            return {title:g('#title'), desc:g('#description'), price:g('#price'),
                    city:g('#city'), cat:g('#category'), age_min:g('#age_min'),
                    age_max:g('#age_max'),
                    warnings:[...document.querySelectorAll('[class*=warn],[class*=alert],'
                        + '[role=alert],[class*=notice]')]
                        .filter(e=>e.getBoundingClientRect().width)
                        .map(e=>e.innerText.trim().slice(0,180))}; }""")
        print("назад в объявлении:", back)
        page.screenshot(path=str(OUT / "s25_back.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
