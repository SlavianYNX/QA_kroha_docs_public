#!/usr/bin/env python3
"""Проверка готовности данных перед перезапуском BLOCKED-кейсов."""
import json
import sys

import sweep_utils as su
from sweep_utils import CFG, OUT, body_text, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = CFG["account_url"]
RESULT = OUT / "probe_ready.json"


def session(browser, who, vp=None):
    ctx = browser.new_context(viewport=vp or {"width": 1280, "height": 900},
                              ignore_https_errors=True)
    page = ctx.new_page()
    page.set_default_timeout(12000)
    ok = su.login(page, who) if who else True
    return ctx, page, ok


def admin_tab(page, tab, marker):
    for attempt in range(4):
        goto(page, ADMIN, 350)
        link = page.locator(f'a[href="admin.php?tab={tab}"]').first
        if link.count():
            link.click(timeout=4000)
            page.wait_for_timeout(500)
        else:
            goto(page, f"{ADMIN}?tab={tab}", 500)
        txt = body_text(page, 3000)
        if marker in txt:
            return True
    return False


def main():
    pw, br = su.launch()
    out = {}
    try:
        # --- модератор: отзывы о сайте иEntre реальные кнопки
        ctx, page, ok = session(br, "qa_moderator")
        out["mod_login"] = ok
        if ok:
            out["sitereviews_tab"] = admin_tab(page, "sitereviews",
                                              "ОПУБЛИКОВАНО ОТЗЫВОВ")
            out["sitereviews"] = page.evaluate("""() => ({
                url:location.href,
                head:document.body.innerText.slice(0,1500).replace(/\\n/g,' | '),
                buttons:[...document.querySelectorAll('button')].map(b=>{
                  const c=b.closest('article,tr,li,form,div[class*=card],div[class*=row]')||b.parentElement;
                  return {t:(b.innerText||'').trim().slice(0,50),
                          tip:b.getAttribute('data-tooltip')||'',
                          title:b.getAttribute('title')||'',
                          val:b.getAttribute('value')||'',
                          form:b.form?b.form.getAttribute('action'):'',
                          card:(c.innerText||'').trim().replace(/\\n/g,' | ').slice(0,180)};
                }).filter(x=>/Опублик|Снять|Изменить|Сохранить|Отклонить/.test(x.t+x.tip+x.title)).slice(0,25),
                forms:[...document.querySelectorAll('form')].filter(f=>
                   f.querySelector('textarea[name=text]')).map(f=>f.outerHTML.slice(0,2000)).slice(0,5)
            })""")
            out["sitereviews_shot"] = shot(page, "ready_sitereviews")
        ctx.close()

        # --- админ: платежи и споры
        ctx, page, ok = session(br, "admin")
        if ok:
            out["payments_tab"] = admin_tab(page, "payments", "Заказы и платежи")
            out["payments"] = page.evaluate("""() => ({
                url:location.href,
                pagers:[...document.querySelectorAll('[class*=pager],[class*=pagination]')]
                   .map(e=>e.outerHTML.slice(0,1200)),
                nav:[...document.querySelectorAll('button,a')].map(e=>(e.innerText||'').trim())
                   .filter(t=>/вперед|назад|^\\d+$/i.test(t)).slice(0,20),
                rows:document.querySelectorAll('tbody tr').length,
                tail:document.body.innerText.slice(-1500).replace(/\\n/g,' | ')})""")
            out["payments_shot"] = shot(page, "ready_payments")

            out["reports_tab"] = admin_tab(page, "reports", "Открыть переписку сторон")
            out["reports_links"] = page.evaluate("""() => [...document.querySelectorAll('a[href]')]
                .filter(a=>/переписк/i.test(a.innerText||''))
                .map(a=>({t:(a.innerText||'').trim(),h:a.getAttribute('href'),
                          card:(a.closest('article,div[class*=card],tr')||a.parentElement).innerText
                             .replace(/\\n/g,' | ').slice(0,300)}))""")
            for href in [x["h"] for x in out["reports_links"]][:4]:
                goto(page, ORIGIN + "/" + href.lstrip("/"), 600)
                key = "dispute_" + href.split("=")[-1]
                out[key] = page.evaluate("""() => ({
                    head:document.body.innerText.slice(0,2200).replace(/\\n/g,' | '),
                    cards:[...document.querySelectorAll('.dispute-card')]
                      .map(e=>({cls:(''+e.className).slice(0,60),
                                t:(e.innerText||'').trim().replace(/\\n/g,' | ').slice(0,500)}))})""")
                out[key + "_shot"] = shot(page, "ready_" + key)
        ctx.close()

        # --- datalist городов (#7)
        ctx, page, ok = session(br, "masha")
        if ok:
            from sweep_utils import open_post
            open_post(page, "Объявление")
            out["datalist"] = page.evaluate("""() => {
                const i=document.querySelector('input#city, input[name=city]');
                const dl=i && document.querySelector('datalist#'+(i.getAttribute('list')||'')+', datalist#cities');
                const opts=dl?[...dl.querySelectorAll('option')].map(o=>o.value):[];
                return {input:i?{id:i.id,list:i.getAttribute('list')}:null,
                        total:opts.length,
                        startsM:opts.filter(v=>v.toLowerCase().startsWith('м')).slice(0,15),
                        otherM:opts.filter(v=>v.toLowerCase().includes('м')&&
                                          !v.toLowerCase().startsWith('м')).slice(0,15)};
            }""")
        ctx.close()
    finally:
        br.close()
        pw.stop()

    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", RESULT)
    for k, v in out.items():
        print(k, "=", json.dumps(v, ensure_ascii=False)[:220])


if __name__ == "__main__":
    main()
