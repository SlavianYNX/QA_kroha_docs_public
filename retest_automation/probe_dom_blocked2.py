#!/usr/bin/env python3
"""Второй заход DOM-разбора: спор, отзывы о сайте, пагинация, поиск, заказ."""
import json
import sys

import sweep_utils as su
from sweep_utils import CFG, OUT, body_text, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = CFG["account_url"]
RESULT = OUT / "probe_dom_blocked2.json"
LONG = "А" * 120


def session(browser, who, vp=None):
    ctx = browser.new_context(viewport=vp or {"width": 1280, "height": 900},
                              ignore_https_errors=True)
    page = ctx.new_page()
    page.set_default_timeout(12000)
    ok = su.login(page, who) if who else True
    return ctx, page, ok


def main():
    pw, br = su.launch()
    out = {}
    try:
        # --- спор по отзыву: админ,reports -> ссылка
        ctx, page, ok = session(br, "admin")
        if ok:
            goto(page, ADMIN, 350)  # разогрев сессии
            goto(page, ADMIN + "?tab=reports", 500)
            href = page.evaluate("""() => {
                const a=[...document.querySelectorAll('a[href]')].find(e =>
                  /переписк/i.test(e.innerText||''));
                return a ? a.getAttribute('href') : '';
            }""")
            out["dispute_href"] = href
            if href:
                goto(page, ORIGIN + "/" + href.lstrip("/"), 600)
                out["dispute_dom"] = page.evaluate("""() => ({
                    head: document.body.innerText.slice(0,3500).replace(/\\n/g,' | '),
                    sections: [...document.querySelectorAll('section,article,div[class]')]
                      .filter(e => (e.innerText||'').includes('Переписка') ||
                                   (e.innerText||'').includes('Отзыв'))
                      .slice(0,12).map(e => ({cls:(''+e.className).slice(0,70),
                                             t:(e.innerText||'').trim().slice(0,220)})),
                    titles: [...document.querySelectorAll('h1,h2,h3,h4,p,span,a')]
                      .map(e=>({tag:e.tagName,cls:(''+e.className).slice(0,60),
                                t:(e.innerText||'').trim().slice(0,90)}))
                      .filter(x=>x.t).slice(0,45)})""")
                out["dispute_shot"] = shot(page, "dom_dispute")
            # платежи: низ страницы
            goto(page, ADMIN + "?tab=payments", 700)
            out["payments_tail"] = page.evaluate("""() => ({
                mainTail: (document.querySelector('main')||{}).innerHTML?.slice(-3500) || '',
                selects: [...document.querySelectorAll('select')].map(s =>
                  ({name:s.name, html:s.outerHTML.slice(0,700)})),
                forms: [...document.querySelectorAll('form')].map(f =>
                  ({action:f.getAttribute('action'), html:f.outerHTML.slice(0,500)}))
                  .slice(0,8)})""")
        ctx.close()

        # --- отзывы о сайте: разогрев + карточки/кнопки
        ctx, page, ok = session(br, "qa_moderator")
        if ok:
            goto(page, ADMIN, 350)
            goto(page, ADMIN + "?tab=sitreviews", 600)
            out["sitereview_cards"] = page.evaluate("""() => {
                const btns=[...document.querySelectorAll('button')].filter(b =>
                  /Опубликовать|Снять|Изменить|Сохранить/.test(
                    (b.getAttribute('data-tooltip')||'')+' '+
                    (b.getAttribute('aria-label')||'')+' '+(b.innerText||'')+' '+
                    (b.getAttribute('title')||'')));
                return btns.map(b => {
                  const c=b.closest('article,tr,li,form,div[class*=card],div[class*=row]')||b.parentElement;
                  return {btn:(b.innerText||'').trim().slice(0,50),
                          title:b.getAttribute('data-tooltip')||b.getAttribute('aria-label')||'',
                          form:b.form ? b.form.getAttribute('action') : '',
                          value:b.getAttribute('value')||'',
                          cardCls:(''+c.className).slice(0,60),
                          card:(c.innerText||'').trim().replace(/\\n/g,' | ').slice(0,220)};
                }).slice(0,20);
            }""")
            out["sitereview_forms"] = page.evaluate("""() => [...document.querySelectorAll('form')]
                .filter(f => f.querySelector('textarea'))
                .map(f => ({action:f.getAttribute('action'),
                            html:f.outerHTML.slice(0,1500)})).slice(0,6)""")
            out["sitereview_shot"] = shot(page, "dom_sitereviews")
        ctx.close()

        # --- поиск: длины и прямой URL
        ctx, page, ok = session(br, None)
        for n in (100, 101, 120):
            goto(page, CFG["base_url"], 350)
            inp = page.locator("#header-q").first
            inp.fill("А" * n)
            page.wait_for_timeout(400)
            out[f"search_{n}"] = page.evaluate("""() => ({
                len:(document.querySelector('#header-q')||{}).value?.length||0,
                hint:document.body.innerText.slice(0,240).replace(/\\n/g,' | ')})""")
        goto(page, CFG["base_url"].replace("index.php", "index.php") +
             "?type=all&q=" + LONG, 700)
        out["search_direct"] = page.evaluate("""() => ({
            url:location.href,
            q:(document.querySelector('#header-q')||{}).value?.length||0,
            chips:[...document.querySelectorAll('[class*=chip],[class*=filter]')]
              .map(e=>({cls:(''+e.className).slice(0,60),
                        t:(e.innerText||'').trim().slice(0,120),
                        sw:e.scrollWidth,cw:e.clientWidth}))
              .filter(x=>x.t.includes('А'.repeat(20)) || x.cls.includes('active')).slice(0,10),
            head:document.body.innerText.slice(0,900).replace(/\\n/g,' | ')})""")
        out["search_direct_shot"] = shot(page, "dom_search_direct")
        ctx.close()

        # --- заказ 7 под покупателя
        ctx, page, ok = session(br, "buyer")
        if ok:
            goto(page, ORIGIN + "/order.php?id=7", 600)
            out["order7_buyer"] = page.evaluate("""() => ({
                url:location.href,
                text:document.body.innerText.slice(0,3000).replace(/\\n/g,' | '),
                controls:[...document.querySelectorAll('button,a')]
                  .map(e=>({tag:e.tagName,t:(e.innerText||'').trim().slice(0,60),
                            href:e.getAttribute('href')||''}))
                  .filter(x=>x.t).slice(0,30)})""")
            out["order7_shot"] = shot(page, "dom_order7")
        ctx.close()
    finally:
        br.close()
        pw.stop()

    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", RESULT)
    for k in out:
        print(k, "=", json.dumps(out[k], ensure_ascii=False)[:220])


if __name__ == "__main__":
    main()
