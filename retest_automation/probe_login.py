#!/usr/bin/env python3
"""Проверка login() через модалку во всех браузерах."""
import sys

from sweep_utils import CFG, body_text, goto, is_logged_in, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

names = sys.argv[1:] or ["chromium", "firefox"]
for name in names:
    pw, br = launch(name)
    ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
    page = ctx.new_page()
    ok = login(page, "authorized")
    goto(page, CFG["account_url"], 900)
    txt = body_text(page, 4000)
    print(f"{name}: login={ok} url={page.url} logged_in={is_logged_in(page)} "
          f"account_ui={'Мой кабинет' in txt or 'Настройки' in txt}")
    print("  head:", txt[:180].replace("\n", " | "))
    ctx.close(); br.close(); pw.stop()
