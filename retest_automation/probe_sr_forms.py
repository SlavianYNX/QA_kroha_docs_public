#!/usr/bin/env python3
"""Детальный разбор форм отзывов о сайте в админке (только чтение)."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
RESULT = OUT / "probe_sr_forms.json"


def main():
    pw, br = su.launch()
    out = {}
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        su.login(page, "qa_moderator")
        for attempt in range(6):
            goto(page, ADMIN, 350)
            link = page.locator("a:has-text('Отзывы о сайте')").first
            if link.count():
                link.click(timeout=5000)
                page.wait_for_timeout(500)
            else:
                goto(page, ADMIN + "?tab=sitreviews", 500)
            if "ОПУБЛИКОВАНО ОТЗЫВОВ" in su.body_text(page, 3000):
                break
        out["url"] = page.url
        out["attempts"] = attempt + 1
        out["all_actions"] = page.evaluate(
            "() => [...document.querySelectorAll('form')].map(f=>f.getAttribute('action'))")
        out["forms"] = page.evaluate("""() => [...document.querySelectorAll('form')]
            .map(f => ({action:f.getAttribute('action'),
                        hidden:[...f.querySelectorAll('input[type=hidden]')].map(i=>
                          ({name:i.name,value:i.value})),
                        fields:[...f.querySelectorAll('input:not([type=hidden]),textarea,select,button')]
                          .map(e=>({tag:e.tagName,name:e.name,type:e.getAttribute('type'),
                                    value:e.value,txt:(e.innerText||'').trim().slice(0,60),
                                    title:e.getAttribute('title')||'',
                                    tip:e.getAttribute('data-tooltip')||''})),
                        text:(f.innerText||'').trim().replace(/\\n/g,' | ').slice(0,350)}))
        """)
        out["sr19"] = [f for f in out["forms"]
                       if any(h.get("name") == "sr_id" and h.get("value") == "19"
                              for h in f["hidden"])]
        out["sr1"] = [f for f in out["forms"]
                      if any(h.get("name") == "sr_id" and h.get("value") == "1"
                             for h in f["hidden"])]
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", RESULT)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])


if __name__ == "__main__":
    main()
