#!/usr/bin/env python3
"""Уточнение 21.12: #40 на 375, #104/#115/#196 на 768/812, #73/#86 детали."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
DIALOG = ORIGIN + "/message.php?to=21&item=16"
OUT = Path(__file__).parent / "results" / "layout_probe_1221_f.json"
out = {}
p, browser = launch()


def page_for(who, url, vp):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]},
                              ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    if who:
        login(pg, who)
    pg.goto(url, wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(1100)
    return ctx, pg


try:
    # #40: 375 — какие карточки/классы
    ctx, pg = page_for(None, CFG["catalog_url"], (375, 812))
    out["40_375_cards"] = pg.evaluate(r"""() => {
      const cards = [...document.querySelectorAll('article.card')];
      const vis = cards.filter(c => c.offsetParent && c.getBoundingClientRect().width > 5);
      const first = vis[0];
      return {total: cards.length, visible: vis.length,
        firstHTML: first ? first.outerHTML.replace(/\s+/g, ' ').slice(0, 1500) : null,
        sellers: [...document.querySelectorAll('.seller')].slice(0, 5).map(e => {
          const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
          return {text: e.innerText, x: Math.round(r.left), y: Math.round(r.top),
                  w: Math.round(r.width), h: Math.round(r.height),
                  disp: cs.display, ellipsis: cs.textOverflow};}),
        cta: [...document.querySelectorAll('.card-cta')].slice(0, 5).map(e => {
          const r = e.getBoundingClientRect();
          return {text: e.innerText, x: Math.round(r.left), y: Math.round(r.top),
                  right: Math.round(r.right), disp: getComputedStyle(e).display};})};
    }""")
    ctx.close()

    # #104/#115/#196: шапка чата на 768x1024 и 812x375
    for vp in [(375, 812), (768, 1024), (812, 375), (667, 375)]:
        ctx, pg = page_for("anna", DIALOG, vp)
        out[f"chat_{vp[0]}x{vp[1]}"] = pg.evaluate(r"""() => {
          const head = document.querySelector('.chat-head, [class*=chat-head], header');
          const pick = sel => [...document.querySelectorAll(sel)].slice(0, 4).map(e => {
            const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
            return {tag: e.tagName, cls: (e.className||'').toString().slice(0,50),
              text: (e.innerText||'').replace(/\s+/g,' ').slice(0,40),
              x: Math.round(r.left), y: Math.round(r.top), right: Math.round(r.right),
              bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
              sw: e.scrollWidth, cw: e.clientWidth, ow: cs.overflowX, ws: cs.whiteSpace,
              toh: cs.textOverflow, wrap: cs.overflowWrap, ws2: cs.wordBreak};});
          return {url: location.href,
            header: head ? head.outerHTML.replace(/\s+/g,' ').slice(0, 1800) : null,
            names: pick('[class*=chat-user], .chat-name, [class*=user-name]'),
            backs: pick('.chat-back, [class*=back], .icon-btn'),
            doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}};
        }""")
        ctx.close()

    # #86: полная разметка main
    ctx, pg = page_for("anna", ORIGIN + "/edit_review.php?id=3", (375, 812))
    out["86_main"] = pg.evaluate(r"""() => {
      const main = document.querySelector('main') || document.body;
      const meta = document.querySelector('p.review-edit-meta, .review-edit-meta');
      const r = meta.getBoundingClientRect(); const cs = getComputedStyle(meta);
      return {html: main.outerHTML.replace(/\s+/g,' ').slice(0, 1600),
        meta: {text: meta.innerText, x: Math.round(r.left), y: Math.round(r.top),
          w: Math.round(r.width), h: Math.round(r.height),
          wrap: cs.overflowWrap, ws: cs.whiteSpace, sw: meta.scrollWidth, cw: meta.clientWidth}};
    }""")
    ctx.close()
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in out.items():
    print("=" * 12, k)
    print(json.dumps(v, ensure_ascii=False)[:2000])
print("->", OUT)
