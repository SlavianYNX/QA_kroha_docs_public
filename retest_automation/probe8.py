#!/usr/bin/env python3
"""Проба 8: #193 (баннер iPad, scrollY=0) и #178 (плашка сравнения на карточке)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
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
        ctx = browser.new_context(viewport={"width": 820, "height": 1180})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        def dismiss():
            b = page.locator("#cookieBannerAccept")
            try:
                if b.count() and b.first.is_visible():
                    b.first.click(timeout=4000)
            except Exception:
                pass

        print("=== #193 БАННЕР iPad ===")
        for name, vp in (("portrait", {"width": 820, "height": 1180}),
                         ("landscape", {"width": 1180, "height": 820})):
            page.set_viewport_size(vp)
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_timeout(2500)
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_timeout(500)
            dismiss()
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_timeout(300)
            print(f"\n-- {name} scrollY=", page.evaluate("window.scrollY"))
            print(page.evaluate("""() => {
                const hero = document.querySelector('.hero');
                const pic  = document.querySelector('.hero-art');
                const img  = pic ? pic.querySelector('img,source') || pic : null;
                const box = el => { if(!el) return null; const r = el.getBoundingClientRect();
                    return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; };
                const hs = hero ? getComputedStyle(hero) : null;
                const is = img && img.tagName === 'IMG' ? getComputedStyle(img) : null;
                return {
                    hero: box(hero), heroOverflow: hs ? hs.overflow : null,
                    picture: box(pic),
                    img: box(img), imgNatural: img && img.tagName==='IMG' ? [img.naturalWidth, img.naturalHeight] : null,
                    imgObjectFit: is ? is.objectFit : null,
                    clipped: (hero && pic) ? (pic.getBoundingClientRect().bottom > hero.getBoundingClientRect().bottom + 1
                            || pic.getBoundingClientRect().right > hero.getBoundingClientRect().right + 1
                            || pic.getBoundingClientRect().top < hero.getBoundingClientRect().top - 1
                            || pic.getBoundingClientRect().left < hero.getBoundingClientRect().left - 1) : null,
                };
            }"""))
            page.screenshot(path=str(OUT / f"r8_193_{name}.png"))

        print("\n=== #178 ПЛАШКА СРАВНЕНИЯ (Android 390x844) ===")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(catalog, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        dismiss()
        # открыть первую карточку
        page.locator("a.card-cta, a:has-text('Смотреть')").first.click()
        page.wait_for_timeout(2500)
        print("URL карточки:", page.url)
        print(page.evaluate("""() => {
            const out=[];
            document.querySelectorAll('button,a').forEach(el=>{
                const t=(el.innerText||'').trim();
                const lbl=(el.getAttribute('aria-label')||'') + ' ' + (el.getAttribute('title')||'');
                if(/сравн|весы/i.test(t+' '+lbl) || /compare/i.test(el.className.toString()))
                    out.push({tag:el.tagName.toLowerCase(), cls:(el.className||'').toString().slice(0,60),
                              aria:el.getAttribute('aria-label'), text:t.slice(0,30),
                              visible: !!el.getBoundingClientRect().width});
            });
            return out;
        }"""))
        cmp_btn = page.locator("[data-compare-toggle]").first
        if cmp_btn.count():
            cmp_btn.click(timeout=8000)
            page.wait_for_timeout(1500)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1000)
            print(page.evaluate("""() => {
                const bar = document.querySelector('.compare-bar');
                const nav = document.querySelector('.bottom-nav');
                const box = el => { if(!el) return null; const r=el.getBoundingClientRect();
                    return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; };
                const info = el => { if(!el) return null; const s=getComputedStyle(el);
                    return {rect:box(el), display:s.display, pos:s.position, z:s.zIndex, bg:s.backgroundColor}; };
                const b = info(bar), n = info(nav);
                let overlap = null;
                if (bar && nav && b.rect && n.rect && b.rect[2] && n.rect[2]) {
                    overlap = b.rect[1] + b.rect[3] > n.rect[1];   // низ плашки ниже верха меню
                }
                return {compareBar:b, bottomNav:n, overlapped:overlap};
            }"""))
            page.screenshot(path=str(OUT / "r8_178_compare.png"))
        else:
            print("кнопка сравнения не найдена")

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
