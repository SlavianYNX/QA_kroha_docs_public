#!/usr/bin/env python3
"""Разведывательный проход перед дозаполнением стенда (только чтение)."""
import json
import sys
from pathlib import Path

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
RESULT = OUT / "seed_data2.json"
BASE = su.CFG["base_url"].split("/index.php")[0].rstrip("/")

DATA = {
    "searches": {}, "history": {}, "admin_page2": {}, "promoted": [],
    "site_review": {}, "free_lot_buttons": [], "notes": [],
}


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print("[json]", RESULT, flush=True)


def show(label, obj, limit=4000):
    print(f"\n=== {label} ===", flush=True)
    print(json.dumps(obj, ensure_ascii=False, indent=2)[:limit], flush=True)


def dump_page(page, label, limit=2500):
    show(label + " text", su.body_text(page, limit), limit + 200)


def controls(page, root="main"):
    return page.evaluate("""(root) => [...document.querySelectorAll(root + ' button,'
        + root + ' a, ' + root + ' input[type=submit]')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => ({tag:e.tagName.toLowerCase(), text:(e.innerText||e.value||'').trim().slice(0,70),
                    href:e.getAttribute('href')||'', name:e.getAttribute('name')||'',
                    value:e.getAttribute('value')||'', cls:String(e.className||'').slice(0,60),
                    title:e.getAttribute('title')||''})).slice(0,60)""", root)


