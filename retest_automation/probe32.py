#!/usr/bin/env python3
"""Проба 32: #224 — счётчик символов в форме возврата денег (заказ KR-000002)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

B = {"email": "retestbuyer@kroha.test", "password": "Retest123!"}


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


def counter_state(page):
    """Геометрия: textarea, счётчик, кнопка «Запросить возврат»."""
    return page.evaluate("""() => {
        const ta=[...document.querySelectorAll('textarea')]
            .find(e=>/Что произошло/i.test(e.placeholder||'') || e.getBoundingClientRect().width);
        const btn=[...document.querySelectorAll('button,a')]
            .find(b=>/Запросить возврат/i.test(b.innerText||''));
        const cands=[...document.querySelectorAll('*')].filter(e=>{
            const t=(e.innerText||'').trim();
            return e.children.length===0 && (/\\d+\\s*\\/\\s*\\d+/.test(t)
                || /осталось/i.test(t) || /символ/i.test(t)
                || /Достигнут лимит/i.test(t));
        });
        const info = e => { const r=e.getBoundingClientRect(); return {
            tag:e.tagName, cls:(e.className||'').toString().slice(0,60),
            text:(e.innerText||'').trim().slice(0,60),
            top:Math.round(r.top+scrollY), left:Math.round(r.left),
            w:Math.round(r.width), h:Math.round(r.height), vis:!!r.width}; };
        return {
            textarea: ta?info(ta):null,
            button: btn?info(btn):null,
            counters: cands.map(info)
        };
    }""")


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("B вход:", login(page, cfg, B))

        page.goto("https://cu890693.tw1.ru/order.php?id=2",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print("кнопки заказа:", page.evaluate("""() => [...document.querySelectorAll('button,a')]
            .filter(b=>b.getBoundingClientRect().width)
            .map(b=>b.innerText.trim()).filter(Boolean)"""))

        # открываем форму возврата
        btn = page.locator("button:has-text('Вернуть деньги'), "
                           "a:has-text('Вернуть деньги')")
        print("кнопка возврата:", btn.count())
        if not btn.count():
            print("КНОПКИ НЕТ")
            ctx.close(); browser.close(); return 1
        btn.first.click()
        page.wait_for_timeout(2000)
        print("текст после клика:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,900).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s32_refund_form.png"), full_page=True)

        st = counter_state(page)
        print("до ввода:", st)

        ta = page.locator("textarea:visible").first
        if not ta.count():
            ta = page.locator("textarea").first
        # 300 символов
        ta.fill("А" * 300)
        page.wait_for_timeout(800)
        st = counter_state(page)
        print("\nпосле 300 символов:")
        print("  textarea:", st["textarea"])
        print("  button:", st["button"])
        print("  counters:", st["counters"])
        if st["textarea"] and st["button"]:
            under_field = [c for c in st["counters"]
                           if c["vis"] and st["textarea"]["top"]
                           <= c["top"] <= st["button"]["top"]]
            below_btn = [c for c in st["counters"]
                         if c["vis"] and c["top"] > st["button"]["top"]]
            print("  под полем (до кнопки):", under_field)
            print("  под кнопкой:", below_btn)
        page.screenshot(path=str(OUT / "s32_300_chars.png"), full_page=True)

        # лимит 400
        ta.fill("Б" * 450)
        page.wait_for_timeout(800)
        st = counter_state(page)
        print("\nпосле 450 символов (ввод обрезан?):")
        print("  длина:", ta.input_value().__len__() if ta.count() else "?")
        print("  counters:", st["counters"])
        print("  button:", st["button"])
        page.screenshot(path=str(OUT / "s32_limit.png"), full_page=True)

        # мобильный вьюпорт (Android, дефект адаптивный)
        page.set_viewport_size({"width": 412, "height": 915})
        page.wait_for_timeout(800)
        ta.fill("В" * 300)
        page.wait_for_timeout(800)
        st = counter_state(page)
        print("\nмобильный вьюпорт 412x915, 300 символов:")
        print("  textarea:", st["textarea"])
        print("  button:", st["button"])
        print("  counters:", st["counters"])
        page.screenshot(path=str(OUT / "s32_mobile.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
