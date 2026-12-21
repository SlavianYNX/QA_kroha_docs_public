#!/usr/bin/env python3
"""Проба 50: #5 (email-валидация, без автологина), #7/#8 (город в форме лота),
#18 (поиск обработчика по pw_current/aria-expanded)."""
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

        # ===== #18: ищем обработчик по другим маркерам =====
        print("=== #18: содержимое js-файлов ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        js_urls = []
        page.on("response", lambda r: js_urls.append(r.url)
                if ".js" in r.url and r.status == 200 else None)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        for u in sorted(set(js_urls)):
            try:
                body = page.request.get(u).text()
            except Exception:
                continue
            marks = [m for m in ("pass-toggle", "pw_current", "aria-expanded",
                                 "pass-card") if m in body]
            print(f"{u.split('/')[-1]}: метки={marks}, длина={len(body)}")
            for m in marks:
                i = body.find(m)
                print(f"   …{m}:", body[max(0, i - 250):i + 350].replace("\n", " ")[:500])
        ctx.close()

        # ===== #5: email =====
        print("\n=== #5: email ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        def try_email(addr, label):
            ctx.close()
            c = browser.new_context(viewport={"width": 1280, "height": 900})
            pg = c.new_page()
            pg.set_default_timeout(15000)
            pg.goto(cfg["register_url"], wait_until="domcontentloaded")
            pg.wait_for_timeout(1200)
            if pg.locator("input[name=email]:visible").count() == 0:
                print(f"{label}: страница регистрации недоступна (автологин)")
                c.close()
                return
            pg.fill("input[name=name]:visible", "Тест Email")
            pg.fill("input[name=email]:visible", addr)
            pg.fill("input[name=city]:visible", "Москва")
            pg.fill("input[name=password]:visible", "Retest123!")
            pg.fill("input[name=password2]:visible", "Retest123!")
            if pg.locator("input[name=agree]:visible").count():
                pg.check("input[name=agree]:visible")
            info = pg.evaluate("""() => {const f=document.querySelector(
                'form:has(input[name=password2])');
                const e=f.querySelector('input[name=email]');
                return {type:e.type, required:e.required, len:e.value.length,
                        valid:f.checkValidity(), msg:e.validationMessage,
                        invalid:[...f.querySelectorAll(':invalid')]
                            .map(x=>x.name||x.id||x.tagName)};}""")
            pg.click("form:has(input[name=password2]) button[type='submit']")
            pg.wait_for_timeout(2500)
            errs = pg.evaluate("""() => [...document.querySelectorAll(
                    '.form-error,.field-error,[role=alert],.error,.kr-alert')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,120))""")
            ok = pg.locator("input[name=email]:visible").count() == 0
            print(f"{label}: {info} | ошибки={errs} | зарегистрирован={ok}")
            pg.screenshot(path=str(OUT / f"s50_{label.split()[0]}.png"),
                          full_page=True)
            c.close()

        loc = "a" * 64
        try_email(loc + "@" + ("b" * 251) + ".ru", "319")
        try_email(("c" * 240) + "@x.ru", "243")
        try_email("retest5b@kroha.test", "контроль")

        # ===== #7/#8: город =====
        print("\n=== #7/#8: поле «Город» в форме лота ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        info = page.evaluate("""() => {
            const c=document.querySelector('#city');
            if(!c) return 'нет #city';
            const out = {type:c.type, list:c.getAttribute('list'),
                         placeholder:c.placeholder, autocomplete:c.autocomplete};
            const dl=c.getAttribute('list')
                ? document.getElementById(c.getAttribute('list')) : null;
            out.opts = dl ? [...dl.options].map(o=>o.value) : null;
            out.selects = [...document.querySelectorAll('select')]
                .map(s=>({id:s.id, n:s.options.length,
                          first:[...s.options].slice(0,5).map(o=>o.value)}));
            out.lists = [...document.querySelectorAll('datalist')]
                .map(d=>({id:d.id, n:d.options.length}));
            return out;}""")
        print("поле Город:", info)
        if isinstance(info, dict) and info.get("opts") is not None:
            opts = info["opts"]
            print("всего опций datalist:", len(opts), "| первые 10:", opts[:10])
            for letter in ("А", "Б", "Я"):
                page.fill("#city", letter)
                page.wait_for_timeout(700)
                shown = page.evaluate("""() => {
                    const c=document.querySelector('#city');
                    const dl=c.getAttribute('list')
                        ? document.getElementById(c.getAttribute('list')) : null;
                    return dl ? [...dl.options].map(o=>o.value) : 'нет';}""")
                print(f"ввод «{letter}»: {shown if shown=='нет' else str(shown)[:300]}")
        # город в регистрации: подсказки
        print("\nгород в регистрации:")
        ctxR = browser.new_context(viewport={"width": 1280, "height": 900})
        pgR = ctxR.new_page()
        pgR.set_default_timeout(15000)
        pgR.goto(cfg["register_url"], wait_until="domcontentloaded")
        pgR.wait_for_timeout(1200)
        print("city-инпут:", pgR.evaluate("""() => {const c=document.querySelector(
            'input[name=city]'); if(!c) return null;
            return {type:c.type, list:c.getAttribute('list'),
                    ac:c.autocomplete, ph:c.placeholder};}"""))
        ctxR.close()
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
