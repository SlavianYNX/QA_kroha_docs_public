#!/usr/bin/env python3
"""Проба 57: #7 — перечисление подсказок datalist через ArrowDown+Enter
(окно, локальный контроль; bring_to_front)."""
import sys
from pathlib import Path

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

        # отладка: печатаем «Б», пробуем Enter
        page.click("#c")
        page.type("#c", "Б", delay=100)
        page.wait_for_timeout(800)
        print("после ввода «Б»:", page.evaluate(
            "() => document.querySelector('#c').value"))
        page.keyboard.press("Enter")
        page.wait_for_timeout(300)
        print("после Enter:", page.evaluate(
            "() => document.querySelector('#c').value"))
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(300)
        print("после ArrowDown:", page.evaluate(
            "() => document.querySelector('#c').value"))

        # перечисление подсказок для «А»: k нажатий ArrowDown + Enter
        print("\nперечисление для «А»:")
        for k in range(1, 8):
            page.fill("#c", "")
            page.click("#c")
            page.type("#c", "А", delay=100)
            page.wait_for_timeout(500)
            for _ in range(k):
                page.keyboard.press("ArrowDown")
                page.wait_for_timeout(120)
            page.keyboard.press("Enter")
            page.wait_for_timeout(250)
            v = page.evaluate("() => document.querySelector('#c').value")
            print(f"  {k}xArrowDown+Enter -> {v!r}")
        browser.close()
    print("\nГотово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
