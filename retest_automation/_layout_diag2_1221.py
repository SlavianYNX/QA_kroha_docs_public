#!/usr/bin/env python3
"""Проба разметки спорных мест (21.12.2026): #12 mng-card, #40 карточка
каталога, #48 имя продавца в отзывах, #73 сравнение, #197/#202 аукцион."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe_1221_b.json"
out = {}

SNIP = r"""(a) => {
  const els = [...document.querySelectorAll(a.sel)].slice(0, a.max || 2);
  return els.map(e => (e.outerHTML || '').replace(/\s+/g, ' ').slice(0, 900));
}"""

p, browser = launch()


def ctx_page(who=None, vp=(375, 812)):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]},
                              ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    if who:
        login(pg, who)
    return ctx, pg


try:
    # ---- #12: mng-card на tab=items (masha)
    ctx, pg = ctx_page("masha")
    pg.goto(CFG["account_url"] + "?tab=items", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["12_cards"] = pg.evaluate(SNIP, {"sel": "article.mng-card", "max": 2})
    out["12_classes"] = pg.evaluate("""() => [...new Set(
        [...document.querySelectorAll('article.mng-card *')]
        .map(e => e.tagName + '.' + (e.className || '').toString().split(' ')[0]))]""")
    ctx.close()

    # ---- #40: карточка каталога: город/рейтинг/кнопка
    ctx, pg = ctx_page()
    pg.goto(CFG["catalog_url"], wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    out["40_card"] = pg.evaluate(SNIP, {"sel": "article.card", "max": 2})
    ctx.close()

    # ---- #48: отзывы (anna): имя продавца
    ctx, pg = ctx_page("anna")
    pg.goto(CFG["account_url"] + "?tab=reviews", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["48_row"] = pg.evaluate(SNIP, {"sel": "article.manage-row, article.review-row", "max": 1})
    out["48_allsellers"] = pg.evaluate("""() => [...new Set(
        [...document.querySelectorAll(
          '[class*=seller], [class*=review-who], [class*=review-author], '
          + 'article.manage-row strong, article.manage-row b')]
        .map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 40)
          + ' | ' + (e.innerText || '').trim().slice(0, 40)))].slice(0, 20)""")
    ctx.close()

    # ---- #73: сравнение — добавить 4 товара и посмотреть таблицу
    ctx, pg = ctx_page()
    pg.goto(CFG["catalog_url"], wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    pg.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
      .slice(0, 4).forEach(b => {
        if (!b.classList.contains('is-active') &&
            b.getAttribute('aria-pressed') !== 'true') b.click(); })""")
    pg.wait_for_timeout(600)
    pg.goto(ORIGIN + "/compare.php", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["73_body"] = pg.evaluate("""() => ({
      url: location.href,
      tables: [...document.querySelectorAll('table, [class*=compare]')].slice(0, 6)
        .map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 50)),
      text: (document.body.innerText || '').replace(/\\s+/g, ' ').slice(0, 400)
    })""")
    out["73_html"] = pg.evaluate("""() => {
      const t = document.querySelector('table.compare-table, table, .compare-table');
      if (!t) return '';
      return (t.parentElement ? t.parentElement.outerHTML : t.outerHTML)
        .replace(/\\s+/g, ' ').slice(0, 1800);
    }""")
    ctx.close()

    # ---- #197/#202: аукцион — разметка около seller и winner
    ctx, pg = ctx_page()
    pg.goto(ORIGIN + "/auction.php?id=2", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["auction_sellers"] = pg.evaluate("""() => [...document.querySelectorAll(
        '[class*=seller], [class*=winner], strong')].slice(0, 30)
      .map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 45)
        + ' | ' + (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 50))""")
    out["auction_block"] = pg.evaluate("""() => {
      const e = document.querySelector('[class*=winner], .auction-result, .auction-status');
      let r = e; for (let i = 0; i < 3 && r && r.parentElement; i++) r = r.parentElement;
      return r ? r.outerHTML.replace(/\\s+/g, ' ').slice(0, 2200) : '';
    }""")
    out["seller_parent"] = pg.evaluate("""() => {
      const e = document.querySelector('strong.seller-name, .seller-name');
      return e ? e.parentElement.outerHTML.replace(/\\s+/g, ' ').slice(0, 800) : '';
    }""")
    ctx.close()

    # ---- #61: login page error/notice разметка + стили
    ctx, pg = ctx_page()
    pg.goto(CFG["login_url"], wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    out["61_login"] = pg.evaluate("""() => ({
      url: location.href,
      els: [...document.querySelectorAll(
        '.error,.error-message,.notice,[role=alert],.form-auth,form')].slice(0, 8)
        .map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 40)
          + ' | ' + (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 80)),
      errorStyle: (() => { const e = document.querySelector('.error,.notice,[role=alert]');
        if (!e) return null; const cs = getComputedStyle(e);
        return {ow: cs.overflowWrap, wb: cs.wordBreak, ws: cs.whiteSpace,
                owx: cs.overflowX}; })()
    })""")
    ctx.close()
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in out.items():
    print("==", k)
    print("  ", json.dumps(v, ensure_ascii=False)[:1300])
print("->", OUT)
