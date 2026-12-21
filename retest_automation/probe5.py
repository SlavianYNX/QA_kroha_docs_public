#!/usr/bin/env python3
"""Проба 5: чип применённого фильтра, затемнение фона (#160), мобильный вход (#214/#215)."""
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

        # ---- чип применённого фильтра ----
        print("=== ЧИП ПРИМЕНЁННОГО ФИЛЬТРА ===")
        page.goto(catalog, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss_cookies(page)
        page.click("#filtersToggle")
        page.fill("#f-price-min", "500")
        page.fill("#f-price-max", "20")
        page.click("#filtersForm button[type='submit']")
        page.wait_for_timeout(2500)
        print(page.evaluate("""() => {
            const el = [...document.querySelectorAll('body *')].find(e =>
                /^Цена:\\s*500/.test((e.innerText||'').trim()) && e.children.length <= 4);
            if (!el) return 'чип не найден';
            let chain = [], n = el;
            while (n && n !== document.body) {
                chain.push(n.tagName.toLowerCase() + (n.className ? '.' + n.className.toString().trim().split(/\\s+/).join('.') : ''));
                n = n.parentElement;
            }
            return {text: el.innerText.trim(), chain,
                    html: el.outerHTML.slice(0, 600)};
        }"""))
        print("все элементы с классом, содержащим chip/filter:", page.evaluate("""() => {
            const seen = new Set();
            document.querySelectorAll('[class*=chip],[class*=filter],[class*=active]').forEach(e=>{
                const c=(e.className||'').toString();
                if(!c) return;
                c.split(/\\s+/).forEach(x=>{ if(/chip|filter|active/i.test(x)) seen.add(x); });
            });
            return [...seen];
        }"""))

        # ---- #160: затемнение фона ----
        print("\n=== #160 ЗАТЕМНЕНИЕ ФОНА ===")
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss_cookies(page)
        page.screenshot(path=str(OUT / "r5_before_modal.png"))
        page.click("a.nav-auth")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / "r5_after_modal.png"))
        print(page.evaluate("""() => {
            const out = {body: {}, html: {}, candidates: []};
            const bs = getComputedStyle(document.body);
            out.body = {bg: bs.backgroundColor, cls: document.body.className};
            const hs = getComputedStyle(document.documentElement);
            out.html = {bg: hs.backgroundColor, cls: document.documentElement.className};
            ['::before','::after'].forEach(pe=>{
                const s = getComputedStyle(document.body, pe);
                out.body[pe] = {content:s.content, bg:s.backgroundColor, pos:s.position,
                                z:s.zIndex, inset:[s.top,s.right,s.bottom,s.left], opacity:s.opacity};
                const s2 = getComputedStyle(document.documentElement, pe);
                out.html[pe] = {content:s2.content, bg:s2.backgroundColor, pos:s2.position, z:s2.zIndex};
            });
            // элементы, покрывающие экран
            document.querySelectorAll('body *').forEach(el=>{
                const s = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                if (r.width < 600 || r.height < 400) return;
                if (s.position !== 'fixed' && s.position !== 'absolute') return;
                if (!/rgba?\\(/.test(s.backgroundColor)) return;
                out.candidates.push({cls:(el.className||'').toString().slice(0,60), id:el.id,
                                      bg:s.backgroundColor, z:s.zIndex, pos:s.position,
                                      rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            // псевдоэлементы модалки
            const m = document.querySelector('#loginModal');
            if (m) ['::before','::after'].forEach(pe=>{
                const s = getComputedStyle(m, pe);
                out['modal'+pe] = {content:s.content, bg:s.backgroundColor, pos:s.position, z:s.zIndex};
            });
            return out;
        }"""))

        # ---- мобильный вход #214 ----
        print("\n=== #214 МОБИЛЬНЫЙ ВХОД ===")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss_cookies(page)
        page.click(".bottom-nav-item:has-text('Войти')")
        page.wait_for_timeout(1500)
        print("URL:", page.url)
        print(page.evaluate("""() => {
            const m = document.querySelector('#loginModal');
            const res = {url: location.href, modal: null, visibleInputs: [], eyes: []};
            if (m) {
                const s = getComputedStyle(m); const r = m.getBoundingClientRect();
                res.modal = {display:s.display, vis:s.visibility, opacity:s.opacity,
                             rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                             cls:m.className};
            }
            document.querySelectorAll('input').forEach(el=>{
                const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
                if (r.width && s.display!=='none' && s.visibility!=='hidden')
                    res.visibleInputs.push({type:el.type,id:el.id,name:el.name,cls:(el.className||'').toString(),
                                            rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            document.querySelectorAll('.pass-toggle,[class*=eye],[class*=pass-toggle]').forEach(el=>{
                const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
                res.eyes.push({cls:(el.className||'').toString(), bg:s.backgroundColor, display:s.display,
                               rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            return res;
        }"""))
        page.screenshot(path=str(OUT / "r5_214_mobile.png"))

        vis_pw = page.locator("#login-password:visible")
        if vis_pw.count():
            vis_pw.first.fill("TestPass123!")
            page.wait_for_timeout(400)
            print("фон глаза (ввод пароля):", page.evaluate("""() => {
                const t=document.querySelector('.pass-toggle');
                return t?getComputedStyle(t).backgroundColor:'НЕТ';
            }"""))
            page.screenshot(path=str(OUT / "r5_214_typed.png"))
        else:
            print("поле пароля не видимо — модалка не открылась, URL:", page.url)

        # ---- мобильная регистрация #215 ----
        print("\n=== #215 РЕГИСТРАЦИЯ ===")
        sw = page.locator("button.auth-switch:visible")
        if sw.count():
            sw.first.click()
            page.wait_for_timeout(1200)
            print(page.evaluate("""() => {
                const res={inputs:[], eye:null};
                document.querySelectorAll('input').forEach(el=>{
                    const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                    if(r.width && s.display!=='none' && s.visibility!=='hidden')
                        res.inputs.push({type:el.type,id:el.id,name:el.name,ph:el.placeholder,
                                         cls:(el.className||'').toString()});
                });
                const t=document.querySelector('.pass-toggle');
                if(t) res.eye={bg:getComputedStyle(t).backgroundColor};
                return res;
            }"""))
            pw = page.locator("input[type='password']:visible").first
            if pw.count():
                pw.fill("TestPass123!")
                page.wait_for_timeout(400)
                print("фон глаза (регистрация):", page.evaluate("""() => {
                    const t=document.querySelector('.pass-toggle');
                    return t?getComputedStyle(t).backgroundColor:'НЕТ';
                }"""))
            page.screenshot(path=str(OUT / "r5_215_mobile.png"))
        else:
            print("переключатель регистрации не найден")

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
