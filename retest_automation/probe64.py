#!/usr/bin/env python3
"""Проба 64: #7 — фильтрация datalist на латинице (реальные keydown).
«o»: prefix-совпадений нет, substring-совпадения есть (Boston, Moscow, Rome)."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CITIES = ["Amsterdam", "Berlin", "Boston", "Moscow", "Rome"]


def enumerate_matches(page, letter, max_steps=8):
    results = []
    for k in range(1, max_steps + 1):
        page.fill("#c", "")
        page.click("#c")
        page.type("#c", letter, delay=60)
        page.wait_for_timeout(300)
        for _ in range(k):
            page.keyboard.press("ArrowDown")
            page.wait_for_timeout(100)
        page.keyboard.press("Enter")
        page.wait_for_timeout(150)
        v = page.evaluate("() => document.querySelector('#c').value")
        if not v or v == letter:
            break
        if v not in results:
            results.append(v)
        else:
            break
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
        for letter in ("o", "r", "b"):
            print(f"«{letter}» ->", enumerate_matches(page, letter))
        browser.close()
    print("\nГотово")
    return 0


if __name__ == "__main__":
    sys.exit(main())
