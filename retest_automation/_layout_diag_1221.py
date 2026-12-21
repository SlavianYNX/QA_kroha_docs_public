#!/usr/bin/env python3
"""Диагностика спорных версточных ID отчёта 17.12 (21.12.2026).

Для каждого ID: отдельный контекст и пользователь; находит КОНТЕНТНЫЕ элементы,
замеряет геометрию и вычисленные CSS-свойства (overflow/text-overflow/
white-space/word-break/overflow-wrap), подставляет длинную строку 'А'*110
в контентный элемент и смотрит, есть ли видимый выход за границы/скролл.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
OUT = Path(__file__).parent / "results" / "layout_diag_1221.json"
DIALOG = ORIGIN + "/message.php?to=21&item=16"

JS = r"""(conf) => {
  const long = conf.long || 'А'.repeat(110);
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && e.offsetParent !== null; };
  const styles = e => { const cs = getComputedStyle(e);
    return {ow: cs.overflowX, oy: cs.overflowY, toh: cs.textOverflow,
            ws: cs.whiteSpace, wb: cs.wordBreak, owrap: cs.overflowWrap,
            disp: cs.display}; };
  const info = e => { const r = e.getBoundingClientRect();
    return {tag: e.tagName.toLowerCase(), cls: (e.className || '').toString().slice(0, 50),
            text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 50),
            x: Math.round(r.left), right: Math.round(r.right),
            w: Math.round(r.width), sw: e.scrollWidth, cw: e.clientWidth,
            css: styles(e)}; };
  const out = {};
  for (const [key, sel] of Object.entries(conf.selectors || {})) {
    let els = [];
    try { els = [...document.querySelectorAll(sel)]; } catch (e) {}
    els = els.filter(vis);
    out[key] = {count: els.length, before: els.slice(0, 3).map(info)};
    if (conf.inject && els.length) {
      const nodes = [];
      els.slice(0, conf.max || 2).forEach(el => {
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
          nodes.push({el, html: el.value, kind: 'val'});
          el.value = long;
        } else {
          nodes.push({el, html: el.innerHTML, kind: 'html'});
          el.textContent = long;
        }
      });
      window.__diag_nodes = (window.__diag_nodes || []).concat(
        nodes.map(n => ({el: n.el, html: n.html, kind: n.kind})));
      out[key].after = els.slice(0, conf.max || 2).map(info);
    }
  }
  out.docScroller = {sw: document.documentElement.scrollWidth,
                     cw: document.documentElement.clientWidth,
                     vw: innerWidth};
  return out;
}"""

RESTORE = r"""() => {
  (window.__diag_nodes || []).forEach(n => {
    try { if (n.kind === 'val') n.el.value = n.html;
          else n.el.innerHTML = n.html; } catch (e) {}
  });
  window.__diag_nodes = [];
  return true;
}"""

CASES = [
    dict(num=11, who=None, url=ORIGIN + "/item.php?id=16",
         selectors={"item_title": "h1.item-title, .item-title",
                    "desc": "[class*=description], .item-desc"},
         note="страница лота: h1.item-title"),
    dict(num=71, who="masha", url=CFG["account_url"] + "?tab=items",
         selectors={"rows": "article, .manage-row, .account-row, "
                    "[class*=lot-row], [class*=ad-row], main a[href*=item]"},
         note="«Мои объявления»: контейнеры строк"),
    dict(num=40, who=None, url=CFG["catalog_url"],
         selectors={"card_titles": "article.card [class*=title], article.card h3, "
                    "article.card a[href*=item]",
                    "card": "article.card"},
         note="каталог: заголовок карточки vs целая карточка"),
    dict(num=48, who="anna", url=CFG["account_url"] + "?tab=reviews",
         selectors={"review_topic": "article.manage-row .review-topic, "
                    "article.manage-row h3, article.manage-row a[href*=item], "
                    ".review-topic",
                    "row": "article.manage-row, article.review-row, .review-row"},
         note="отзывы: контент строки"),
    dict(num=67, who=None, url=ORIGIN + "/item.php?id=16",
         selectors={"spec_dd": "dl.specs dd, dl.specs dd a, .specs dd, "
                    "[class*=spec] dd",
                    "spec_dl": "dl.specs, dl[class*=spec]"},
         note="характеристики лота: ячейка значения vs весь dl"),
    dict(num=72, who="masha", url=CFG["account_url"] + "?tab=bids",
         selectors={"bid_rows": "article.manage-row, .bid-row, .card, "
                    "main a[href*=auction], [class*=bid]"},
         note="«Мои ставки» masha"),
    dict(num=72, who="authorized", url=CFG["account_url"] + "?tab=bids",
         selectors={"bid_rows": "article.manage-row, .bid-row, .card, "
                    "main a[href*=auction], [class*=bid]"},
         note="«Мои ставки» authorized"),
    dict(num=73, who=None, url=ORIGIN + "/compare.php",
         selectors={"compare_title": "a.compare-title, .compare-title, "
                    ".compare-table td a[href*=item]",
                    "compare_table": ".compare-table, table.compare, "
                    "[class*=compare] table, .compare-wrap"},
         note="сравнение: заголовок и таблица/обёртка"),
    dict(num=104, who="anna", url=DIALOG,
         selectors={"chat_user": ".chat-user-name, [class*=chat-user-name]"},
         note="чат: имя собеседника"),
    dict(num=115, who="anna", url=DIALOG,
         selectors={"chat_user": ".chat-user-name, [class*=chat-user-name]",
                    "chat_topic": ".chat-topic-text, [class*=chat-topic-text]"},
         note="переписка: имя/тема"),
    dict(num=196, who="anna", url=DIALOG,
         selectors={"chat_user": ".chat-user-name, [class*=chat-user-name]",
                    "chat_topic": ".chat-topic-text, [class*=chat-topic-text]"},
         note="диалог: имя/тема"),
    dict(num=197, who="anna", url=ORIGIN + "/auction.php?id=2",
         selectors={"seller_name": ".seller-name, strong.seller-name, "
                    "[class*=seller-name]",
                    "seller_name_link": ".seller-name a, strong.seller-name a, "
                    "[class*=seller-name] a"},
         note="аукцион: имя продавца и вложенная ссылка"),
    dict(num=202, who=None, url=ORIGIN + "/auction.php?id=2",
         selectors={"seller_name": ".seller-name, strong.seller-name",
                    "seller_name_link": ".seller-name a, strong.seller-name a",
                    "winner_check": ".winner-banner-check, "
                    "[class*=winner-banner-check]"},
         note="завершённый аукцион: имя победителя/галочка"),
    dict(num=86, who="anna", url=ORIGIN + "/edit_review.php?id=3",
         selectors={"meta": "p.review-edit-meta, .review-edit-meta, "
                    "form .form-card p.muted"},
         note="форма «Изменить отзыв»: «Продавец …, лот «…»»"),
]


def main():
    p, browser = launch()
    out = {}
    try:
        for c in CASES:
            key = f"{c['num']}" + (f"_{c['who']}" if c['num'] in (72,) else "")
            if key in out:
                key += "_2"
            ctx = browser.new_context(viewport={"width": 375, "height": 812},
                                      ignore_https_errors=True)
            ctx.set_default_timeout(20000)
            page = ctx.new_page()
            try:
                if c["who"]:
                    ok = login(page, c["who"])
                    if not ok:
                        out[key] = {"note": c["note"], "error": "login failed"}
                        print(f"== {key} LOGIN FAIL")
                        continue
                page.goto(c["url"], wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(1100)
                r = page.evaluate(JS, {"selectors": c["selectors"],
                                       "inject": True, "max": 2})
                page.evaluate(RESTORE)
                out[key] = {"note": c["note"], "url": page.url, "res": r}
                print(f"== #{key} {c['note']} url={page.url}")
                for sel_key, val in r.items():
                    if sel_key == "docScroller":
                        continue
                    print(f"   [{sel_key}] count={val['count']}")
                    for what in ("before", "after"):
                        for it in val.get(what, []) or []:
                            css = it["css"]
                            print(f"     {what}: <{it['tag']} class={it['cls']!r} "
                                  f"txt={it['text'][:30]!r}> x={it['x']} "
                                  f"right={it['right']} w={it['w']} sw={it['sw']} "
                                  f"cw={it['cw']} ow={css['ow']} toh={css['toh']} "
                                  f"ws={css['ws']} wb={css['wb']} owrap={css['owrap']}")
                ds = r.get("docScroller")
                print(f"     doc: scrollWidth={ds['sw']} clientWidth={ds['cw']} vw={ds['vw']}")
            except Exception as e:
                out[key] = {"note": c["note"], "error": str(e)[:250]}
                print(f"== #{key} ERROR: {str(e)[:200]}")
            finally:
                ctx.close()
    finally:
        browser.close()
        p.stop()
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("->", OUT)


if __name__ == "__main__":
    main()
