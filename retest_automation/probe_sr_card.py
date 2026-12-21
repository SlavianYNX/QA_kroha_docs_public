#!/usr/bin/env python3
"""DOM карточки отзыва о сайте id=19 после публикации."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
RESULT = OUT / "probe_sr_card.json"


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
        out["url"] = p.url
        out["cards"] = p.evaluate("""() => [...document.querySelectorAll('form')]
          .filter(f => [...f.querySelectorAll('input[name=sr_id]')]
                        .some(i => i.value === '19'))
          .map(f => ({cls:(''+f.className).slice(0,80),
                      display:getComputedStyle(f).display,
                      html:f.outerHTML.slice(0,900)}))""")
        out["btns"] = p.evaluate("""() => [...document.querySelectorAll('button,a')]
          .map(e => ({tag:e.tagName, t:(e.innerText||'').trim().slice(0,40),
                      val:e.getAttribute('value')||'',
                      tip:e.getAttribute('data-tooltip')||'',
                      title:e.getAttribute('title')||'',
                      cls:(''+e.className).slice(0,70),
                      onclick:(e.getAttribute('onclick')||'').slice(0,100)}))
          .filter(x => x.t || x.val || x.tip).slice(0,60)""")
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:14000])


if __name__ == "__main__":
    main()
