#!/usr/bin/env python3
"""Проба 10: список ресурсов, дающих 404/5xx на ключевых страницах."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    cfg = load_config()
    base = cfg["base_url"]
    urls = [
        ("главная", base),
        ("каталог", base + "?type=all"),
        ("регистрация", cfg["register_url"]),
        ("модалка входа", base),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=cfg.get("browser_executable"),
        )
        page = browser.new_context(viewport={"width": 1280, "height": 720}).new_page()
        for name, url in urls:
            bad = []
            page.on("response", lambda r: bad.append((r.status, r.url))
                    if r.status >= 400 else None)
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(2500)
            if name == "модалка входа":
                try:
                    page.click("a.nav-auth", timeout=4000)
                    page.wait_for_timeout(1500)
                except Exception:
                    pass
            print(f"--- {name}: {len(bad)} ошибок")
            for st, u in bad:
                print(f"    {st} {u}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
