#!/usr/bin/env python3
"""Точечная проверка #223/#224: форма возврата денег в заказе покупателя."""
import json
import sys
from pathlib import Path

from sweep_utils import BASE, OUT, CFG, goto, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PURCHASES = CFG["account_url"] + "?tab=purchases"


def main():
    p, browser = __import__("sweep_utils").launch()
    out = {}
    try:
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        login(page, "buyer")
        goto(page, PURCHASES, 500)
        hrefs = page.evaluate("""() => [...document.querySelectorAll('a.order-row')]
            .map(a => a.getAttribute('href')).filter(Boolean)""")
        origin = CFG["base_url"].split("/index.php")[0]
        urls = [h if h.startswith("http") else origin + "/" + h.lstrip("/")
                for h in hrefs[:8]]
        print("заказы:", len(urls))
        target = None
        for url in urls:
            goto(page, url, 400)
            opened = page.evaluate("""() => {
                const d = document.querySelector('details.refund-box');
                if (!d) return false;
                d.open = true;
                return !!document.querySelector('textarea[name=comment]');
            }""")
            if opened:
                target = url
                break
        print("форма возврата:", target)
        if not target:
            print("НЕ НАЙДЕНА")
            return 1

        goto(page, target, 500)
        page.evaluate("""() => {
            const d = document.querySelector('details.refund-box');
            if (d) d.open = true;
        }""")
        page.wait_for_timeout(250)

        # #223 — лимит 400 и повторный ввод
        ta = page.locator("textarea[name=comment]").first
        ta.fill("q" * 400)
        page.wait_for_timeout(200)
        n400 = len(ta.input_value())
        ta.press("z")
        page.wait_for_timeout(150)
        n401 = len(ta.input_value())
        sel = page.evaluate("() => (window.getSelection()||{}).toString ? window.getSelection().toString() : ''")
        out[223] = ("PASS" if n400 == 400 and n401 == 400 and not sel else "FAIL",
                    f"символов после 400: {n400} → {n401}, выделение={sel[:30]!r}",
                    shot(page, "g4_223"))
        print("#223:", out[223][0], out[223][1])

        # #224 — положение счётчика
        ta.fill("x" * 300)
        page.wait_for_timeout(200)
        info = page.evaluate("""() => {
            const t = document.querySelector('textarea[name=comment]');
            const c = document.querySelector('.char-limit, #char-limit-1');
            const b = [...document.querySelectorAll('button')]
                .find(b => /Запросить возврат/.test(b.innerText));
            if (!t || !c || !b) return null;
            return {
                text: c.textContent.trim().slice(0,80),
                counterTop: Math.round(c.getBoundingClientRect().top),
                fieldBottom: Math.round(t.getBoundingClientRect().bottom),
                buttonTop: Math.round(b.getBoundingClientRect().top),
                afterField: !!(c.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_PRECEDING)
            };
        }""")
        if not info:
            out[224] = ("BLOCKED", "счётчик/кнопка не найдены", "")
        else:
            good = (info["afterField"] and info["counterTop"] >= info["fieldBottom"] - 2
                    and info["counterTop"] < info["buttonTop"] and "симв" in info["text"].lower())
            out[224] = ("PASS" if good else "FAIL",
                        f"{info['text']}, под полем={info['afterField']}, "
                        f"y: поле {info['fieldBottom']} / счётчик {info['counterTop']} / кнопка {info['buttonTop']}",
                        shot(page, "g4_224"))
        print("#224:", out[224][0], out[224][1])
    finally:
        browser.close()
        p.stop()

    path = OUT / "sweep_223_224.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
