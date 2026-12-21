import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sweep_utils as su
from sweep_utils import CFG, goto, login, body_text

OUT = {}

p, browser = su.launch()
try:
    def newpage():
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  ignore_https_errors=True)
        pg = ctx.new_page()
        pg.set_default_timeout(10000)
        return ctx, pg

    # buyer: purchases + order pages
    ctx, pg = newpage()
    login(pg, "buyer")
    goto(pg, CFG["account_url"] + "?tab=purchases", 800)
    rows = pg.evaluate("""() => [...document.querySelectorAll('a.order-row')].map(a => ({
        href: a.getAttribute('href'),
        text: (a.innerText||'').replace(/\\s+/g,' ').slice(0,160)}))""")
    OUT["buyer_purchases"] = {"url": pg.url, "rows": rows,
                              "text": body_text(pg, 800)}
    order_info = []
    for r in rows[:8]:
        href = r["href"] or ""
        url = href if href.startswith("http") else "https://cu890693.tw1.ru/" + href.lstrip("/")
        goto(pg, url, 600)
        order_info.append({
            "url": url,
            "has_return_btn": pg.locator("text=Вернуть деньги").count(),
            "visible_textarea": pg.locator("textarea[name=comment]:visible").count(),
            "all_textarea": pg.locator("textarea[name=comment]").count(),
            "refund_note": pg.locator(".order-refund-note").count(),
            "refund_note_text": pg.locator(".order-refund-note").first.inner_text()[:200] if pg.locator(".order-refund-note").count() else "",
            "text": body_text(pg, 700).replace("\n", " | ")[:700],
        })
    OUT["buyer_order_pages"] = order_info
    ctx.close()

    # authorized: history, listings, searches, notifications
    ctx, pg = newpage()
    login(pg, "authorized")
    for tab in ("history", "listings", "searches", "notifications"):
        goto(pg, CFG["account_url"] + "?tab=" + tab, 900)
        info = pg.evaluate("""() => {
            const main = document.querySelector('main') || document.body;
            const pager = [...main.querySelectorAll('a,button')].filter(e =>
                /pagination|pager|page=|\u0412\u043f\u0435\u0440\u0435\u0434|\u0412\u043f\u0435\u0440\u0451\u0434|\u041d\u0430\u0437\u0430\u0434/i.test(
                    (e.className||'') + ' ' + (e.getAttribute('href')||'') + ' ' + (e.innerText||'')));
            return {
                url: location.href,
                text: (main.innerText||'').replace(/\\s+/g,' ').slice(0,900),
                pager: pager.map(e => ({tag:e.tagName, t:(e.innerText||'').trim().slice(0,30),
                    href:e.getAttribute('href'), cls:(e.className||'').toString().slice(0,50)})).slice(0,10),
                anchors: [...main.querySelectorAll('a')].map(a => ({t:(a.innerText||'').trim().slice(0,25), h:a.getAttribute('href')})).slice(0,25)
            };
        }""")
        OUT["auth_" + tab] = info
    ctx.close()

    # admin complaints search
    ctx, pg = newpage()
    login(pg, "admin")
    goto(pg, "https://cu890693.tw1.ru/admin.php?tab=reports", 900)
    OUT["admin_reports"] = pg.evaluate("""() => ({
        url: location.href,
        text: (document.querySelector('main')||document.body).innerText.replace(/\\s+/g,' ').slice(0,1200),
        inputs: [...document.querySelectorAll('main input,main select,main textarea')].map(e => ({tag:e.tagName,name:e.name,id:e.id,ph:e.placeholder,cls:e.className}))
    })""")
    ctx.close()

    # buyer messages: dialogs and timestamps
    ctx, pg = newpage()
    login(pg, "buyer")
    goto(pg, CFG["account_url"] + "?tab=messages", 1200)
    OUT["buyer_messages"] = pg.evaluate("""() => ({
        url: location.href,
        text: (document.querySelector('main')||document.body).innerText.replace(/\\s+/g,' ').slice(0,800),
        links: [...document.querySelectorAll('main a')].map(a => ({t:(a.innerText||'').trim().slice(0,40),h:a.getAttribute('href')})).slice(0,20)
    })""")
    # open first conversation if id in URL not present
    ids = pg.evaluate("""() => [...document.querySelectorAll('main a')].map(a=>a.getAttribute('href')||'').filter(h=>/id=\\d+/.test(h)).slice(0,3)""")
    OUT["buyer_message_links"] = ids
    if ids:
        h = ids[0]
        goto(pg, CFG["account_url"] + "?tab=messages&" + h.split("?")[-1] if "?" in h and "account.php" not in h else (h if h.startswith("http") else "https://cu890693.tw1.ru/" + h.lstrip("/")), 1200)
        OUT["buyer_dialog"] = pg.evaluate("""() => {
            const th = document.querySelector('#chatThread') || document.querySelector('[class*=chat]');
            const main = document.querySelector('main')||document.body;
            return {
                url: location.href,
                threadHTML: th ? th.innerHTML.slice(0,1500) : '',
                text: main.innerText.replace(/\\s+/g,' ').slice(0,900)
            };
        }""")
    ctx.close()
finally:
    browser.close()
    p.stop()

Path(__file__).with_name("results").joinpath("probe_ui_blocked.json").write_text(
    json.dumps(OUT, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved results/probe_ui_blocked.json")
