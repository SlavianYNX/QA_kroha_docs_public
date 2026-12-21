#!/usr/bin/env python3
"""Проба 45: #18 (почему скрыт блок смены пароля), #99 (перехват POST публикации)."""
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

        # ===== #18 =====
        print("=== #18: почему скрыт блок смены пароля ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate("""() => {
            const inp=document.querySelector('#pw_current');
            const chain=[];
            let e=inp;
            while(e && e!==document.body){
                const cs=getComputedStyle(e);
                chain.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,50),
                            display:cs.display, vis:cs.visibility, h:Math.round(e.getBoundingClientRect().height)});
                e=e.parentElement;
            }
            const toggles=[...document.querySelectorAll('main *')]
                .filter(el=>el.children.length===0 && /Сменить пароль|Пароль/.test(el.innerText||''))
                .map(el=>({tag:el.tagName, cls:(el.className||'').toString().slice(0,50),
                           vis:!!el.getBoundingClientRect().width,
                           text:el.innerText.trim().slice(0,40)}));
            return {chain, toggles};
        }"""))
        # пробуем все элементы-переключатели
        for sel in ("main h3:has-text('Сменить пароль')",
                    "main h4:has-text('Сменить пароль')",
                    "main .acc-toggle:has-text('Пароль')",
                    "main [data-tab]:has-text('Пароль')",
                    "main button:has-text('Сменить пароль')"):
            loc = page.locator(sel)
            if loc.count():
                try:
                    loc.first.click(timeout=3000)
                    page.wait_for_timeout(600)
                    if page.locator("#pw_current").is_visible():
                        print("раскрыто кликом:", sel)
                        break
                except Exception:
                    pass
        print("видимость #pw_current:", page.locator("#pw_current").is_visible())
        # возможно, блок раскрывается при наведении/скролле — пробуем JS-проверку offsetParent
        print(page.evaluate("""() => {const i=document.querySelector('#pw_current');
            return {offsetParent: i.offsetParent?i.offsetParent.tagName+'.'+i.offsetParent.className:null,
                    rect: i.getBoundingClientRect().toJSON()};}"""))
        page.screenshot(path=str(OUT / "s45_settings.png"), full_page=True)

        if page.locator("#pw_current").is_visible():
            new_pass = "Retest456!"
            page.fill("#pw_current", USER["password"])
            page.fill("#pw_new", new_pass)
            page.fill("#pw_new2", new_pass)
            page.click("form.pass-card button[type=submit]")
            page.wait_for_timeout(3000)
            print("после смены URL:", page.url,
                  "| входа видна:", page.locator("#email, #login-email").count() > 0)
            ok = login(page, cfg, {"email": USER["email"], "password": new_pass})
            print("вход новым паролем:", ok)
            if ok:
                page.goto(cfg["account_url"] + "?tab=settings",
                          wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                if page.locator("#pw_current").is_visible():
                    page.fill("#pw_current", new_pass)
                    page.fill("#pw_new", USER["password"])
                    page.fill("#pw_new2", USER["password"])
                    page.click("form.pass-card button[type=submit]")
                    page.wait_for_timeout(2500)
                    print("пароль возвращён:", login(page, cfg, USER))
        ctx.close()

        # ===== #99 =====
        print("\n=== #99: перехват POST публикации ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        photo = OUT / "counter_photo4.jpg"
        Image.new("RGB", (400, 300), (110, 130, 170)).save(photo, "JPEG")

        posts = []
        page.on("response", lambda r: posts.append((r.request.method, r.status, r.url))
                if r.request.method == "POST" else None)
        page.on("console", lambda m: print("  console:", m.type, m.text[:150])
                if m.type in ("error", "warning") else None)

        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        if page.locator("button:has-text('Начать заново')").count():
            page.locator("button:has-text('Начать заново')").first.click()
            page.wait_for_timeout(1000)
        print("форма:", page.evaluate("""() => {const f=document.querySelector('form[action*=post], form.post-form, form:has(.post-submit)');
            return f?{action:f.getAttribute('action'), cls:f.className}:'нет формы';}"""))
        page.fill("#title", "Тест счётчика 99 четвёртый")
        page.fill("#description", "Объявление для проверки счётчика админки.")
        page.fill("#price", "450")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        if page.locator("#age_min").count():
            page.fill("#age_min", "0")
            page.fill("#age_max", "3")
        page.set_input_files("#photos", str(photo))
        page.wait_for_timeout(700)
        posts.clear()
        page.click("button.post-submit")
        page.wait_for_timeout(4000)
        print("POST-ответы:", posts)
        print("URL:", page.url)
        print("ошибки:", page.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,160))"""))
        print("текст модалки/страницы:", page.evaluate(
            "() => (document.querySelector('.post-modal, main')||document.body)"
            ".innerText.slice(0,500).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s45_publish.png"), full_page=True)

        # есть ли лот в «Мои объявления» / каталоге
        page.goto(cfg["account_url"] + "?tab=items", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("Мои объявления:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,700).replace(/\\n+/g,' | ')"))
        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
