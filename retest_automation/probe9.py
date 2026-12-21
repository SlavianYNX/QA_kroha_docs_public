#!/usr/bin/env python3
"""Проба 9: где живёт функция сравнения на мобильной вёрстке (#178)."""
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
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  is_mobile=True, has_touch=True)
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(catalog, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        b = page.locator("#cookieBannerAccept")
        try:
            if b.count() and b.first.is_visible():
                b.first.click(timeout=4000)
        except Exception:
            pass

        print("=== Правило CSS для .card-compare ===")
        print(page.evaluate("""() => {
            const res = [];
            for (const sheet of document.styleSheets) {
                let rules; try { rules = sheet.cssRules; } catch(e) { continue; }
                const walk = (list, media) => {
                    for (const r of list) {
                        if (r.media) { walk(r.cssRules, r.conditionText || r.media.mediaText); continue; }
                        if (!r.selectorText) continue;
                        if (/card-compare|compare-bar/.test(r.selectorText))
                            res.push({media: media || '', sel: r.selectorText, css: r.style.cssText.slice(0,200)});
                    }
                };
                walk(rules, '');
            }
            return res;
        }"""))

        print("\n=== Состояние кнопок сравнения на 390px ===")
        print(page.evaluate("""() => {
            const res = {cards: [], bar: null, nav: null};
            document.querySelectorAll('[data-compare-toggle]').forEach((el,i)=>{
                if (i>2) return;
                const s = getComputedStyle(el), r = el.getBoundingClientRect();
                res.cards.push({display:s.display, vis:s.visibility, opacity:s.opacity,
                                rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            const bar = document.querySelector('.compare-bar');
            if (bar) { const s=getComputedStyle(bar), r=bar.getBoundingClientRect();
                res.bar = {display:s.display, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]}; }
            const nav = document.querySelector('.bottom-nav');
            if (nav) { const s=getComputedStyle(nav), r=nav.getBoundingClientRect();
                res.nav = {display:s.display, z:s.zIndex, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]}; }
            return res;
        }"""))

        # Принудительно добавим товар в сравнение, чтобы появилась плашка
        print("\n=== Принудительное добавление в сравнение ===")
        print(page.evaluate("""() => {
            const btn = document.querySelector('[data-compare-toggle]');
            if (!btn) return 'нет кнопки';
            btn.click();
            return 'клик выполнен';
        }"""))
        page.wait_for_timeout(1500)
        print(page.evaluate("""() => {
            const bar = document.querySelector('.compare-bar');
            const nav = document.querySelector('.bottom-nav');
            const box = el => { if(!el) return null; const r=el.getBoundingClientRect();
                return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; };
            const info = el => { if(!el) return null; const s=getComputedStyle(el);
                return {rect:box(el), display:s.display, pos:s.position, z:s.zIndex}; };
            const b = info(bar), n = info(nav);
            let overlapped = null, covered = null;
            if (bar && nav && b.rect && n.rect) {
                overlapped = b.rect[1] + b.rect[3] > n.rect[1] && b.rect[2] && n.rect[2];
                // проверка перекрытия по центру плашки
                const cx = b.rect[0] + b.rect[2]/2, cy = b.rect[1] + b.rect[3]/2;
                const top = document.elementFromPoint(cx, cy);
                covered = top ? (top.closest('.bottom-nav') ? 'нижнее меню поверх плашки' : 'проверено: ' + top.className) : null;
            }
            return {compareBar:b, bottomNav:n, geometryOverlap:overlapped, hitTest:covered};
        }"""))
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / "r9_178_compare.png"))
        print("\nскриншот:", OUT / "r9_178_compare.png")

        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
