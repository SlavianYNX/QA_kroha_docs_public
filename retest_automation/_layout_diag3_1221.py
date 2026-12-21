#!/usr/bin/env python3
"""Проба #40 (карточка каталога: город/рейтинг/кнопка Смотреть) и #73
(контейнер сравнения) + #12 mng-title, #197 seller-name a CSS (21.12.2026)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe_1221_c.json"
out = {}

p, browser = launch()


def ctx_page(who=None):
    ctx = browser.new_context(viewport={"width": 375, "height": 812},
                              ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    if who:
        login(pg, who)
    return ctx, pg


try:
    # #40: карточка каталога целиком
    ctx, pg = ctx_page()
    pg.goto(CFG["catalog_url"], wait_until="domcontentloaded")
    pg.wait_for_timeout(1300)
    out["40_meta"] = pg.evaluate("""() => [...document.querySelectorAll(
        'article.card .card-meta, article.card .card-foot, article.card .card-body')]
      .slice(0, 3).map(e => e.outerHTML.replace(/\\s+/g, ' ').slice(0, 1100))""")
    out["40_btn_texts"] = pg.evaluate("""() => [...new Set(
        [...document.querySelectorAll('article.card a, article.card button')]
        .map(e => (e.innerText || e.getAttribute('aria-label') || '').trim()))]""")
    out["40_seller_parts"] = pg.evaluate("""() => {
      const c = document.querySelector('article.card');
      if (!c) return [];
      return [...c.querySelectorAll('*')]
        .filter(e => e.children.length === 0 && (e.innerText || '').trim())
        .slice(0, 14)
        .map(e => e.tagName + '.' + (e.className || '').toString().slice(0, 30)
          + ' | ' + (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 40));
    }""")
    # ищем карточки с рейтингом/городом
    out["40_with_rating"] = pg.evaluate("""() => {
      const cs = [...document.querySelectorAll('article.card')];
      const c = cs.find(x => /рейтинг|★|оценк/i.test(x.innerText || '')) || cs[0];
      return c ? c.outerHTML.replace(/\\s+/g, ' ').slice(0, 1800) : '';
    }""")
    ctx.close()

    # #12 / #197: computed styles
    ctx, pg = ctx_page("masha")
    pg.goto(CFG["account_url"] + "?tab=items", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["12_css"] = pg.evaluate("""() => {
      const out = [];
      for (const sel of ['article.mng-card h3.mng-title',
                         'article.mng-card h3.mng-title a']) {
        const e = document.querySelector(sel);
        if (!e) continue;
        const cs = getComputedStyle(e);
        out.push({sel, tag: e.tagName, ow: cs.overflowX, ws: cs.whiteSpace,
                  wb: cs.wordBreak, owrap: cs.overflowWrap,
                  toh: cs.textOverflow, w: Math.round(e.getBoundingClientRect().width)});
      }
      return out;
    }""")
    ctx.close()

    ctx, pg = ctx_page()
    pg.goto(ORIGIN + "/auction.php?id=2", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["197_css"] = pg.evaluate("""() => {
      const out = [];
      for (const sel of ['strong.seller-name', 'strong.seller-name a',
                         '.seller-sub', '.seller-sub .seller-fact',
                         '.winner-banner-name', '.winner-banner']) {
        const e = document.querySelector(sel);
        if (!e) { out.push({sel, missing: true}); continue; }
        const cs = getComputedStyle(e);
        out.push({sel, tag: e.tagName, ow: cs.overflowX, ws: cs.whiteSpace,
                  wb: cs.wordBreak, owrap: cs.overflowWrap,
                  toh: cs.textOverflow, w: Math.round(e.getBoundingClientRect().width),
                  text: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 40)});
      }
      return out;
    }""")
    ctx.close()

    # #73 compare CSS + ширина колонок
    ctx, pg = ctx_page()
    pg.goto(CFG["catalog_url"], wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    pg.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
      .slice(0, 4).forEach(b => { if (!b.classList.contains('is-active') &&
        b.getAttribute('aria-pressed') !== 'true') b.click(); })""")
    pg.wait_for_timeout(600)
    pg.goto(ORIGIN + "/compare.php", wait_until="domcontentloaded")
    pg.wait_for_timeout(1100)
    out["73_css"] = pg.evaluate("""() => {
      const res = {};
      for (const sel of ['.compare-wrap', '.compare-table', '.compare-title',
                         '.compare-table th', '.compare-table td']) {
        const e = document.querySelector(sel);
        if (!e) continue;
        const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
        res[sel] = {ow: cs.overflowX, ws: cs.whiteSpace, wb: cs.wordBreak,
                    owrap: cs.overflowWrap, w: Math.round(r.width),
                    sw: e.scrollWidth, cw: e.clientWidth,
                    minW: cs.minWidth, tableLayout: cs.tableLayout};
      }
      const w = document.querySelector('.compare-wrap');
      res._wrap_rect = w ? {x: Math.round(w.getBoundingClientRect().left),
        right: Math.round(w.getBoundingClientRect().right),
        sw: w.scrollWidth, cw: w.clientWidth} : null;
      res._ths = [...document.querySelectorAll('.compare-table thead th')]
        .map(th => Math.round(th.getBoundingClientRect().x) + ':'
          + Math.round(th.getBoundingClientRect().width));
      return res;
    }""")
    # инъекция длинного названия в compare-title и повторные замеры
    out["73_after"] = pg.evaluate("""() => {
      const t = document.querySelector('.compare-table a.compare-title');
      if (!t) return {error: 'нет compare-title'};
      const orig = t.innerHTML, ot = t.getAttribute('title');
      t.textContent = 'А'.repeat(110);
      const wrap = document.querySelector('.compare-wrap');
      const r = {
        title_rect: (() => { const q = t.getBoundingClientRect();
          return {x: Math.round(q.left), right: Math.round(q.right), w: Math.round(q.width)}; })(),
        title_sw_cw: [t.scrollWidth, t.clientWidth],
        title_css: (() => { const cs = getComputedStyle(t);
          return {ow: cs.overflowX, ws: cs.whiteSpace, wb: cs.wordBreak,
                  owrap: cs.overflowWrap, toh: cs.textOverflow}; })(),
        wrap: wrap ? {sw: wrap.scrollWidth, cw: wrap.clientWidth,
                      ow: getComputedStyle(wrap).overflowX} : null,
        doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth},
        ths: [...document.querySelectorAll('.compare-table thead th')]
          .map(th => Math.round(th.getBoundingClientRect().x) + ':'
            + Math.round(th.getBoundingClientRect().width))
      };
      t.innerHTML = orig; if (ot !== null) t.setAttribute('title', ot);
      return r;
    }""")
    ctx.close()
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in out.items():
    print("==", k)
    print(" ", json.dumps(v, ensure_ascii=False)[:1500])
print("->", OUT)
