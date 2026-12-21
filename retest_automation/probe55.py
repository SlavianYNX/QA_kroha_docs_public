#!/usr/bin/env python3
"""Проба 55: #7 — фильтрация datalist через клавиатурную навигацию
(локальный контроль + реальное поле «Город» в форме лота)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CITIES = ["Москва", "Санкт-Петербург", "Казань", "Брянск", "Астрахань",
          "Ярославль", "Тверь", "Омск", "Пермь", "Тула"]


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def walk_suggestions(page, sel, letter, steps=12):
    page.fill(sel, "")
    page.click(sel)
    page.type(sel, letter, delay=80)
    page.wait_for_timeout(600)
    seen = []
    for _ in range(steps):
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(150)
        v = page.evaluate("(s) => document.querySelector(s).value", sel)
        if v and v not in seen:
            seen.append(v)
    return seen


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))

        # ===== локальный контроль =====
        print("=== #7 локально (10 городов) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        opts = "".join(f"<option value='{c}'>" for c in CITIES)
        page.set_content(f"<input id=c list=dl><datalist id=dl>{opts}</datalist>")
        for letter in ("А", "Б"):
            seen = walk_suggestions(page, "#c", letter)
            print(f"буква «{letter}» -> подсказки: {seen}")
        ctx.close()

        # ===== реальное поле «Город» =====
        print("\n=== #7 на стенде (72 города) ===")
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        if page.locator("input[name=email]:visible").count():
            page.fill("#email", "retest2026@kroha.test")
            page.fill("#password", "Retest123!")
            page.click("form.form-auth:has(#email) button[type='submit']")
            page.wait_for_timeout(2200)
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        page.click("a.nav-cta")
        page.wait_for_timeout(800)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        for letter in ("А", "Б", "М"):
            seen = walk_suggestions(page, "#city", letter, steps=15)
            print(f"буква «{letter}» -> подсказки: {seen}")
        page.screenshot(path=str(OUT / "s55_city.png"), full_page=True)
        ctx.close()

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
