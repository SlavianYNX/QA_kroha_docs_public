#!/usr/bin/env python3
"""Probe 14: compare bar items/limits, reset control, empty state."""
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

        # add 5
        for i in range(5):
            page.evaluate("""() => { const b=[...document.querySelectorAll('.card-compare')]
                .find(x=>x.getAttribute('aria-pressed')!=='true'); if (b) b.click(); }""")
            page.wait_for_timeout(350)
            print("after click", i + 1,
                  page.evaluate("() => (document.querySelector('#compareBar [data-compare-count]')||{}).innerText"))
        show(page, "bar after 5", """() => { const b=document.querySelector('#compareBar');
            return {html:b.innerHTML.replace(/\\s+/g,' ').slice(0,1200), count:(b.querySelector('[data-compare-count]')||{}).innerText,
                    items:[...b.querySelectorAll('.compare-item,[data-compare-remove],button')].map(x=>(x.className||'')+'|'+(x.getAttribute('aria-label')||'')+'|'+(x.dataset.compareRemove||'')).slice(0,20)}; }""")

        # remove one
        page.evaluate("""() => { const x=document.querySelector('#compareBar [data-compare-remove]'); if (x) x.click(); }""")
        page.wait_for_timeout(500)
        print("after remove", page.evaluate("() => (document.querySelector('#compareBar [data-compare-count]')||{}).innerText"))

        page.evaluate("""() => { const x=document.querySelector('#compareBar [data-compare-clear]'); if (x) x.click(); }""")
        page.wait_for_timeout(500)
        show(page, "after clear", """() => { const b=document.querySelector('#compareBar');
            return {hidden:b.hidden, count:(b.querySelector('[data-compare-count]')||{}).innerText,
                    visible:b.offsetParent!==null}; }""")

        # reset control
        goto(page, BASE + "?type=items&used=1", 700)
        show(page, "reset control", """() => [...document.querySelectorAll('#filtersForm a,#filtersForm button,.filters-reset,a[href*=index.php]')]
            .map(e=>e.tagName+'|'+(e.className||'')+'|'+(e.innerText||'').trim().slice(0,30)+'|'+(e.getAttribute('href')||'')).slice(0,15)""")

        # empty state via incompatible price
        goto(page, BASE + "?type=items&price_min=99999&price_max=1", 700)
        show(page, "empty", """() => ({cards:document.querySelectorAll('.card').length,
            text:document.body.innerText.slice(0,400),
            empty:!!document.querySelector('.empty-state')})""")
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
