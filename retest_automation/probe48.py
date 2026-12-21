#!/usr/bin/env python3
"""Проба 48: NA — #204 (404 uploads), #18 (переключатель пароля), #52 (автофокус),
#5 (email 320), #7/#8 (список городов), #85 (модерация)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

USER = {"email": "retest2026@kroha.test", "password": "Retest123!"}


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

        # ===== #204: 404 в /uploads/ =====
        print("=== #204: битые фото в /uploads/ ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        bad = []
        page.on("response", lambda r: bad.append((r.status, r.url))
                if r.status >= 400 and "/uploads/" in r.url else None)
        urls = [cfg["base_url"], cfg["catalog_url"]]
        for href in page.evaluate(
                "() => []") or []:
            pass
        for url in urls:
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(2500)
        links = page.evaluate("""() => [...new Set([...document.querySelectorAll(
                'a[href*="item/"]')].map(a=>a.getAttribute('href')))].slice(0,8)""")
        print("карточек для обхода:", len(links))
        for href in links:
            page.goto(page.evaluate("() => location.origin") + "/" + href,
                      wait_until="domcontentloaded")
            page.wait_for_timeout(1200)
        # профиль пользователя
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        uniq = sorted(set(bad))
        print("404-ответов /uploads/:", len(uniq))
        for s, u in uniq[:15]:
            print("   ", s, u)
        broken = page.evaluate("""() => [...document.querySelectorAll('img')]
            .filter(i=>i.complete && i.naturalWidth===0)
            .map(i=>i.src)""")
        page.screenshot(path=str(OUT / "s48_404.png"), full_page=True)
        ctx.close()

        # ===== #18/#52: блок «Сменить пароль» =====
        print("\n=== #18/#52: блок смены пароля ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        errs = []
        failed = []
        page.on("console", lambda m: errs.append(m.text[:200])
                if m.type == "error" else None)
        page.on("requestfailed", lambda r: failed.append(r.url))
        page.on("response", lambda r: failed.append(f"{r.status} {r.url}")
                if r.status >= 400 else None)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("ошибки консоли:", errs)
        print("упавшие запросы:", [u for u in failed if "account" in u or "js" in u][:10])
        print("кнопка HTML:", page.evaluate(
            "() => (document.querySelector('button.pass-toggle-card')||{}).outerHTML"))
        print("кнопка родитель:", page.evaluate("""() => {const b=document.querySelector(
            'button.pass-toggle-card'); return b?b.parentElement.outerHTML.slice(0,500):null;}"""))
        # пробуем раскрыть все возможные способы
        opened = False
        for action in ("click", "dispatch", "enter"):
            b = page.locator("button.pass-toggle-card").first
            try:
                if action == "click":
                    b.click(timeout=3000)
                elif action == "dispatch":
                    page.evaluate("""() => {const b=document.querySelector(
                        'button.pass-toggle-card');
                        b.dispatchEvent(new MouseEvent('click',{bubbles:true}));}""")
                else:
                    b.focus()
                    page.keyboard.press("Enter")
                page.wait_for_timeout(600)
            except Exception as e:
                print(f"{action}: {str(e)[:80]}")
            if page.locator("#pw_current").is_visible():
                opened = True
                print(f"раскрыто через: {action}")
                break
        print("форма раскрыта:", opened)
        # атрибуты полей (#52 — автофокус)
        print("поля:", page.evaluate("""() => [...document.querySelectorAll(
                'form.pass-card input')].map(e=>({id:e.id, af:e.hasAttribute('autofocus'),
                autocomplete:e.autocomplete, display:getComputedStyle(e).display}))"""))
        page.screenshot(path=str(OUT / "s48_settings.png"), full_page=True)
        ctx.close()

        # ===== #5: email 320 символов при регистрации =====
        print("\n=== #5: email максимальной длины (320) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["register_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        local = "a" * 64
        domain = ("b" * 251) + ".ru"  # 255 символов домена
        email320 = local + "@" + domain
        print("длина email:", len(email320))
        print("maxlength email:", page.evaluate(
            "() => {const e=document.querySelector('input[name=email]');"
            "return e?e.maxLength:null;}"))
        page.fill("input[name=name]:visible", "Тест Email 5")
        page.fill("input[name=email]:visible", email320)
        page.fill("input[name=city]:visible", "Москва")
        page.fill("input[name=password]:visible", "Retest123!")
        page.fill("input[name=password2]:visible", "Retest123!")
        if page.locator("input[name=agree]:visible").count():
            page.check("input[name=agree]:visible")
        page.click("form:has(input[name=password2]) button[type='submit']")
        page.wait_for_timeout(3000)
        print("ошибки:", page.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,140))"""))
        print("регистрация прошла:",
              page.locator("input[name=email]:visible").count() == 0)
        page.screenshot(path=str(OUT / "s48_email320.png"), full_page=True)
        ctx.close()

        # ===== #7/#8: список городов =====
        print("\n=== #7/#8: город в регистрации и в форме лота ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["register_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.fill("input[name=city]:visible", "А")
        page.wait_for_timeout(1200)
        print("подсказки (регистрация):", page.evaluate("""() => {
            const sels=[...document.querySelectorAll('[class*=suggest],[class*=autocomplete],'
                +'[class*=dropdown],[class*=hints],datalist option,[role=listbox]')]
                .filter(e=>e.getBoundingClientRect().width || e.tagName==='OPTION');
            return sels.slice(0,40).map(e=>(e.innerText||e.value||'').trim().slice(0,40))
                .filter(Boolean);}"""))
        ctx.close()

        # ===== #85: модерация =====
        print("\n=== #85: публикация сразу видна? ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["catalog_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        text = page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,600).replace(/\\n+/g,' | ')")
        print("каталог:", text)
        print("счётчик 99-й лот в каталоге:", "счётчика" in text.lower())
        page.screenshot(path=str(OUT / "s48_catalog.png"), full_page=True)
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
