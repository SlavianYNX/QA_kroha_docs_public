#!/usr/bin/env python3
"""Точечная проверка #26 и #137 после исправлений 26.11.2026."""
import sys

import sweep_g3_catalog
import sweep_g9_final
from sweep_utils import launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

pw, br = launch()
got = {}
try:
    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(12000)
    login(p, "authorized")
    try:
        verdict, fact = sweep_g3_catalog.check026(p)
    except Exception as e:
        verdict, fact = "ERROR", f"{type(e).__name__}: {e}"
    print("#26", verdict, "|", str(fact)[:240], flush=True)
    c.close()

    c = br.new_context(viewport={"width": 1280, "height": 720},
                       ignore_https_errors=True)
    p = c.new_page()
    p.set_default_timeout(12000)
    login(p, "admin")
    sweep_g9_final.run(p, lambda n, v, f, s="": got.__setitem__(
        int(n), (str(v).upper(), str(f)[:240])))
    print("#137", got.get(137), flush=True)
    c.close()
finally:
    br.close()
    pw.stop()
