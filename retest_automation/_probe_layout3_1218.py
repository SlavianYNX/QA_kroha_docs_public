#!/usr/bin/env python3
"""Проба v3: разметка «Мои объявления» (tab=items), «Мои ставки» (tab=bids)
и формы edit_review.php — для #12, #72, #86 (18.12.2026)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe3_1218.json"
out = {}

DUMP_JS = r"""() => {
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && e.offsetParent !== null; };
  const cands = [...document.querySelectorAll(
      'main *, .container *, section *')].filter(e => {
    const c = (e.className || '').toString();
    return vis(e) && e.children.length <= 6 &&
      /row|card|item|lot|bid|ad | ad-|list|title|name/i.test(c + ' ' + e.tagName);
  }).slice(0, 14);
  return cands.map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 45)
    + ' | ' + (e.innerText || '').replace(/\s+/g, ' ').slice(0, 70));
}"""

FORM_JS = r"""() => {
  const f = document.querySelector('form');
  if (!f) return {error: 'нет form'};
  const els = [...f.querySelectorAll('h1,h2,h3,h4,a,strong,span,div,label,p')]
    .filter(e => (e.innerText || '').trim().length > 1).slice(0, 18);
  return {
    action: f.getAttribute('action'),
    cls: (f.className || '').toString(),
    els: els.map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 40)
      + ' | ' + (e.innerText || '').replace(/\s+/g, ' ').slice(0, 60))
  };
}"""

p, browser = launch()


def session(who):
    ctx = browser.new_context(viewport={"width": 375, "height": 812},
                              ignore_https_errors=True)
    ctx.set_default_timeout(15000)
    pg = ctx.new_page()
    return ctx, pg, login(pg, who)


# #12: tab=items (masha)
ctx, pg, ok = session("masha")
try:
    goto(pg, CFG["account_url"] + "?tab=items", 1100)
    out["12_items"] = pg.evaluate(DUMP_JS)
    print("== 12 tab=items:")
    for x in out["12_items"]:
        print("   ", x)
finally:
    ctx.close()

# #72: tab=bids у нескольких юзеров
for who in ("anna", "buyer", "authorized", "masha"):
    ctx, pg, ok = session(who)
    try:
        goto(pg, CFG["account_url"] + "?tab=bids", 1100)
        rows = pg.evaluate("""() => ({
            rows: document.querySelectorAll('article, .manage-row, li, tr').length,
            text: (document.querySelector('main, .container') || document.body)
                  .innerText.replace(/\\s+/g, ' ').slice(0, 300)})""")
        print(f"== 72 bids {who}: rows={rows['rows']} | {rows['text'][:160]}")
        out[f"72_bids_{who}"] = rows
        if rows["rows"] > 0 and who in ("anna", "buyer", "authorized"):
            out[f"72_dump_{who}"] = pg.evaluate(DUMP_JS)
            for x in out[f"72_dump_{who}"]:
                print("     ", x)
            if any("bid" in x.lower() or "ставка" in x.lower()
                   for x in out[f"72_dump_{who}"]):
                ctx.close()
                break
    finally:
        try:
            ctx.close()
        except Exception:
            pass

# #86: edit_review.php
ctx, pg, ok = session("anna")
try:
    goto(pg, ORIGIN + "/edit_review.php?id=3", 1100)
    out["86_form"] = pg.evaluate(FORM_JS)
    print("== 86 form:", json.dumps(out["86_form"], ensure_ascii=False, indent=1)[:1500])
finally:
    ctx.close()

p.stop()
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
