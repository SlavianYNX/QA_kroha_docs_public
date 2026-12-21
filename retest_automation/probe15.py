#!/usr/bin/env python3
"""Проба 15: клик по «Разместить» (не goto), полный список уведомлений, заказ."""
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


def login(page, cfg):
    page.goto(cfg["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("#email", cfg["accounts"]["authorized"]["login"])
    page.fill("#password", cfg["accounts"]["authorized"]["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2500)
    return "nav-user" in page.evaluate(
        "() => (document.querySelector('.nav-user')||{}).className || ''")


def main():
    cfg = load_config()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True,
                                    executable_path=cfg.get("browser_executable"))
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)
        print("вход:", login(page, cfg))

        # --- #108: клик по кнопке «Разместить» ---
        print("\n=== клик «Разместить» ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        page.click("a.nav-cta")
        page.wait_for_timeout(3000)
        print("URL:", page.url)
        print(page.evaluate("""() => ({
            h:(document.querySelector('h1,h2')||{}).innerText||'',
            visibleFields:[...document.querySelectorAll('input,textarea,select')]
                .filter(e=>e.getBoundingClientRect().width && e.type!=='hidden')
                .map(e=>({tag:e.tagName.toLowerCase(), type:e.type||'', id:e.id, name:e.name,
                          ph:e.placeholder||'',
                          label:(document.querySelector(`label[for="${e.id}"]`)||{}).innerText||''})),
            cards:[...document.querySelectorAll('a,button,label,.type-card,[class*=type]')]
                .filter(b=>b.getBoundingClientRect().width && /аукцион|объявлен|тип/i.test(b.innerText))
                .map(b=>({t:b.innerText.trim().slice(0,60), cls:(b.className||'').toString().slice(0,40),
                          href:b.getAttribute('href')})).slice(0,12)
        })"""))
        page.screenshot(path=str(OUT / "p15_post.png"), full_page=True)

        # --- #126: полный список уведомлений ---
        print("\n=== Уведомления: все тексты ===")
        page.goto("https://kupi.ktsf.ru/account.php?tab=notifications",
                  wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        print(page.evaluate("""() => {
            const main = document.querySelector('main') || document.body;
            const links = [...main.querySelectorAll('a')].filter(a=>a.innerText.trim().length>8);
            return links.map(a=>({t:a.innerText.trim().slice(0,140), h:a.getAttribute('href')}));
        }"""))

        # --- #224: заказ ---
        print("\n=== Заказ KR-000003 (order.php?id=3) ===")
        page.goto("https://kupi.ktsf.ru/order.php?id=3", wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("URL:", page.url)
        print(page.evaluate("""() => ({
            h:(document.querySelector('h1,h2')||{}).innerText||'',
            text:(document.querySelector('main')||document.body).innerText.slice(0,900),
            buttons:[...document.querySelectorAll('button,a.btn')]
                .filter(b=>b.getBoundingClientRect().width)
                .map(b=>({t:b.innerText.trim().slice(0,50), cls:(b.className||'').toString().slice(0,30),
                          href:b.getAttribute('href')})).slice(0,25)
        })"""))
        page.screenshot(path=str(OUT / "p15_order.png"), full_page=True)

        # нажмём «Вернуть деньги», если есть
        ret = page.locator("text=Вернуть деньги")
        if ret.count() and ret.first.is_visible():
            ret.first.click()
            page.wait_for_timeout(1500)
            print("\nпосле клика «Вернуть деньги»:")
            print(page.evaluate("""() => ({
                textareas:[...document.querySelectorAll('textarea')].map(t=>({
                    id:t.id, name:t.name, ph:t.placeholder, max:t.maxLength,
                    rect:[Math.round(t.getBoundingClientRect().x), Math.round(t.getBoundingClientRect().y),
                          Math.round(t.getBoundingClientRect().width), Math.round(t.getBoundingClientRect().height)]})),
                counters:[...document.querySelectorAll('[class*=counter],[class*=count],.limit')]
                    .map(c=>({cls:(c.className||'').toString().slice(0,40), text:c.innerText.slice(0,40),
                              rect:[Math.round(c.getBoundingClientRect().x), Math.round(c.getBoundingClientRect().y)]})),
                near:[...document.querySelectorAll('main *')].filter(e=>/символ/i.test(e.innerText||'')
                        && e.children.length===0)
                    .map(e=>({cls:(e.className||'').toString().slice(0,30), text:e.innerText.slice(0,60),
                              rect:[Math.round(e.getBoundingClientRect().x), Math.round(e.getBoundingClientRect().y)]})).slice(0,8)
            })"""))
            page.screenshot(path=str(OUT / "p15_return.png"), full_page=True)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
