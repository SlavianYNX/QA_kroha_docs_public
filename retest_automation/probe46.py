#!/usr/bin/env python3
"""Проба 46: #99 (инструментация публикации: форма кнопки, все запросы),
#18 (поиск переключателя блока пароля)."""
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

        # ===== #18: секция с блоком пароля =====
        print("=== #18: HTML секции настроек ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate("""() => {
            const form=document.querySelector('form.pass-card');
            const sec=form.closest('section');
            // что идёт перед формой в секции
            const prev=[]; let e=form.previousElementSibling;
            while(e){ prev.push(e.tagName+'.'+(e.className||'')+' :: '
                +(e.innerText||'').trim().slice(0,60)); e=e.previousElementSibling; }
            // все элементы с текстом «пароль»
            const all=[...document.querySelectorAll('main *')]
                .filter(el=>/парол/i.test(el.innerText||'') && el.innerText.length<60)
                .map(el=>({tag:el.tagName, cls:(el.className||'').toString().slice(0,40),
                           vis:!!el.getBoundingClientRect().width,
                           t:el.innerText.trim().slice(0,50)}));
            return {secHTML: sec.outerHTML.slice(0,1200), prev, all};
        }"""))
        # переключатель найден: button.pass-toggle-card
        page.locator("button.pass-toggle-card").first.click()
        page.wait_for_timeout(800)
        print("видимость после pass-toggle-card:",
              page.locator("#pw_current").is_visible())
        if page.locator("#pw_current").is_visible():
            new_pass = "Retest456!"
            page.fill("#pw_current", USER["password"])
            page.fill("#pw_new", new_pass)
            page.fill("#pw_new2", new_pass)
            page.click("form.pass-card button[type=submit]")
            page.wait_for_timeout(3000)
            print("после смены URL:", page.url,
                  "| видна форма входа:", page.locator("#email, #login-email").count() > 0,
                  "| nav-user:", page.locator(".nav-user").count())
            print("сообщения:", page.evaluate("""() => [...document.querySelectorAll(
                    '[class*=flash],[class*=alert],[role=alert],[class*=notice],'
                    + '[class*=message],[class*=success]')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,160))"""))
            page.screenshot(path=str(OUT / "s46_pw_changed.png"), full_page=True)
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
        else:
            print("форма пароля не раскрылась")
        page.screenshot(path=str(OUT / "s46_settings.png"), full_page=True)
        ctx.close()

        # ===== #99: инструментация =====
        print("\n=== #99: публикация с инструментацией ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        photo = OUT / "counter_photo5.jpg"
        Image.new("RGB", (400, 300), (170, 130, 150)).save(photo, "JPEG")

        reqs = []
        page.on("request", lambda r: reqs.append((r.method, r.url))
                if r.resource_type in ("xhr", "fetch", "document") else None)

        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        # НЕ нажимаем «Начать заново» — проверяем поведение как есть
        print("черновик-баннер:", page.evaluate("""() => [...document.querySelectorAll(
                '[class*=draft],[class*=notice]')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,120))"""))
        info = page.evaluate("""() => {
            const b=document.querySelector('button.post-submit');
            return {inForm: !!(b&&b.form),
                    formAction: b&&b.form?b.form.getAttribute('action'):null,
                    formMethod: b&&b.form?b.form.getAttribute('method'):null,
                    formCls: b&&b.form?b.form.className:null,
                    btnDisabled: b?b.disabled:null};}""")
        print("кнопка «Опубликовать»:", info)

        page.fill("#title", "Тест счётчика 99 пятый")
        page.fill("#description", "Объявление для проверки счётчика админки.")
        page.fill("#price", "450")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        if page.locator("#age_min").count():
            page.fill("#age_min", "0")
            page.fill("#age_max", "3")
        page.set_input_files("#photos", str(photo))
        page.wait_for_timeout(700)
        print("валидация формы:", page.evaluate("""() => {const f=document.querySelector(
                'button.post-submit').form;
            return {valid:f?f.checkValidity():null,
                    invalid:[...f.querySelectorAll(':invalid')]
                        .map(e=>e.name||e.id||e.tagName).slice(0,10)};}"""))
        reqs.clear()
        page.click("button.post-submit")
        page.wait_for_timeout(4500)
        print("запросы:", reqs)
        print("URL:", page.url)
        print("ошибки:", page.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,160))"""))
        page.screenshot(path=str(OUT / "s46_publish.png"), full_page=True)

        # ищем лот в каталоге
        page.goto(cfg["catalog_url"] + "&q=" + "счётчика",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("поиск лота:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,400).replace(/\\n+/g,' | ')"))
        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
