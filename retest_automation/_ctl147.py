#!/usr/bin/env python3
"""Контроль #147: сколько лотов без фильтра и с валидным городом."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, body_text  # noqa: E402


def found(page):
    txt = body_text(page, 9000)
    m = re.search(r"Найдено:\s*(\d+)", txt)
    return m.group(1) if m else "?"


def open_catalog(page):
    last = None
    for i in range(5):
        try:
            goto(page, CFG["catalog_url"], 1500)
            return
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("retry", i, str(exc)[:50])
            page.wait_for_timeout(5000)
    raise last


def apply_city(page, value):
    fb = page.locator("button:has-text('Фильтры')")
    if fb.count() and fb.first.is_visible():
        fb.first.click()
        page.wait_for_timeout(400)
    city = page.locator("#city, input[name=city]").first
    city.fill(value)
    page.wait_for_timeout(250)
    page.locator("button:has-text('Применить')").first.click()
    page.wait_for_timeout(1800)
    err = page.evaluate("""() => [...document.querySelectorAll(
        '.field-error,[role=alert],[class*=error]')]
        .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
        .map(e => e.innerText.trim().slice(0, 80))""")
    return found(page), err, page.url


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        open_catalog(page)
        print("без фильтра:", found(page))
        for val in ("Москва", "%%", "__"):
            open_catalog(page)
            f, err, url = apply_city(page, val)
            print(f"город={val!r}: Найдено={f} url={url} err={err[:1]}")
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
