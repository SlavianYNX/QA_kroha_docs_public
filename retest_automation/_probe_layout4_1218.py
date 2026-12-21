#!/usr/bin/env python3
"""Проба v4: текст основной области вкладок items/bids и edit_review.php."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe4_1218.json"
out = {}

CONTENT_JS = r"""() => {
  const roots = ['main', '.account-content', '.tab-content', '#content',
                 '.container main', 'section.account-body'];
  let root = null;
  for (const s of roots) { const e = document.querySelector(s);
    if (e && (e.innerText || '').length > 40) { root = e; break; } }
  if (!root) root = document.body;
  const cls = [...root.querySelectorAll('*')].slice(0, 400)
    .filter(e => e.children.length <= 4 && (e.innerText || '').trim())
    .slice(0, 25)
    .map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 40)
         + ' | ' + (e.innerText || '').replace(/\s+/g, ' ').slice(0, 60));
  return {text: (root.innerText || '').replace(/\s+/g, ' ').slice(0, 600),
          cls: cls};
}"""

p, browser = launch()


def session(who):
    ctx = browser.new_context(viewport={"width": 375, "height": 812},
                              ignore_https_errors=True)
    ctx.set_default_timeout(15000)
    pg = ctx.new_page()
    return ctx, pg, login(pg, who)


def show(name, pg):
    out[name] = pg.evaluate(CONTENT_JS)
    print("==", name)
    print("   text:", out[name]["text"][:400])
    for x in out[name]["cls"][:14]:
        print("     ", x)


# #12: masha tab=items
ctx, pg, ok = session("masha")
try:
    goto(pg, CFG["account_url"] + "?tab=items", 1200)
    show("12_items", pg)
finally:
    ctx.close()

# #72: bids — anna и buyer
for who in ("anna", "buyer"):
    ctx, pg, ok = session(who)
    try:
        goto(pg, CFG["account_url"] + "?tab=bids", 1200)
        show(f"72_bids_{who}", pg)
    finally:
        ctx.close()

# #86: edit_review
ctx, pg, ok = session("anna")
try:
    goto(pg, ORIGIN + "/edit_review.php?id=3", 1200)
    show("86_edit", pg)
    out["86_forms"] = pg.evaluate("""() => [...document.querySelectorAll('form')]
      .map(f => ({cls: (f.className || '').toString().slice(0, 50),
                  action: f.getAttribute('action'),
                  text: (f.innerText || '').replace(/\\s+/g, ' ').slice(0, 150)}))""")
    print("   forms:", json.dumps(out["86_forms"], ensure_ascii=False)[:800])
finally:
    ctx.close()

p.stop()
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
