#!/usr/bin/env python3
"""Точечная проверка исправленных кейсов #136, #137, #205."""
import sys

from sweep_utils import launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    pw, br = launch()
    collected = {}
    try:
        for mod_name in ("sweep_g5_admin", "sweep_g9_final", "sweep_g2_form"):
            mod = __import__(mod_name)
            ctx = br.new_context(viewport={"width": 1280, "height": 720},
                                 ignore_https_errors=True)
            p = ctx.new_page()
            p.set_default_timeout(12000)
            login(p, "admin")
            print("===", mod_name, flush=True)
            try:
                mod.run(p, lambda n, v, f, s="": collected.__setitem__(
                    int(n), (str(v).upper(), str(f)[:160])))
            except Exception as e:
                print("group error:", type(e).__name__, str(e)[:200], flush=True)
            for n in sorted(collected):
                if n in (136, 137, 205):
                    print("#%d %s | %s" % (n, collected[n][0], collected[n][1]),
                          flush=True)
            ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
