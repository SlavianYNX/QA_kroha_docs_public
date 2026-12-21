#!/usr/bin/env python3
"""Проба 41: #14 (jfif отдельно, без мусорных файлов) и #15 (чистый черновик)."""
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


def open_form(page):
    page.goto(page.evaluate("() => location.origin") + "/index.php",
              wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    # если открылся черновик — начинаем заново
    restart = page.locator("button:has-text('Начать заново'), "
                           "a:has-text('Начать заново')")
    page.click("a.nav-cta")
    page.wait_for_timeout(800)
    page.click(".post-kind-card:has-text('Объявление')")
    page.wait_for_timeout(1600)
    if restart.count():
        try:
            restart.first.click(timeout=3000)
            page.wait_for_timeout(1200)
        except Exception:
            pass
    return page.locator("button:has-text('Начать заново')").count() > 0


def errors(page):
    return page.evaluate("""() => [...document.querySelectorAll(
            '.form-error,.field-error,[role=alert],.error,.kr-alert,'
            + '.upload-error,.photo-error,[class*=error]')]
        .filter(e=>e.getBoundingClientRect().width)
        .map(e=>e.innerText.trim().slice(0,140))""")


def main():
    cfg = load_config()
    jfif = OUT / "only.jfif"
    Image.new("RGB", (400, 300), (90, 140, 190)).save(jfif, "JPEG")
    png = OUT / "only.png"
    Image.new("RGB", (400, 300), (90, 190, 140)).save(png, "PNG")
    txt = OUT / "only.txt"
    txt.write_text("not an image", encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))

        # ===== #14: jfif отдельно =====
        print("\n=== #14a: только .jfif ===")
        had_draft = open_form(page)
        print("открыт из черновика:", had_draft)
        page.set_input_files("#photos", str(jfif))
        page.wait_for_timeout(2500)
        print("ошибки:", errors(page))
        print("превью/файлы:", page.evaluate("""() => [...document.querySelectorAll(
                '[class*=thumb],[class*=preview],[class*=file],[class*=photo]')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>(e.innerText||'').trim().slice(0,50)).filter(Boolean).slice(0,10)"""))
        print("input[type=file] value:", page.evaluate(
            "() => {const f=document.querySelector('#photos');"
            "return f&&f.files?f.files.length:0;}"))
        page.screenshot(path=str(OUT / "s41_jfif_only.png"), full_page=True)

        print("\n=== #14b: только .txt ===")
        page.goto(page.evaluate("() => location.origin") + "/index.php",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        page.set_input_files("#photos", str(txt))
        page.wait_for_timeout(2500)
        print("ошибки:", errors(page))
        page.screenshot(path=str(OUT / "s41_txt_only.png"), full_page=True)

        print("\n=== #14c: только .png (негативный контроль) ===")
        page.goto(page.evaluate("() => location.origin") + "/index.php",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        page.set_input_files("#photos", str(png))
        page.wait_for_timeout(2500)
        print("ошибки:", errors(page))

        # ===== #15: чистый черновик =====
        print("\n=== #15: чистое сохранение черновика ===")
        page.goto(page.evaluate("() => location.origin") + "/index.php",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1000)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        if page.locator("button:has-text('Начать заново')").count():
            page.locator("button:has-text('Начать заново')").first.click()
            page.wait_for_timeout(1200)
        page.fill("#title", "Черновик ретест 15")
        page.fill("#description", "Описание для проверки сохранения черновика.")
        page.fill("#price", "700")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        print("ошибки до сохранения:", errors(page))
        page.click("button:has-text('Сохранить черновик')")
        page.wait_for_timeout(3000)
        print("URL после сохранения:", page.url)
        print("сообщения:", errors(page))
        print("общие сообщения:", page.evaluate("""() => [...document.querySelectorAll(
                '[class*=notice],[class*=message],[role=status],[class*=toast]')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>e.innerText.trim().slice(0,160))"""))
        page.screenshot(path=str(OUT / "s41_draft_saved.png"), full_page=True)

        page.goto(cfg["account_url"] + "?tab=drafts", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("Черновики:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,700).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s41_drafts.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
