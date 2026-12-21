#!/usr/bin/env python3
"""Probe 16: compare buttons state at limit."""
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
        goto(page, BASE + "?type=all", 700)
        print("initial", page.evaluate("""() => [...document.querySelectorAll('.card-compare')].slice(0,6)
            .map(x=>x.getAttribute('aria-disabled')+'/'+x.getAttribute('aria-pressed')+'/'+x.disabled)"""))
        for i in range(4):
            page.evaluate("""() => { const b=[...document.querySelectorAll('.card-compare')]
                .find(x=>x.getAttribute('aria-pressed')!=='true'); if (b) b.click(); }""")
            page.wait_for_timeout(350)
        print("at limit", page.evaluate("""() => [...document.querySelectorAll('.card-compare')].slice(0,8)
            .map(x=>(x.getAttribute('aria-disabled')||'')+'/'+x.getAttribute('aria-pressed')+'/'+x.disabled+'/'+x.className)"""))
        print("limit toast/hint", page.evaluate("""() => [...document.querySelectorAll('[class*=compare],[aria-live]')]
            .filter(e=>e.offsetParent!==null).map(e=>e.className+'|'+e.innerText.trim().slice(0,80)).slice(0,10)"""))
        # already selected card click behavior
        print("selected click", page.evaluate("""() => { const b=document.querySelector('.card-compare[aria-pressed=true]');
            if (!b) return 'none'; b.click(); return 'clicked'; }"""))
        page.wait_for_timeout(400)
        print("after", page.evaluate("() => document.querySelectorAll('.card-compare[aria-pressed=true]').length"))
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
