#!/usr/bin/env python3
"""Проба 4: применение фильтров настоящей кнопкой, модалка входа, иконка «Глаз»."""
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


def dismiss_cookies(page):
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=4000)
    except Exception:
        pass


def filter_state(page):
    return page.evaluate("""() => {
        const q = (s) => document.querySelector(s);
        const errs = [...document.querySelectorAll('[class*=error],[class*=invalid],[role=alert],.form-message,.kr-alert')]
            .filter(el => { const r = el.getBoundingClientRect();
                const s = getComputedStyle(el);
                return r.width>0 && r.height>0 && s.display!=='none' && s.visibility!=='hidden'; })
            .map(el => ({cls:(el.className||'').toString().slice(0,60),
                         text:(el.innerText||'').trim().slice(0,120)}));
        const chips = [...document.querySelectorAll('#filtersForm .chip, .active-filters .chip, .filter-chips .chip, .applied-chip, .search-chip')]
            .map(el => (el.innerText||'').trim().slice(0,60));
        return {
            url: location.href,
            price_min: q('#f-price-min')?.value ?? null,
            price_max: q('#f-price-max')?.value ?? null,
            age_min: q('#f-age-min')?.value ?? null,
            age_max: q('#f-age-max')?.value ?? null,
            hint: q('.filters-hint')?.innerText?.trim() ?? null,
            errors: errs,
            chips: chips,
            found_text: [...document.querySelectorAll('h1,.page-head p,.empty-state,.no-results')]
                .map(e => (e.innerText||'').trim().slice(0,120)),
        };
    }""")


def open_filters(page, catalog):
    page.goto(catalog, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    dismiss_cookies(page)
    if not page.locator("#filtersPanel").is_visible():
        page.click("#filtersToggle")
        page.wait_for_timeout(600)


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

        print("=== КНОПКИ В ФОРМЕ ФИЛЬТРОВ ===")
        open_filters(page, catalog)
        print(page.evaluate("""() => [...document.querySelectorAll('#filtersForm button, #filtersForm a')]
            .map(b => ({tag:b.tagName.toLowerCase(), type:b.type||'', text:(b.innerText||'').trim().slice(0,40),
                        cls:(b.className||'').toString().slice(0,60), id:b.id||''}))"""))

        cases = [
            ("219", {"#f-price-min": "0567", "#f-price-max": "0893"}),
            ("220", {"#f-price-min": "500", "#f-price-max": "20"}),
            ("221", {"#f-age-min": "0007", "#f-age-max": "0003"}),
            ("222", {"#f-age-min": "18", "#f-age-max": "5"}),
        ]
        for defect, fields in cases:
            print(f"\n=== #{defect} ===")
            open_filters(page, catalog)
            for sel, val in fields.items():
                page.fill(sel, val)
            print("до применения:", filter_state(page))
            page.click("#filtersForm button[type='submit']")
            page.wait_for_timeout(2500)
            print("после применения:", filter_state(page))
            page.screenshot(path=str(OUT / f"r4_{defect}.png"), full_page=True)

        # ---- модалка входа (#160) ----
        print("\n=== #160 МОДАЛКА ВХОДА (десктоп) ===")
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss_cookies(page)
        page.click("a.nav-auth")
        page.wait_for_timeout(1200)
        print(page.evaluate("""() => {
            const out=[];
            document.querySelectorAll('body *').forEach(el=>{
                const s=getComputedStyle(el);
                if(s.position!=='fixed'&&s.position!=='absolute') return;
                const r=el.getBoundingClientRect();
                if(r.width<200||r.height<150) return;
                out.push({cls:(el.className||'').toString().slice(0,70), id:el.id||'', pos:s.position,
                          z:s.zIndex, bg:s.backgroundColor, op:s.opacity,
                          rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return out.slice(0,25);
        }"""))
        print("глаз:", page.evaluate("""() => {
            const t=document.querySelector('.pass-toggle');
            if(!t) return 'НЕТ';
            const s=getComputedStyle(t); const r=t.getBoundingClientRect();
            return {bg:s.backgroundColor, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]};
        }"""))
        page.screenshot(path=str(OUT / "r4_160_modal.png"))

        # ---- мобильный вход (#214) ----
        print("\n=== #214 МОБИЛЬНЫЙ ВХОД ===")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss_cookies(page)
        page.click(".bottom-nav-item:has-text('Войти')")
        page.wait_for_timeout(1200)
        page.fill("#login-password", "TestPass123!")
        page.wait_for_timeout(400)
        print("фон глаза при курсоре в поле:", page.evaluate("""() => {
            const t=document.querySelector('.pass-toggle');
            if(!t) return 'НЕТ';
            const s=getComputedStyle(t);
            return {bg:s.backgroundColor, outline:s.outline, boxShadow:s.boxShadow};
        }"""))
        page.screenshot(path=str(OUT / "r4_214_mobile.png"))
        page.click(".pass-toggle")
        page.wait_for_timeout(400)
        print("после клика:", page.evaluate("""() => {
            const t=document.querySelector('.pass-toggle');
            const i=document.querySelector('#login-password');
            return {bg:t?getComputedStyle(t).backgroundColor:'НЕТ', inputType:i?i.type:'НЕТ'};
        }"""))

        # ---- регистрация (#215) ----
        print("\n=== #215 МОБИЛЬНАЯ РЕГИСТРАЦИЯ ===")
        page.click("button.auth-switch")
        page.wait_for_timeout(1200)
        print(page.evaluate("""() => {
            const inputs=[...document.querySelectorAll('input')].filter(e=>e.getBoundingClientRect().width)
                .map(e=>({type:e.type,id:e.id,name:e.name,ph:e.placeholder,cls:(e.className||'').toString().slice(0,50)}));
            const t=document.querySelector('.pass-toggle');
            const s=t?getComputedStyle(t):null;
            return {inputs, eye: s?{bg:s.backgroundColor}:null};
        }"""))
        pw = page.locator("input[type='password']").first
        if pw.count():
            pw.fill("TestPass123!")
            page.wait_for_timeout(400)
            print("фон глаза (регистрация):", page.evaluate("""() => {
                const t=document.querySelector('.pass-toggle');
                return t?getComputedStyle(t).backgroundColor:'НЕТ';
            }"""))
        page.screenshot(path=str(OUT / "r4_215_mobile.png"))

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
