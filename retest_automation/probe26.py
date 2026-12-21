#!/usr/bin/env python3
"""Проба 26: #126 — отзыв о площадке -> отклонение админом -> клик по уведомлению."""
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


def login(page, cfg, email, password):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2200)
    return page.locator("#email").count() == 0


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ---------- 1. участник пишет отзыв о площадке ----------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход участника:", login(page, cfg, USER["email"], USER["password"]))

        page.goto(cfg["account_url"] + "?tab=reviews", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("вкладка Отзывы:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,600).replace(/\\n+/g,' | ')"))
        # подвкладка «О площадке»
        sub = page.locator("text=О площадке")
        print("подвкладка «О площадке»:", sub.count())
        if sub.count():
            sub.first.click()
            page.wait_for_timeout(1500)
        print("после клика:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,800).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s26_sitereview_form.png"), full_page=True)

        # заполняем форму отзыва о площадке
        forms = page.evaluate("""() => [...document.querySelectorAll('form')]
            .filter(f=>f.getBoundingClientRect().width)
            .map(f=>({action:f.getAttribute('action'), cls:f.className,
                      fields:[...f.querySelectorAll('input,textarea,select,button')]
                        .map(e=>({tag:e.tagName.toLowerCase(), type:e.type||'', name:e.name,
                                  id:e.id, ph:e.placeholder||'', text:(e.innerText||'').trim().slice(0,30)}))}))""")
        print("формы:", forms)

        submitted = False
        for f in forms:
            names = [fl["name"] for fl in f["fields"]]
            if any("text" in (fl["type"] or "") or fl["tag"] == "textarea"
                   for fl in f["fields"]):
                # звёзды
                star = page.locator(
                    "form input[name*=rating][value='5'], "
                    "form label:has-text('5'), form .star[data-v='5']")
                if star.count():
                    try:
                        star.first.click(timeout=3000)
                    except Exception:
                        pass
                ta = page.locator("form textarea:visible").first
                if ta.count():
                    ta.fill("Отличный сервис, быстро нашла нужные вещи. "
                            "Тест ретеста #126 — текст отзыва о площадке.")
                else:
                    inp = page.locator("form input[type=text]:visible").last
                    if inp.count():
                        inp.fill("Отличный сервис! Тест ретеста #126.")
                btn = page.locator(
                    "form button[type=submit]:visible").first
                if btn.count():
                    btn.click()
                    submitted = True
                    page.wait_for_timeout(2500)
                    break
        print("отзыв отправлен:", submitted)
        print("после отправки:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,700).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s26_after_submit.png"), full_page=True)
        ctx.close()

        # ---------- 2. админ отклоняет отзыв ----------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("\nвход admin:", login(page, cfg, cfg["accounts"]["admin"]["login"],
                                     cfg["accounts"]["admin"]["password"]))
        page.goto("https://cu890693.tw1.ru/admin.php?tab=sitereviews",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("sitereviews:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,900).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s26_admin_reviews.png"), full_page=True)
        # ищем кнопку отклонения
        reject = page.locator(
            "button:has-text('Отклонить'), a:has-text('Отклонить'), "
            "button:has-text('Отклон'), [data-action=reject]")
        print("кнопок отклонения:", reject.count())
        if reject.count():
            reject.first.click()
            page.wait_for_timeout(2000)
            # возможно, модалка с причиной
            if page.locator("textarea:visible, input[name*=reason]:visible").count():
                page.locator("textarea:visible").first.fill(
                    "Тест: отзыв не соответствует правилам (ретест #126).")
                page.locator("button:visible:has-text('Отклонить'), "
                             "button:visible:has-text('Подтвердить')").first.click()
                page.wait_for_timeout(2000)
            print("после отклонения:", page.evaluate(
                "() => (document.querySelector('main')||document.body).innerText"
                ".slice(0,700).replace(/\\n+/g,' | ')"))
            page.screenshot(path=str(OUT / "s26_admin_rejected.png"), full_page=True)
        ctx.close()

        # ---------- 3. участник кликает по уведомлению ----------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("\nвход участника:", login(page, cfg, USER["email"], USER["password"]))
        page.goto(cfg["account_url"] + "?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        items = page.evaluate("""() => [...document.querySelectorAll('main a')]
            .filter(a=>a.innerText.trim().length>8)
            .map(a=>({t:a.innerText.trim().slice(0,130), h:a.getAttribute('href')}))""")
        print("уведомления:", items)
        target = None
        for it in items:
            if "отзыв о площадке" in it["t"].lower() and "отклон" in it["t"].lower():
                target = it
                break
        if target:
            print("ЦЕЛЬ:", target)
            page.click(f"a[href='{target['h']}']")
            page.wait_for_timeout(2500)
            print("URL после клика:", page.url)
            print("заголовок:", page.evaluate(
                "() => (document.querySelector('h1,h2')||{}).innerText||''"))
            page.screenshot(path=str(OUT / "s26_notif_click.png"), full_page=True)
        else:
            print("уведомление об отклонении не найдено")
            page.screenshot(path=str(OUT / "s26_notifications.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
