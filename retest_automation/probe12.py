#!/usr/bin/env python3
"""Проба 12: диагностика входа — ответ сервера, ошибки, куки, состояние шапки."""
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
        browser = p.chromium.launch(
            headless=True,
            executable_path=cfg.get("browser_executable"),
        )
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        responses = []
        page.on("response", lambda r: responses.append((r.status, r.request.method, r.url))
                if r.request.method in ("POST",) or "login" in r.url else None)

        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        print("=== формы на login.php ===")
        print(page.evaluate("""() => [...document.querySelectorAll('form')].map(f=>({
            action:f.getAttribute('action'), method:f.method, id:f.id, cls:f.className,
            fields:[...f.querySelectorAll('input,button')].map(i=>({
                tag:i.tagName.toLowerCase(), type:i.type||'', name:i.name||'', id:i.id,
                text:(i.innerText||'').trim().slice(0,25)}))}))"""))

        # --- попытка 1: как есть ---
        page.fill("#email", cfg["accounts"]["authorized"]["login"])
        page.fill("#password", cfg["accounts"]["authorized"]["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2500)
        print("URL после:", page.url)
        print("куки:", [(c["name"], c["value"][:20]) for c in ctx.cookies()])
        print("шапка:", page.evaluate("""() => {
            const a=document.querySelector('a.nav-auth');
            const u=document.querySelector('.nav-user, .avatar, [class*=nav-user]');
            return {auth: a? a.innerText.trim() : null, user: u? u.className : null};
        }"""))
        err = page.locator("[role='alert'], .form-error, .field-error, .error, "
                           ".auth-error, .kr-alert, .login-error, .form-message")
        print("ошибки на странице:", [err.nth(i).inner_text().strip()[:80]
                                      for i in range(min(err.count(), 5))])
        page.screenshot(path=str(OUT / "p12_login.png"), full_page=True)

        # --- попытка 2: через модалку на главной ---
        print("\n=== модалка входа на главной ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("до клика шапка:", page.evaluate(
            "() => {const a=document.querySelector('a.nav-auth'); return a?a.innerText.trim():null;}"))
        page.click("a.nav-auth")
        page.wait_for_timeout(800)
        page.fill("#login-email", cfg["accounts"]["authorized"]["login"])
        page.fill("#login-password", cfg["accounts"]["authorized"]["password"])
        page.click("#loginModal button[type='submit']")
        page.wait_for_timeout(2500)
        print("URL после:", page.url)
        print("куки:", [(c["name"], c["value"][:20]) for c in ctx.cookies()])
        print("шапка:", page.evaluate("""() => {
            const a=document.querySelector('a.nav-auth');
            const u=document.querySelector('.nav-user, .avatar, [class*=nav-user]');
            return {auth: a? a.innerText.trim() : null, user: u? u.className : null};
        }"""))
        err = page.locator("[role='alert'], .form-error, .field-error, .error, "
                           ".auth-error, .kr-alert, .login-error, .form-message")
        print("ошибки:", [err.nth(i).inner_text().strip()[:80]
                          for i in range(min(err.count(), 5))])
        page.screenshot(path=str(OUT / "p12_modal.png"), full_page=False)

        print("\n=== POST-запросы ===")
        for st, m, u in responses:
            print(" ", st, m, u)

        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
