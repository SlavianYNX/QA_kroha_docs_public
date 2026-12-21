#!/usr/bin/env python3
"""Создать свои лоты так, чтобы один из них оказался на 2-й странице админки (#137)."""
import json
import sys
import time

import seed_data_main as sd
import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = su.CFG["base_url"].split("index.php")[0].rstrip("/")
ADMIN = BASE + "/admin.php"
RESULT = su.OUT / "seed_page2.json"
TS = time.strftime("%Y%m%d%H%M%S")
TITLES = [f"Г3 страница2 ретест {TS} {i}" for i in range(1, 9)]


def main():
    out = {"created": [], "notes": []}
    pw, br = su.launch()
    try:
        photo = sd.photo()
        for who in ("anna", "masha"):
            ctx = br.new_context(viewport={"width": 1280, "height": 900},
                                  ignore_https_errors=True)
            p = ctx.new_page()
            p.set_default_timeout(15000)
            if not su.login(p, who):
                out["notes"].append(f"логин {who} не удался")
                ctx.close()
                continue
            for title in TITLES:
                if len(out["created"]) >= 8:
                    break
                res = sd.publish_advert(p, title, 30 + len(out["created"]), photo, attempts=1)
                res["account"] = who
                out["created"].append(res)
                print(who, title, res["status"], res.get("reason", "")[:80], flush=True)
                if res["status"] == "RATE_LIMITED":
                    break
            ctx.close()
            if len(out["created"]) >= 8:
                break

        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        a = ctx.new_page()
        a.set_default_timeout(12000)
        su.login(a, "admin")
        su.goto(a, ADMIN + "?tab=items&page=2", 800)
        out["admin_page2"] = su.body_text(a, 6000)[:3500]
        out["own_on_page2"] = [t for t in TITLES if t in out["admin_page2"]]
        print("Лоты на странице 2:", out["own_on_page2"], flush=True)
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
