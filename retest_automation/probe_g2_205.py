#!/usr/bin/env python3
"""Точечная проверка #205 после исправления открытия формы."""
import sys

import sweep_g2_form
from sweep_utils import launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
got = {}
try:
    ctx = br.new_context(viewport={"width": 1280, "height": 720},
                         ignore_https_errors=True)
    p = ctx.new_page()
    p.set_default_timeout(12000)
    sweep_g2_form.run(p, lambda n, v, f, s="": got.__setitem__(
        int(n), (str(v).upper(), str(f)[:200])))
    for n in (9, 119, 205, 206, 207, 210, 211, 216):
        if n in got:
            print("#%d %s | %s" % (n, got[n][0], got[n][1]), flush=True)
    ctx.close()
finally:
    br.close()
    pw.stop()
