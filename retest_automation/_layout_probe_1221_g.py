#!/usr/bin/env python3
"""Уточнение 21.12 (часть G): шапка чата (375/768/667x375/812x375),
#40 375 повтор, #73 колонки, #86 мета."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login, shot  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_probe_1221_g.json"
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
    pg.wait_for_timeout(1200)
    return ctx, pg


try:
    # чат: account.php?tab=messages&id=7
    for vp in [(375, 812), (768, 1024), (667, 375), (812, 375)]:
        ctx, pg = page_for("anna", CFG["account_url"] + "?tab=messages&id=7", vp)
        out[f"chat_{vp[0]}x{vp[1]}"] = pg.evaluate(r"""() => {
          const head = document.querySelector('.chat-head');
          const h = document.querySelector('.chat-user');
          const info = document.querySelector('.chat-user-info');
          const name = document.querySelector('.chat-user-name');
          const topic = document.querySelector('.chat-topic-text, .chat-topic');
          const css = e => { if (!e) return null; const cs = getComputedStyle(e);
            const r = e.getBoundingClientRect();
            return {tag: e.tagName, cls: (e.className||'').toString(),
              text: (e.innerText||'').replace(/\s+/g,' ').slice(0,60),
              x: Math.round(r.left), y: Math.round(r.top), right: Math.round(r.right),
              bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
              sw: e.scrollWidth, cw: e.clientWidth,
              ow: cs.overflowX, ws: cs.whiteSpace, toh: cs.textOverflow,
              wrap: cs.overflowWrap, wb: cs.wordBreak, disp: cs.display,
              flex: cs.flex, minW: cs.minWidth}; };
          return {url: location.href,
            html: head ? head.outerHTML.replace(/\s+/g,' ').slice(0, 2200) : null,
            head: css(head), user: css(h), info: css(info), name: css(name),
            topic: css(topic),
            allBtns: [...document.querySelectorAll('.chat-head a, .chat-head button')]
              .map(e => { const r = e.getBoundingClientRect(); return {
                tag: e.tagName, cls: (e.className||'').toString(),
                label: (e.getAttribute('aria-label')||e.innerText||'').trim(),
                x: Math.round(r.left), right: Math.round(r.right),
                y: Math.round(r.top), bottom: Math.round(r.bottom)}; }),
            doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}};
        }""")
        shot(pg, f"probe1221_chat_{vp[0]}x{vp[1]}")
        ctx.close()

    # #40 375 повтор
    ctx, pg = page_for(None, CFG["catalog_url"], (375, 812))
    out["40_375"] = pg.evaluate(r"""() => {
      const vis = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
      const sel = document.querySelectorAll('.card-footer .seller');
      const s = [...sel].filter(vis)[0];
      if (!s) return {found: 0, all: sel.length, bodyW: document.body.scrollWidth};
      const card = s.closest('article.card');
      const cr = card.getBoundingClientRect(); const sr = s.getBoundingClientRect();
      const cs = getComputedStyle(s);
      const cta = [...card.querySelectorAll('.card-cta')].filter(vis)[0];
      s.textContent = 'ЖелезногорскКрасноярскогокрая'.repeat(3);
      const sr2 = s.getBoundingClientRect(); const cs2 = getComputedStyle(s);
      const cta2 = cta ? cta.getBoundingClientRect() : null;
      return {found: sel.length, card: {x: Math.round(cr.left), right: Math.round(cr.right), w: Math.round(cr.width)},
        before: {x: Math.round(sr.left), right: Math.round(sr.right), w: Math.round(sr.width), toh: cs.textOverflow, ow: cs.overflowX},
        after: {x: Math.round(sr2.left), right: Math.round(sr2.right), w: Math.round(sr2.width),
                sw: s.scrollWidth, cw: s.clientWidth, wrap: cs2.overflowWrap, ws: cs2.whiteSpace,
                ow: cs2.overflowX, toh: cs2.textOverflow, ellipsis: cs2.textOverflow === 'ellipsis'},
        cta: cta ? {x: Math.round(cta.getBoundingClientRect().left), right: Math.round(cta.getBoundingClientRect().right),
                    w: Math.round(cta.getBoundingClientRect().width), text: cta.innerText} : null,
        ctaAfter: cta2 ? {x: Math.round(cta2.left), right: Math.round(cta2.right), w: Math.round(cta2.width)} : null,
        doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}};
    }""")
    shot(pg, "probe1221_40_375x812")
    ctx.close()

    # #86 разметка main
    ctx, pg = page_for("anna", ORIGIN + "/edit_review.php?id=3", (375, 812))
    out["86_meta"] = pg.evaluate(r"""() => {
      const main = document.querySelector('main');
      const m = document.querySelector('p.review-edit-meta');
      const h1 = document.querySelector('h1');
      const r = m.getBoundingClientRect(); const cs = getComputedStyle(m);
      const before = {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height),
        sw: m.scrollWidth, cw: m.clientWidth, wrap: cs.overflowWrap, doc: document.documentElement.scrollWidth};
      m.textContent = 'Продавец ' + 'А'.repeat(110) + ', лот «' + 'Б'.repeat(120) + '»';
      const r2 = m.getBoundingClientRect(); const cs2 = getComputedStyle(m);
      return {h1: {text: h1.innerText, x: Math.round(h1.getBoundingClientRect().left), right: Math.round(h1.getBoundingClientRect().right)},
        main: {x: Math.round(main.getBoundingClientRect().left), right: Math.round(main.getBoundingClientRect().right), w: Math.round(main.getBoundingClientRect().width)},
        before, after: {x: Math.round(r2.left), y: Math.round(r2.top), right: Math.round(r2.right),
          w: Math.round(r2.width), h: Math.round(r2.height), sw: m.scrollWidth, cw: m.clientWidth,
          wrap: cs2.overflowWrap, doc: document.documentElement.scrollWidth, cwDoc: document.documentElement.clientWidth}};
    }""")
    shot(pg, "probe1221_86_375x812")
    ctx.close()

    # #73 сравнение: колонки до/после, документ
    ctx, pg = page_for(None, CFG["catalog_url"], (375, 812))
    pg.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')].slice(0, 4)
      .forEach(b => { if (!b.classList.contains('is-active') && b.getAttribute('aria-pressed') !== 'true') b.click(); })""")
    pg.wait_for_timeout(600)
    pg.goto(ORIGIN + "/compare.php", wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(1100)
    out["73_compare"] = pg.evaluate(r"""() => {
      const ths = () => [...document.querySelectorAll('.compare-table thead th')].map(e => {
        const r = e.getBoundingClientRect(); return {x: Math.round(r.left), w: Math.round(r.width), text: (e.innerText||'').trim().slice(0, 25)}; });
      const before = ths();
      const links = [...document.querySelectorAll('a.compare-title')];
      const titles = links.map(a => {
        const r = a.getBoundingClientRect(); const cs = getComputedStyle(a);
        const old = a.textContent;
        a.textContent = 'А'.repeat(110);
        const r2 = a.getBoundingClientRect();
        const res = {before: {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height)},
          after: {x: Math.round(r2.left), y: Math.round(r2.top), w: Math.round(r2.width), h: Math.round(r2.height)},
          sw: a.scrollWidth, cw: a.clientWidth, wrap: cs.overflowWrap, ov: cs.overflowX};
        a.textContent = old;
        return res;
      });
      const after = ths();
      const wrap = document.querySelector('.compare-wrap');
      return {before, after, titles, wrap: wrap ? {sw: wrap.scrollWidth, cw: wrap.clientWidth,
        ow: getComputedStyle(wrap).overflowX, x: Math.round(wrap.getBoundingClientRect().left),
        right: Math.round(wrap.getBoundingClientRect().right)} : null,
        doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}};
    }""")
    shot(pg, "probe1221_73_375x812")
    ctx.close()
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in out.items():
    print("=" * 12, k)
    print(json.dumps(v, ensure_ascii=False)[:2600])
print("->", OUT)
