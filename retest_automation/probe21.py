#!/usr/bin/env python3
"""Проба 21: новый стенд — аккаунты anna/masha, заказы (#224), отзыв о площадке (#126)."""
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


def try_login(page, cfg, who):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    acc = cfg["accounts"][who]
    page.fill("#email", acc["login"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2200)
    return page.locator("#email").count() == 0


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        for who in ("authorized", "seller"):
            print(f"\n########## {who} ({cfg['accounts'][who]['login']}) ##########")
            ctx = browser.new_context(viewport={"width": 1280, "height": 900})
            page = ctx.new_page()
            page.set_default_timeout(15000)
            ok = try_login(page, cfg, who)
            print("вход:", ok)
            if not ok:
                ctx.close()
                continue

            print("-- покупки:")
            page.goto(cfg["account_url"] + "?tab=purchases",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            rows = page.evaluate("""() => [...document.querySelectorAll('a.order-row')]
                .map(a=>({t:a.innerText.replace(/\\n/g,' | ').slice(0,120),
                          h:a.getAttribute('href')}))""")
            for r in rows:
                print("   ", r)
            # первый заказ со статусом «Оплачен» — проверяем кнопку возврата
            for r in rows:
                if "Оплачен" in r["t"]:
                    page.goto("https://cu890693.tw1.ru/" + r["h"],
                              wait_until="domcontentloaded")
                    page.wait_for_timeout(1500)
                    print("   детали:", r["h"], page.evaluate("""() => ({
                        status:(document.querySelector('.badge, .status')||{}).innerText||'',
                        buttons:[...document.querySelectorAll('button,a')]
                            .filter(b=>b.getBoundingClientRect().width)
                            .map(b=>b.innerText.trim()).filter(Boolean).slice(0,20)})"""))
                    page.screenshot(path=str(OUT / f"s21_order_{who}.png"),
                                    full_page=True)
                    break

            print("-- уведомления (отзыв о площадке / отклон):")
            page.goto(cfg["account_url"] + "?tab=notifications",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            print("   'отзыв о площадке':", page.evaluate("""() => [...document.querySelectorAll('main a')]
                .filter(a=>/отзыв о площадке/i.test(a.innerText))
                .map(a=>({t:a.innerText.trim().slice(0,130), h:a.getAttribute('href')}))"""))
            print("   'отклон':", page.evaluate("""() => [...document.querySelectorAll('main a')]
                .filter(a=>/отклон/i.test(a.innerText))
                .map(a=>({t:a.innerText.trim().slice(0,130), h:a.getAttribute('href')}))"""))

            print("-- вкладка Отзывы / О площадке:")
            page.goto(cfg["account_url"] + "?tab=reviews",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(1800)
            print("   ", page.evaluate("""() => {
                const m=document.querySelector('main')||document.body;
                return m.innerText.slice(0,700).replace(/\\n+/g,' | ');
            }"""))
            ctx.close()

        # ---- админ: отзывы о сайте + пользователи ----
        print("\n########## admin ##########")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", try_login(page, cfg, "admin"))
        page.goto("https://cu890693.tw1.ru/admin.php?tab=users",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print("-- пользователи:")
        print("   ", page.evaluate("""() => {
            const m=document.querySelector('main')||document.body;
            return m.innerText.slice(0,700).replace(/\\n+/g,' | ');
        }"""))
        page.screenshot(path=str(OUT / "s21_admin_users.png"), full_page=True)

        print("-- sitereviews:")
        page.goto("https://cu890693.tw1.ru/admin.php?tab=sitereviews",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(1800)
        print("   ", page.evaluate("""() => {
            const m=document.querySelector('main')||document.body;
            return m.innerText.slice(0,700).replace(/\\n+/g,' | ');
        }"""))

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
