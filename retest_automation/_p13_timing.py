#!/usr/bin/env python3
"""Тайминг ошибки #13: когда появляется field-error после submit (1.2с vs 4с)."""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"
FORM = 'form:has(input[name="password2"])'


def err_now(page):
    return page.evaluate("""(name) => {
        const i = document.querySelector('input[name="' + name + '"]');
        if (!i) return 'NO_INPUT';
        const row = i.closest('.form-row') || i.parentElement || i;
        const e = row.querySelector('.field-error, .error, [role=alert]');
        if (!e) return '';
        const r = e.getBoundingClientRect();
        return (r.width && r.height) ? e.innerText.trim().slice(0, 80) : '';
    }""", "password")


def main():
    p, b = launch()
    out = {"at": datetime.now().strftime("%d.%m.%Y %H:%M:%S"), "timeline": []}
    try:
        page = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(30000)
        for i in range(6):
            try:
                goto(page, CFG["register_url"], 1500)
                break
            except Exception as e:
                print(f"goto retry {i}: {str(e)[:60]}")
                time.sleep(4)
        uniq = f"p13t{int(time.time())}@kroha.test"
        page.fill('input[name="name"]', "Проба Тайм")
        page.fill('input[name="email"]', uniq)
        page.fill('input[name="city"]', "Москва")
        page.fill('input[name="password"]', "tttttttt")
        page.fill('input[name="password2"]', "tttttttt")
        chk = page.locator("input[type=checkbox][name=agree]").first
        if chk.count() and not chk.is_checked():
            chk.check()
        page.wait_for_timeout(300)
        t0 = time.time()
        page.click(f'{FORM} button[type=submit]')
        for i in range(12):
            page.wait_for_timeout(500)
            e = err_now(page)
            out["timeline"].append({"ms": int((time.time() - t0) * 1000),
                                    "err": e, "url": page.url})
            print(out["timeline"][-1])
            if e and e != "NO_INPUT":
                break
        out["final_err"] = err_now(page)
        out["url"] = page.url
        print("FINAL:", out["final_err"], "|", out["url"])
    finally:
        b.close()
        p.stop()
    (OUT / "p13_timing_15.12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
