#!/usr/bin/env python3
"""Проба 19: #224 (заказ 41 в окне возврата), #126 (аккаунт модератора),
#108 (возврат цены при смене типа туда-обратно)."""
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


def fresh_login(browser, cfg, who):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.set_default_timeout(15000)
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("#email", cfg["accounts"][who]["login"])
    page.fill("#password", cfg["accounts"][who]["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2500)
    ok = page.locator("#email").count() == 0
    return ctx, page, ok


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ---------- #224: заказ 41 (оплачен 18.11, окно возврата 14 дней) ----------
        print("=== #224 заказ 41 как masha (покупатель) ===")
        ctx, page, ok = fresh_login(browser, cfg, "seller")
        print("вход masha:", ok)
        page.goto("https://kupi.ktsf.ru/order.php?id=41", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate("""() => ({
            text:(document.querySelector('main')||document.body).innerText.slice(0,1200),
            buttons:[...document.querySelectorAll('button,a')].map(b=>({
                t:(b.innerText||'').trim().slice(0,45), cls:(b.className||'').toString().slice(0,30),
                href:b.getAttribute('href'), vis:!!b.getBoundingClientRect().width}))
                .filter(b=>b.vis && b.t)
        })"""))
        page.screenshot(path=str(OUT / "p19_order41.png"), full_page=True)
        ctx.close()

        # ---------- #126/#85: проба модераторских/админских демо-учёток ----------
        print("\n=== проба демо-учёток ===")
        for who in ("moderator", "admin"):
            for login in (f"{who}@kroha.test", f"{who}@kroha.ru"):
                try:
                    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
                    page = ctx.new_page()
                    page.set_default_timeout(8000)
                    page.goto(cfg["login_url"], wait_until="domcontentloaded")
                    page.wait_for_timeout(1200)
                    page.fill("#email", login)
                    page.fill("#password", "demo")
                    page.click("form.form-auth:has(#email) button[type='submit']")
                    page.wait_for_timeout(2000)
                    logged = page.locator("#email").count() == 0
                    print(f"  {login}/demo -> {'OK' if logged else 'нет'}")
                    if logged:
                        page.goto("https://kupi.ktsf.ru/account.php?tab=notifications",
                                  wait_until="domcontentloaded")
                        page.wait_for_timeout(1800)
                        print("    'отзыв о площадке отклонён':", page.evaluate(
                            """() => [...document.querySelectorAll('main a')]
                            .filter(a=>/отзыв о площадке.*отклон|отклон.*отзыв о площадке/i.test(a.innerText))
                            .map(a=>({t:a.innerText.trim().slice(0,120), h:a.getAttribute('href')}))"""))
                    ctx.close()
                except Exception as e:
                    print(f"  {login} err {str(e)[:100]}")

        # ---------- #108: цена при переключении туда-обратно ----------
        print("\n=== #108 цена: объявление -> аукцион -> объявление ===")
        ctx, page, ok = fresh_login(browser, cfg, "authorized")
        print("вход anna:", ok)
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.click("a.nav-cta")
        page.wait_for_timeout(1000)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(2000)
        page.fill("#title", "Тестовый лот ретест 108")
        page.fill("#description", "Описание тестового лота для проверки дефекта 108")
        page.fill("#price", "1000")
        page.fill("#city", "Санкт-Петербург")
        before = page.evaluate("""() => { const g=s=>{const e=document.querySelector(s);return e?e.value:null;};
            return {price:g('#price'), city:g('#city'), title:g('#title')}; }""")
        print("до:", before)

        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Аукцион')")
        page.wait_for_timeout(1200)
        mid = page.evaluate("""() => ({warnings:[...document.querySelectorAll(
                '[class*=warn],[class*=alert],[role=alert],[class*=notice]')]
                .filter(e=>e.getBoundingClientRect().width).map(e=>e.innerText.trim().slice(0,150)),
            start_price:(document.querySelector('#start_price')||{}).value,
            bin_price:(document.querySelector('#bin_price')||{}).value})""")
        print("в аукционе:", mid)

        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1200)
        back = page.evaluate("""() => { const g=s=>{const e=document.querySelector(s);return e?e.value:null;};
            return {price:g('#price'), city:g('#city'), title:g('#title'),
                    desc:g('#description'),
                    warnings:[...document.querySelectorAll(
                        '[class*=warn],[class*=alert],[role=alert],[class*=notice]')]
                    .filter(e=>e.getBoundingClientRect().width).map(e=>e.innerText.trim().slice(0,150))}; }""")
        print("назад в объявлении:", back)
        page.screenshot(path=str(OUT / "p19_108_back.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
