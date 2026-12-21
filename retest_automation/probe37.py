#!/usr/bin/env python3
"""Проба 37: #108 — финальный вердикт: данные формы при смене типа лота (туда-обратно)."""
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
OUT = BASE_DIR / "results"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def load_config():
    with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def login(page, cfg, acc):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1200)
    if page.locator("input[name=email]:visible").count() == 0:
        return True
    page.fill("#email", acc["login"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2200)
    return page.locator("#email").count() == 0


SNAP = """() => { const g=s=>{const e=document.querySelector(s);return e?e.value:null;};
    return {title:g('#title'), desc:g('#description'), price:g('#price'),
            city:g('#city'), cat:g('#category'), cond:g('#condition_label'),
            age_min:g('#age_min'), age_max:g('#age_max'),
            start_price:g('#start_price'), bin_price:g('#bin_price'),
            warnings:[...document.querySelectorAll('[class*=warn],[class*=alert],'
                + '[role=alert],[class*=notice]')]
                .filter(e=>e.getBoundingClientRect().width)
                .map(e=>e.innerText.trim().slice(0,140))}; }"""


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg, cfg["accounts"]["authorized"]))

        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.click("a.nav-cta")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1800)

        page.fill("#title", "Тест ретеста 108")
        page.fill("#description", "Описание лота для проверки дефекта 108.")
        page.fill("#price", "1000")
        page.fill("#city", "Москва")
        page.select_option("#category", index=1)
        page.select_option("#condition_label", index=1)
        page.fill("#age_min", "0")
        page.fill("#age_max", "3")
        print("\n1) Объявление (заполнено):", page.evaluate(SNAP))

        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Аукцион')")
        page.wait_for_timeout(1500)
        print("2) Аукцион:", page.evaluate(SNAP))
        page.screenshot(path=str(OUT / "s37_auction.png"), full_page=True)

        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        back = page.evaluate(SNAP)
        print("3) Объявление (назад):", back)
        page.screenshot(path=str(OUT / "s37_back.png"), full_page=True)

        # вердикт
        ok = (back["title"] == "Тест ретеста 108"
              and back["price"] == "1000"
              and back["desc"] == "Описание лота для проверки дефекта 108."
              and back["city"] == "Москва")
        print("\nВЕРДИКТ #108:", "PASSED — все данные сохранены" if ok
              else "FAILED — данные потеряны")

        ctx.close()
        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