def main():
    save()
    p, browser = su.launch()
    try:
        # ---------------- Masha ----------------
        mctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        mp = mctx.new_page()
        mp.set_default_timeout(12000)
        print("masha login:", su.login(mp, "masha"), flush=True)

        su.goto(mp, su.CFG["account_url"] + "?tab=searches", 700)
        search_info = mp.evaluate("""() => {
            const main = document.querySelector('main')||document.body;
            return {
                text: main.innerText.slice(0,2500),
                openLinks: [...main.querySelectorAll('a')]
                    .filter(a=>/Открыть/.test(a.innerText))
                    .map(a=>({text:a.innerText.trim(), href:a.getAttribute('href'),
                              html:a.outerHTML.slice(0,250)})),
                pager: [...main.querySelectorAll('a,button')]
                    .filter(e=>/pagination|pager|page=|страниц/i.test(
                        (e.className||'')+' '+(e.getAttribute('href')||'')+' '+(e.innerText||'')))
                    .map(e=>({text:e.innerText.trim().slice(0,30), href:e.getAttribute('href'),
                              cls:String(e.className||'').slice(0,60)})).slice(0,20),
                cards: [...main.querySelectorAll('article,.saved-search,.search-card,li,tr')]
                    .filter(e=>/Открыть/.test(e.innerText)).slice(0,3)
                    .map(e=>e.outerHTML.slice(0,550))
            };
        }""")
        show("masha searches", search_info, 6000)
        DATA["searches"] = {"before": {"count_open_links": len(search_info["openLinks"]),
                                       "pager": search_info["pager"],
                                       "text_head": search_info["text"][:1200]}}
        save()

        su.goto(mp, su.CFG["account_url"] + "?tab=history", 700)
        hist_info = mp.evaluate("""() => {
            const main = document.querySelector('main')||document.body;
            return {
                text: main.innerText.slice(0,3500),
                fwd: [...main.querySelectorAll('a,button')]
                    .filter(e=>/впер|next|дальше|page=/i.test(
                        (e.innerText||'')+' '+(e.getAttribute('href')||'')+' '+(e.className||'')))
                    .map(e=>({text:e.innerText.trim().slice(0,40), href:e.getAttribute('href'),
                              cls:String(e.className||'').slice(0,60), html:e.outerHTML.slice(0,260)})),
                rows: [...main.querySelectorAll('article,.hist-row,.history-item,li,tr,.h-row')]
                    .map(e=>({cls:String(e.className||'').slice(0,60),
                              text:e.innerText.replace(/\\s+/g,' ').slice(0,100)})).slice(0,25),
                forms: [...main.querySelectorAll('form')].map(f=>({action:f.getAttribute('action'),
                    inputs:[...f.querySelectorAll('input,select,textarea,button')]
                        .map(e=>({tag:e.tagName.toLowerCase(),name:e.getAttribute('name'),
                                  value:(e.value||'').slice(0,40),text:(e.innerText||'').slice(0,40)}))}))
            };
        }""")
        show("masha history", hist_info, 7000)
        DATA["history"]["before"] = {"text_head": hist_info["text"][:1500],
                                     "fwd": hist_info["fwd"],
                                     "rows_sample": hist_info["rows"][:15]}
        save()

        su.goto(mp, su.CFG["account_url"] + "?tab=items", 700)
        items_info = mp.evaluate("""() => {
            const main = document.querySelector('main')||document.body;
            return {text:main.innerText.slice(0,3000),
                cards:[...main.querySelectorAll('article.mng-card')].map(c=>({
                    id:c.getAttribute('data-item-id'),
                    title:(c.querySelector('a[title]')||{}).getAttribute?.('title')||
                          (c.innerText||'').split('\\n').find(x=>x.trim())||'',
                    controls:[...c.querySelectorAll('a,button')].map(e=>({
                        text:(e.innerText||'').trim().slice(0,40),
                        href:e.getAttribute('href')||'', value:e.getAttribute('value')||''}))
                })).slice(0,25)};
        }""")
        show("masha items", items_info, 7000)

        for url, label in (
            (su.CFG["account_url"] + "?tab=reviews", "account reviews"),
            (su.CFG["account_url"] + "?tab=reviews&sub=site", "account site reviews"),
            (BASE + "/review.php", "review.php"),
            (BASE + "/site_review.php", "site_review.php"),
        ):
            su.goto(mp, url, 500)
            info = mp.evaluate("""() => {
                const main=document.querySelector('main')||document.body;
                return {text:main.innerText.slice(0,1800), url:location.href,
                    forms:[...main.querySelectorAll('form')].map(f=>({
                        action:f.getAttribute('action'), method:f.getAttribute('method'),
                        fields:[...f.querySelectorAll('input,select,textarea,button')].map(e=>({
                            tag:e.tagName.toLowerCase(),type:e.getAttribute('type'),
                            name:e.getAttribute('name'),id:e.id,
                            placeholder:e.getAttribute('placeholder'),
                            text:(e.innerText||'').trim().slice(0,50)}))})),
                    links:[...main.querySelectorAll('a,button')].filter(e=>
                        /отзыв|review|написать|оставить/i.test((e.innerText||'')+' '+(e.getAttribute('href')||'')))
                        .map(e=>({text:(e.innerText||'').trim().slice(0,60),
                                  href:e.getAttribute('href')||''})).slice(0,25)};
            }""")
            show(label, info, 3500)

        for kind, ident in (("item", "16"), ("auction", "2")):
            url = f"{BASE}/promote.php?type={kind}&id={ident}"
            su.goto(mp, url, 600)
            info = mp.evaluate("""() => {
                const main=document.querySelector('main')||document.body;
                return {text:main.innerText.slice(0,2500), url:location.href,
                    forms:[...main.querySelectorAll('form')].map(f=>({
                        action:f.getAttribute('action'),method:f.getAttribute('method'),
                        fields:[...f.querySelectorAll('input,select,textarea,button')].map(e=>({
                            tag:e.tagName.toLowerCase(),type:e.getAttribute('type'),
                            name:e.getAttribute('name'),value:(e.value||'').slice(0,60),
                            text:(e.innerText||'').trim().slice(0,60),
                            checked:!!e.checked}))})),
                    controls:[...main.querySelectorAll('a,button')].filter(e=>e.getBoundingClientRect().width)
                        .map(e=>({text:(e.innerText||'').trim().slice(0,60),
                                  href:e.getAttribute('href')||''})).slice(0,30)};
            }""")
            show(f"promote {kind}/{ident}", info, 4000)
        mctx.close()

        # ---------------- Admin ----------------
        actx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        ap = actx.new_page()
        ap.set_default_timeout(12000)
        print("admin login:", su.login(ap, "admin"), flush=True)
        su.goto(ap, BASE + "/admin.php?tab=items", 700)
        admin_info = ap.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            return {text:main.innerText.slice(0,3000),
                pager:[...main.querySelectorAll('a,button')].filter(e=>
                    /pagination|pager|page=|страниц/i.test((e.className||'')+' '+
                    (e.getAttribute('href')||'')+' '+(e.innerText||'')))
                    .map(e=>({text:e.innerText.trim().slice(0,30),href:e.getAttribute('href'),
                              cls:String(e.className||'').slice(0,60)})),
                cards:[...main.querySelectorAll('.admin-card,article,tr')].slice(0,30)
                    .map(e=>({cls:String(e.className||'').slice(0,50),
                              text:e.innerText.replace(/\\s+/g,' ').slice(0,120),
                              href:(e.querySelector('a')||{}).getAttribute?.('href')||''}))};
        }""")
        show("admin items", admin_info, 6000)
        DATA["admin_page2"]["before"] = {"pager": admin_info["pager"],
                                         "text_head": admin_info["text"][:1000]}
        save()
        su.goto(ap, BASE + "/admin.php?tab=sitereviews", 600)
        show("admin sitereviews", su.body_text(ap, 2200), 2500)
        actx.close()

        # ---------------- Anna: free lot ----------------
        nctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        np = nctx.new_page()
        np.set_default_timeout(12000)
        print("anna login:", su.login(np, "anna"), flush=True)
        su.goto(np, BASE + "/item/17-test-darom-retest-20261125174416", 700)
        free_info = np.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            return {text:main.innerText.slice(0,2200),
                controls:[...main.querySelectorAll('button,a,input[type=submit],form')]
                  .filter(e=>e.getBoundingClientRect().width && e.tagName!=='FORM')
                  .map(e=>({tag:e.tagName.toLowerCase(),text:(e.innerText||e.value||'').trim().slice(0,60),
                            href:e.getAttribute('href')||'',type:e.getAttribute('type')||'',
                            name:e.getAttribute('name')||'',cls:String(e.className||'').slice(0,60),
                            onclick:(e.getAttribute('onclick')||'').slice(0,80),
                            html:e.outerHTML.slice(0,220)})).slice(0,70),
                forms:[...main.querySelectorAll('form')].map(f=>({action:f.getAttribute('action'),
                    method:f.getAttribute('method'),html:f.outerHTML.slice(0,700)}))};
        }""")
        show("free lot buttons", free_info, 9000)
        DATA["free_lot_buttons"] = free_info["controls"]
        save()
        nctx.close()
    except Exception as exc:
        DATA["notes"].append(f"probe fatal: {type(exc).__name__}: {str(exc)[:400]}")
        print("fatal:", type(exc).__name__, str(exc)[:400], flush=True)
    finally:
        save()
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
