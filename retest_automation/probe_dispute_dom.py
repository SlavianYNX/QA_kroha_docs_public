#!/usr/bin/env python3
"""Разбор DOM страницы разбора спора для LONG-строк."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
RESULT = OUT / "probe_dispute_dom.json"


def main():
    pw, br = su.launch()
    out = {}
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        su.login(p, "admin")
        goto(p, ADMIN, 350)
        for rv in (3, 4, 2):
            goto(p, f"{ORIGIN}/review_dispute.php?review={rv}", 600)
            out[f"rv{rv}"] = p.evaluate("""() => {
                const longs=[...document.querySelectorAll('*')].filter(e =>
                  (e.innerText||'').includes('А'.repeat(60)));
                const leaf=longs.filter(e => !longs.some(o=>o!==e && e.contains(o)));
                const walk=e=>{let n=e,p=[];while(n&&n.tagName!=='BODY'&&p.length<7){
                  p.unshift(n.tagName.toLowerCase()+(n.className?'.'+(''+n.className).trim()
                    .split(/\\s+/).slice(0,3).join('.'):''));n=n.parentElement;}return p.join(' > ');};
                return {n:longs.length, paths:leaf.slice(0,6).map(walk),
                        html:leaf.slice(0,4).map(e=>e.outerHTML.slice(0,450))};
            }""")
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])


if __name__ == "__main__":
    main()
