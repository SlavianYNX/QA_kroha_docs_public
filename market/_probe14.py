#!/usr/bin/env python3
"""Probe 15: compare toggle-off, 5th toast, reset link."""
import os
import sys
from pathlib import Path

os.environ.setdefault("TEMP", r"D:\temp")
os.environ.setdefault("TMP", r"D:\temp")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "retest_automation"))

from sweep_utils import CFG, goto, launch  # noqa: E402

BASE = CFG["base_url"]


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
        goto(page, BASE + "?type=all", 700)
        for i in range(5):
            page.evaluate("""() => { const b=[...document.querySelectorAll('.card-compare')]
                .find(x=>x.getAttribute('aria-pressed')!=='true'); if (b) b.click(); }""")
            page.wait_for_timeout(400)
            if i == 4:
                show(page, "5th toast", """() => ({
                    toasts:[...document.querySelectorAll('.toast,.alert,.notice,[role=status],[role=alert],.compare-hint')]
                      .filter(e=>e.offsetParent!==null).map(e=>e.className+'|'+e.innerText.trim().slice(0,120)),
                    count:(document.querySelector('#compareBar [data-compare-count]')||{}).innerText})""")

        # toggle off first pressed
        page.evaluate("""() => { const b=document.querySelector('.card-compare[aria-pressed=true]'); if (b) b.click(); }""")
        page.wait_for_timeout(500)
        show(page, "after toggle off", """() => ({
            count:(document.querySelector('#compareBar [data-compare-count]')||{}).innerText,
            pressed:[...document.querySelectorAll('.card-compare')].filter(x=>x.getAttribute('aria-pressed')==='true').length})""")

        # add again
        page.evaluate("""() => { const b=[...document.querySelectorAll('.card-compare')]
            .find(x=>x.getAttribute('aria-pressed')!=='true'); if (b) b.click(); }""")
        page.wait_for_timeout(500)
        print("after re-add", page.evaluate("() => (document.querySelector('#compareBar [data-compare-count]')||{}).innerText"))

        # reset link
        goto(page, BASE + "?type=items&used=1", 700)
        show(page, "reset links", """() => [...document.querySelectorAll('#filtersForm a, .filters-reset, a')]
            .filter(a=>/Сброс/i.test(a.innerText||''))
            .map(a=>a.className+'|'+a.innerText.trim()+'|'+a.getAttribute('href'))""")
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
