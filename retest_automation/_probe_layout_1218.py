#!/usr/bin/env python3
"""Проба DOM: найти контентные элементы (названия лота) на страницах спорных
версточных дефектов #12, #36, #59, #68, #70, #72, #75, #86 (18.12.2026)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
OUT = Path(__file__).parent / "results" / "layout_probe_1218.json"
out = {}

PROBE_JS = r"""() => {
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && e.offsetParent !== null; };
  const rows = [...document.querySelectorAll(
      'article.manage-row, .manage-row, .card, [class*=order], li[class*=row],'
      + ' tr, [class*=review-item], form[class*=review]')]
    .filter(vis).slice(0, 4);
  return rows.map(r => ({
    row: r.tagName + '.' + (r.className || '').toString().slice(0, 50),
    html: (r.outerHTML || '').replace(/\s+/g, ' ').slice(0, 700),
    links: [...r.querySelectorAll('a[href]')].slice(0, 5).map(a =>
      (a.className || '') + '|' + (a.innerText || '').trim().slice(0, 40)
      + '|' + (a.getAttribute('href') || '')),
    titles: [...r.querySelectorAll('[class*=title],[class*=name],[class*=topic],h2,h3,h4')]
      .slice(0, 6).map(t => t.tagName + '.' + (t.className || '').toString().slice(0, 40)
      + '|' + (t.innerText || '').trim().slice(0, 40))
  }));
}"""

PAGES = [
    ("12_ads", "masha", CFG["account_url"] + "?tab=ads"),
    ("70_history", "masha", CFG["account_url"] + "?tab=history"),
    ("72_bids", "masha", CFG["account_url"] + "?tab=bids"),
    ("68_75_reviews", "anna", CFG["account_url"] + "?tab=reviews"),
    ("36_admin_items", "admin", ADMIN + "?tab=items"),
    ("36_admin_auctions", "admin", ADMIN + "?tab=auctions"),
]

p, browser = launch()
ctx = browser.new_context(viewport={"width": 375, "height": 812},
                          ignore_https_errors=True)
ctx.set_default_timeout(15000)
page = ctx.new_page()
try:
    for name, who, url in PAGES:
        login(page, who)
        goto(page, url, 900)
        try:
            out[name] = page.evaluate(PROBE_JS)
        except Exception as e:
            out[name] = {"error": str(e)[:200]}
        print("==", name, "->", len(out[name]) if isinstance(out[name], list) else out[name])
        if isinstance(out[name], list):
            for r in out[name]:
                print("   row:", r["row"])
                print("     links:", r["links"])
                print("     titles:", r["titles"])

    # заказ (anna)
    login(page, "anna")
    goto(page, CFG["account_url"] + "?tab=purchases", 800)
    href = page.evaluate("""() => {
        const a = [...document.querySelectorAll('a[href]')].find(e =>
            /order\\.php/i.test(e.getAttribute('href') || ''));
        return a ? a.getAttribute('href') : ''; }""")
    if href:
        url = href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/")
        goto(page, url, 900)
        out["59_order"] = page.evaluate(PROBE_JS)
        print("== 59_order ->", len(out["59_order"]))
        for r in out["59_order"]:
            print("   row:", r["row"])
            print("     links:", r["links"])
            print("     titles:", r["titles"])
    else:
        out["59_order"] = {"error": "order link not found"}
        print("== 59_order: ссылка на заказ не найдена")

    # форма изменения отзыва (#86)
    login(page, "anna")
    goto(page, CFG["account_url"] + "?tab=reviews", 800)
    out["86_form"] = page.evaluate("""() => {
      const f = [...document.querySelectorAll('form')].filter(f =>
        /отзыв/i.test(f.innerText || '') || f.querySelector('[class*=review]'));
      return f.slice(0, 2).map(f => (f.outerHTML || '')
        .replace(/\\s+/g, ' ').slice(0, 700));
    }""")
    print("== 86_form:", len(out["86_form"]) if isinstance(out["86_form"], list) else out["86_form"])
finally:
    ctx.close()
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
