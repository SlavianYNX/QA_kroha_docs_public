#!/usr/bin/env python3
"""Проба 59: #7 — клик по стрелке datalist + снимок экрана."""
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
YANDEX = ("C:\\Program Files\\Yandex\\YandexBrowser\\Application\\browser.exe")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, executable_path=YANDEX)
        ctx = browser.new_context(viewport={"width": 900, "height": 700})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        page.bring_to_front()
        opts = "".join(f"<option value='{c}'>" for c in CITIES)
        page.set_content(
            "<h3>Тест datalist</h3>"
            f"<input id=c list=dl style='width:400px;font-size:18px'>"
            f"<datalist id=dl>{opts}</datalist>")
        box = page.locator("#c").bounding_box()
        # ввод буквы
        page.click("#c")
        page.type("#c", "А", delay=120)
        page.wait_for_timeout(600)
        # клик по стрелке (правый край поля)
        page.mouse.click(box["x"] + box["width"] - 14,
                         box["y"] + box["height"] / 2)
        page.wait_for_timeout(900)
        ImageGrab.grab().save(OUT / "s59_popup.png")
        print("скрин s59_popup.png; value:",
              page.evaluate("() => document.querySelector('#c').value"))
        # навигация
        for i in range(3):
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(250)
        v = page.evaluate("() => document.querySelector('#c').value")
        print("после 3 ArrowDown:", repr(v))
        ImageGrab.grab().save(OUT / "s59_after_arrow.png")
        browser.close()
    print("\nГотово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
