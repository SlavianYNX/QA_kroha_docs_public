#!/usr/bin/env python3
"""Проба 58: #7 — снимок экрана (OS) с открытой подсказкой datalist."""
import sys
import time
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
        page.click("#c")
        page.type("#c", "А", delay=120)
        page.wait_for_timeout(1000)
        # снимок всего экрана
        shot = OUT / "s58_screen_A.png"
        ImageGrab.grab().save(shot)
        print("скрин:", shot)
        # пробуем стрелки и Enter, затем снова снимок
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(400)
        ImageGrab.grab().save(OUT / "s58_screen_arrow.png")
        print("value:", page.evaluate("() => document.querySelector('#c').value"))
        browser.close()
    print("\nГотово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
