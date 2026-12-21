#!/usr/bin/env python3
"""Проба 31: #126 — принудительное отклонение отзыва + клик по уведомлению."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

A = {"email": "retest2026@kroha.test", "password": "Retest123!"}
ADMIN = {"email": "admin@kroha.test", "password": "admin123AA!"}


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

        # ===== админ: отклонение =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("ADMIN вход:", login(page, cfg, ADMIN))
        page.goto("https://cu890693.tw1.ru/admin.php?tab=sitereviews",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        info = page.evaluate("""() => [...document.querySelectorAll("button[value='sr_reject']")]
            .map(b=>({vis:!!b.getBoundingClientRect().width,
                      cls:b.className,
                      form:(b.form||{}).className||'',
                      parent:b.parentElement.className||''}))""")
        print("sr_reject кнопки:", info)
        # возможно, кнопка в свёрнутой карточке — раскрываем или кликаем через JS
        page.evaluate("""() => {
            const b=document.querySelector("button[value='sr_reject']");
            if(b){ b.scrollIntoView({block:'center'}); b.click(); }
        }""")
        page.wait_for_timeout(2500)
        print("после JS-клика:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,900).replace(/\\n+/g,' | ')"))
        # возможная модалка подтверждения
        modal_btn = page.locator(
            "button:visible:has-text('Отклонить'), "
            "button:visible:has-text('Подтвердить'), "
            "button:visible:has-text('Да'), "
            "button:visible:has-text('Отклон')")
        print("модальных кнопок:", modal_btn.count())
        if modal_btn.count():
            print("тексты:", [modal_btn.nth(i).inner_text().strip()[:40]
                              for i in range(modal_btn.count())])
            modal_btn.last.click()
            page.wait_for_timeout(2500)
        print("итог admin:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,900).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s31_admin_rejected.png"), full_page=True)
        ctx.close()

        # ===== A: уведомления =====
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("\nA вход:", login(page, cfg, A))
        page.goto(cfg["account_url"] + "?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2200)
        items = page.evaluate("""() => [...document.querySelectorAll('main a')]
            .filter(a=>a.innerText.trim().length>8 && !a.closest('nav')
                        && !a.closest('.side-nav'))
            .map(a=>({t:a.innerText.trim().slice(0,160), h:a.getAttribute('href')}))""")
        print("уведомления:")
        for it in items:
            if "Мой " not in it["t"] and "Уведомления" not in it["t"]:
                print("   ", it)
        target = None
        for it in items:
            tl = it["t"].lower()
            if "отзыв" in tl and "отклон" in tl:
                target = it
                break
        if target:
            print("ЦЕЛЬ:", target)
            page.click(f"a[href='{target['h']}']")
            page.wait_for_timeout(2500)
            print("URL после клика:", page.url)
            print("заголовок:", page.evaluate(
                "() => (document.querySelector('h1,h2')||{}).innerText||''"))
            print("текст:", page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,400).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s31_notif_click.png"), full_page=True)
        else:
            print("уведомление об отклонении не найдено")
            page.screenshot(path=str(OUT / "s31_notifications.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
