#!/usr/bin/env python3
"""Разбор #41/#43/#181 перед финальными проверками."""
import json
import sys

import sweep_utils as su
from sweep_utils import CFG, OUT, body_text, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = CFG["account_url"]
RESULT = OUT / "probe_misc_blocked.json"


def main():
    pw, br = su.launch()
    out = {}
    try:
        # #41: pending lot в админке -> открыть карточку
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        su.login(p, "admin")
        goto(p, ADMIN + "?tab=items", 500)
        out["pending"] = p.evaluate("""() => [...document.querySelectorAll('.admin-card')]
          .filter(c=>/На проверке|модерац/i.test(c.innerText||''))
          .map(c=>({t:(c.innerText||'').replace(/\\n/g,' | ').slice(0,300),
                    href:c.querySelector('h3 a')?.getAttribute('href')||'',
                    html:c.querySelector('h3')?.outerHTML||''}))""")
        href = out["pending"][0]["href"] if out["pending"] else ""
        if href:
            goto(p, ORIGIN + "/" + href.lstrip("/"), 600)
            out["pending_open"] = body_text(p, 3000)[:1800]
            out["pending_url"] = p.url
        ctx.close()

        # #43: настройки подтверждённого номера
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        su.login(p, "authorized")
        goto(p, ACCOUNT + "?tab=settings", 600)
        out["phone"] = p.evaluate("""() => ({
          text:document.body.innerText.slice(0,2500).replace(/\\n/g,' | '),
          controls:[...document.querySelectorAll('button,a')]
            .map(e=>({tag:e.tagName,t:(e.innerText||'').trim().slice(0,60),
                      cls:(''+e.className).slice(0,60)}))
            .filter(x=>/номер|телефон|отправить код|изменить/i.test(x.t)).slice(0,20)})""")
        ctx.close()

        # #181: заказ с разобранным спором — ищем по id 7 у разных ролей
        for who in ("authorized", "seller", "buyer", "admin"):
            ctx = br.new_context(viewport={"width": 1280, "height": 900},
                                 ignore_https_errors=True)
            p = ctx.new_page()
            p.set_default_timeout(10000)
            su.login(p, who)
            goto(p, ORIGIN + "/order.php?id=7", 500)
            out["order7_" + who] = {
                "url": p.url,
                "text": body_text(p, 1200)[:500],
            }
            ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1)[:14000])


if __name__ == "__main__":
    main()
