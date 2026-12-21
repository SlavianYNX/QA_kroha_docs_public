#!/usr/bin/env python3
"""Проба 49: NA — #18 (источник обработчика переключателя), #5 (валидация email),
#7/#8 (поле «Город» в форме лота)."""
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

        # ===== #18: где обработчик переключателя =====
        print("=== #18: скрипты настроек и обработчик ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, USER))
        page.goto(cfg["account_url"] + "?tab=settings",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        scripts = page.evaluate("""() => [...document.scripts].map(s=>({
            src: s.src, has: /pass-toggle|pass-card|aria-expanded/.test(s.textContent)}))""")
        print("скрипты:", scripts)
        # содержимое инлайн-скриптов с pass-toggle
        inline = page.evaluate("""() => [...document.scripts]
            .filter(s=>!s.src && /pass-toggle|pass-card/.test(s.textContent))
            .map(s=>s.textContent.slice(0,800))""")
        print("инлайн с pass-toggle:", inline)
        # внешние скрипты: ищем в них обработчик
        for s in scripts:
            if s["src"] and not s["has"]:
                try:
                    resp = page.request.get(s["src"])
                    body = resp.text()
                    if "pass-toggle" in body:
                        i = body.find("pass-toggle")
                        print(f"найдено в {s['src']}:",
                              body[max(0, i - 300):i + 400])
                except Exception as e:
                    print("ошибка чтения", s["src"], str(e)[:60])
        # все внешние js, загруженные страницей
        js = page.evaluate("""() => performance.getEntriesByType('resource')
            .filter(r=>r.name.endsWith('.js')||r.name.includes('.js?'))
            .map(r=>r.name)""")
        print("загруженные js:", js)
        for u in js:
            try:
                resp = page.request.get(u)
                body = resp.text()
                if "pass-toggle" in body:
                    i = body.find("pass-toggle")
                    print(f"найдено в {u}:", body[max(0, i - 400):i + 500])
            except Exception:
                pass
        # альтернативные цели клика
        for sel in (".pass-toggle-arrow", ".pass-toggle-card span",
                    "section.profile-about .pass-toggle-card"):
            loc = page.locator(sel)
            if loc.count():
                try:
                    loc.first.click(timeout=2500)
                    page.wait_for_timeout(500)
                    if page.locator("#pw_current").is_visible():
                        print("раскрыто кликом:", sel)
                        break
                except Exception:
                    pass
        print("форма раскрыта:", page.locator("#pw_current").is_visible())
        page.screenshot(path=str(OUT / "s49_settings.png"), full_page=True)
        ctx.close()

        # ===== #5: email 320 =====
        print("\n=== #5: email разной длины ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["register_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)

        def try_email(addr, label):
            page.goto(cfg["register_url"], wait_until="domcontentloaded")
            page.wait_for_timeout(900)
            page.fill("input[name=name]:visible", "Тест Email")
            page.fill("input[name=email]:visible", addr)
            page.fill("input[name=city]:visible", "Москва")
            page.fill("input[name=password]:visible", "Retest123!")
            page.fill("input[name=password2]:visible", "Retest123!")
            if page.locator("input[name=agree]:visible").count():
                page.check("input[name=agree]:visible")
            info = page.evaluate("""() => {const f=document.querySelector(
                'form:has(input[name=password2])');
                const e=f.querySelector('input[name=email]');
                return {valid:f.checkValidity(), msg:e.validationMessage,
                        len:e.value.length};}""")
            page.click("form:has(input[name=password2]) button[type='submit']")
            page.wait_for_timeout(2500)
            errs = page.evaluate("""() => [...document.querySelectorAll(
                    '.form-error,.field-error,[role=alert],.error,.kr-alert')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,120))""")
            ok = page.locator("input[name=email]:visible").count() == 0
            print(f"{label} (len={len(addr)}): checkValidity={info['valid']} "
                  f"msg={info['msg']!r} | ошибки={errs} | зарегистрирован={ok}")
            return ok

        loc = "a" * 64
        dom255 = ("b" * 251) + ".ru"
        try_email(loc + "@" + dom255, "319 символов (макс)")
        try_email("retest5a@kroha.test", "обычный (контроль)")
        # 254 символа — стандартный лимит
        addr254 = ("c" * 240) + "@x.ru"
        addr254 = addr254[:254]
        try_email(addr254, f"{len(addr254)} символов")
        ctx.close()

        # ===== #7/#8: город в форме лота =====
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
            const dl=document.querySelector('datalist#'+c.getAttribute('list'));
            return {tag:c.tagName, type:c.type, list:c.getAttribute('list'),
                    opts: dl?[...dl.options].map(o=>o.value):null,
                    placeholder:c.placeholder};}""")
        print("поле Город:", info)
        if isinstance(info, dict) and info.get("opts"):
            opts = info["opts"]
            print("всего опций:", len(opts))
            print("первые 15:", opts[:15])
            # фильтрация при вводе
            page.fill("#city", "А")
            page.wait_for_timeout(800)
            print("после ввода «А»:", page.evaluate("""() => {
                const c=document.querySelector('#city');
                const dl=document.querySelector('datalist#'+c.getAttribute('list'));
                if(!dl) return 'нет datalist';
                return [...dl.options].map(o=>o.value).slice(0,20);}"""))
            page.fill("#city", "Б")
            page.wait_for_timeout(800)
            print("после ввода «Б»:", page.evaluate("""() => {
                const c=document.querySelector('#city');
                const dl=document.querySelector('datalist#'+c.getAttribute('list'));
                if(!dl) return 'нет datalist';
                return [...dl.options].map(o=>o.value).slice(0,20);}"""))
        # список опций/подсказок в DOM
        print("списки в форме:", page.evaluate("""() => [...document.querySelectorAll(
                'select, datalist, [class*=suggest], [class*=city]')]
            .map(e=>({tag:e.tagName, id:e.id, cls:(e.className||'').toString().slice(0,40),
                      n:e.options?e.options.length:0}))"""))
        page.screenshot(path=str(OUT / "s49_city.png"), full_page=True)
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
