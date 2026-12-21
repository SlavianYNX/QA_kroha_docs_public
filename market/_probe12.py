#!/usr/bin/env python3
"""Probe 13: full card list per sort with promoted flags."""
import os
import sys
from pathlib import Path

os.environ.setdefault("TEMP", r"D:\temp")
os.environ.setdefault("TMP", r"D:\temp")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "retest_automation"))

from sweep_utils import CFG, goto, launch  # noqa: E402

BASE = CFG["base_url"]


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900},
                            ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(10000)
        for sort in ("price_asc", "price_desc", "newest"):
            goto(page, BASE + f"?type=items&sort={sort}", 700)
            print("\n==", sort)
            rows = page.evaluate("""() => [...document.querySelectorAll('.card')].map(c => ({
                t:(c.querySelector('.card-title')||{}).innerText||'',
                p:((c.querySelector('.card-price')||{}).innerText||'').trim().replace(/\\s+/g,' '),
                pr:c.classList.contains('is-promoted')}))""")
            for r in rows:
                print(("*" if r["pr"] else " "), r["p"], "|", r["t"][:40])
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
