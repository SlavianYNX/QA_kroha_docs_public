import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sweep_utils as su
from sweep_utils import CFG, goto, login

OUT = {}
p, browser = su.launch()
try:
    ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                              ignore_https_errors=True)
    pg = ctx.new_page()
    pg.set_default_timeout(12000)

    login(pg, "authorized")
    goto(pg, CFG["account_url"] + "?tab=items", 1000)
    OUT["auth_items"] = pg.evaluate("""() => {
        const main = document.querySelector('main') || document.body;
        const pager = [...main.querySelectorAll('a,button')].filter(e =>
            /pagination|pager|page=|\u0412\u043f\u0435\u0440/i.test(
                (e.className||'') + ' ' + (e.getAttribute('href')||'') + ' ' + (e.innerText||'')));
        return {
            url: location.href,
            text: (main.innerText||'').replace(/\\s+/g,' ').slice(0,500),
            pager: pager.map(e => ({tag:e.tagName, t:(e.innerText||'').trim().slice(0,30),
                href:e.getAttribute('href'), cls:(e.className||'').toString().slice(0,60)})).slice(0,12)
        };
    }""")

    # history click next
    goto(pg, CFG["account_url"] + "?tab=history", 1000)
    btn = pg.locator("main a.page-btn, main a:has-text('Впер')").first
    OUT["history_btn"] = {"count": pg.locator("main a.page-btn, main a:has-text('Впер')").count(),
                         "href": btn.get_attribute("href") if btn.count() else None}
    if btn.count():
        btn.click()
        pg.wait_for_timeout(800)
        OUT["history_after_click"] = {"url": pg.url,
            "text": pg.locator("main").inner_text()[:200]}
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                              ignore_https_errors=True)
    pg = ctx.new_page()
    pg.set_default_timeout(12000)
    login(pg, "buyer")
    for oid in (4, 3, 2):
        goto(pg, f"https://cu890693.tw1.ru/order.php?id={oid}", 700)
        html = pg.evaluate("() => document.documentElement.outerHTML")
        hints = {}
        for w in ("Вернуть", "возврат", "refund", "dispute", "Спор", "textarea", "comment", "cancel_reason"):
            hints[w] = [line.strip()[:160] for line in html.splitlines() if w.lower() in line.lower()][:4]
        OUT[f"order_{oid}_hints"] = hints
    goto(pg, CFG["account_url"] + "?tab=messages", 800)
    dialogs = pg.evaluate("""() => [...document.querySelectorAll('a[href*="tab=messages&id="]')]
        .map(a => ({h:a.getAttribute('href'), t:(a.innerText||'').replace(/\\s+/g,' ').slice(0,120)}))""")
    OUT["buyer_dialogs"] = dialogs
    for d in dialogs[:3]:
        goto(pg, "https://cu890693.tw1.ru/" + d["h"].lstrip("/"), 900)
        info = pg.evaluate("""() => {
            const t = document.querySelector('#chatThread');
            const main = document.querySelector('main') || document.body;
            return {
                url: location.href,
                hasThread: !!t,
                threadText: t ? (t.innerText||'').replace(/\\s+/g,' ').slice(0,400) : '',
                html: t ? t.innerHTML.slice(0,1200) : main.innerHTML.slice(0,600),
                times: [...document.querySelectorAll('#chatThread *, [class*=msg]')]
                    .filter(e => e.getBoundingClientRect().width>0)
                    .map(e => ({cls:(e.className||'').toString().slice(0,40),
                        text:(e.innerText||'').trim().slice(0,40),
                        dt:e.getAttribute('datetime')||e.getAttribute('data-time')||''}))
                    .filter(x => /^\\d{1,2}:\\d{2}/.test(x.text) || /\\d{4}-\\d{2}-\\d{2}/.test(x.dt)).slice(0,8)
            };
        }""")
        OUT["dialog_" + d["h"].split("id=")[-1]] = info
    ctx.close()
finally:
    browser.close()
    p.stop()

Path(__file__).with_name("results").joinpath("probe_ui_blocked2.json").write_text(
    json.dumps(OUT, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved results/probe_ui_blocked2.json")
