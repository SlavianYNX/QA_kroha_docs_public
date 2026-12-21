#!/usr/bin/env python3
"""Probe 12: sort URL values, admin access for B/moderator."""
import os
import sys
from pathlib import Path

os.environ.setdefault("TEMP", r"D:\temp")
os.environ.setdefault("TMP", r"D:\temp")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "retest_automation"))

from market import settings  # noqa: E402
from market.pages.auth import AuthPage  # noqa: E402
from sweep_utils import CFG, goto, launch  # noqa: E402

BASE = CFG["base_url"]
ORIGIN = BASE.split("/index.php")[0]


def show(page, label, js):
    print("\n==", label)
    try:
        print(page.evaluate(js))
    except Exception as exc:
        print("ERR", type(exc).__name__, exc)


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900},
                            ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(10000)

        for sort in ("newest", "price_asc", "price_desc", "oldest"):
            goto(page, BASE + f"?type=items&sort={sort}", 700)
            print(sort, page.evaluate("""() => ({
                url: location.href,
                active: [...document.querySelectorAll('.kr-select-btn')].map(e=>e.innerText.trim()).slice(0,3),
                prices: [...document.querySelectorAll('.card .card-price')].slice(0,6)
                    .map(e=>e.innerText.trim().replace(/\\s+/g,' ')),
                promoted: [...document.querySelectorAll('.card')].slice(0,6)
                    .map(c=>c.classList.contains('is-promoted'))})"""))

        for role in ("B", "moderator"):
            ctxr = b.new_context(viewport={"width": 1280, "height": 900},
                                 ignore_https_errors=True)
            pg = ctxr.new_page()
            AuthPage(pg).login_as(role)
            for path in ("admin.php", "moderation.php", "admin/users.php"):
                r = pg.request.get(ORIGIN + "/" + path, max_redirects=0)
                print(role, path, r.status, r.headers.get("location"))
            pg.goto(ORIGIN + "/admin.php", wait_until="domcontentloaded")
            pg.wait_for_timeout(600)
            print(role, "admin body:", pg.evaluate("() => document.body.innerText.slice(0,180)"))
            ctxr.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
