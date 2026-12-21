#!/usr/bin/env python3
"""Диагностический скрипт: запуск Яндекс Браузера + сбор реальных селекторов стенда.

Запуск:  python probe_stand.py
Результат: консольный отчёт + скриншоты в results/probe_*.png
"""
import os
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
OUT.mkdir(exist_ok=True)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def dump(page, title):
    print("\n" + "=" * 70)
    print(title, "| URL:", page.url)
    print("=" * 70)
    data = page.evaluate(
        """() => {
        const pick = (el) => ({
            tag: el.tagName.toLowerCase(),
            text: (el.innerText || el.value || '').trim().slice(0, 60),
            cls: (el.className && el.className.toString ? el.className.toString() : '').slice(0, 80),
            id: el.id || '',
            testid: el.getAttribute('data-testid') || '',
            name: el.getAttribute('name') || '',
            ph: el.getAttribute('placeholder') || '',
            type: el.getAttribute('type') || '',
        });
        const visible = (el) => {
            const r = el.getBoundingClientRect();
            const s = getComputedStyle(el);
            return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
        };
        return {
            buttons: [...document.querySelectorAll('button, a[role=button], .btn')]
                .filter(visible).map(pick),
            links: [...document.querySelectorAll('a')].filter(visible).map(pick),
            inputs: [...document.querySelectorAll('input, textarea, select')]
                .filter(visible).map(pick),
        };
    }"""
    )
    for group in ("buttons", "links", "inputs"):
        print(f"\n--- {group} ({len(data[group])}) ---")
        for item in data[group][:60]:
            print("   ", item)


def main():
    cfg = load_config()
    base_url = cfg["base_url"]
    exe = cfg.get("browser_executable")
    print("Браузер:", exe or "(chromium из playwright)")
    if exe and not os.path.exists(exe):
        print("ОШИБКА: исполняемый файл браузера не найден")
        return 1

    with sync_playwright() as p:
        kwargs = {"headless": cfg["headless"], "slow_mo": cfg["slow_mo"]}
        if exe:
            kwargs["executable_path"] = exe
        browser = p.chromium.launch(**kwargs)
        print("Версия браузера:", browser.version)
        ctx = browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        page.set_default_timeout(cfg["timeout"])

        page.goto(base_url, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)
        print("User-Agent:", page.evaluate("navigator.userAgent"))
        page.screenshot(path=str(OUT / "probe_01_home.png"), full_page=True)
        dump(page, "1. ГЛАВНАЯ")

        for label, shot in (("Найти вещь", "probe_02_catalog.png"),
                            ("Фильтры", "probe_03_filters.png")):
            try:
                page.get_by_text(label, exact=True).first.click(timeout=8000)
                page.wait_for_timeout(2000)
                page.screenshot(path=str(OUT / shot), full_page=True)
                dump(page, label.upper())
            except Exception as e:
                print(f"\n[!] Не удалось нажать «{label}»: {str(e)[:200]}")

        # Проверка валидации фильтров (#219–222)
        try:
            page.fill("input[name='priceFrom'], [placeholder*='Цена от']", "0567")
            page.fill("input[name='priceTo'], [placeholder*='Цена до']", "0893")
            page.get_by_text("Применить", exact=True).first.click(timeout=8000)
            page.wait_for_timeout(1500)
            page.screenshot(path=str(OUT / "probe_04_filter_apply.png"), full_page=True)
            dump(page, "ПОСЛЕ «ПРИМЕНИТЬ» (0567-0893)")
        except Exception as e:
            print(f"\n[!] Прогон фильтра не удался: {str(e)[:300]}")

        browser.close()
    print("\nГотово. Скриншоты:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
