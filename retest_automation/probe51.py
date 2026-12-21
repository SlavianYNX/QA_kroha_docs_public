#!/usr/bin/env python3
"""Проба 51: #5 (email 320 — трассировка значения), #18 (инлайн-скрипты с паролем)."""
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

        # ===== #5: email разной длины, трассировка =====
        print("=== #5: email ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        def try_email(addr, label):
            page.goto(cfg["register_url"], wait_until="domcontentloaded")
            page.wait_for_timeout(1200)
            if page.locator("input[name=email]:visible").count() == 0:
                print(f"{label}: страница регистрации недоступна (автологин)")
                return
            html = page.evaluate("""() => {const e=document.querySelector(
                'form input[name=email]');
                return {type:e.type, maxlength:e.maxLength,
                        dataMax:e.getAttribute('data-text-maxlength'),
                        outer:e.outerHTML.slice(0,300)};}""")
            print(f"{label}: инпут={html}")
            page.fill("input[name=email]:visible", addr)
            v1 = page.evaluate("""() => {const e=document.querySelector(
                'form input[name=email]'); return {len:e.value.length,
                head:e.value.slice(0,20), tail:e.value.slice(-10)};}""")
            page.wait_for_timeout(800)
            v2 = page.evaluate("""() => document.querySelector(
                'form input[name=email]').value.length""")
            print(f"{label}: сразу после fill={v1}, через 0.8с={v2}")
            page.fill("input[name=name]:visible", "Тест Email")
            page.fill("input[name=city]:visible", "Москва")
            page.fill("input[name=password]:visible", "Retest123!")
            page.fill("input[name=password2]:visible", "Retest123!")
            if page.locator("input[name=agree]:visible").count():
                page.check("input[name=agree]:visible")
            v3 = page.evaluate("""() => document.querySelector(
                'form input[name=email]').value.length""")
            page.click("form:has(input[name=password2]) button[type='submit']")
            page.wait_for_timeout(2500)
            errs = page.evaluate("""() => [...document.querySelectorAll(
                    '.form-error,.field-error,[role=alert],.error,.kr-alert')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,120))""")
            ok = page.locator("input[name=email]:visible").count() == 0
            print(f"{label}: len перед submit={v3} | ошибки={errs} | "
                  f"зарегистрирован={ok} | URL={page.url}")
            page.screenshot(path=str(OUT / f"s51_{label}.png"), full_page=True)

        # 64 локальная + 255 домен = 320 (RFC 5321 максимум)
        addr320 = ("a" * 64) + "@" + ("b" * 249) + ".ru"  # домен 253? считаем:
        dom = ("b" * 250) + ".ru"  # 254
        addr320 = ("a" * 64) + "@" + dom  # 64+1+254=319
        try_email(addr320, "319")
        # 254 (общепринятый лимит): 64 + 1 + 189
        addr254 = ("c" * 64) + "@" + ("d" * 188) + ".ru"  # 64+1+189=254
        try_email(addr254, "254")
        # 255: на 1 больше лимита
        addr255 = ("e" * 64) + "@" + ("f" * 189) + ".ru"  # 255
        try_email(addr255, "255")
        ctx.close()

        # ===== #18: инлайн-скрипты =====
        print("\n=== #18: все инлайн-скрипты страницы настроек ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        inline = page.evaluate("""() => [...document.scripts]
            .filter(s=>!s.src).map((s,i)=>({i, len:s.textContent.length,
                has:/парол|password|toggle|pw_/i.test(s.textContent),
                head:s.textContent.slice(0,120).replace(/\\s+/g,' ')}))""")
        for s in inline:
            print(s)
        # ищем обработчик по маркерам «парол» и «toggle» в инлайне
        hits = page.evaluate("""() => [...document.scripts]
            .filter(s=>!s.src && /парол|toggle|pw_/i.test(s.textContent))
            .map(s=>s.textContent.slice(0,1500))""")
        print("инлайн с паролем/toggle:", len(hits))
        for h in hits:
            print(h[:1200])
            print("-----")
        # реальный мышиный клик по кнопке
        btn = page.locator("button.pass-toggle-card")
        box = btn.first.bounding_box()
        if box:
            page.mouse.click(box["x"] + box["width"] / 2,
                             box["y"] + box["height"] / 2)
            page.wait_for_timeout(900)
        print("после мышиного клика раскрыто:",
              page.locator("#pw_current").is_visible(),
              "| aria:", btn.first.get_attribute("aria-expanded"))
        page.screenshot(path=str(OUT / "s51_settings.png"), full_page=True)
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
