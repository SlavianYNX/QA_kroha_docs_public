#!/usr/bin/env python3
"""Проба DOM v2: отдельный браузерный контекст на пользователя, выяснение
вкладок кабинета и контентных элементов для #12, #36, #59, #68, #70, #72,
#75, #86 (18.12.2026)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
OUT = Path(__file__).parent / "results" / "layout_probe2_1218.json"
out = {}

PROBE_JS = r"""() => {
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && e.offsetParent !== null; };
  const rows = [...document.querySelectorAll(
      'article.manage-row, .manage-row, .card, [class*=bid], [class*=order],'
      + ' li[class*=row], tr, [class*=review]')]
    .filter(vis).slice(0, 4);
  return rows.map(r => ({
    row: r.tagName + '.' + (r.className || '').toString().slice(0, 50),
    links: [...r.querySelectorAll('a[href]')].slice(0, 5).map(a =>
      (a.className || '') + '|' + (a.innerText || '').trim().slice(0, 40)
      + '|' + (a.getAttribute('href') || '')),
    titles: [...r.querySelectorAll('[class*=title],[class*=name],[class*=topic],h2,h3,h4')]
      .slice(0, 6).map(t => t.tagName + '.' + (t.className || '').toString().slice(0, 40)
      + '|' + (t.innerText || '').trim().slice(0, 40)),
    html: (r.outerHTML || '').replace(/\s+/g, ' ').slice(0, 500)
  }));
}"""

TABS_JS = """() => [...document.querySelectorAll('a[href*="tab="]')]
  .map(a => (a.innerText || '').trim().slice(0, 30) + ' -> '
            + a.getAttribute('href')).slice(0, 25)"""

p, browser = launch()


def session(who):
    ctx = browser.new_context(viewport={"width": 375, "height": 812},
                              ignore_https_errors=True)
    ctx.set_default_timeout(15000)
    pg = ctx.new_page()
    ok = login(pg, who)
    return ctx, pg, ok


def probe(name, who, url, click_text=None):
    ctx, pg, ok = session(who)
    try:
        if not ok:
            out[name] = {"error": f"login {who} failed"}
            print("==", name, "LOGIN FAILED")
            return
        goto(pg, url, 1100)
        if click_text:
            loc = pg.locator(f"a:has-text('{click_text}'), button:has-text('{click_text}')")
            if loc.count():
                try:
                    loc.first.click(timeout=3000)
                    pg.wait_for_timeout(800)
                except Exception:
                    pass
        if name == "tabs_account":
            out[name] = pg.evaluate(TABS_JS)
            print("== tabs:", out[name])
            return
        out[name] = pg.evaluate(PROBE_JS)
        print("==", name, "->", len(out[name]) if isinstance(out[name], list) else out[name])
        if isinstance(out[name], list):
            for r in out[name]:
                print("   row:", r["row"], "| titles:", r["titles"], "| links:", r["links"])
    finally:
        ctx.close()


# вкладки кабинета
probe("tabs_account", "authorized", CFG["account_url"])

# #12: «Мои объявления»
probe("12_listings", "masha", CFG["account_url"] + "?tab=listings")
probe("12_ads", "masha", CFG["account_url"] + "?tab=ads")

# #70 история, #72 ставки (masha)
probe("70_history", "masha", CFG["account_url"] + "?tab=history")
probe("72_bids", "masha", CFG["account_url"] + "?tab=bids")

# #68/#75 отзывы (anna), подвкладки
probe("75_reviews_mine", "anna", CFG["account_url"] + "?tab=reviews",
      click_text="Мои отзывы")
probe("68_reviews_wait", "anna", CFG["account_url"] + "?tab=reviews",
      click_text="Ожидают отзыва")

# #36 админка
probe("36_admin_items", "admin", ADMIN + "?tab=items")
probe("36_admin_auctions", "admin", ADMIN + "?tab=auctions")

# #59 заказ (anna)
ctx, pg, ok = session("anna")
try:
    if ok:
        goto(pg, CFG["account_url"] + "?tab=purchases", 1000)
        href = pg.evaluate("""() => {
            const a = [...document.querySelectorAll('a[href]')].find(e =>
                /order\\.php/i.test(e.getAttribute('href') || ''));
            return a ? a.getAttribute('href') : ''; }""")
        if href:
            url = href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/")
            goto(pg, url, 1000)
            out["59_order"] = pg.evaluate(PROBE_JS)
            print("== 59_order ->", len(out["59_order"]))
            for r in out["59_order"]:
                print("   row:", r["row"], "| titles:", r["titles"], "| links:", r["links"])
        else:
            out["59_order"] = {"error": "no order link"}
            print("== 59_order: ссылки нет; purchases:", pg.evaluate(PROBE_JS))
finally:
    ctx.close()

# #86 форма «Изменить отзыв» (anna)
ctx, pg, ok = session("anna")
try:
    if ok:
        goto(pg, CFG["account_url"] + "?tab=reviews", 1000)
        btn = pg.locator("a:has-text('Изменить'), button:has-text('Изменить')")
        if btn.count():
            btn.first.click()
            pg.wait_for_timeout(900)
        out["86_form"] = pg.evaluate("""() => {
          const f = [...document.querySelectorAll('form')].filter(f =>
            /отзыв|измен/i.test((f.innerText || '') + ' ' + (f.className || '')));
          return f.slice(0, 2).map(f => ({
            cls: (f.className || '').toString().slice(0, 60),
            html: (f.outerHTML || '').replace(/\\s+/g, ' ').slice(0, 600)}));
        }""")
        print("== 86_form:", out["86_form"])
finally:
    ctx.close()

p.stop()
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
