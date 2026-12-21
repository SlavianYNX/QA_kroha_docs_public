#!/usr/bin/env python3
"""Подготовка UI-данных под BLOCKED-кейсы: 2 throwaway-аккаунта + аватар.

Регистрирует qa-mod@kroha.test (роль модератора выставляется отдельно в БД)
и qa-avatar@kroha.test (длинное имя + загруженный аватар).
Ничего чужого не меняет.
"""
import json
import sys

import sweep_utils as su
from sweep_utils import CFG, OUT, body_text, err_texts, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FORM = "form:has(input[name=password2])"
PHOTO = OUT / "counter_photo.jpg"
ACCOUNTS = [
    # (email, who in config.yaml, name, city,already_registered)
    ("qa-mod@kroha.test", "qa_moderator", "Тест Модератор", "Москва", True),
    ("qa-avatar@kroha.test", "qa_avatar",
     "АлександрАлександрАлександрАлександрАлександр", "Москва", False),
]
RESULT = OUT / "seed_blocked_ui.json"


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
    text = body_text(page, 2500)
    return {"url": page.url,
            "registered": ("account.php" in page.url or "Успеш" in text),
            "limited": "Слишком много регистраций" in text,
            "errors": err_texts(page)[:5],
            "text": text.replace("\n", " ")[:250]}


def login_creds(page, email, password):
    goto(page, CFG["login_url"], 400)
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(1000)
    return "login.php" not in page.url and page.locator("#email:visible").count() == 0


def upload_avatar(page):
    goto(page, CFG["account_url"] + "?tab=settings", 600)
    inp = page.locator("input[name='avatar[]']")
    if not inp.count():
        return {"ok": False, "reason": "поле avatar[] не найдено"}
    inp.set_input_files(str(PHOTO))
    btn = page.locator("form.avatar-card button[type=submit]")
    if not btn.count():
        return {"ok": False, "reason": "кнопка формы аватара не найдена"}
    btn.first.click()
    page.wait_for_timeout(1000)
    return {"ok": True,
            "url": page.url,
            "errors": err_texts(page)[:5],
            "text": body_text(page, 1200).replace("\n", " ")[:250],
            "shot": shot(page, "seed_avatar_upload")}


def main():
    p, browser = su.launch()
    out = {}
    try:
        for email, who, name, city, already in ACCOUNTS:
            ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                      ignore_https_errors=True)
            page = ctx.new_page()
            page.set_default_timeout(15000)
            item = {"name": name}
            if not already:
                item["register"] = register(
                    page, email, CFG["accounts"][who]["password"], name, city)
            item["login_ok"] = su.login(page, who)
            if who == "qa_avatar" and item["login_ok"]:
                item["avatar"] = upload_avatar(page)
            out[email] = item
            print(email, "| login=", item["login_ok"],
                  "| reg=", item.get("register", {}).get("registered", "уже есть"))
            ctx.close()
    finally:
        browser.close()
        p.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    print("итог:", RESULT)


if __name__ == "__main__":
    main()
