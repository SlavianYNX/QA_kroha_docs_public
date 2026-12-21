#!/usr/bin/env python3
"""Уточнение по #13: почему форма с паролем tttttttt не отправляется."""
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, body_text  # noqa: E402


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        for attempt in range(3):
            try:
                goto(page, CFG["register_url"], 700)
                break
            except Exception as exc:  # noqa: BLE001
                print("goto retry", attempt, str(exc)[:60])
                page.wait_for_timeout(2500)
        uniq = "g1w%s@kroha.test" % (int(time.time()) % 100000000)
        page.fill("#name", "Слабый Тест")
        page.fill("#email", uniq)
        page.fill("#city", "Москва")
        chk = page.locator(
            "form:has(input[name=password2]) input[type=checkbox]").first
        if chk.count() and not chk.is_checked():
            chk.check()
        page.fill("#password", "tttttttt")
        page.fill("#password2", "tttttttt")
        page.wait_for_timeout(300)
        page.locator(
            "form:has(input[name=password2]) button[type=submit]").first.click()
        page.wait_for_timeout(2500)

        state = page.evaluate("""() => {
            const form = document.querySelector('form:has(input[name=password2])');
            const invalid = [...form.querySelectorAll('[aria-invalid=true]')]
                .map(e => e.name || e.id || e.tagName);
            const errs = [...form.querySelectorAll(
                '.field-error,.alert,[role=alert],[class*=error]')]
                .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
                .map(e => e.innerText.trim().slice(0, 120));
            const pwd = document.querySelector('#password');
            return {invalid, errs, pwd_len: pwd ? pwd.value.length : -1,
                    pwd_placeholder: pwd ? pwd.placeholder : ''};
        }""")
        print(datetime.now().strftime("%H:%M:%S"), "URL:", page.url)
        print("invalid:", state["invalid"])
        print("pwd_len:", state["pwd_len"], state["pwd_placeholder"])
        for e in state["errs"]:
            print(" err:", e)
        txt = body_text(page, 9000)
        print("создан:", "kabinet" in page.url or "account" in page.url
              or "добро пожаловать" in txt.lower())
        page.screenshot(path=str(
            Path(__file__).resolve().parent / "results" / "evidence_1212"
            / "ev_13_diag.png"))
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
