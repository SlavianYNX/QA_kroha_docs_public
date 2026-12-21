#!/usr/bin/env python3
"""A/B по #13: одна и та же форма, разные пароли.

A: tttttttt (слабый) — ожидаем отклонение;
B: Qwerty123! (валидный) — ожидаем создание аккаунта.
Если A отклоняется, а B проходит — требования к паролю работают.
"""
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, body_text  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"


def attempt(page, pwd, tag):
    for i in range(3):
        try:
            goto(page, CFG["register_url"], 700)
            break
        except Exception as exc:  # noqa: BLE001
            print("goto retry", i, str(exc)[:60])
            page.wait_for_timeout(2500)
    uniq = "g1w%s@kroha.test" % (int(time.time() % 100000000))
    page.fill("#name", "Тест Пароль")
    page.fill("#email", uniq)
    page.fill("#city", "Москва")
    chk = page.locator(
        "form:has(input[name=password2]) input[type=checkbox]").first
    if chk.count() and not chk.is_checked():
        chk.check()
    page.fill("#password", pwd)
    page.fill("#password2", pwd)
    page.wait_for_timeout(300)
    filled = page.eval_on_selector("#password", "e => e.value.length")
    page.locator(
        "form:has(input[name=password2]) button[type=submit]").first.click()
    page.wait_for_timeout(3000)
    txt = body_text(page, 9000)
    created = ("kabinet" in page.url or "account" in page.url
               or "добро пожаловать" in txt.lower())
    state = page.evaluate("""() => {
        const p = document.querySelector('#password');
        const form = document.querySelector('form:has(input[name=password2])');
        return {pwd_len: p ? p.value.length : -1,
                form_visible: !!(form && form.getBoundingClientRect().width),
                alert: [...document.querySelectorAll(
                    '[role=alert],.field-error,.alert')]
                    .filter(e => e.getBoundingClientRect().width
                            && e.innerText.trim())
                    .map(e => e.innerText.trim().slice(0, 100))};
    }""")
    print(f"[{tag}] pwd={pwd!r} filled={filled} -> created={created} "
          f"URL={page.url} pwd_len_after={state['pwd_len']} "
          f"form={state['form_visible']}")
    for a in state["alert"][:4]:
        print(f"   alert: {a}")
    page.screenshot(path=str(OUT / f"ev_13_{tag}.png"))
    return {"tag": tag, "pwd": pwd, "created": created,
            "url": page.url, "filled": filled, "alerts": state["alert"],
            "at": datetime.now().strftime("%d.%m.%Y %H:%M:%S")}


def main():
    p, b = launch()
    results = []
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        results.append(attempt(page, "tttttttt", "A_weak"))
        results.append(attempt(page, "Qwerty123!", "B_strong"))
        ctx.close()
    finally:
        b.close()
        p.stop()
    import json
    (OUT / "ev_13_ab.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("A created:", results[0]["created"], "| B created:",
          results[1]["created"])


if __name__ == "__main__":
    main()
