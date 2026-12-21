#!/usr/bin/env python3
"""Проба 20: новый стенд cu890693.tw1.ru — админ, структура, #126/#224/#108."""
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


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        # --- главная ---
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("=== главная ===")
        print("title:", page.title())
        print(page.evaluate("""() => ({
            hero: !!document.querySelector('.hero'),
            heroArt: !!document.querySelector('.hero-art'),
            filtersToggle: !!document.querySelector('#filtersToggle'),
            cookie: !!document.querySelector('#cookieBannerAccept'),
            navAuth: (document.querySelector('a.nav-auth')||{}).innerText||null,
            navCta: (document.querySelector('a.nav-cta')||{}).innerText||null,
            demo: (document.body.innerText.match(/\\S+@\\S+\\s*\\/\\s*\\S+/g)||[]).slice(0,3)
        })"""))
        page.screenshot(path=str(OUT / "s20_home.png"), full_page=False)

        # --- вход админом ---
        print("\n=== вход admin ===")
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.fill("#email", cfg["accounts"]["admin"]["login"])
        page.fill("#password", cfg["accounts"]["admin"]["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2500)
        print("URL:", page.url, "| залогинен:", page.locator("#email").count() == 0)
        print("шапка:", page.evaluate("""() => {
            const a=document.querySelector('a.nav-auth');
            const u=document.querySelector('.nav-user');
            return {auth:a?a.innerText.trim():null, user:u?u.innerText.trim().slice(0,60):null};
        }"""))

        # --- админка ---
        print("\n=== /admin ===")
        for href in ("/admin", "/admin.php", "/admin/", "/staff.php"):
            try:
                r = page.goto("https://cu890693.tw1.ru" + href,
                              wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                h = (page.locator("h1,h2").first.inner_text()
                     if page.locator("h1,h2").count() else "")
                print(f"  {href} -> {r.status if r else '?'}, url={page.url}, h={h[:60]!r}")
                if r and r.status == 200 and "Вход" not in h and "Такой" not in h:
                    print("   текст:", page.locator("body").inner_text()[:400].replace("\n", " | "))
                    page.screenshot(path=str(OUT / "s20_admin.png"), full_page=True)
                    break
            except Exception as e:
                print(f"  {href} err {str(e)[:90]}")

        # --- уведомления (админ может видеть отзывы о площадке / модерацию) ---
        print("\n=== уведомления admin ===")
        page.goto("https://cu890693.tw1.ru/account.php?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("URL:", page.url)
        print("'отзыв о площадке':", page.evaluate("""() => [...document.querySelectorAll('main a, .notif a, main li a')]
            .filter(a=>/отзыв о площадке/i.test(a.innerText))
            .map(a=>({t:a.innerText.trim().slice(0,130), h:a.getAttribute('href')}))"""))
        print("'отклон':", page.evaluate("""() => [...document.querySelectorAll('main a, main li')]
            .filter(a=>/отклон/i.test(a.innerText) && a.children.length<5)
            .map(a=>({t:a.innerText.trim().slice(0,130), h:a.getAttribute('href')})).slice(0,8)"""))

        # --- покупки админа (для #224) / общий список заказов ---
        print("\n=== покупки admin ===")
        page.goto("https://cu890693.tw1.ru/account.php?tab=purchases",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        rows = page.evaluate("""() => [...document.querySelectorAll('a.order-row')]
            .map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,120), h:a.getAttribute('href')}))""")
        for r in rows:
            print("  ", r)
        # проверяем первый «Оплачен»
        for r in rows:
            if "Оплачен" in r["t"]:
                page.goto("https://cu890693.tw1.ru/" + r["h"],
                          wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                print("  детали", r["h"], page.evaluate("""() => ({
                    status:(document.querySelector('.badge')||{}).innerText||'',
                    buttons:[...document.querySelectorAll('button,a')]
                        .filter(b=>b.getBoundingClientRect().width)
                        .map(b=>b.innerText.trim()).filter(Boolean)})"""))
                page.screenshot(path=str(OUT / "s20_order.png"), full_page=True)
                break

        # --- админ: отзывы о площадке (модерация) ---
        print("\n=== админ: отзывы о площадке ===")
        for href in ("/admin?tab=sitereviews", "/admin.php?tab=sitereviews",
                     "/admin#sitereviews"):
            try:
                page.goto("https://cu890693.tw1.ru" + href,
                          wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                t = page.locator("body").inner_text()
                if "отзыв" in t.lower() and "Такой страницы" not in t:
                    print(f"  {href} OK:", t[:500].replace("\n", " | "))
                    page.screenshot(path=str(OUT / "s20_sitereviews.png"), full_page=True)
                    break
                else:
                    print(f"  {href} -> нет данных")
            except Exception as e:
                print(f"  {href} err {str(e)[:80]}")

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
