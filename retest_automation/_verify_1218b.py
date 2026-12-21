#!/usr/bin/env python3
"""Допроверка группы лимитов (#206 размер, #211 город) набором с клавиатуры
и доступность register.php из интерфейса (18.12.2026).

Дефект #205-группы: при лимите+1 введенная строка выделяется и заменяется.
Прошлый чекер мерил красную рамку через page.fill (повторяющиеся символы
сбрасывали поле в 0) — неверный критерий. Здесь: реальный набор varied-текста.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login, shot  # noqa: E402

OUT = Path(__file__).parent / "results" / "recheck_1218_b.json"
out = {}

p, browser = launch()
ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                          ignore_https_errors=True)
ctx.set_default_timeout(15000)
page = ctx.new_page()


def state(sel):
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        return {len: e.value.length, ss: e.selectionStart, se: e.selectionEnd,
                tail: e.value.slice(-20),
                border: getComputedStyle(e).borderColor,
                aria: e.getAttribute('aria-invalid')};
    }""", sel)


def typing_test(sel, text, extra="ZXY"):
    """Набрать text, затем extra-символы; замер до/после."""
    res = {}
    page.click(sel)
    page.keyboard.type(text, delay=2)
    page.wait_for_timeout(250)
    res["at_limit"] = state(sel)
    page.keyboard.type(extra, delay=2)
    page.wait_for_timeout(250)
    res["after_extra"] = state(sel)
    return res


try:
    login(page, "authorized")
    from sweep_g2_form import _fresh
    _fresh(page)

    # #206: размер, лимит 20
    out["c206"] = typing_test("#size", "Новогодний комбинезон размер", "ABC")
    print("[#206]", json.dumps(out["c206"], ensure_ascii=False))

    # #211: город, лимит 100 (кириллица, без повторов)
    city = ("Санкт-Петербург Санкт-Петербург Санкт-Петербург Санкт-Петербург "
            "Санкт-Петербург Санкт-Петербург Санкт-Петербург Санкт-Петербург "
            "Санкт-Петербург Санкт-Петербург Санкт-Петербург")[:100]
    out["c211"] = typing_test("#city", city, "XYZ")
    print("[#211] len city-text:", len(city))
    print("[#211]", json.dumps(out["c211"], ensure_ascii=False))
    shot(page, "recheck1218b_limits")

    # доступность register.php из интерфейса + ссылки на него
    goto(page, CFG["base_url"], 900)
    out["register_links"] = page.evaluate("""() => [...document.querySelectorAll(
        'a[href*="register"]')]
        .map(a => (a.innerText || '').trim().slice(0, 40) + ' -> ' + a.getAttribute('href'))""")
    print("[register links]", out["register_links"])

    # #243: register.php в чистом контексте (без входа) — H1?
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 720},
                               ignore_https_errors=True)
    pg2 = ctx2.new_page()
    goto(pg2, CFG["register_url"], 1500)
    out["register_fresh"] = pg2.evaluate("""() => ({
        url: location.href,
        h1: [...document.querySelectorAll('h1')]
            .filter(e => e.offsetParent !== null)
            .map(e => (e.innerText || '').trim().slice(0, 60)),
        h2: [...document.querySelectorAll('h2')]
            .filter(e => e.offsetParent !== null)
            .map(e => (e.innerText || '').trim().slice(0, 60))})""")
    print("[register fresh]", json.dumps(out["register_fresh"], ensure_ascii=False))
    shot(pg2, "recheck1218b_register")
    ctx2.close()
finally:
    ctx.close()
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
