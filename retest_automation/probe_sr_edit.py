#!/usr/bin/env python3
"""Почему textarea формы sr_update невидима."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
RESULT = OUT / "probe_sr_edit.json"


def main():
    pw, br = su.launch()
    out = {}
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        su.login(p, "qa_moderator")
        goto(p, ADMIN, 400)
        link = p.locator("a:has-text('Отзывы о сайте')").first
        if link.count():
            link.click(timeout=5000)
            p.wait_for_timeout(600)
        out = p.evaluate("""() => {
          const f=[...document.querySelectorAll('form')]
            .find(x=>[...x.querySelectorAll('input[name=sr_id]')]
                       .some(i=>i.value==='19') &&
                  [...x.querySelectorAll('input[name=action]')]
                       .some(i=>i.value==='sr_update'));
          if(!f) return {error:'нет формы'};
          const ta=f.querySelector('textarea[name=text]');
          const chain=[]; let n=ta;
          while(n && n!==document.body && chain.length<8){
            const cs=getComputedStyle(n), r=n.getBoundingClientRect();
            chain.push({tag:n.tagName, cls:(''+n.className).slice(0,70),
              display:cs.display, visibility:cs.visibility, opacity:cs.opacity,
              rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
              open:n.hasAttribute('open')?true:undefined});
            n=n.parentElement;
          }
          return {html:f.outerHTML, chain:chain};
        }""")
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:16000])


if __name__ == "__main__":
    main()
