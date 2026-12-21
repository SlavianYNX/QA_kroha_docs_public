#!/usr/bin/env python3
"""Проба 11: обследование авторизованных страниц — post.php, уведомления, кабинет."""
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


def main():
    cfg = load_config()
    acc = cfg["accounts"]["authorized"]

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=cfg.get("browser_executable"),
        )
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(15000)

        # --- вход ---
        page.goto(cfg["login_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        page.fill("#email", acc["login"])
        page.fill("#password", acc["password"])
        page.click("form button[type='submit']")
        page.wait_for_timeout(2500)
        print("после входа URL:", page.url)
        print("заголовок:", page.title())

        # --- форма лота ---
        print("\n=== post.php ===")
        page.goto(cfg["post_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        print("URL:", page.url)
        print(page.evaluate("""() => {
            const out = {inputs: [], buttons: [], texts: []};
            document.querySelectorAll('input,textarea,select').forEach(el=>{
                const r=el.getBoundingClientRect();
                out.inputs.push({tag:el.tagName.toLowerCase(), type:el.type||'',
                    id:el.id, name:el.name||'', ph:el.placeholder||'',
                    cls:(el.className||'').toString().slice(0,40),
                    vis: !!r.width, rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width)]});
            });
            document.querySelectorAll('button,a.btn,[role=button]').forEach(el=>{
                const r=el.getBoundingClientRect();
                if(!r.width) return;
                out.buttons.push({tag:el.tagName.toLowerCase(), text:(el.innerText||'').trim().slice(0,40),
                    cls:(el.className||'').toString().slice(0,40), id:el.id});
            });
            return out;
        }"""))
        page.screenshot(path=str(OUT / "p11_post.png"), full_page=True)

        # --- кабинет ---
        print("\n=== Мой кабинет ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        links = page.evaluate("""() => [...document.querySelectorAll('a')]
            .filter(a=>a.getBoundingClientRect().width)
            .map(a=>({t:(a.innerText||'').trim().slice(0,30), h:a.getAttribute('href')}))""")
        for l in links:
            if any(k in (l["t"] or "").lower() for k in
                   ("кабинет", "уведомлен", "покуп", "продав", "профил")):
                print("  ", l)

        # перейти в кабинет
        for href in ("/cabinet.php", "/profile.php", "/cabinet", "/me.php"):
            try:
                page.goto("https://kupi.ktsf.ru" + href, wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                if "404" not in page.title() and page.locator("main").count():
                    txt = page.locator("main").inner_text()[:400]
                    if "404" not in txt[:100]:
                        print(f"\n-- {href} -> OK, URL={page.url}")
                        print(txt.replace("\n", " | ")[:400])
                        page.screenshot(path=str(OUT / "p11_cabinet.png"), full_page=True)
                        break
            except Exception as e:
                print(href, "err", str(e)[:100])

        # --- уведомления ---
        print("\n=== Уведомления ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        try:
            page.click("text=Уведомления", timeout=5000)
        except Exception:
            try:
                page.click("#navBurger", timeout=3000)
                page.wait_for_timeout(500)
                page.click("text=Уведомления", timeout=5000)
            except Exception as e:
                print("не удалось открыть:", str(e)[:200])
        page.wait_for_timeout(2000)
        print("URL:", page.url)
        print(page.evaluate("""() => {
            const out=[];
            document.querySelectorAll('a,li,div').forEach(el=>{
                const t=(el.innerText||'').trim();
                if(t && t.length<80 && /отзыв|отклон|уведомлен/i.test(t) && el.children.length<3)
                    out.push({tag:el.tagName.toLowerCase(), cls:(el.className||'').toString().slice(0,40),
                              text:t, href:el.getAttribute('href')});
            });
            return out.slice(0,20);
        }"""))
        page.screenshot(path=str(OUT / "p11_notifications.png"), full_page=True)

        # --- покупки / возврат ---
        print("\n=== Покупки / возврат ===")
        page.goto(cfg["base_url"], wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        for t in ("Мой кабинет", "Мои покупки", "Покупки"):
            try:
                page.click(f"text={t}", timeout=4000)
                page.wait_for_timeout(1500)
                print(f"клик '{t}' -> {page.url}")
            except Exception as e:
                print(f"клик '{t}' не удался: {str(e)[:80]}")
        print(page.evaluate("""() => {
            const out={links:[], buttons:[]};
            document.querySelectorAll('a').forEach(a=>{
                const t=(a.innerText||'').trim();
                if(t && /покуп|заказ|возврат|кабинет/i.test(t))
                    out.links.push({t:t.slice(0,40), h:a.getAttribute('href')});
            });
            document.querySelectorAll('button').forEach(b=>{
                const t=(b.innerText||'').trim();
                if(t && /возврат|вернуть/i.test(t))
                    out.buttons.push(t.slice(0,40));
            });
            return out;
        }"""))
        page.screenshot(path=str(OUT / "p11_purchases.png"), full_page=True)

        browser.close()
    print("\nГотово:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
