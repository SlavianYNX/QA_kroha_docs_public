#!/usr/bin/env python3
"""Probe: реальный набор текста в поле «Заголовок» до лимита и за ним (#205).

Проверяет, воспроизводится ли самопроизвольное выделение и замена строки
при наборе 201-го символа (на десктопе, Win11/Yandex 26.8).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, shot  # noqa: E402

BASE_TEXT = ("Кроха обьявление тест ретест лимит заголовка номер "
             "два три четыре пять ")          # без повторов 5+ одного символа


def state(page, sel):
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        return {
            len: e.value.length,
            maxlength: e.getAttribute('maxlength'),
            ss: e.selectionStart, se: e.selectionEnd,
            selected: e.value.slice(e.selectionStart, e.selectionEnd).length,
            aria: e.getAttribute('aria-invalid'),
            border: getComputedStyle(e).borderColor
        };
    }""", sel)


def open_form(page):
    from sweep_g2_form import _fresh
    from sweep_utils import login
    page.set_default_timeout(60000)
    if not login(page):
        raise RuntimeError("нет входа")
    for attempt in range(3):
        try:
            _fresh(page)
            return
        except Exception as exc:  # noqa: BLE001
            print("open_form retry", attempt, str(exc)[:80])
            page.wait_for_timeout(2000)
    raise RuntimeError("не удалось открыть форму публикации")


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        open_form(page)
        page.click("#title")
        # набираем ровно 200 символов
        text = BASE_TEXT
        while len(text) < 200:
            text += BASE_TEXT
        text = text[:200]
        page.keyboard.type(text, delay=0)
        page.wait_for_timeout(300)
        s200 = state(page, "#title")
        print("after 200:", s200)

        page.keyboard.type("X", delay=30)   # 201-й символ
        page.wait_for_timeout(300)
        s201 = state(page, "#title")
        print("after 201:", s201)
        shot(page, "probe_205_after201")

        page.keyboard.type("Y", delay=30)   # 202-й символ
        page.wait_for_timeout(300)
        s202 = state(page, "#title")
        print("after 202:", s202)
        shot(page, "probe_205_after202")

        # что осталось в поле (первые/последние 40 символов)
        val = page.eval_on_selector("#title", "e => e.value")
        print("value len:", len(val))
        print("value head:", val[:60])
        print("value tail:", val[-60:])
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
