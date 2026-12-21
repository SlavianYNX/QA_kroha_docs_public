#!/usr/bin/env python3
"""#181: где в UI открывается повторный спор по уже разобранной сделке."""
import json
import sys

import pma_query
import sweep_utils as su
from sweep_utils import OUT, body_text, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = su.CFG["account_url"]
RESULT = OUT / "probe_order181.json"


def sql(q):
    heads, rows = pma_query.run(q)
    return [dict(zip(heads, r[-len(heads):])) for r in rows]


def main():
    pw, br = su.launch()
    out = {
        "users": sql("SELECT id, email, name, is_moderator FROM users WHERE id IN (6,36,37,39) ORDER BY id"),
        "order": sql("SELECT id, status, buyer_id, seller_id, item_id FROM orders WHERE id=7"),
        "disputes": sql("SELECT id, order_id, opened_by, status, resolution FROM order_disputes WHERE order_id=7"),
    }
    try:
        for who in ("authorized", "qa_moderator", "admin"):
            ctx = br.new_context(viewport={"width": 1280, "height": 900},
                                 ignore_https_errors=True)
            p = ctx.new_page()
            p.set_default_timeout(12000)
            su.login(p, who)
            goto(p, ORIGIN + "/order.php?id=7", 650)
            out[f"order_{who}"] = {
                "url": p.url,
                "tail": body_text(p, 6000)[-2200:],
                "buttons": p.evaluate("""() => [...document.querySelectorAll('button,a,summary')]
                  .map(e => ({t:(e.innerText||'').trim().slice(0,50),
                              cls:(''+e.className).slice(0,50),
                              href:e.getAttribute('href')||'',
                              action:e.getAttribute('value')||''}))
                  .filter(x => /спор|возврат|жалоб|открыть/i.test(x.t)).slice(0,20)"""),
            }
            if who == "admin":
                goto(p, ADMIN, 400)
                link = p.locator("a:has-text('Платежи')").first
                if link.count():
                    link.click(timeout=5000)
                    p.wait_for_timeout(600)
                out["payments_disputes"] = p.evaluate("""() => {
                  const hs=[...document.querySelectorAll('h2,h3,h4')]
                    .filter(e=>/Споры по сделкам/i.test(e.innerText||''));
                  if(!hs.length) return null;
                  let n=hs[0].parentElement;
                  return {html:n.outerHTML.slice(0,3000), text:(n.innerText||'').slice(0,1500)};
                }""")
            ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])


if __name__ == "__main__":
    main()
