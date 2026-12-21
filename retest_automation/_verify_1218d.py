#!/usr/bin/env python3
"""#216: имя ребёнка, лимит 60 — набор 60 + 3 лишних символа с клавиатуры."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import launch, login  # noqa: E402

OUT = Path(__file__).parent / "results" / "recheck_1218_d.json"


def state(page, sel):
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        return {len: e.value.length, ss: e.selectionStart, se: e.selectionEnd,
                tail: e.value.slice(-20), border: getComputedStyle(e).borderColor};
    }""", sel)


p, browser = launch()
ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                          ignore_https_errors=True)
ctx.set_default_timeout(20000)
page = ctx.new_page()
out = {}
try:
    login(page, "authorized")
    from sweep_g2_form import _fresh
    _fresh(page)
    if not page.locator("#farewell_enabled").count():
        out = {"error": "нет #farewell_enabled"}
    else:
        page.check("#farewell_enabled")
        page.wait_for_timeout(300)
        text = ("ДашаСашаМашаЛенаСветаОляТаняКатяЮляВаляНадяИраГаляРаяЗоя"
                "ПоляКира")[:60]
        page.click("#farewell_child_name")
        page.keyboard.type(text, delay=2)
        page.wait_for_timeout(250)
        at = state(page, "#farewell_child_name")
        page.keyboard.type("XYZ", delay=2)
        page.wait_for_timeout(250)
        aft = state(page, "#farewell_child_name")
        out = {"text_len": len(text), "at_limit": at, "after_extra": aft}
        print("[#216] text_len:", len(text))
        print("[#216] at:", json.dumps(at, ensure_ascii=False))
        print("[#216] after:", json.dumps(aft, ensure_ascii=False))
finally:
    ctx.close()
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
