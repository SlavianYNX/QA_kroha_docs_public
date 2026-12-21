#!/usr/bin/env python3
"""Проверка подсветки лимита при наборе с клавиатуры."""
import sys

from sweep_g2_form import _fresh, _limit_state, _visual_red
from sweep_utils import launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(12000)
    login(p)
    _fresh(p)
    p.fill("#title", "X" * 199)
    p.locator("#title").press("End")
    p.keyboard.type("XX", delay=30)
    p.wait_for_timeout(400)
    s = _limit_state(p, "#title", 5)
    print("после набора:", s, "red:", _visual_red(s), flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
