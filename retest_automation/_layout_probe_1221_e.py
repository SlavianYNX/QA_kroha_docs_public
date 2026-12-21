#!/usr/bin/env python3
"""Быстрая инспекция (21.12.2026): #197 блок «Ваша ставка», #40 карточки с
рейтингом, #48 CSS имени, #12/#72/#86 CSS контентных элементов."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe_1221_e.json"
out = {}
p, browser = launch()


def page_for(who, url, vp=(375, 812)):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]},
                              ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    if who:
        login(pg, who)
    pg.goto(url, wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(1000)
    return ctx, pg


try:
    # #40: все карточки каталога: есть ли рейтинг продавца
    ctx, pg = page_for(None, CFG["catalog_url"])
    out["40_rating_cards"] = pg.evaluate(r"""() => {
      const cards = [...document.querySelectorAll('article.card')];
      return {
        total: cards.length,
        withRating: cards.filter(c => /рейтинг|★|оценк/i.test(c.innerText || ''))
          .slice(0, 3).map(c => c.innerText.replace(/\s+/g, ' ').slice(0, 200)),
        sellerSamples: [...new Set(cards.map(c => (c.querySelector('.seller') || {}).outerHTML || ''))]
          .slice(0, 6),
        sellerCSS: (() => {
          const e = document.querySelector('.card-footer .seller');
          if (!e) return null; const cs = getComputedStyle(e);
          return {textOverflow: cs.textOverflow, overflow: cs.overflowX,
                  ws: cs.whiteSpace, flex: cs.flex, basis: cs.flexBasis,
                  maxW: cs.maxWidth, w: Math.round(e.getBoundingClientRect().width)};
        })()
      };
    }""")
    ctx.close()

    # #197: текст страницы аукциона 11 (qa_order_buyer) — ищем «Ваша ставка»
    ctx, pg = page_for("qa_order_buyer", ORIGIN + "/auction.php?id=11")
    out["197_search"] = pg.evaluate(r"""() => {
      const b = document.body.innerText || '';
      const i = b.indexOf('Ваша ставка');
      const j = b.indexOf('ставка');
      return {found: i >= 0, around: i >= 0 ? b.slice(Math.max(0, i-200), i+400).replace(/\s+/g, ' ') : '',
              firstStavka: j >= 0 ? b.slice(Math.max(0, j-120), j+250).replace(/\s+/g, ' ') : '',
              betEls: [...document.querySelectorAll('[class*=bet], [class*=stavka], [class*=rate]')]
                .slice(0, 10).map(e => e.tagName + '.' + (e.className||'').toString().slice(0, 50)
                  + ' | ' + (e.innerText||'').replace(/\s+/g, ' ').slice(0, 80))};
    }""")
    ctx.close()

    # #48 CSS имени в «Мои отзывы»
    ctx, pg = page_for("anna", CFG["account_url"] + "?tab=reviews&sub=given")
    out["48_css"] = pg.evaluate(r"""() => {
      const out = {};
      for (const sel of ['.review-row', '.review-head', '.review-who',
                         '.review-who strong', '.review-topic', '.review-topic a']) {
        const e = document.querySelector(sel);
        if (!e) { out[sel] = null; continue; }
        const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
        out[sel] = {text: (e.innerText||'').replace(/\s+/g, ' ').slice(0, 40),
          x: Math.round(r.left), right: Math.round(r.right), y: Math.round(r.top),
          w: Math.round(r.width), sw: e.scrollWidth, cw: e.clientWidth,
          ow: cs.overflowX, ws: cs.whiteSpace, toh: cs.textOverflow,
          wrap: cs.overflowWrap, display: cs.display};
      }
      return out;
    }""")
    ctx.close()

    # #12 CSS
    ctx, pg = page_for("masha", CFG["account_url"] + "?tab=items")
    out["12_css"] = pg.evaluate(r"""() => {
      const out = {};
      for (const sel of ['article.mng-card', '.mng-body', 'h3.mng-title', 'h3.mng-title a']) {
        const e = document.querySelector(sel);
        if (!e) { out[sel] = null; continue; }
        const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
        out[sel] = {text: (e.innerText||'').replace(/\s+/g, ' ').slice(0, 40),
          x: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width),
          sw: e.scrollWidth, cw: e.clientWidth, ow: cs.overflowX, ws: cs.whiteSpace,
          wrap: cs.overflowWrap, wb: cs.wordBreak, display: cs.display};
      }
      return out;
    }""")
    ctx.close()

    # #72 CSS (qa_order_buyer)
    ctx, pg = page_for("qa_order_buyer", CFG["account_url"] + "?tab=bids")
    out["72_css"] = pg.evaluate(r"""() => {
      const out = {};
      for (const sel of ['article.bid-row', '.bid-row .manage-info', '.bid-row h3',
                         '.bid-row h3 a', '.bid-row .manage-actions', '.bid-row .manage-actions .btn']) {
        const e = document.querySelector(sel);
        if (!e) { out[sel] = null; continue; }
        const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
        out[sel] = {text: (e.innerText||'').replace(/\s+/g, ' ').slice(0, 40),
          x: Math.round(r.left), right: Math.round(r.right), y: Math.round(r.top),
          w: Math.round(r.width), sw: e.scrollWidth, cw: e.clientWidth,
          ow: cs.overflowX, ws: cs.whiteSpace, wrap: cs.overflowWrap, wb: cs.wordBreak};
      }
      return out;
    }""")
    ctx.close()

    # #86 форма edit_review.php?id=3
    ctx, pg = page_for("anna", ORIGIN + "/edit_review.php?id=3")
    out["86_form"] = pg.evaluate(r"""() => {
      const form = document.querySelector('form[class*=review], form.review-edit, main form');
      const meta = document.querySelector('p.review-edit-meta, .review-edit-meta');
      const h1 = document.querySelector('h1');
      const css = e => { if (!e) return null; const cs = getComputedStyle(e);
        const r = e.getBoundingClientRect();
        return {tag: e.tagName, cls: (e.className||'').toString(), text: (e.innerText||'').replace(/\s+/g,' ').slice(0,120),
          x: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width),
          sw: e.scrollWidth, cw: e.clientWidth, ow: cs.overflowX, wrap: cs.overflowWrap,
          ws: cs.whiteSpace, html: e.outerHTML.replace(/\s+/g,' ').slice(0,700)}; };
      return {url: location.href, h1: css(h1), meta: css(meta),
              form: form ? {cls: (form.className||'').toString(), html: form.outerHTML.replace(/\s+/g,' ').slice(0,1500)} : null,
              mainText: (document.querySelector('main') || document.body).innerText.replace(/\s+/g,' ').slice(0, 600)};
    }""")
    ctx.close()
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in out.items():
    print("=" * 12, k)
    print(json.dumps(v, ensure_ascii=False)[:2400])
print("->", OUT)
