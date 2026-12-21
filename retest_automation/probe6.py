#!/usr/bin/env python3
"""Проба 6: анализ равномерности затемнения (#160) + мобильная страница входа (#214/#215)."""
import sys
from pathlib import Path

import yaml
from PIL import Image
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def analyze_dimming():
    a = Image.open(OUT / "r5_before_modal.png").convert("RGB")
    b = Image.open(OUT / "r5_after_modal.png").convert("RGB")
    w, h = a.size
    ratios = []
    light_patches = []
    for y in range(0, h, 3):
        for x in range(0, w, 3):
            if 405 <= x <= 865 and 150 <= y <= 570:   # зона модалки
                continue
            pa = a.getpixel((x, y))
            ra = sum(pa) / 3
            if ra < 90:                                # тёмные пиксели — шум
                continue
            rb = sum(b.getpixel((x, y))) / 3
            r = rb / ra
            ratios.append(r)
            if r > 0.92:                              # почти не затемнено
                light_patches.append((x, y, round(ra, 1), round(rb, 1), round(r, 3)))
    ratios.sort()
    n = len(ratios)
    print(f"Пикселей проанализировано: {n}")
    print(f"Медиана отношения: {ratios[n // 2]:.3f}")
    print(f"min={ratios[0]:.3f}  max={ratios[-1]:.3f}")
    print(f"5%: {ratios[int(n * 0.05)]:.3f}   95%: {ratios[int(n * 0.95)]:.3f}")
    print(f"Светлых участков (ratio>0.92): {len(light_patches)}")
    # группировка светлых участков по ячейкам 60x60
    cells = {}
    for x, y, *_ in light_patches:
        cells.setdefault((x // 60 * 60, y // 60 * 60), 0)
        cells[(x // 60 * 60, y // 60 * 60)] += 1
    top = sorted(cells.items(), key=lambda kv: -kv[1])[:15]
    print("Ячейки со светлыми пикселями (x,y -> кол-во):", top)
    return light_patches


def main():
    cfg = load_config()
    base = cfg["base_url"]
    login_url = base.rsplit("/", 1)[0] + "/login.php"

    print("=== #160 РАВНОМЕРНОСТЬ ЗАТЕМНЕНИЯ ===")
    analyze_dimming()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=cfg["headless"], slow_mo=cfg["slow_mo"],
            executable_path=cfg.get("browser_executable"),
        )
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        page.set_default_timeout(15000)

        def dismiss():
            btn = page.locator("#cookieBannerAccept")
            try:
                if btn.count() and btn.first.is_visible():
                    btn.first.click(timeout=4000)
            except Exception:
                pass

        print("\n=== #214 СТРАНИЦА ВХОДА (мобайл) ===")
        page.goto(login_url, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        dismiss()
        print(page.evaluate("""() => {
            const res={inputs:[], eyes:[], links:[], pageBg:getComputedStyle(document.body).backgroundColor};
            document.querySelectorAll('input,textarea').forEach(el=>{
                const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                if(r.width && s.display!=='none' && s.visibility!=='hidden')
                    res.inputs.push({type:el.type,id:el.id,name:el.name,ph:el.placeholder,
                                     cls:(el.className||'').toString(),
                                     rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            document.querySelectorAll('.pass-toggle').forEach(el=>{
                const r=el.getBoundingClientRect();
                res.eyes.push({bg:getComputedStyle(el).backgroundColor,
                               rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
            });
            document.querySelectorAll('a,button').forEach(el=>{
                const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                if(!r.width || s.display==='none') return;
                const t=(el.innerText||'').trim();
                if(/регистр|вход|парол/i.test(t))
                    res.links.push({tag:el.tagName.toLowerCase(), text:t.slice(0,40),
                                    href:el.getAttribute('href')||'', cls:(el.className||'').toString().slice(0,50)});
            });
            return res;
        }"""))

        page.fill("#password", "TestPass123!")
        page.wait_for_timeout(400)
        print("Фон «Глаз» при вводе пароля:", page.evaluate("""() => {
            const t=[...document.querySelectorAll('.pass-toggle')]
                .find(e=>e.getBoundingClientRect().width>0);
            return t ? getComputedStyle(t).backgroundColor : 'НЕТ';
        }"""))
        page.screenshot(path=str(OUT / "r6_214_login_page.png"))

        # фокус в поле + клик по глазу
        page.focus("#password")
        page.wait_for_timeout(300)
        print("Фон «Глаз» при фокусе в поле:", page.evaluate("""() => {
            const t=[...document.querySelectorAll('.pass-toggle')]
                .find(e=>e.getBoundingClientRect().width>0);
            return t ? getComputedStyle(t).backgroundColor : 'НЕТ';
        }"""))
        page.click(".pass-toggle:visible")
        page.wait_for_timeout(300)
        print("Тип поля после клика:", page.evaluate(
            "() => document.querySelector('#password')?.type"))
        print("Фон «Глаз» после клика:", page.evaluate("""() => {
            const t=[...document.querySelectorAll('.pass-toggle')]
                .find(e=>e.getBoundingClientRect().width>0);
            return t ? getComputedStyle(t).backgroundColor : 'НЕТ';
        }"""))
        page.screenshot(path=str(OUT / "r6_214_after_eye.png"))

        print("\n=== #215 РЕГИСТРАЦИЯ (мобайл) ===")
        reg = page.locator("a:has-text('Зарегистрируйтесь'), button:has-text('Зарегистрируйтесь')")
        if reg.count():
            reg.first.click()
            page.wait_for_timeout(1500)
            print("URL:", page.url)
            print(page.evaluate("""() => {
                const res={inputs:[]};
                document.querySelectorAll('input').forEach(el=>{
                    const r=el.getBoundingClientRect(); const s=getComputedStyle(el);
                    if(r.width && s.display!=='none' && s.visibility!=='hidden')
                        res.inputs.push({type:el.type,id:el.id,name:el.name,ph:el.placeholder,
                                         cls:(el.className||'').toString()});
                });
                const t=[...document.querySelectorAll('.pass-toggle')].find(e=>e.getBoundingClientRect().width>0);
                res.eye = t ? {bg:getComputedStyle(t).backgroundColor} : null;
                return res;
            }"""))
            pws = page.locator("input[type='password']:visible")
            if pws.count():
                pws.first.fill("TestPass123!")
                page.wait_for_timeout(400)
                print("Фон «Глаз» (регистрация, ввод):", page.evaluate("""() => {
                    const t=[...document.querySelectorAll('.pass-toggle')]
                        .find(e=>e.getBoundingClientRect().width>0);
                    return t ? getComputedStyle(t).backgroundColor : 'НЕТ';
                }"""))
            page.screenshot(path=str(OUT / "r6_215_register.png"))
        else:
            print("ссылка регистрации не найдена; URL:", page.url)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
