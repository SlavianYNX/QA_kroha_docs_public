#!/usr/bin/env python3
"""Проба 36: #224 — точная геометрия: textarea / счётчик / кнопка «Запросить возврат»."""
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
        page.wait_for_timeout(1800)
        page.evaluate("""() => {
            const s=[...document.querySelectorAll('summary')]
                .find(e=>/Вернуть деньги/.test(e.innerText));
            if(s){ s.scrollIntoView({block:'center'}); s.click(); }
        }""")
        page.wait_for_timeout(1500)

        ta = page.locator("textarea:visible").first
        print("maxlength:", ta.get_attribute("maxlength"))
        ta.fill("А" * 300)
        page.wait_for_timeout(700)

        geo = page.evaluate("""() => {
            const leaf = txt => [...document.querySelectorAll('*')]
                .find(e=>e.children.length===0 && (e.innerText||'').trim()===txt
                        && e.getBoundingClientRect().width);
            const ta=[...document.querySelectorAll('textarea')]
                .find(e=>e.getBoundingClientRect().width);
            const btn=leaf('Запросить возврат');
            const counter=[...document.querySelectorAll('.char-limit')]
                .find(e=>e.getBoundingClientRect().width);
            const box=e=>{const r=e.getBoundingClientRect();
                return {top:Math.round(r.top+scrollY), bottom:Math.round(r.bottom+scrollY),
                        left:Math.round(r.left), w:Math.round(r.width)};};
            return {textarea: ta?box(ta):null,
                    counter: counter?{...box(counter), text:counter.innerText.trim()}:null,
                    button: btn?{...box(btn), tag:btn.tagName, cls:btn.className}:null};
        }""")
        print("геометрия (300 символов):")
        for k, v in geo.items():
            print(f"  {k}: {v}")
        if geo["textarea"] and geo["counter"] and geo["button"]:
            c = geo["counter"]
            print("\nПРОВЕРКА:")
            print("  счётчик ниже низа поля:",
                  c["top"] >= geo["textarea"]["bottom"],
                  f"(поле кончается {geo['textarea']['bottom']}, счётчик {c['top']})")
            print("  счётчик выше кнопки:",
                  c["bottom"] <= geo["button"]["top"],
                  f"(кнопка начинается {geo['button']['top']})")
            verdict = (c["top"] >= geo["textarea"]["bottom"]
                       and c["bottom"] <= geo["button"]["top"])
            print("  ВЕРДИКТ:", "счётчик непосредственно под полем, до кнопки -> PASSED"
                  if verdict else "счётчик под кнопкой -> FAILED")
        page.screenshot(path=str(OUT / "s36_geometry.png"), full_page=True)

        # лимит: добиваем до предела
        ta.fill("Б" * 400)
        page.wait_for_timeout(700)
        print("\nпосле 400: длина =", len(ta.input_value()),
              "| счётчик:", page.evaluate(
                  "() => {const c=[...document.querySelectorAll('.char-limit')]"
                  ".find(e=>e.getBoundingClientRect().width);"
                  "return c?c.innerText.trim():null;}"))
        ta.fill("Б" * 500)
        page.wait_for_timeout(700)
        print("после 500: длина =", len(ta.input_value()),
              "| счётчик:", page.evaluate(
                  "() => {const c=[...document.querySelectorAll('.char-limit')]"
                  ".find(e=>e.getBoundingClientRect().width);"
                  "return c?c.innerText.trim():null;}"))
        page.screenshot(path=str(OUT / "s36_limit.png"), full_page=True)

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
