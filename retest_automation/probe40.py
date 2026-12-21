#!/usr/bin/env python3
"""Проба 40: перепроверка NA — #4/#169 (латиница в имени/городе), #10 (5000 знаков),
#14 (jfif), #15 (черновик)."""
import sys
from pathlib import Path

import yaml
from PIL import Image
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

USER = {"name": "Тест Ретест", "email": "retest2026@kroha.test",
        "password": "Retest123!"}
LATIN = {"name": "John Smith", "city": "Moscow",
         "email": "latin.retest2026@kroha.test", "password": "Retest123!"}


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


def open_lot_form(page, kind="Объявление"):
    page.goto(page.context.pages[0].url.split("?")[0]
              if False else page.evaluate("() => location.origin") + "/index.php",
              wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    page.click("a.nav-cta")
    page.wait_for_timeout(800)
    page.click(f".post-kind-card:has-text('{kind}')")
    page.wait_for_timeout(1600)


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ===== #4/#169: латиница в имени и городе при регистрации =====
        print("=== #4/#169: регистрация с латиницей ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["register_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.fill("input[name=name]:visible", LATIN["name"], timeout=8000)
        page.fill("input[name=email]:visible", LATIN["email"], timeout=8000)
        page.fill("input[name=city]:visible", LATIN["city"], timeout=8000)
        page.fill("input[name=password]:visible", LATIN["password"], timeout=8000)
        page.fill("input[name=password2]:visible", LATIN["password"], timeout=8000)
        if page.locator("input[name=agree]:visible").count():
            page.check("input[name=agree]:visible")
        page.click("form:has(input[name=password2]) button[type='submit']")
        page.wait_for_timeout(3000)
        errs = page.evaluate("""() => [...document.querySelectorAll(
                '.form-error,.field-error,[role=alert],.error,.kr-alert')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,140))""")
        print("URL:", page.url)
        print("ошибки валидации:", errs)
        registered = page.locator("input[name=email]:visible").count() == 0
        print("регистрация прошла:", registered)
        page.screenshot(path=str(OUT / "s40_latin_register.png"), full_page=True)
        # если прошла — латиница принимается
        ctx.close()

        # ===== #10, #14, #15: форма лота =====
        print("\n=== вход участника ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        open_lot_form(page)

        # --- #10: лимит описания ---
        print("\n=== #10: лимит поля «Описание» ===")
        print("maxlength у #description:",
              page.get_attribute("#description", "maxlength"))
        page.fill("#title", "Тест лимита описания 10")
        text5000 = ("Описание лота. " * 400)[:5000]
        page.fill("#description", text5000)
        page.wait_for_timeout(500)
        real_len = len(page.input_value("#description"))
        print(f"введено 5000, в поле осталось: {real_len}")
        # добиваем до 5000 вручную (если поле обрезает — узнаем предел)
        page.fill("#description", "")
        page.type("#description", "А" * 5000, delay=0)
        page.wait_for_timeout(500)
        typed_len = len(page.input_value("#description"))
        print(f"набрано 5000 подряд, в поле: {typed_len}")
        print("счётчик под полем:", page.evaluate("""() => [...document.querySelectorAll(
                '*')].filter(e=>e.children.length===0 && /символ|осталось|\\d+\\s*\\/\\s*\\d+/
                .test(e.innerText||'') && e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,80))"""))
        page.screenshot(path=str(OUT / "s40_desc_limit.png"), full_page=True)

        # --- #14: jfif / другие форматы ---
        print("\n=== #14: форматы файлов ===")
        jfif = OUT / "test_photo.jfif"
        Image.new("RGB", (400, 300), (90, 140, 190)).save(jfif, "JPEG")
        gif = OUT / "test_photo.gif"
        Image.new("RGB", (400, 300), (190, 140, 90)).save(gif, "GIF")
        txt = OUT / "test_photo.txt"
        txt.write_text("not an image", encoding="utf-8")

        def upload(path):
            page.set_input_files("#photos", str(path))
            page.wait_for_timeout(2500)
            return page.evaluate("""() => [...document.querySelectorAll(
                    '.form-error,.field-error,[role=alert],.error,.kr-alert,'
                    + '.upload-error,.photo-error')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,140))""")

        print(".jfif ->", upload(jfif))
        print("файлы после jfif:", page.evaluate("""() => [...document.querySelectorAll(
                '.photo-thumb,.uploaded-file,[class*=file-name],[class*=preview]')]
            .map(e=>e.innerText.trim().slice(0,60)).filter(Boolean)"""))
        page.screenshot(path=str(OUT / "s40_jfif.png"), full_page=True)
        print(".gif  ->", upload(gif))
        page.screenshot(path=str(OUT / "s40_gif.png"), full_page=True)
        print(".txt  ->", upload(txt))
        page.screenshot(path=str(OUT / "s40_txt.png"), full_page=True)

        # --- #15: черновик ---
        print("\n=== #15: «Сохранить черновик» ===")
        # очищаем фото, заполняем валидно
        page.fill("#title", "Тест черновика 15")
        page.fill("#description", "Описание для проверки сохранения черновика.")
        page.fill("#price", "700")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        draft_btn = page.locator(
            "button:has-text('Сохранить черновик'), "
            "button:has-text('черновик'), a:has-text('Сохранить черновик')")
        print("кнопок черновика:", draft_btn.count(),
              [draft_btn.nth(i).inner_text().strip()[:40]
               for i in range(draft_btn.count())])
        if draft_btn.count():
            draft_btn.first.click()
            page.wait_for_timeout(3000)
            print("сообщение:", page.evaluate("""() => [...document.querySelectorAll(
                    '[class*=notice],[class*=alert],[role=alert],[class*=message],'
                    + '.form-error,.kr-alert,.toast')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,160))"""))
            print("URL:", page.url)
            page.screenshot(path=str(OUT / "s40_draft.png"), full_page=True)
            # кабинет → Черновики
            page.goto(cfg["account_url"] + "?tab=drafts",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            print("Черновики:", page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,600).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s40_drafts_tab.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
