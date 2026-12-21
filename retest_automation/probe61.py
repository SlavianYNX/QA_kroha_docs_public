#!/usr/bin/env python3
"""Проба 61: #7 — Chrome, контроль фокуса документа при вводе в datalist."""
import sys
from pathlib import Path

from PIL import ImageGrab
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CITIES = ["Москва", "Санкт-Петербург", "Казань", "Брянск", "Астрахань",
          "Ярославль", "Тверь", "Омск", "Пермь", "Тула"]


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, channel="chrome",
                                    args=["--start-maximized"])
        ctx = browser.new_context(no_viewport=True)
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.goto("https://example.com")
        page.bring_to_front()
        opts = "".join(f"<option value='{c}'>" for c in CITIES)
        page.set_content(
            "<h3>Тест datalist</h3>"
            f"<input id=c list=dl autofocus style='width:400px;font-size:18px'>"
            f"<datalist id=dl>{opts}</datalist>")
        page.click("#c")
        print("фокус:", page.evaluate("() => document.hasFocus()"))
        page.type("#c", "Б", delay=120)
        page.wait_for_timeout(800)
        print("значение:", page.evaluate(
            "() => document.querySelector('#c').value"),
            "| фокус:", page.evaluate("() => document.hasFocus()"))
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(300)
        print("после ArrowDown:", repr(page.evaluate(
            "() => document.querySelector('#c').value")))
        ImageGrab.grab().save(OUT / "s61_chrome.png")
        browser.close()
    print("\nГотово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
