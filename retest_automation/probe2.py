#!/usr/bin/env python3
"""Проба 2: оверлей входа (#160/#214/#215), форма лота (#108), фильтры (#219–222)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
OUT.mkdir(exist_ok=True)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def js(page, script):
    return page.evaluate(script)


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=cfg["headless"], slow_mo=cfg["slow_mo"],
            executable_path=cfg.get("browser_executable"),
        )
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.set_default_timeout(cfg["timeout"])
        catalog_url = cfg["base_url"] + "?type=all"

        # ---------- #160: оверлей входа на десктопе ----------
        print("\n=== #160 Оверлей входа ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        page.get_by_text("Войти", exact=True).first.click()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / "r2_160_overlay.png"), full_page=False)
        print("Модалка/оверлей:", js(page, """() => {
            const out = [];
            document.querySelectorAll('div,section').forEach(el => {
                const s = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                if (r.width>500 && r.height>300 && (s.position==='fixed'||s.position==='absolute')) {
                    out.push({cls:(el.className||'').toString().slice(0,60),
                              z:s.zIndex, bg:s.backgroundColor, pos:s.position,
                              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
                }
            });
            return out.slice(0,12);
        }"""))
        print("Пароль/глаз:", js(page, """() => {
            const out = [];
            document.querySelectorAll('input').forEach(el => {
                if (el.type!=='password' && el.type!=='text') return;
                const r = el.getBoundingClientRect();
                if (!r.width) return;
                out.push({type:el.type, name:el.name, id:el.id, ph:el.placeholder,
                          cls:(el.className||'').toString().slice(0,60),
                          rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return out;
        }"""))
        print("Кнопки в модалке:", js(page, """() => {
            const out=[];
            document.querySelectorAll('button,a').forEach(el=>{
                const r=el.getBoundingClientRect();
                if(!r.width||!r.height) return;
                const s=getComputedStyle(el);
                if(s.visibility==='hidden'||s.display==='none') return;
                out.push({tag:el.tagName.toLowerCase(), text:(el.innerText||'').trim().slice(0,40),
                          cls:(el.className||'').toString().slice(0,60),
                          bg:s.backgroundColor, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return out.slice(0,40);
        }"""))

        # ---------- #214/#215: мобильный оверлей ----------
        print("\n=== #214/#215 Мобильный оверлей «Вход» ===")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        try:
            page.get_by_text("Войти", exact=True).first.click()
            page.wait_for_timeout(1500)
        except Exception as e:
            print("клик Войти не удался:", str(e)[:200])
        page.screenshot(path=str(OUT / "r2_214_mobile_login.png"))
        print(js(page, """() => {
            const out=[];
            document.querySelectorAll('input,button,a').forEach(el=>{
                const r=el.getBoundingClientRect();
                if(!r.width||!r.height) return;
                const s=getComputedStyle(el);
                if(s.visibility==='hidden'||s.display==='none') return;
                const t=(el.innerText||el.getAttribute('aria-label')||el.getAttribute('title')||'').trim();
                out.push({tag:el.tagName.toLowerCase(), type:el.type||'', text:t.slice(0,30),
                          name:el.name||'', id:el.id||'', cls:(el.className||'').toString().slice(0,50),
                          bg:s.backgroundColor, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return out.slice(0,50);
        }"""))
        try:
            page.get_by_text("Зарегистрируйтесь", exact=False).first.click()
            page.wait_for_timeout(1500)
            page.screenshot(path=str(OUT / "r2_215_mobile_register.png"))
            print("\n=== #215 Регистрация ===")
            print(js(page, """() => {
                const out=[];
                document.querySelectorAll('input,button').forEach(el=>{
                    const r=el.getBoundingClientRect();
                    if(!r.width||!r.height) return;
                    out.push({tag:el.tagName.toLowerCase(), type:el.type||'', name:el.name||'', id:el.id||'',
                              cls:(el.className||'').toString().slice(0,50),
                              bg:getComputedStyle(el).backgroundColor,
                              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
                });
                return out.slice(0,40);
            }"""))
        except Exception as e:
            print("регистрация не открылась:", str(e)[:200])

        # ---------- #108: «Разместить» без авторизации ----------
        print("\n=== #108 «Разместить» ===")
        page.set_viewport_size({"width": 1280, "height": 720})
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        try:
            page.get_by_text("Разместить", exact=True).first.click()
            page.wait_for_timeout(2500)
            print("URL после «Разместить»:", page.url)
            page.screenshot(path=str(OUT / "r2_108_place.png"), full_page=True)
            print(js(page, """() => {
                const out=[];
                document.querySelectorAll('button,a,input,textarea').forEach(el=>{
                    const r=el.getBoundingClientRect();
                    if(!r.width||!r.height) return;
                    const s=getComputedStyle(el);
                    if(s.visibility==='hidden'||s.display==='none') return;
                    out.push({tag:el.tagName.toLowerCase(), text:(el.innerText||'').trim().slice(0,40),
                              type:el.type||'', name:el.name||'', id:el.id||'', ph:el.placeholder||'',
                              cls:(el.className||'').toString().slice(0,50)});
                });
                return out.slice(0,60);
            }"""))
        except Exception as e:
            print("«Разместить» не сработал:", str(e)[:300])

        # ---------- #219–222: фильтры ----------
        print("\n=== #219 Фильтры: цена 0567-0893 ===")
        catalog_url = cfg["base_url"] + "?type=all"
        page.goto(catalog_url, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        page.click("#filtersToggle")
        page.wait_for_timeout(800)
        page.fill("#f-price-min", "0567")
        page.fill("#f-price-max", "0893")
        page.click("button.btn.btn-primary[type='submit']")
        page.wait_for_timeout(2000)
        print("URL:", page.url)
        page.screenshot(path=str(OUT / "r2_219_after_apply.png"), full_page=True)
        print("Значения после применения:", js(page, """() => ({
            min: document.querySelector('#f-price-min')?.value,
            max: document.querySelector('#f-price-max')?.value,
            url: location.href
        })"""))
        print("Элементы с текстом «Цена»/чипы/ошибки:", js(page, """() => {
            const out=[];
            document.querySelectorAll('*').forEach(el=>{
                if(el.children.length>2) return;
                const t=(el.innerText||'').trim();
                if(!t || t.length>80) return;
                if(/Цена|Возраст|chip|ошиб|некоррект/i.test(t) || /chip|tag/i.test(el.className.toString())) {
                    const r=el.getBoundingClientRect();
                    if(!r.width) return;
                    out.push({tag:el.tagName.toLowerCase(), cls:(el.className||'').toString().slice(0,60), text:t.slice(0,80),
                              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
                }
            });
            return out.slice(0,30);
        }"""))

        print("\n=== #220 Фильтры: цена 500-20 ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        page.click("#filtersToggle")
        page.wait_for_timeout(500)
        page.fill("#f-price-min", "500")
        page.fill("#f-price-max", "20")
        page.click("button.btn.btn-primary[type='submit']")
        page.wait_for_timeout(2000)
        print("URL:", page.url)
        page.screenshot(path=str(OUT / "r2_220_after_apply.png"), full_page=True)
        print("Значения:", js(page, """() => ({
            min: document.querySelector('#f-price-min')?.value,
            max: document.querySelector('#f-price-max')?.value
        })"""))

        print("\n=== #222 Фильтры: возраст 18-5 ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        page.click("#filtersToggle")
        page.wait_for_timeout(500)
        page.fill("#f-age-min", "18")
        page.fill("#f-age-max", "5")
        page.click("button.btn.btn-primary[type='submit']")
        page.wait_for_timeout(2000)
        print("URL:", page.url)
        page.screenshot(path=str(OUT / "r2_222_after_apply.png"), full_page=True)
        print("Значения:", js(page, """() => ({
            min: document.querySelector('#f-age-min')?.value,
            max: document.querySelector('#f-age-max')?.value
        })"""))

        browser.close()
    print("\nГотово, скриншоты:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
