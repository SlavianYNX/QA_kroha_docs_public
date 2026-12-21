#!/usr/bin/env python3
"""Допроверка #210 (описание, лимит 5000) и #216 (имя ребёнка, лимит 60)
набором с клавиатуры — критерий карточки: выделение/замена при лимите+1."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login, shot  # noqa: E402

OUT = Path(__file__).parent / "results" / "recheck_1218_c.json"
out = {}

p, browser = launch()
ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                          ignore_https_errors=True)
ctx.set_default_timeout(20000)
page = ctx.new_page()


def state(sel):
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        return {len: e.value.length, ss: e.selectionStart, se: e.selectionEnd,
                tail: e.value.slice(-20), border: getComputedStyle(e).borderColor};
    }""", sel)


try:
    login(page, "authorized")
    from sweep_g2_form import _fresh
    _fresh(page)

    # #210: описание, лимит 5000
    phrase = ("Описание тест лимита детского маркетплейса Кроха номер ")
    page.click("#description")
    page.keyboard.type(phrase * 95, delay=0)   # 95 * ~57 ≈ 5400 символов
    page.wait_for_timeout(300)
    at = state("#description")
    page.keyboard.type("ABC", delay=0)
    page.wait_for_timeout(300)
    aft = state("#description")
    out["c210"] = {"at_limit": at, "after_extra": aft}
    print("[#210] at:", json.dumps(at, ensure_ascii=False))
    print("[#210] after:", json.dumps(aft, ensure_ascii=False))

    # #216: имя ребёнка, лимит 60 (чекбокс открытки)
    if page.locator("#farewell_enabled").count():
        page.check("#farewell_enabled")
        page.wait_for_timeout(300)
        page.click("#farewell_child_name")
        page.keyboard.type("ДашаСашаМашаЛенаСветаОляТаняКатяЮляВаляНадя", delay=2)
        page.wait_for_timeout(250)
        at = state("#farewell_child_name")
        page.keyboard.type("XYZ", delay=2)
        page.wait_for_timeout(250)
        aft = state("#farewell_child_name")
        out["c216"] = {"at_limit": at, "after_extra": aft}
        print("[#216] at:", json.dumps(at, ensure_ascii=False))
        print("[#216] after:", json.dumps(aft, ensure_ascii=False))
    else:
        out["c216"] = {"error": "нет #farewell_enabled"}
        print("[#216] нет чекбокса")
    shot(page, "recheck1218c_limits")
finally:
    ctx.close()
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
