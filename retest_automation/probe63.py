#!/usr/bin/env python3
"""Проба 63: #7 — showPicker() для datalist + перечисление подсказок."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CITIES = ["Москва", "Санкт-Петербург", "Казань", "Брянск", "Астрахань",
          "Ярославль", "Тверь", "Омск", "Пермь", "Тула"]


def enumerate_matches(page, letter, max_steps=10):
    """Возвращает список подсказок: k ArrowDown + Enter для k=1..max_steps."""
    results = []
    for k in range(1, max_steps + 1):
        page.fill("#c", "")
        page.click("#c")
        page.type("#c", letter, delay=60)
        page.wait_for_timeout(300)
        try:
            page.evaluate("() => document.querySelector('#c').showPicker()")
        except Exception as e:
            return [f"showPicker недоступен: {str(e)[:100]}"]
        page.wait_for_timeout(300)
        for _ in range(k):
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(100)
        page.keyboard.press("Enter")
        page.wait_for_timeout(150)
        v = page.evaluate("() => document.querySelector('#c').value")
        if v and (not results or v not in results):
            results.append(v)
        elif v in results:
            break  # закончились подсказки — значение повторилось
    return results


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 900, "height": 700})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        opts = "".join(f"<option value='{c}'>" for c in CITIES)
        page.set_content(
            "<input id=c list=dl autofocus>"
            f"<datalist id=dl>{opts}</datalist>")
        for letter in ("А", "Б", "М"):
            print(f"«{letter}» ->", enumerate_matches(page, letter))
        # контроль: ввод «Брянск» целиком
        page.fill("#c", "")
        page.click("#c")
        page.type("#c", "Брянск", delay=40)
        page.wait_for_timeout(300)
        print("полный ввод «Брянск» ->", repr(page.evaluate(
            "() => document.querySelector('#c').value")))
        browser.close()
    print("\nГотово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
