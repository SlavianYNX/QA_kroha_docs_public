#!/usr/bin/env python3
"""Проба 24: точный статус входа anna/masha на новом стенде + полный список пользователей."""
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

        # --- вход anna: точный результат ---
        print("=== вход anna@kroha.test / demo ===")
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.fill("#email", "anna@kroha.test")
        page.fill("#password", "demo")
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2500)
        print("URL:", page.url, "| поле email есть:", page.locator("#email").count() > 0)
        errs = page.locator(".form-error, .field-error, [role=alert], .error, .kr-alert")
        print("ошибки:", [errs.nth(i).inner_text().strip()[:100]
                          for i in range(min(errs.count(), 3))])

        # --- полный список пользователей в админке ---
        print("\n=== admin: пользователи (все) ===")
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.fill("#email", cfg["accounts"]["admin"]["login"])
        page.fill("#password", cfg["accounts"]["admin"]["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2200)
        page.goto("https://cu890693.tw1.ru/admin.php?tab=users",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        # карточки пользователей
        print(page.evaluate("""() => {
            const out=[];
            document.querySelectorAll('main a, main .user-card, main li, main tr')
                .forEach(el=>{
                    const t=el.innerText.replace(/\\n+/g,' | ').trim();
                    if(/@/.test(t) && t.length<300) out.push(t.slice(0,200));
                });
            return [...new Set(out)];
        }"""))
        # есть ли пагинация/показать ещё
        print("кнопки:", page.evaluate("""() => [...document.querySelectorAll('main button, main a')]
            .map(b=>b.innerText.trim()).filter(t=>t && /ещё|показать|все|далее|→/.test(t))"""))
        page.screenshot(path=str(OUT / "s24_users.png"), full_page=True)

        # --- публичные профили: перебор id 1..8 ---
        print("\n=== публичные профили ===")
        for i in range(1, 9):
            r = page.goto(f"https://cu890693.tw1.ru/profile.php?id={i}",
                          wait_until="domcontentloaded")
            page.wait_for_timeout(900)
            h = (page.locator("h1,h2").first.inner_text()
                 if page.locator("h1,h2").count() else "")
            txt = (page.locator("main").inner_text()[:200].replace("\n", " | ")
                   if page.locator("main").count() else "")
            print(f"  id={i} status={r.status if r else '?'} h={h[:40]!r} :: {txt[:120]}")

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
