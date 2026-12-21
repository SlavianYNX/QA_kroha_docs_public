#!/usr/bin/env python3
"""Точечная перепроверка спорных пунктов отчёта 17.12 (18.12.2026).

#56 — что открывается по клику «Разместить объявление» (форма/страница или
      окно выбора). По карточке: баг = окно выбора объявление/аукцион.
#205 — выделение/замена строки при 201-м символе (карточка дефекта), набор
      с реальной клавиатуры, замер selectionStart/End и значения.
#242 — последовательность уровней заголовков каталога (сейчас H2 или H3?).
#243 — H1 на отдельной странице register.php.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login, shot  # noqa: E402

OUT = Path(__file__).parent / "results" / "recheck_1218.json"
out = {}

p, browser = launch()
ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                          ignore_https_errors=True)
ctx.set_default_timeout(15000)
page = ctx.new_page()
try:
    # ---------------- #56: быстрое действие «Разместить объявление» --------
    login(page, "authorized")
    goto(page, CFG["account_url"], 900)
    page.click("a.quick-action.is-primary")
    page.wait_for_timeout(900)
    m56 = page.evaluate("""() => {
        const vis = e => e.getBoundingClientRect().width &&
            getComputedStyle(e).visibility !== 'hidden';
        const modals = [...document.querySelectorAll(
            '.post-modal, [role=dialog], .modal')]
            .filter(e => !/cookie/i.test(e.className || '') && vis(e))
            .map(e => (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 600));
        return {
            url: location.href,
            modals: modals,
            choice: !!document.querySelector(
                '.post-modal a[href*="post"], .post-modal .post-type'),
            form: !!document.querySelector(
                '.post-modal #title, .post-modal [name=title]'),
            page_form: !!document.querySelector('#title')
        };
    }""")
    out["c56"] = m56
    shot(page, "recheck1218_056")
    print("[#56] url=%s modals=%d form_in_modal=%s choice=%s" % (
        m56["url"], len(m56["modals"]), m56["form"], m56["choice"]))
    for i, t in enumerate(m56["modals"]):
        print("  modal[%d]: %s" % (i, t[:400]))
    # закрыть модалку, если открыта
    for sel in (".post-modal-close", ".modal-close", "[data-close]"):
        loc = page.locator(sel)
        if loc.count():
            try:
                loc.first.click(timeout=1200)
                page.wait_for_timeout(300)
                break
            except Exception:
                pass

    # ---------------- #205: выделение/замена при 201-м символе -------------
    from sweep_g2_form import _fresh
    _fresh(page)  # чистая форма создания лота («Разместить» → Объявление)

    def st():
        return page.evaluate("""() => {
            const e = document.querySelector('#title');
            if (!e) return null;
            return {len: e.value.length, ss: e.selectionStart,
                    se: e.selectionEnd, tail: e.value.slice(-25),
                    border: getComputedStyle(e).borderColor};
        }""")

    snap = {}
    if page.locator("#title").count():
        page.click("#title")
        page.keyboard.type("Кроха тест выделения лимита заголовка объявления номер "
                           "два три четыре пять шесть семь восемь девять десять "
                           "одиннадцать двенадцать тринадцать четырнадцать "
                           "пятнадцать шестнадцать семнадцать восемнадцать")
        page.wait_for_timeout(300)
        snap["at_200"] = st()
        page.keyboard.type("Z")
        page.wait_for_timeout(250)
        snap["after_201"] = st()
        page.keyboard.type("Y")
        page.wait_for_timeout(250)
        snap["after_202"] = st()
        # визуально: выделение видно?
        snap["selection_visible"] = page.evaluate("""() => {
            const e = document.querySelector('#title');
            e.focus();
            return {ss: e.selectionStart, se: e.selectionEnd};
        }""")
        shot(page, "recheck1218_205")
    else:
        snap["error"] = "поле #title не найдено"
    out["c205"] = snap
    print("[#205]", json.dumps(snap, ensure_ascii=False))

    # ---------------- #242: уровни заголовков каталога ---------------------
    goto(page, CFG["catalog_url"], 1300)
    h242 = page.evaluate("""() => [...document.querySelectorAll(
        'h1,h2,h3,h4,h5,h6')]
        .filter(e => e.offsetParent !== null)
        .map(e => e.tagName + ':' + (e.innerText || '').trim().slice(0, 30))""")
    out["c242"] = h242
    print("[#242]", h242[:16])

    # ---------------- #243: H1 на register.php ----------------------------
    goto(page, "https://cu890693.tw1.ru/register.php", 1300)
    h243 = page.evaluate("""() => ({
        h1: [...document.querySelectorAll('h1')]
            .filter(e => e.offsetParent !== null)
            .map(e => (e.innerText || '').trim().slice(0, 60)),
        h2: [...document.querySelectorAll('h2')]
            .filter(e => e.offsetParent !== null)
            .map(e => (e.innerText || '').trim().slice(0, 60)),
        url: location.href})""")
    out["c243"] = h243
    shot(page, "recheck1218_243")
    print("[#243]", json.dumps(h243, ensure_ascii=False))
finally:
    ctx.close()
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
