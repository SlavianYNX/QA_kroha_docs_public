#!/usr/bin/env python3
"""#181: формы и кнопки на странице сделки #7 (без отправки)."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
out = {}
pw, br = su.launch()
try:
    for who in ("qa_order_buyer", "qa_order_seller"):
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        su.login(p, who)
        goto(p, ORIGIN + "/order.php?id=7", 650)
        out[who] = p.evaluate("""() => ({
          forms:[...document.querySelectorAll('form')].map(f => ({
            action:f.getAttribute('action')||'', method:f.getAttribute('method')||'',
            text:(f.innerText||'').trim().slice(0,300),
            html:f.outerHTML.slice(0,1800)})),
          buttons:[...document.querySelectorAll('button,input[type=submit],a.btn')].map(e => ({
            tag:e.tagName, text:(e.innerText||e.value||'').trim().slice(0,80),
            name:e.getAttribute('name')||'', value:e.getAttribute('value')||'',
            cls:(''+e.className).slice(0,70), href:e.getAttribute('href')||''}))
        })""")
        ctx.close()
finally:
    br.close()
    pw.stop()
path = OUT / "probe_order181_forms.json"
path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1)[:16000])
