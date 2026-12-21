#!/usr/bin/env python3
"""Проба 52: #5 — email точные длины (253/254/255/320), правильный селектор формы."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FORM = "form:has(input[name=password2])"


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        def try_email(addr, label):
            ctx = browser.new_context(viewport={"width": 1280, "height": 900})
            page = ctx.new_page()
            page.set_default_timeout(15000)
            page.goto(cfg["register_url"], wait_until="domcontentloaded")
            page.wait_for_timeout(1200)
            if page.locator(f"{FORM} input[name=email]:visible").count() == 0:
                print(f"{label}: регистрации нет (автологин?)")
                ctx.close()
                return
            sel = f"{FORM} input[name=email]"
            page.fill(sel, addr)
            v1 = page.evaluate(
                "(s) => document.querySelector(s).value.length", sel)
            # пробуем набрать посимвольно (срабатывает ли JS-лимит при вводе)
            page.fill(sel, "")
            page.type(sel, addr, delay=1)
            page.wait_for_timeout(600)
            v2 = page.evaluate(
                "(s) => document.querySelector(s).value.length", sel)
            lim = page.evaluate(
                """(s) => {const e=document.querySelector(s);
                    const c=document.getElementById(
                        e.getAttribute('aria-describedby'));
                    return c?c.innerText:null;}""", sel)
            page.fill(f"{FORM} input[name=name]", "Тест Email")
            page.fill(f"{FORM} input[name=city]", "Москва")
            page.fill(f"{FORM} input[name=password]", "Retest123!")
            page.fill(f"{FORM} input[name=password2]", "Retest123!")
            if page.locator(f"{FORM} input[name=agree]:visible").count():
                page.check(f"{FORM} input[name=agree]:visible")
            v3 = page.evaluate(
                "(s) => document.querySelector(s).value.length", sel)
            page.click(f"{FORM} button[type='submit']")
            page.wait_for_timeout(2800)
            errs = page.evaluate("""() => [...document.querySelectorAll(
                    '.form-error,.field-error,[role=alert],.error,.kr-alert')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,140))""")
            ok = page.locator(f"{FORM} input[name=email]:visible").count() == 0
            print(f"len={len(addr)} ({label}): после fill={v1}, после "
                  f"набора={v2}, перед submit={v3}, счётчик={lim!r} | "
                  f"ошибки={errs} | зарегистрирован={ok} | {page.url}")
            page.screenshot(path=str(OUT / f"s52_{label}.png"), full_page=True)
            ctx.close()

        print("=== #5: точные длины email ===")
        # итог = 64 (локальная) + 1 (@) + домен; метки домена ≤63 символов
        dom188 = "a" * 63 + "." + "b" * 63 + "." + "c" * 60   # 63+1+63+1+60=188
        dom189 = "d" * 63 + "." + "e" * 63 + "." + "f" * 61   # 189
        dom190 = "g" * 63 + "." + "h" * 63 + "." + "i" * 62   # 190
        dom255 = ("j" * 63 + "." + "k" * 63 + "." + "l" * 63
                  + "." + "m" * 63)                            # 63*4+3=255
        a253 = ("c" * 64) + "@" + dom188                       # 253
        a254 = ("a" * 64) + "@" + dom189                       # 254
        a255 = ("e" * 64) + "@" + dom190                       # 255
        a320 = ("g" * 64) + "@" + dom255                       # 320
        for addr, lab in ((a253, "253"), (a254, "254"),
                          (a255, "255"), (a320, "320")):
            try_email(addr, lab)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
