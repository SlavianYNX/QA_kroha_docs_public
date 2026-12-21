#!/usr/bin/env python3
"""Проба 54: #7 — реальный попап datalist в оконном режиме (скриншот)."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CITIES = ["Москва", "Санкт-Петербург", "Казань", "Брянск", "Астрахань",
          "Ярославль", "Тверь", "Омск", "Пермь", "Тула"]


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            executable_path="C:\\Program Files\\Yandex\\YandexBrowser\\"
                            "Application\\browser.exe")
        ctx = browser.new_context(viewport={"width": 900, "height": 700})
        page = ctx.new_page()
        opts = "".join(f"<option value='{c}'>" for c in CITIES)
        page.set_content(
            "<h3>Тест datalist</h3>"
            f"<input id=c list=dl style='width:400px;font-size:18px'>"
            f"<datalist id=dl>{opts}</datalist>")
        for letter in ("А", "Б"):
            page.fill("#c", "")
            page.click("#c")
            page.type("#c", letter, delay=80)
            page.wait_for_timeout(900)
            page.screenshot(path=str(OUT / f"s54_datalist_{letter}.png"))
            print(f"буква {letter}: скрин s54_datalist_{letter}.png")
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
