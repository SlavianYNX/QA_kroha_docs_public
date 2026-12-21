#!/usr/bin/env python3
"""Проба 13: авторизованные разделы — размещение лота, кабинет, уведомления, покупки."""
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


def dump_forms(page):
    return page.evaluate("""() => ({
        forms: [...document.querySelectorAll('form')].map(f=>({
            action:f.getAttribute('action'), method:f.method, id:f.id, cls:f.className,
            fields:[...f.querySelectorAll('input,textarea,select,button')].map(i=>({
                tag:i.tagName.toLowerCase(), type:i.type||'', name:i.name||'', id:i.id,
                ph:i.placeholder||'', text:(i.innerText||'').trim().slice(0,30),
                vis:!!i.getBoundingClientRect().width}))})),
        h1: (document.querySelector('h1,h2')||{}).innerText || '',
        nav: [...document.querySelectorAll('header a, .nav-user a, .nav-user button')]
             .filter(a=>a.getBoundingClientRect().width)
             .map(a=>({t:(a.innerText||'').trim().slice(0,25),
                       h:a.getAttribute('href'), cls:(a.className||'').toString().slice(0,30)}))
    })""")


def main():
    cfg = load_config()
    acc = cfg["accounts"]["authorized"]

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=cfg.get("browser_executable"),
        )
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)

        # --- вход на login.php ---
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.fill("#email", acc["login"])
        page.fill("#password", acc["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2500)
        print("URL после входа:", page.url)
        print("шапка:", page.evaluate("""() => {
            const a=document.querySelector('a.nav-auth');
            const u=document.querySelector('.nav-user');
            return {auth: a?a.innerText.trim():null,
                    user: u?u.innerText.trim().slice(0,60):null};
        }"""))

        # --- «Разместить» ---
        print("\n=== Разместить (форма лота, #108) ===")
        page.click("a.nav-cta")
        page.wait_for_timeout(2500)
        print("URL:", page.url)
        d = dump_forms(page)
        print("заголовок:", d["h1"])
        for f in d["forms"]:
            print(" форма:", f["action"], f["method"], f["id"], f["cls"])
            for fl in f["fields"]:
                if fl["vis"]:
                    print("    ", fl)
        page.screenshot(path=str(OUT / "p13_post.png"), full_page=True)

        # --- кабинет ---
        print("\n=== Кабинет ===")
        nav = dump_forms(page)["nav"]
        print("навигация:", nav)
        for l in nav:
            if any(k in (l["t"] or "").lower() for k in
                   ("кабинет", "профил", "мои", "уведомлен")):
                page.click(f"a[href='{l['h']}'] >> nth=0")
                page.wait_for_timeout(2000)
                print(f"\n-- {l['t']} -> {page.url}")
                dd = dump_forms(page)
                print("заголовок:", dd["h1"])
                txt = page.locator("main").inner_text()[:600] if page.locator("main").count() else ""
                print("текст:", txt.replace("\n", " | ")[:600])
                page.screenshot(path=str(OUT / "p13_cabinet.png"), full_page=True)
                break

        # --- уведомления (прямые ссылки) ---
        print("\n=== Уведомления ===")
        for href in ("/notifications.php", "/index.php?notifications=1",
                     "/cabinet.php", "/profile.php?tab=notifications"):
            try:
                page.goto("https://kupi.ktsf.ru" + href, wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                h = (page.locator("h1,h2").first.inner_text()
                     if page.locator("h1,h2").count() else "")
                if "404" not in h and "Вход" != h.strip():
                    print(f"-- {href} OK, URL={page.url}, h1={h!r}")
                    print(page.locator("main").inner_text()[:500].replace("\n", " | "))
                    page.screenshot(path=str(OUT / "p13_notif.png"), full_page=True)
                    break
                else:
                    print(f"-- {href} -> {h!r}")
            except Exception as e:
                print(href, "err", str(e)[:100])

        # --- покупки / возврат ---
        print("\n=== Покупки ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        links = page.evaluate("""() => [...document.querySelectorAll('a')]
            .filter(a=>a.getBoundingClientRect().width)
            .map(a=>({t:(a.innerText||'').trim().slice(0,30), h:a.getAttribute('href')}))""")
        for l in links:
            if any(k in (l["t"] or "").lower() for k in
                   ("покуп", "продаж", "заказ", "кабинет", "объявлен", "лот")):
                print("  ", l)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
