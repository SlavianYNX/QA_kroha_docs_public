#!/usr/bin/env python3
"""Инспекция разметки спорных версточных ID (21.12.2026), часть D:
#40 (seller/rating в карточке), #48 (имя продавца в «Мои отзывы»),
#67 (город в specs), #72 (ставки qa_order_buyer), #104/#115/#196 (шапка чата),
#197/#202 (аукцион с победителем/ставкой qa_order_buyer)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe_1221_d.json"
out = {}


def run(who, url, fn, vp=(375, 812), actions=None):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]},
                              ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    try:
        if who:
            login(pg, who)
        pg.goto(url, wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(1000)
        if actions:
            for act in actions:
                try:
                    if act[0] == "click":
                        loc = pg.locator(act[1])
                        if loc.count():
                            loc.first.click(timeout=4000)
                            pg.wait_for_timeout(800)
                except Exception as e:
                    out.setdefault("_notes", []).append(f"action {act}: {e}")
        return pg.evaluate(fn)
    finally:
        ctx.close()


p, browser = launch()
try:
    # #40: карточка каталога — city + рейтинг продавца
    out["40_home_cards"] = run(None, CFG["catalog_url"], r"""() => {
      const cards = [...document.querySelectorAll('article.card')].slice(0, 12);
      return cards.map(c => ({
        title: (c.querySelector('.card-title') || {}).innerText || '',
        footer: (c.querySelector('.card-footer') || {}).innerText || '',
        seller: (c.querySelector('.seller') || {}).innerText || '',
        sellerHTML: (c.querySelector('.seller') || {}).outerHTML || '',
        cta: (c.querySelector('.card-cta, a.btn') || {}).innerText || '',
        hasRating: /рейтинг|★|оцен/i.test(c.innerText || ''),
        footerHTML: (c.querySelector('.card-footer') || {}).outerHTML
          ? c.querySelector('.card-footer').outerHTML.replace(/\s+/g, ' ').slice(0, 600) : ''
      }));
    }""")
    out["40_layout_css"] = run(None, CFG["catalog_url"], r"""() => {
      const out = {};
      for (const sel of ['article.card', '.card-body', '.card-footer',
                         '.card-footer .seller', '.card-cta', '.card-price']) {
        const e = document.querySelector(sel);
        if (!e) { out[sel] = null; continue; }
        const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
        out[sel] = {x: Math.round(r.left), right: Math.round(r.right),
          w: Math.round(r.width), sw: e.scrollWidth, cw: e.clientWidth,
          display: cs.display, flexWrap: cs.flexWrap, overflowX: cs.overflowX,
          wrap: cs.overflowWrap, minW: cs.minWidth, ws: cs.whiteSpace};
      }
      return out;
    }""")

    # #48: «Мои отзывы»
    out["48_reviews"] = run("anna", CFG["account_url"] + "?tab=reviews", r"""() => {
      const sub = [...document.querySelectorAll('a,button')]
        .filter(e => /Мои отзывы/i.test(e.innerText || ''))
        .map(e => ({tag: e.tagName, cls: (e.className||'').toString(),
                    href: e.getAttribute('href'), text: e.innerText.trim()}));
      const rows = [...document.querySelectorAll('article.manage-row, article.review-row, .review-card')]
        .slice(0, 4).map(r => r.outerHTML.replace(/\s+/g, ' ').slice(0, 1200));
      return {sub, rows, body: (document.querySelector('main') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 500)};
    }""", actions=[("click", "text=Мои отзывы")])

    out["48_reviews_after"] = run("anna", CFG["account_url"] + "?tab=reviews", r"""() => {
      const rows = [...document.querySelectorAll('article.manage-row, article.review-row, .review-card')]
        .slice(0, 4).map(r => r.outerHTML.replace(/\s+/g, ' ').slice(0, 1500));
      return {url: location.href, rows};
    }""", actions=[("click", "text=Мои отзывы")])

    # #67: specs item 16
    out["67_specs"] = run(None, ORIGIN + "/item.php?id=16", r"""() => {
      const dl = document.querySelector('dl.specs');
      if (!dl) return {error: 'нет dl.specs'};
      return {
        html: dl.outerHTML.replace(/\s+/g, ' ').slice(0, 1600),
        dt_dd: [...dl.querySelectorAll('dt')].map((dt, i) =>
          ({dt: dt.innerText.trim(),
            dd: (dt.nextElementSibling || {}).innerText || '',
            ddHTML: (dt.nextElementSibling || {}).outerHTML || ''}))
      };
    }""")

    # #72: ставки qa_order_buyer
    out["72_buyer_bids"] = run("qa_order_buyer", CFG["account_url"] + "?tab=bids", r"""() => {
      const main = document.querySelector('main');
      return {
        url: location.href,
        text: (main || document.body).innerText.replace(/\s+/g, ' ').slice(0, 900),
        rows: [...document.querySelectorAll('article, .manage-row, [class*=bid], [class*=card]')]
          .filter(e => e.offsetParent && (e.innerText || '').trim().length > 10)
          .slice(0, 6).map(e => ({tag: e.tagName, cls: (e.className||'').toString().slice(0, 60),
            html: e.outerHTML.replace(/\s+/g, ' ').slice(0, 900)}))
      };
    }""")

    # #197/#202: аукцион 11 (ставка qa_order_buyer)
    for aid in (11, 9):
        out[f"197_auction_{aid}"] = run("qa_order_buyer", ORIGIN + f"/auction.php?id={aid}", r"""() => {
          const pick = sel => [...document.querySelectorAll(sel)].slice(0, 8)
            .map(e => ({tag: e.tagName, cls: (e.className||'').toString().slice(0, 50),
                        text: (e.innerText || '').replace(/\s+/g, ' ').slice(0, 80),
                        html: e.outerHTML.replace(/\s+/g, ' ').slice(0, 400)}));
          return {
            url: location.href,
            bet: pick('[class*=bet]'),
            seller: pick('.seller-meta, .seller-name, .seller-sub'),
            winner: pick('.winner-banner, .winner-banner-name, [class*=winner]'),
            mainText: (document.querySelector('main') || document.body).innerText.replace(/\s+/g, ' ').slice(0, 700)
          };
        }""")

    # #104/#115/#196: шапка чата
    dialog = ORIGIN + "/message.php?to=21&item=16"
    out["104_chat_head"] = run("anna", dialog, r"""() => {
      const head = document.querySelector('.chat-head, [class*=chat-head]');
      const name = document.querySelector('.chat-user-name');
      const sub = document.querySelector('.chat-user-sub');
      const css = e => { if (!e) return null; const cs = getComputedStyle(e);
        const r = e.getBoundingClientRect();
        return {tag: e.tagName, cls: (e.className||'').toString(), text: (e.innerText||'').trim(),
          x: Math.round(r.left), right: Math.round(r.right), y: Math.round(r.top),
          w: Math.round(r.width), h: Math.round(r.height),
          sw: e.scrollWidth, cw: e.clientWidth,
          ow: cs.overflowX, ws: cs.whiteSpace, toh: cs.textOverflow,
          wrap: cs.overflowWrap, minW: cs.minWidth, flex: cs.flex,
          html: e.outerHTML.replace(/\s+/g, ' ').slice(0, 700)}; };
      return {head: css(head), name: css(name), sub: css(sub),
              buttons: [...document.querySelectorAll('.chat-head a, .chat-head button, [class*=chat-head] a, [class*=chat-head] button')]
                .map(e => { const r = e.getBoundingClientRect();
                  return {text: (e.innerText||e.getAttribute('aria-label')||'').trim(),
                          cls: (e.className||'').toString().slice(0, 40),
                          x: Math.round(r.left), right: Math.round(r.right),
                          y: Math.round(r.top), w: Math.round(r.width)}; })};
    }""")
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in out.items():
    print("=" * 12, k)
    print(json.dumps(v, ensure_ascii=False)[:2200])
print("->", OUT)
