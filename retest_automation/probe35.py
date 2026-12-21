#!/usr/bin/env python3
"""Проба 35: #224 — найти элемент «Вернуть деньги», открыть форму, позиция счётчика."""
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


STATE_JS = """() => {
    const ta=[...document.querySelectorAll('textarea')]
        .find(e=>e.getBoundingClientRect().width);
    const btn=[...document.querySelectorAll('button,a,input[type=submit],div,span')]
        .find(b=>/Запросить возврат/i.test(b.innerText||b.value||''));
    const cands=[...document.querySelectorAll('*')].filter(e=>{
        if(e.children.length) return false;
        const t=(e.innerText||'').trim();
        return /\\d+\\s*\\/\\s*\\d+/.test(t) || /осталось/i.test(t)
            || /символ/i.test(t) || /Достигнут лимит/i.test(t);
    });
    const info = e => { const r=e.getBoundingClientRect(); return {
        tag:e.tagName, cls:(e.className||'').toString().slice(0,70),
        text:(e.innerText||e.value||'').trim().slice(0,70),
        top:Math.round(r.top+scrollY), w:Math.round(r.width),
        h:Math.round(r.height), vis:!!(r.width&&r.height)}; };
    return {textarea: ta?info(ta):null, button: btn?info(btn):null,
            counters: cands.map(info)};
}"""


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("B вход:", login(page, cfg, B))
        page.goto("https://cu890693.tw1.ru/order.php?id=3",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        print("элементы с «Вернуть деньги»:")
        print(page.evaluate("""() => [...document.querySelectorAll('*')]
            .filter(e=>e.children.length===0 && /Вернуть деньги/.test(e.innerText||''))
            .map(e=>({tag:e.tagName, cls:(e.className||'').toString().slice(0,60),
                      parent:e.parentElement.tagName+'.'+e.parentElement.className,
                      href:e.getAttribute&&e.getAttribute('href'),
                      type:e.getAttribute&&e.getAttribute('type')}))"""))

        # кликаем по любому элементу с этим текстом (closest clickable)
        clicked = page.evaluate("""() => {
            const el=[...document.querySelectorAll('*')]
                .find(e=>e.children.length===0 && /Вернуть деньги/.test(e.innerText||''));
            if(!el) return null;
            const t=el.closest('button,a,[role=button],input[type=submit],form')||el;
            t.scrollIntoView({block:'center'});
            if(t.click) t.click();
            return t.tagName+'.'+(t.className||'');
        }""")
        print("клик по:", clicked)
        page.wait_for_timeout(2200)
        print("текст:", page.evaluate(
            "() => (document.querySelector('main')||document.body).innerText"
            ".slice(0,1100).replace(/\\n+/g,' | ')"))
        page.screenshot(path=str(OUT / "s35_refund.png"), full_page=True)

        st = page.evaluate(STATE_JS)
        print("\nдо ввода:", st)

        ta = page.locator("textarea:visible").first
        if not ta.count():
            ta = page.locator("textarea").first
        print("textarea count:", page.locator("textarea").count())
        if ta.count():
            ta.fill("А" * 300)
            page.wait_for_timeout(800)
            st = page.evaluate(STATE_JS)
            print("\n=== 300 символов ===")
            print("textarea:", st["textarea"])
            print("button:", st["button"])
            print("counters:", st["counters"])
            if st["textarea"] and st["button"]:
                under = [c for c in st["counters"] if c["vis"]
                         and st["textarea"]["top"] <= c["top"] < st["button"]["top"]]
                below = [c for c in st["counters"] if c["vis"]
                         and c["top"] >= st["button"]["top"]]
                print("ПОД ПОЛЕМ (до кнопки):", under)
                print("ПОД КНОПКОЙ/НИЖЕ:", below)
            page.screenshot(path=str(OUT / "s35_300.png"), full_page=True)

            ta.fill("Б" * 450)
            page.wait_for_timeout(800)
            st = page.evaluate(STATE_JS)
            print("\n=== 450 символов, длина:", len(ta.input_value()), "===")
            print("counters:", st["counters"])
            page.screenshot(path=str(OUT / "s35_limit.png"), full_page=True)

            page.set_viewport_size({"width": 412, "height": 915})
            page.wait_for_timeout(800)
            ta.fill("В" * 300)
            page.wait_for_timeout(800)
            st = page.evaluate(STATE_JS)
            print("\n=== мобильный 412x915, 300 символов ===")
            print("textarea:", st["textarea"])
            print("button:", st["button"])
            print("counters:", st["counters"])
            if st["textarea"] and st["button"]:
                under = [c for c in st["counters"] if c["vis"]
                         and st["textarea"]["top"] <= c["top"] < st["button"]["top"]]
                below = [c for c in st["counters"] if c["vis"]
                         and c["top"] >= st["button"]["top"]]
                print("ПОД ПОЛЕМ:", under)
                print("ПОД КНОПКОЙ/НИЖЕ:", below)
            page.screenshot(path=str(OUT / "s35_mobile.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
