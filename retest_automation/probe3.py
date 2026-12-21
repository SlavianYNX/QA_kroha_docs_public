#!/usr/bin/env python3
"""Проба 3: структура панели фильтров, модалка входа (#160), иконка «Глаз» (#214/#215)."""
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


def main():
    cfg = load_config()
    base = cfg["base_url"]
    catalog = base + "?type=all"
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=cfg["headless"], slow_mo=cfg["slow_mo"],
            executable_path=cfg.get("browser_executable"),
        )
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        # ---- фильтры ----
        print("\n=== ПАНЕЛЬ ФИЛЬТРОВ ===")
        page.goto(catalog, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        page.click("#cookieBannerAccept")
        page.click("#filtersToggle")
        page.wait_for_timeout(800)
        print(page.evaluate("""() => {
            const t = document.querySelector('#filtersToggle');
            // ближайший контейнер фильтров
            let root = t;
            for (let i=0;i<6 && root;i++) root = root.parentElement;
            const info = [];
            (root||document).querySelectorAll('button,input,select,a,div,span').forEach(el=>{
                const r = el.getBoundingClientRect();
                if(!r.width||!r.height) return;
                const s = getComputedStyle(el);
                if(s.display==='none'||s.visibility==='hidden') return;
                info.push({tag:el.tagName.toLowerCase(), id:el.id||'', cls:(el.className||'').toString().slice(0,70),
                           type:el.type||'', text:(el.innerText||'').trim().slice(0,50),
                           name:el.name||'', ph:el.placeholder||'',
                           rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return {rootTag: root ? root.tagName+'.'+(root.className||'') : null, items: info.slice(0,60)};
        }"""))
        print("\n--- HTML панели (12000 симв.) ---")
        print(page.evaluate("""() => {
            const t = document.querySelector('#filtersToggle');
            let root = t;
            for (let i=0;i<6 && root;i++) root = root.parentElement;
            return (root ? root.outerHTML : 'N/A').slice(0,12000);
        }"""))

        # ---- модалка входа на десктопе (#160) ----
        print("\n\n=== МОДАЛКА ВХОДА (десктоп) ===")
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        page.click("#cookieBannerAccept")
        page.click("a.nav-auth")
        page.wait_for_timeout(1500)
        print(page.evaluate("""() => {
            const out = [];
            document.querySelectorAll('div,section,aside').forEach(el => {
                const s = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                if (s.position !== 'fixed' && s.position !== 'absolute') return;
                if (r.width < 300 || r.height < 200) return;
                out.push({cls:(el.className||'').toString().slice(0,80), id:el.id||'', pos:s.position,
                          z:s.zIndex, bg:s.backgroundColor, op:s.opacity,
                          rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return out.slice(0,20);
        }"""))
        print("\n-- pass-toggle (глаз) --")
        print(page.evaluate("""() => {
            const t = document.querySelector('.pass-toggle');
            if (!t) return 'НЕТ .pass-toggle';
            const s = getComputedStyle(t);
            const r = t.getBoundingClientRect();
            return {cls:t.className, bg:s.backgroundColor, bgImage:(s.backgroundImage||'').slice(0,60),
                    border:s.border, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                    outer:t.outerHTML.slice(0,400)};
        }"""))
        page.screenshot(path=str(OUT / "r3_160_modal.png"))

        # ---- мобильный вход/регистрация (#214/#215) ----
        print("\n=== МОБИЛЬНЫЙ ВХОД (#214) ===")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        page.click("#cookieBannerAccept")
        page.click(".bottom-nav-item:has-text('Войти')")
        page.wait_for_timeout(1200)
        print(page.evaluate("""() => {
            const t = document.querySelector('.pass-toggle');
            if (!t) return 'НЕТ .pass-toggle';
            const s = getComputedStyle(t);
            const r = t.getBoundingClientRect();
            return {bg:s.backgroundColor, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};
        }"""))
        page.fill("#login-password", "TestPass123!")
        page.wait_for_timeout(400)
        print("после ввода пароля:", page.evaluate("""() => {
            const t = document.querySelector('.pass-toggle');
            if (!t) return 'НЕТ';
            const s = getComputedStyle(t);
            return {bg:s.backgroundColor, outline:s.outline, boxShadow:s.boxShadow};
        }"""))
        page.click(".pass-toggle")
        page.wait_for_timeout(400)
        print("после клика по глазу:", page.evaluate("""() => {
            const t = document.querySelector('.pass-toggle');
            const inp = document.querySelector('#login-password');
            return {bg:t?getComputedStyle(t).backgroundColor:'НЕТ',
                    inputType: inp?inp.type:'НЕТ'};
        }"""))
        page.screenshot(path=str(OUT / "r3_214_mobile.png"))

        print("\n=== МОБИЛЬНАЯ РЕГИСТРАЦИЯ (#215) ===")
        try:
            page.click("button.auth-switch")
            page.wait_for_timeout(1200)
            print(page.evaluate("""() => {
                const out=[];
                document.querySelectorAll('input,button').forEach(el=>{
                    const r=el.getBoundingClientRect();
                    if(!r.width||!r.height) return;
                    out.push({tag:el.tagName.toLowerCase(), type:el.type||'', id:el.id||'', name:el.name||'',
                              cls:(el.className||'').toString().slice(0,60),
                              bg:getComputedStyle(el).backgroundColor,
                              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
                });
                return out.slice(0,30);
            }"""))
            page.screenshot(path=str(OUT / "r3_215_mobile.png"))
        except Exception as e:
            print("не удалось:", str(e)[:300])

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
