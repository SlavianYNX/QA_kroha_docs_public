#!/usr/bin/env python3
"""Проба 16: #108 (форма лота через модалку), #224 (где кнопка возврата),
#126 (страница «О площадке», уведомление об отклонении отзыва)."""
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


def login(page, cfg, who="authorized"):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("#email", cfg["accounts"][who]["login"])
    page.fill("#password", cfg["accounts"][who]["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2500)
    return "nav-user" in page.evaluate(
        "() => (document.querySelector('.nav-user')||{}).className || ''")


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg))

        # ---------- #108: модалка «Разместить» → «Объявление» ----------
        print("\n=== #108 форма лота ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.click("a.nav-cta")
        page.wait_for_timeout(1200)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(2500)
        print("URL:", page.url)
        form = page.evaluate("""() => ({
            h:(document.querySelector('h1,h2')||{}).innerText||'',
            fields:[...document.querySelectorAll('input,textarea,select')]
                .filter(e=>e.getBoundingClientRect().width && e.type!=='hidden')
                .map(e=>({tag:e.tagName.toLowerCase(), type:e.type||'', id:e.id, name:e.name,
                          ph:e.placeholder||'', cls:(e.className||'').toString().slice(0,30),
                          label:(document.querySelector(`label[for="${e.id}"]`)||{}).innerText||''})),
            buttons:[...document.querySelectorAll('button,a.btn')]
                .filter(b=>b.getBoundingClientRect().width)
                .map(b=>({t:b.innerText.trim().slice(0,40), cls:(b.className||'').toString().slice(0,35)}))
        })""")
        print("заголовок:", form["h"])
        print("поля:")
        for f in form["fields"]:
            print("   ", f)
        print("кнопки:", form["buttons"])
        page.screenshot(path=str(OUT / "p16_lotform.png"), full_page=True)

        # заполнить и переключить тип
        try:
            page.fill("input[name='title']", "Тестовый лот ретест 108")
            if page.locator("textarea[name='description']").count():
                page.fill("textarea[name='description']",
                          "Описание тестового лота для проверки дефекта 108")
            if page.locator("input[name='price']").count():
                page.fill("input[name='price']", "1000")
            print("\nзаполнено; переключатель типа:")
            sw = page.locator("text=Выбрать другой тип")
            print("  'Выбрать другой тип':", sw.count())
            if sw.count():
                sw.first.click()
                page.wait_for_timeout(1000)
                print("  варианты:", page.evaluate("""() => [...document.querySelectorAll('button,a,label,.post-kind-card')]
                    .filter(b=>b.getBoundingClientRect().width && /аукцион|объявлен/i.test(b.innerText))
                    .map(b=>({t:b.innerText.trim().slice(0,45), cls:(b.className||'').toString().slice(0,35)}))"""))
                page.screenshot(path=str(OUT / "p16_typeswitch.png"), full_page=True)
                page.click(".post-kind-card:has-text('Аукцион'), button:has-text('Аукцион')")
                page.wait_for_timeout(1500)
                after = page.evaluate("""() => ({
                    url: location.href,
                    title: (document.querySelector('input[name=title]')||{}).value,
                    desc: (document.querySelector('textarea[name=description]')||{}).value,
                    price: (document.querySelector('input[name=price]')||{}).value,
                    h:(document.querySelector('h1,h2')||{}).innerText||''
                })""")
                print("  после переключения:", after)
                page.screenshot(path=str(OUT / "p16_after_switch.png"), full_page=True)
        except Exception as e:
            print("ошибка #108:", str(e)[:300])

        # ---------- #224: заказы с кнопкой возврата ----------
        print("\n=== #224 поиск «Вернуть деньги» по заказам ===")
        for oid in (1, 4, 6, 20, 41):
            page.goto(f"https://kupi.ktsf.ru/order.php?id={oid}",
                      wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            info = page.evaluate("""() => ({
                h:(document.querySelector('h1,h2')||{}).innerText||'',
                status: (document.querySelector('.badge, .status, [class*=status]')||{}).innerText||'',
                buttons:[...document.querySelectorAll('button,a.btn')]
                    .filter(b=>b.getBoundingClientRect().width)
                    .map(b=>b.innerText.trim().slice(0,40)).filter(Boolean),
                hasReturn: !!([...document.querySelectorAll('button,a')]
                    .find(b=>/вернуть|возврат|спор/i.test(b.innerText)))
            })""")
            print(f" id={oid}:", info)

        # ---------- #126: страница «О площадке» ----------
        print("\n=== #126 страница «О площадке» ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        print("ссылки с «площад/о нас/о компании»:", page.evaluate("""() => [...document.querySelectorAll('a')]
            .map(a=>({t:(a.innerText||'').trim().slice(0,40), h:a.getAttribute('href')}))
            .filter(l=>/площад|о нас|компан/i.test(l.t))"""))
        for href in ("about.php", "about", "index.php?about=1", "help.php", "rules.php"):
            try:
                r = page.goto("https://kupi.ktsf.ru/" + href,
                              wait_until="domcontentloaded")
                page.wait_for_timeout(1000)
                h = (page.locator("h1,h2").first.inner_text()
                     if page.locator("h1,h2").count() else "")
                print(f"  {href} -> {r.status if r else '?'}, h1={h[:50]!r}, url={page.url}")
            except Exception as e:
                print(f"  {href} err {str(e)[:80]}")

        # уведомления аккаунта masha
        print("\n=== уведомления masha ===")
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        login(page, cfg, who="seller")
        page.goto("https://kupi.ktsf.ru/account.php?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("отклонённых:", page.locator("text=отклон").count())
        print("отзыв о площадке:", page.evaluate("""() => [...document.querySelectorAll('a')]
            .filter(a=>/отзыв о площадке/i.test(a.innerText))
            .map(a=>({t:a.innerText.trim().slice(0,90), h:a.getAttribute('href')}))"""))

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
