#!/usr/bin/env python3
"""Диагностика #13: полный снимок после submit (алерты, текст, куда ушёл POST)."""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"
FORM = 'form:has(input[name="password2"])'


def main():
    p, b = launch()
    out = {"at": datetime.now().strftime("%d.%m.%Y %H:%M:%S")}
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

        uniq = f"p13d{int(time.time())}@kroha.test"
        page.fill('input[name="name"]', "Проба Диагност")
        page.fill('input[name="email"]', uniq)
        page.fill('input[name="city"]', "Москва")
        page.fill('input[name="password"]', "tttttttt")
        page.fill('input[name="password2"]', "tttttttt")
        chk = page.locator("input[type=checkbox][name=agree]").first
        if chk.count() and not chk.is_checked():
            chk.check()
        page.wait_for_timeout(300)

        # перехватываем навигацию
        resp = {"status": None, "from": None}
        page.on("request", lambda r: resp.__setitem__("from", r.url)
                if "register" in r.url else None)
        page.on("response", lambda r: resp.__setitem__("status", r.status)
                if "register" in r.url else None)

        page.click(f'{FORM} button[type=submit]')
        page.wait_for_timeout(5000)

        out["url"] = page.url
        out["post_register"] = resp
        out["errors_all"] = page.evaluate("""() => {
            const out = [];
            document.querySelectorAll('.field-error,.alert,[role=alert],'
                + '[class*=error]').forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.width > 0 && r.height > 0 && el.innerText.trim()) {
                    out.push(el.innerText.trim().slice(0, 200));
                }
            });
            return out;
        }""")
        out["form_visible"] = page.locator(f"{FORM}:visible").count() > 0
        out["pwd_value"] = page.evaluate(
            "() => { const i = document.querySelector('input[name=password]');"
            " return i ? i.value : null; }")
        out["body_head"] = page.evaluate(
            "() => document.body.innerText.slice(0, 1200)")
        print(json.dumps(out, ensure_ascii=False, indent=1))
    finally:
        b.close()
        p.stop()
    (OUT / "p13_diag_15.12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
