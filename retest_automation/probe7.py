#!/usr/bin/env python3
"""Проба 7: #178 (плашка сравнения), #193 (баннер iPad), уточнение #214."""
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
    login_url = base.rsplit("/", 1)[0] + "/login.php"
    catalog = base + "?type=all"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=cfg["headless"], slow_mo=cfg["slow_mo"],
            executable_path=cfg.get("browser_executable"),
        )

        def dismiss(page):
            b = page.locator("#cookieBannerAccept")
            try:
                if b.count() and b.first.is_visible():
                    b.first.click(timeout=4000)
            except Exception:
                pass

        # ---- #178 ----
        print("=== #178 ПЛАШКА СРАВНЕНИЯ (Android, вертикаль) ===")
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  device_scale_factor=2, is_mobile=True,
                                  has_touch=True)
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(catalog, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss(page)
        print("элементы сравнения/меню на каталоге:", page.evaluate("""() => {
            const res=[];
            document.querySelectorAll('[class*=compare],[class*=bottom-nav],[class*=navbar],[class*=sticky]').forEach(el=>{
                const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                res.push({cls:(el.className||'').toString().slice(0,60), pos:s.position, z:s.zIndex,
                          rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                          display:s.display});
            });
            return res;
        }"""))
        # открыть карточку товара и добавить в сравнение
        try:
            page.locator(".card-compare").first.click(timeout=8000)
            page.wait_for_timeout(1500)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(1000)
            print("после добавления в сравнение:", page.evaluate("""() => {
                const res=[];
                document.querySelectorAll('[class*=compare],[class*=bottom-nav]').forEach(el=>{
                    const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                    if(!r.width) return;
                    res.push({cls:(el.className||'').toString().slice(0,60), pos:s.position, z:s.zIndex,
                              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
                });
                return res;
            }"""))
            page.screenshot(path=str(OUT / "r7_178_compare.png"))
        except Exception as e:
            print("добавление в сравнение не удалось:", str(e)[:300])

        # ---- #193 ----
        print("\n=== #193 БАННЕР (iPad) ===")
        for name, vp in (("portrait", {"width": 820, "height": 1180}),
                         ("landscape", {"width": 1180, "height": 820})):
            page.set_viewport_size(vp)
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_timeout(2000)
            dismiss(page)
            print(name, page.evaluate("""() => {
                const out=[];
                document.querySelectorAll('.hero-art, .hero, [class*=hero], [class*=banner]').forEach(el=>{
                    const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                    out.push({cls:(el.className||'').toString().slice(0,60), tag:el.tagName.toLowerCase(),
                              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
                              overflow:s.overflow, objectFit:s.objectFit});
                });
                return out;
            }"""))
            page.screenshot(path=str(OUT / f"r7_193_{name}.png"), full_page=False)

        # ---- #214 уточнение ----
        print("\n=== #214 ФОКУС ПОСЛЕ КЛИКА ПО ГЛАЗУ ===")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(login_url, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss(page)
        page.fill("#password", "TestPass123!")
        page.click(".pass-toggle:visible")
        page.wait_for_timeout(300)
        print("активный элемент:", page.evaluate("() => document.activeElement?.className || document.activeElement?.tagName"))
        print("фон глаза:", page.evaluate("""() => {
            const t=[...document.querySelectorAll('.pass-toggle')].find(e=>e.getBoundingClientRect().width>0);
            return t?getComputedStyle(t).backgroundColor:'НЕТ';
        }"""))
        page.focus("#password")
        page.wait_for_timeout(300)
        print("после возврата фокуса в поле — активный:", page.evaluate("() => document.activeElement?.id || document.activeElement?.className"))
        print("фон глаза при фокусе в поле:", page.evaluate("""() => {
            const t=[...document.querySelectorAll('.pass-toggle')].find(e=>e.getBoundingClientRect().width>0);
            return t?getComputedStyle(t).backgroundColor:'НЕТ';
        }"""))
        print("стили .pass-toggle:", page.evaluate("""() => {
            const t=[...document.querySelectorAll('.pass-toggle')].find(e=>e.getBoundingClientRect().width>0);
            if(!t) return 'НЕТ';
            const s=getComputedStyle(t);
            return {bg:s.backgroundColor, hover: t.matches(':hover'), focus:t.matches(':focus'),
                    focusVisible:t.matches(':focus-visible')};
        }"""))
        page.screenshot(path=str(OUT / "r7_214_focus.png"))

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
