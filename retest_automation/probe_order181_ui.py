#!/usr/bin/env python3
"""#181: UI сделки #7 после разбора спора — доступные действия."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, body_text, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
RESULT = OUT / "probe_order181_ui.json"
out = {}


def sql_view(p):
    return p.evaluate("""() => {
      const els = [...document.querySelectorAll('button,a,summary,input[type=submit]')];
      return els.map(e => ({tag:e.tagName, t:(e.innerText||e.value||'').trim().slice(0,60),
        cls:(''+e.className).slice(0,70), href:e.getAttribute('href')||'',
        name:e.getAttribute('name')||'', value:e.getAttribute('value')||''}))
        .filter(x => x.t || x.name);
    }""")


pw, br = su.launch()
try:
    for who in ("qa_order_seller", "qa_order_buyer", "qa_moderator"):
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        print("LOGIN", who, su.login(p, who))
        goto(p, ORIGIN + "/order.php?id=7", 650)
        out[f"order_{who}"] = {
            "url": p.url,
            "text": body_text(p, 9000)[-4000:],
            "controls": sql_view(p),
        }
        if who == "qa_moderator":
            goto(p, ADMIN, 400)
            link = p.locator("a:has-text('Платежи')").first
            if link.count():
                link.click(timeout=5000)
                p.wait_for_timeout(600)
            out["payments"] = {
                "url": p.url,
                "text": body_text(p, 9000)[-4000:],
                "controls": sql_view(p),
            }
        ctx.close()
finally:
    br.close()
    pw.stop()
RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for k, v in out.items():
    print("===", k, v["url"])
    print(v["text"][:2400])
    print("controls:", json.dumps(v["controls"][:40], ensure_ascii=False)[:2000])
