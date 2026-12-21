#!/usr/bin/env python3
"""Создание на cu890693.tw1.ru учёток, предоставленных пользователем."""
import json
import sys
from pathlib import Path

from sweep_utils import CFG, OUT, goto, err_texts, body_text, shot
import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FORM = "form:has(input[name=password2])"
ACCOUNTS = [
    ("masha@kroha.test", "Demo123!", "Маша", "Москва"),
    ("anna@kroha.test", "Demo123!", "Анна", "Москва"),
]
RESULT = OUT / "seed_accounts.json"


def register(page, email, password, name, city):
    goto(page, CFG["register_url"], 500)
    page.fill(f"{FORM} input[name=name]", name)
    page.fill(f"{FORM} input[name=email]", email)
    page.fill(f"{FORM} input[name=city]", city)
    page.fill(f"{FORM} input[name=password]", password)
    page.fill(f"{FORM} input[name=password2]", password)
    agree = page.locator(f"{FORM} input[name=agree]:visible")
    if agree.count() and not agree.first.is_checked():
        agree.first.check()
    page.click(f"{FORM} button[type=submit]")
    page.wait_for_timeout(1200)
    text = body_text(page, 3000)
    errors = err_texts(page)
    limited = "Слишком много регистраций" in text
    return {
        "url": page.url,
        "registered": ("account.php" in page.url or "Аккаунт" in text
                       or "Успеш" in text or "Подтверд" in text),
        "errors": errors[:6],
        "limited": limited,
        "text": text.replace("\n", " ")[:300],
        "shot": shot(page, "seed_" + email.split("@")[0]),
    }


def check_login(page, email, password):
    goto(page, CFG["login_url"], 400)
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(1000)
    return page.locator("input[name=email]:visible").count() == 0, " ".join(err_texts(page))[:120]


def main():
    p, browser = su.launch()
    out = {}
    try:
        for email, password, name, city in ACCOUNTS:
            ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                      ignore_https_errors=True)
            page = ctx.new_page()
            page.set_default_timeout(12000)
            try:
                r = register(page, email, password, name, city)
                ok, err = check_login(page, email, password)
                r["login_ok"] = ok
                r["login_error"] = err
                print(f"{email}: регистрация={r['registered']} вход={ok} ошибки={r['errors']}")
                if r["limited"]:
                    print("  ЛИМИТ РЕГИСТРАЦИЙ — дальше не пробуем")
            except Exception as e:
                r = {"error": str(e)[:300]}
                print(f"{email}: ОШИБКА {r['error']}")
            out[email] = r
            ctx.close()
            if r.get("limited"):
                break
    finally:
        browser.close()
        p.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", RESULT)


if __name__ == "__main__":
    main()
