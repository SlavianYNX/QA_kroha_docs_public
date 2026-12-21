#!/usr/bin/env python3
"""Выяснить, почему post.php редиректит на главную."""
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
    for who in ("authorized", "seller", "admin"):
        ok = login(p, who)
        goto(p, CFG["post_url"], 500)
        print("===", who, "login:", ok, "url:", p.url, flush=True)
        print(body_text(p, 1200).replace("\n", " ")[:700], flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
