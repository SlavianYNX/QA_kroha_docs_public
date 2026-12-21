#!/usr/bin/env python3
"""Точная проверка #74/#150: поведение плашки сравнения после «Очистить»."""
import json
import sys

import sweep_utils as su
from sweep_utils import CFG, OUT, goto, shot
from sweep_utils import launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CATALOG = CFG["catalog_url"]


def state(page):
    return page.evaluate("""() => {
        const b = document.querySelector('.compare-bar');
        if (!b) return {present:false};
        const r = b.getBoundingClientRect();
        return {present:true, visible: getComputedStyle(b).display !== 'none' && r.height > 0,
                top: Math.round(r.top), bottom: Math.round(r.bottom),
                text: b.innerText.trim().slice(0,180),
                buttons: [...b.querySelectorAll('button,a')].map(e => e.innerText.trim()).filter(Boolean)};
    }""")


def main():
    pw, browser = launch()
    out = {}
    try:
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        goto(page, CATALOG, 500)
        cards = page.locator("[data-compare-toggle]")
        print("карточек:", cards.count())
        for i in range(min(3, cards.count())):
            cards.nth(i).click(timeout=4000)
            page.wait_for_timeout(200)
        before = state(page)
        print("до очистки:", before)
        clear = page.locator(".compare-bar :text('Очистить')").first
        print("кнопка Очистить:", clear.count())
        if clear.count():
            clear.click(timeout=4000)
            page.wait_for_timeout(250)
        confirm = page.locator(".compare-bar :text('Очистить список')").first
        if confirm.count():
            confirm.click(timeout=4000)
            page.wait_for_timeout(350)
        after_clear = state(page)
        print("после очистки:", after_clear)

        cards = page.locator("[data-compare-toggle]")
        if cards.count():
            cards.first.click(timeout=4000)
            page.wait_for_timeout(300)
        after_readd = state(page)
        print("после повторного добавления:", after_readd)
        sh = shot(page, "g8_74_150")

        # #74: плашка не должна уезжать в конец страницы
        moved_down = (before.get("visible") and after_readd.get("visible")
                      and after_readd["top"] > before["top"] + 250)
        out[74] = ("FAIL" if moved_down else "PASS",
                   f"до: {before}; после очистки: {after_clear}; после повторного добавления: {after_readd}",
                   sh)
        # #150: кнопка «Очистить список» не должна оставаться при 1 лоте
        has_clear = "Очистить список" in after_readd.get("text", "") or \
                    any("Очистить список" in b for b in after_readd.get("buttons", []))
        out[150] = ("FAIL" if has_clear else "PASS",
                    f"после очистки: {after_clear}; после добавления 1 лота: {after_readd}", sh)
        ctx.close()
    finally:
        browser.close()
        pw.stop()

    (OUT / "sweep_74_150.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", {k: v[0] for k, v in out.items()})


if __name__ == "__main__":
    main()
