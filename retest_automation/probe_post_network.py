#!/usr/bin/env python3
"""Перехват редиректов post.php."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(12000)
    login(p, "authorized")
    events = []
    p.on("response", lambda r: events.append((r.status, r.url,
          r.headers.get("location", ""))) if "post" in r.url else None)
    goto(p, CFG["post_url"], 700)
    print("url:", p.url)
    print("events:", events)
    txt = body_text(p, 6000)
    for word in ("Слишком", "лимит", "ошибк", "размещ"):
        i = txt.find(word)
        print(word, "->", txt[max(0, i-80):i+180].replace("\n", " ") if i >= 0 else "нет")
    c.close()
finally:
    br.close()
    pw.stop()
