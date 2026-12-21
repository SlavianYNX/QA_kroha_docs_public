#!/usr/bin/env python3
"""Финальная проверка созданных данных через UI."""
import json
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RESULT = su.OUT / "seed_data.json"
DATA = json.loads(RESULT.read_text(encoding="utf-8"))
BASE = su.CFG["base_url"].split("index.php")[0].rstrip("/")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        su.login(page, "admin")
        admin = BASE + "/admin.php"
        su.goto(page, admin, 700)
        tabs = page.evaluate("""() => [...document.querySelectorAll('a[href*="tab="]')]
            .map(a => ({t:(a.innerText||'').trim().slice(0,40), href:a.getAttribute('href')}))
            .filter(x => /жалоб|report|complain|moder/i.test(x.t + ' ' + x.href))""")
        print("[admin tabs]", tabs, flush=True)
        found = False
        checked = []
        for tab in tabs:
            url = tab["href"] if tab["href"].startswith("http") else BASE + "/" + tab["href"].lstrip("/")
            su.goto(page, url, 600)
            text = su.body_text(page, 8000)
            hit = "Тестовая жалоба" in text or "Тест жалобы" in text
            checked.append({"tab": tab["t"], "url": url, "found": hit,
                            "fragment": text[-200:]})
            if hit:
                found = True
        DATA["notes"].append(
            f"админка: тестовая жалоба {'найдена' if found else 'не найдена по тексту'} "
            f"в разделах жалоб; проверено: {checked[-4:]}")
        print("[complaints admin]", found, flush=True)

        su.goto(page, su.CFG["catalog_url"], 600)
        cards = page.locator("a.card, article.card, .item-card").count()
        DATA["notes"].append(f"каталог: карточек={cards}")
        print("[catalog cards]", cards, flush=True)
        ctx.close()
    except Exception as exc:
        DATA["notes"].append(f"verify error: {type(exc).__name__}: {str(exc)[:250]}")
    finally:
        RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2),
                          encoding="utf-8")
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
