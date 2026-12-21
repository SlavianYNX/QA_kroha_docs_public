#!/usr/bin/env python3
"""#147: фильтр «Город» со спецсимволами — поле, результат, адрес после Применить."""
import sys
import urllib.parse
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, body_text  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"


def banner(page, lines):
    page.evaluate("""(lines) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;'
                + 'z-index:2147483647;background:rgba(0,0,0,.88);color:#fff;'
                + 'font:13px/1.5 monospace;padding:10px 14px;border-radius:8px;'
                + 'max-width:94vw;white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", lines)


def run(page, sym, tag):
    last = None
    for i in range(5):
        try:
            goto(page, CFG["catalog_url"], 1200)
            last = None
            break
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"  goto retry {i + 1}: {str(exc)[:60]}")
            page.wait_for_timeout(5000)
    if last:
        raise last
    # раскрыть фильтры
    fb = page.locator("button:has-text('Фильтры')")
    if fb.count() and fb.first.is_visible():
        fb.first.click()
        page.wait_for_timeout(500)
    city = page.locator("#city, input[name=city]").first
    if not city.count():
        print(f"[{tag}] поле Город не найдено")
        return None
    city.fill(sym)
    page.wait_for_timeout(300)
    apply = page.locator("button:has-text('Применить')").first
    apply.click()
    page.wait_for_timeout(1800)
    txt = body_text(page, 9000)
    import re
    m = re.search(r"Найдено:\s*(\d+)", txt)
    found = m.group(1) if m else "?"
    ts = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    banner(page, [
        f"Дефект #147: фильтр «Город» = {sym!r} (спецсимвол)",
        f"результат: Найдено {found} (без фильтра — все лоты)",
        f"URL после «Применить»: {page.url}",
        f"дата/время: {ts}",
    ])
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / f"ev_147_{tag}.png"))
    print(f"[{tag}] Найдено={found} URL={page.url}")
    return {"sym": sym, "found": found, "url": page.url, "at": ts}


def main():
    p, b = launch()
    results = []
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        for tag, sym in (("pct", "%%"), ("und", "__")):
            try:
                r = run(page, sym, tag)
                if r:
                    results.append(r)
            except Exception as exc:  # noqa: BLE001
                print(f"[{tag}] ERROR: {str(exc)[:150]}")
        import json
        (OUT / "ev_147.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
