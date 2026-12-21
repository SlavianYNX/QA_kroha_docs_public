#!/usr/bin/env python3
"""Детальный разбор DOM для BLOCKED-кейсов (только чтение, GET)."""
import json
import sys

import sweep_utils as su
from sweep_utils import CFG, OUT, body_text, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = CFG["account_url"]
RESULT = OUT / "probe_dom_blocked.json"
LONG = "А" * 120


def session(browser, who, vp=None):
    ctx = browser.new_context(viewport=vp or {"width": 1280, "height": 900},
                              ignore_https_errors=True)
    page = ctx.new_page()
    page.set_default_timeout(12000)
    ok = su.login(page, who) if who else True
    return ctx, page, ok


def links(page):
    return page.evaluate("""() => [...document.querySelectorAll('a[href]')]
        .map(a => ({t:(a.innerText||'').trim().replace(/\\s+/g,' ').slice(0,60),
                    h:a.getAttribute('href')}))
        .filter(x => x.t || /tab=/.test(x.h||''))""")


def main():
    pw, br = su.launch()
    out = {}
    try:
        # --- модератор: какие вкладки реально есть
        ctx, page, ok = session(br, "qa_moderator")
        out["mod_login"] = ok
        if ok:
            goto(page, ADMIN, 500)
            out["admin_nav"] = links(page)[:40]
            for tab in ("sitereviews", "site_reviews", "site-reviews",
                        "reviews", "complaints", "reports"):
                goto(page, f"{ADMIN}?tab={tab}", 450)
                info = page.evaluate("""() => ({
                    head: document.body.innerText.slice(0,420).replace(/\\n/g,' | '),
                    forms: document.querySelectorAll('form').length,
                    textareas: document.querySelectorAll('textarea').length,
                    buttons: [...document.querySelectorAll('button')].map(b =>
                       ((b.getAttribute('data-tooltip')||'')+' '+
                        (b.getAttribute('aria-label')||'')+' '+
                        (b.innerText||'')).trim()).filter(Boolean).slice(0,25),
                    longFound: document.body.innerText.includes('А'.repeat(80))
                })""")
                out[f"tab_{tab}"] = info
        ctx.close()

        # --- админ: жалобы и платежи
        ctx, page, ok = session(br, "admin")
        if ok:
            for tab in ("complaints", "reports"):
                goto(page, f"{ADMIN}?tab={tab}", 500)
                out[f"admintab_{tab}"] = {
                    "head": body_text(page, 3000)[:1000],
                    "links": [x for x in links(page)
                              if any(k in (x["t"] + x["h"]).lower()
                                     for k in ("переписк", "спор", "review", "report",
                                               "жалоб", "dispute"))][:20],
                }
            goto(page, ADMIN + "?tab=payments", 600)
            out["payments_dom"] = page.evaluate("""() => ({
                pagerEls: [...document.querySelectorAll('[class*=pager],[class*=pagination]')]
                   .map(e => ({cls:(e.className||'').toString(),
                               html:e.outerHTML.slice(0,900)})),
                navTexts: [...document.querySelectorAll('button,a')]
                   .map(e => (e.innerText||'').trim())
                   .filter(t => /вперед|назад|^\\d+$|дальше|предыд/i.test(t)).slice(0,20),
                rows: document.querySelectorAll('tbody tr').length,
                seedRows: document.body.innerText.includes('seed-pager'),
                head: document.body.innerText.slice(0,1800).replace(/\\n/g,' | ')
            })""")
            out["payments_page2"] = page.evaluate("""() => {
                const forms=[...document.querySelectorAll('form')].map(f =>
                   ({action:f.getAttribute('action'), html:f.outerHTML.slice(0,700)}));
                return forms.filter(f => /page|pager|Вперед|Назад/i.test(f.html)).slice(0,5);
            }""")
            goto(page, ADMIN + "?tab=payments&page=2", 600)
            out["payments_p2_head"] = body_text(page, 2500)[:1300]
        ctx.close()

        # --- anna: карточка отзыва о площадке
        ctx, page, ok = session(br, "anna")
        if ok:
            goto(page, ACCOUNT + "?tab=reviews&sub=site", 600)
            out["site_dom"] = page.evaluate("""(L) => {
                const walk = e => {
                  let n=e, path=[];
                  while(n && n.tagName!=='BODY' && path.length<6) {
                    path.unshift(n.tagName.toLowerCase()+(n.className?
                       '.'+(''+n.className).trim().split(/\\s+/).slice(0,3).join('.'):''));
                    n=n.parentElement;
                  }
                  return path.join(' > ');
                };
                const nodes=[...document.querySelectorAll('p,div,span,article')]
                  .filter(e => (e.innerText||'').includes(L.slice(0,60)));
                const leaf=nodes.filter(e => !nodes.some(o=>o!==e && e.contains(o)));
                return {count:nodes.length,
                        paths:leaf.slice(0,4).map(walk),
                        html:leaf[0] ? leaf[0].outerHTML.slice(0,900) : '',
                        btn: [...document.querySelectorAll('button')]
                             .map(b=>({t:(b.innerText||'').trim().slice(0,40),
                                       title:b.getAttribute('data-tooltip')||''}))
                             .filter(x=>x.t||x.title).slice(0,20)};
            }""", LONG)
        ctx.close()

        # --- гость: карточки отзывов профиля
        ctx, page, ok = session(br, None)
        goto(page, ORIGIN + "/item/53", 500)
        href = page.evaluate("""() => {
            const a=[...document.querySelectorAll('a[href]')].find(e=>
              /profile\\.php/.test(e.getAttribute('href')||''));
            return a ? a.getAttribute('href') : '';
        }""")
        out["profile_href"] = href
        if href:
            goto(page, ORIGIN + "/" + href.lstrip("/") + "&tab=reviews", 600)
            out["profile_dom"] = page.evaluate("""() => {
                const nodes=[...document.querySelectorAll('p,div,span,article,li')]
                  .filter(e => (e.innerText||'').includes('Хороший лот') ||
                               (e.innerText||'').includes('А'.repeat(60)));
                const leaf=nodes.filter(e => !nodes.some(o=>o!==e && e.contains(o)));
                const walk=e=>{let n=e,p=[];while(n&&n.tagName!=='BODY'&&p.length<6){
                  p.unshift(n.tagName.toLowerCase()+(n.className?'.'+(''+n.className).trim()
                     .split(/\\s+/).slice(0,3).join('.'):''));n=n.parentElement;}return p.join(' > ');};
                return {count:nodes.length, paths:leaf.slice(0,6).map(walk),
                        html: leaf.slice(0,2).map(e=>e.outerHTML.slice(0,700))};
            }""")
        ctx.close()

        # --- поиск: 120 символов
        ctx, page, ok = session(br, None)
        goto(page, CFG["base_url"], 500)
        inp = page.locator("#header-q").first
        inp.fill(LONG)
        page.wait_for_timeout(900)
        out["search_dom"] = page.evaluate("""() => {
            const i=document.querySelector('#header-q');
            return {valueLen:(i.value||'').length, maxLength:i.maxLength,
                    form:i.form ? {action:i.form.getAttribute('action'),
                                   method:i.form.getAttribute('method')} : null,
                    url:location.href,
                    chips:[...document.querySelectorAll('[class*=chip],[class*=filter],.search-suggest')]
                      .map(e=>({cls:(''+e.className).slice(0,60),
                                t:(e.innerText||'').trim().slice(0,80)})).slice(0,10),
                    head:document.body.innerText.slice(0,500).replace(/\\n/g,' | ')};
        }""")
        inp.press("Enter")
        page.wait_for_timeout(900)
        out["search_after_enter"] = {"url": page.url,
                                     "head": body_text(page, 2000)[:700]}
        ctx.close()

        # --- qa-avatar: бургер
        ctx, page, ok = session(br, "qa_avatar", {"width": 768, "height": 1024})
        if ok:
            goto(page, CFG["base_url"], 500)
            out["burger_before"] = page.evaluate("""() => ({
                toggles:[...document.querySelectorAll('button,a')].filter(e =>
                  /burger|меню/i.test((e.id||'')+' '+(e.className||'')+' '+(e.innerText||'')))
                  .map(e=>({tag:e.tagName,id:e.id,cls:(''+e.className).slice(0,60),
                            t:(e.innerText||'').trim().slice(0,30)})).slice(0,10)})""")
            btn = page.locator("#navBurger, button:has-text('Меню'), [class*=burger-toggle]").first
            if btn.count():
                btn.click(timeout=3000)
                page.wait_for_timeout(500)
            out["burger_after"] = page.evaluate("""() => {
                const rect=e=>{const r=e.getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),
                    Math.round(r.width),Math.round(r.height)];};
                const names=[...document.querySelectorAll('[class*=user-name],[class*=nav-name]')]
                  .map(e=>({cls:(''+e.className).slice(0,70), t:(e.innerText||'').trim().slice(0,80),
                            rect:rect(e)}));
                const avs=[...document.querySelectorAll('[class*=avatar]')]
                  .map(e=>({tag:e.tagName,cls:(''+e.className).slice(0,70),rect:rect(e),
                            bg:getComputedStyle(e).backgroundImage.slice(0,90),
                            src:e.getAttribute('src')||''}));
                return {names:names.slice(0,8), avatars:avs.slice(0,8),
                        menu:[...document.querySelectorAll('[class*=burger]')]
                          .map(e=>({cls:(''+e.className).slice(0,60),
                                    vis:getComputedStyle(e).display})).slice(0,8)};
            }""")
            out["burger_shot"] = shot(page, "dom_burger")
        ctx.close()

        # --- заказ #7 (для #181)
        ctx, page, ok = session(br, "authorized")
        if ok:
            goto(page, ORIGIN + "/order.php?id=7", 600)
            out["order7"] = page.evaluate("""() => ({
                text:document.body.innerText.slice(0,2500).replace(/\\n/g,' | '),
                controls:[...document.querySelectorAll('button,a')]
                  .map(e=>({tag:e.tagName,t:(e.innerText||'').trim().slice(0,50),
                            href:e.getAttribute('href')||''}))
                  .filter(x=>x.t).slice(0,35)})""")
        ctx.close()
    finally:
        br.close()
        pw.stop()

    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", RESULT)
    for k in out:
        print(k, "=", json.dumps(out[k], ensure_ascii=False)[:200])


if __name__ == "__main__":
    main()
