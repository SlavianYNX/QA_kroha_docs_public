#!/usr/bin/env python3
"""Проба 53: #204 (все изображения стенда), #7 (поведение datalist — локальный пример)."""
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
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ===== #204: обход всех страниц, сбор img =====
        print("=== #204: все изображения стенда ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        pages = [cfg["base_url"], cfg["catalog_url"],
                 cfg["catalog_url"] + "&type=item",
                 cfg["catalog_url"] + "&type=auction"]
        # карточки лотов
        page.goto(cfg["catalog_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        items = page.evaluate("""() => [...new Set([...document.querySelectorAll(
                'a[href*="item/"]')].map(a=>a.getAttribute('href')))]""")
        pages += [page.evaluate("() => location.origin") + "/" + h for h in items]
        # профили: ссылки на пользователей
        profs = page.evaluate("""() => [...new Set([...document.querySelectorAll(
                'a[href*="profile"], a[href*="user"]')].map(
                    a=>a.getAttribute('href')))]""")
        pages += [page.evaluate("() => location.origin") + "/" + h for h in profs]
        print("страниц к обходу:", len(pages))

        imgs = set()
        bad = []
        page.on("response", lambda r: bad.append((r.status, r.url))
                if r.status >= 400 and "/uploads/" in r.url else None)
        for u in pages:
            try:
                page.goto(u, wait_until="domcontentloaded")
                page.wait_for_timeout(1400)
            except Exception as e:
                print("  пропуск", u, str(e)[:60])
                continue
            imgs.update(page.evaluate("""() => [...document.querySelectorAll('img')]
                .map(i=>i.src).filter(s=>s && s.includes('/uploads/'))"""))
        # проверяем каждый src напрямую
        non200 = []
        for src in sorted(imgs):
            try:
                r = page.request.get(src)
                if r.status != 200:
                    non200.append((r.status, src))
            except Exception as e:
                non200.append((str(e)[:40], src))
        print("уникальных img из /uploads/:", len(imgs))
        print("не-200:", len(non200))
        for s, u in non200[:20]:
            print("   ", s, u)
        print("404-ответы при обходе:", len(set(bad)))
        for s, u in sorted(set(bad))[:10]:
            print("   ", s, u)
        page.screenshot(path=str(OUT / "s53_uploads.png"), full_page=True)
        ctx.close()

        # ===== #7: как datalist фильтрует (локальный файл) =====
        print("\n=== #7: фильтрация datalist (Chromium) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        cities = ["Москва", "Санкт-Петербург", "Казань", "Брянск", "Астрахань",
                  "Ярославль", "Тверь", "Омск"]
        opts = "".join(f"<option value='{c}'>" for c in cities)
        page.set_content(f"""<input id=c list=dl><datalist id=dl>{opts}</datalist>""")
        for letter in ("А", "Б", "Я"):
            page.fill("#c", letter)
            page.wait_for_timeout(400)
            # доступность: popup datalist виден в дереве доступности
            try:
                snap = page.locator("#c").aria_snapshot()
            except Exception as e:
                snap = f"aria_snapshot недоступен: {str(e)[:80]}"
            print(f"ввод «{letter}»: aria={snap[:400]}")
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
