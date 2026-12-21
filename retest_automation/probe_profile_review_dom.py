#!/usr/bin/env python3
"""DOM карточек отзывов профиля: автор, название лота, текст."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
RESULT = OUT / "probe_profile_review_dom.json"


def main():
    pw, br = su.launch()
    out = {}
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        goto(p, ORIGIN + "/item/53", 400)
        href = p.evaluate("""() => {const a=[...document.querySelectorAll('a[href]')]
            .find(e=>/profile\\.php/.test(e.getAttribute('href')||''));
            return a?a.getAttribute('href'):'';}""")
        out["href"] = href
        if href:
            goto(p, ORIGIN + "/" + href.lstrip("/") + "&tab=reviews", 600)
            out["cards"] = p.evaluate("""() => [...document.querySelectorAll('article.review-row')]
              .map(a => ({text:(a.innerText||'').replace(/\\n/g,' | ').slice(0,300),
                          html:a.outerHTML.slice(0,1800)}))""")
            out["longNodes"] = p.evaluate("""() => {
              const L='А'.repeat(60);
              const ns=[...document.querySelectorAll('article.review-row *')]
                .filter(e=>(e.innerText||'').includes(L));
              const leaf=ns.filter(e=>!ns.some(o=>o!==e&&e.contains(o)));
              const walk=e=>{let n=e,p=[];while(n&&n.tagName!=='BODY'&&p.length<6){
                p.unshift(n.tagName.toLowerCase()+(n.className?'.'+(''+n.className).trim()
                  .split(/\\s+/).slice(0,3).join('.'):''));n=n.parentElement;}return p.join(' > ');};
              return leaf.map(e=>({path:walk(e),html:e.outerHTML.slice(0,260)}));
            }""")
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])


if __name__ == "__main__":
    main()
