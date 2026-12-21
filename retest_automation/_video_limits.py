#!/usr/bin/env python3
"""Запись экрана: ввод текста до лимита и за его пределами (#205/206/210/211/216).

Заказчик просит доказательство самопроизвольного выделения/замены строки —
статичный скриншот этого не показывает. Скрипт пишет видео (Playwright
record_video) с реальным набором текста и выводит на экран факт состояния
поля: длину, рамку, счётчик.

Результат: results/videos/limit_<ID>.webm + results/videos/limit_<ID>.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, login  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "videos"
OUT.mkdir(parents=True, exist_ok=True)

TITLE_BASE = ("Кроха обьявление тест ретест лимит заголовка номер "
              "два три четыре пять ")          # без повторов 5+ одного символа


def _text(prefix, n):
    s = prefix
    while len(s) < n:
        s += prefix
    return s[:n]


def _banner(page, lines):
    """Вывести на экран факт (чтобы читалось с видео)."""
    page.evaluate("""(lines) => {
        let d = document.getElementById('qa-evidence-banner');
        if (!d) {
            d = document.createElement('div');
            d.id = 'qa-evidence-banner';
            d.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:2147483647;'
                + 'background:rgba(0,0,0,.86);color:#fff;font:14px/1.5 monospace;'
                + 'padding:10px 14px;border-radius:8px;max-width:92vw;white-space:pre-wrap;';
            document.body.appendChild(d);
        }
        d.textContent = lines.join('\\n');
    }""", lines)


def _state(page, sel):
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        const s = getComputedStyle(e);
        const l = e.id ? document.getElementById('char-limit-' + e.id.slice(0)) : null;
        return {len: e.value.length, border: s.borderColor,
                aria: e.getAttribute('aria-invalid'),
                ss: e.selectionStart, se: e.selectionEnd,
                selected: e.value.slice(e.selectionStart, e.selectionEnd).length};
    }""", sel)


def _type_until(page, sel, target, prefix, delay=25):
    """Набрать в поле ровно target символов.

    Для длинных полей (описание 5000) основную массу ставим fill,
    а последние 40 символов набираем посвидимо — на видео виден
    момент упирания в лимит.
    """
    page.click(sel)
    page.fill(sel, "")
    if target > 60:
        page.fill(sel, _text(prefix, target - 40))
        page.wait_for_timeout(200)
        page.click(sel)
        page.evaluate("e => e.setSelectionRange(e.value.length, e.value.length)",
                      page.query_selector(sel))
    have = page.eval_on_selector(sel, "e => e.value.length")
    while have < target:
        chunk = _text(prefix, min(40, target - have))
        page.keyboard.type(chunk, delay=delay)
        have += len(chunk)
        page.wait_for_timeout(60)
    # страховка: если JS обрезал раньше — фиксируем фактическую длину
    return page.eval_on_selector(sel, "e => e.value.length")


def _over_limit(page, sel, prefix, extra=5, delay=120):
    """Дописать extra символов сверх лимита — момент дефекта."""
    for i in range(extra):
        page.keyboard.type("Я", delay=delay)
        page.wait_for_timeout(150)
        st = _state(page, sel)
        _banner(page, [
            f"Дописано символов сверх лимита: {i + 1}",
            f"len={st['len']}  selection={st['ss']}..{st['se']} "
            f"(выделено {st['selected']})",
            f"рамка={st['border']}  aria-invalid={st['aria']}",
        ])
    return _state(page, sel)


CASES = [
    # (ID, селектор, лимит, id счётчика, префикс текста, чекбокс, заголовок)
    (205, "#title", 200, 5, TITLE_BASE, None, "Заголовок, лимит 200"),
    (206, "#size", 20, 6, "Размер одежды тест ретест ", None, "Размер, лимит 20"),
    (210, "#description", 5000, 8,
     "Описание лота тест ретест длинное описание для проверки лимита ", None,
     "Описание, лимит 5000"),
    (211, "#city", 100, 7, "Город тест ретест адрес доставки Москва ", None,
     "Город, лимит 100"),
    (216, "#farewell_child_name", 60, 9, "Имя ребёнка тест ретест ",
     "#farewell_enabled", "Имя ребёнка на открытке, лимит 60"),
]


def record(case, browser):
    num, sel, limit, cid, prefix, checkbox, title = case
    video_dir = OUT / f"raw_{num}"
    video_dir.mkdir(exist_ok=True)
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 900},
        record_video_dir=str(video_dir),
        record_video_size={"width": 1280, "height": 900},
    )
    page = ctx.new_page()
    page.set_default_timeout(60000)
    result = {"id": num, "field": sel, "limit": limit, "title": title}
    try:
        if not login(page):
            raise RuntimeError("нет входа")
        from sweep_g2_form import _fresh
        opened = False
        for _ in range(3):
            try:
                _fresh(page)
                opened = True
                break
            except Exception as exc:  # noqa: BLE001
                print(f"  #{num} open retry: {str(exc)[:70]}")
                page.wait_for_timeout(2000)
        if not opened:
            raise RuntimeError("форма публикации не открылась")
        if checkbox:
            page.check(checkbox)
            page.wait_for_timeout(300)

        _banner(page, [f"Дефект #{num}: {title}",
                       "Набираем текст до лимита..."])
        _type_until(page, sel, limit, prefix)
        st_limit = _state(page, sel)
        _banner(page, [f"Дефект #{num}: {title}",
                       f"Набран лимит: len={st_limit['len']}",
                       f"рамка={st_limit['border']} "
                       f"(лимит достигнут — подсветки нет)"])
        page.screenshot(path=str(OUT / f"limit_{num}_at_limit.png"))
        result["at_limit"] = st_limit

        st_over = _over_limit(page, sel, prefix, extra=5)
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / f"limit_{num}_over.png"))
        result["over_limit"] = st_over
        result["red_after_over"] = _is_red(st_over["border"])
        print(f"  #{num}: limit len={st_limit['len']} "
              f"over len={st_over['len']} border={st_over['border']}")
    except Exception as exc:  # noqa: BLE001
        result["error"] = str(exc)[:300]
        print(f"  #{num} ERROR: {str(exc)[:150]}")
        try:
            page.screenshot(path=str(OUT / f"limit_{num}_error.png"))
        except Exception:
            pass
    finally:
        try:
            video = page.video
            ctx.close()
            if video:
                dst = OUT / f"limit_{num}.webm"
                video.save_as(str(dst))
                result["video"] = dst.name
                result["video_bytes"] = dst.stat().st_size
        except Exception as exc:  # noqa: BLE001
            result["video_error"] = str(exc)[:200]
    (OUT / f"limit_{num}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def _is_red(border):
    import re
    m = re.search(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", border or "")
    return bool(m and int(m.group(1)) > 150 and int(m.group(2)) < 110
                and int(m.group(3)) < 110)


def main():
    only = [int(a) for a in sys.argv[1:]] or [c[0] for c in CASES]
    p, b = launch()
    results = []
    try:
        for case in CASES:
            if case[0] not in only:
                continue
            print(f"== #{case[0]} {case[6]}")
            results.append(record(case, b))
    finally:
        b.close()
        p.stop()
    (OUT / "summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = sum(1 for r in results if r.get("video"))
    print(f"видео: {ok}/{len(results)}")


if __name__ == "__main__":
    main()
