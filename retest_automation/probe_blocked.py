#!/usr/bin/env python3
"""Проверка подготовленных данных под BLOCKED-кейсы (только чтение страниц +
одна публикация тестового отзыва через админку для #83/#143)."""
import json
import sys

import pma_query
import sweep_utils as su
from sweep_utils import CFG, OUT, body_text, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
CATALOG = CFG["catalog_url"]
ACCOUNT = CFG["account_url"]
RESULT = OUT / "probe_blocked.json"
LONG = "А" * 120


def rows(sql):
    heads, raw = pma_query.run(sql)
    n = len(heads)
    return [r[-n:] for r in raw if len(r) >= n and any(r[-n:])]


def session(browser, who, vp=None):
    ctx = browser.new_context(viewport=vp or {"width": 1280, "height": 900},
                              ignore_https_errors=True)
    page = ctx.new_page()
    page.set_default_timeout(12000)
    ok = su.login(page, who) if who else True
    return ctx, page, ok


def probe_admin_items(page, out):
    goto(page, ADMIN + "?tab=items", 500)
    cards = page.evaluate("""() => [...document.querySelectorAll('.admin-card')]
        .map(c => ({title:(c.querySelector('h3')||{}).innerText||'',
                    status:(c.querySelector('.manage-status')||{}).innerText||'',
                    href:c.querySelector('h3 a')?.getAttribute('href')||''}))""")
    pending = [c for c in cards if any(k in c["status"].lower()
               for k in ("модерац", "проверк", "рассмотр"))]
    out["admin_items"] = {"cards": len(cards), "pending": pending[:5]}
    if pending:
        goto(page, ORIGIN + "/" + pending[0]["href"].lstrip("/"), 600)
        out["admin_items"]["open_text"] = body_text(page, 1800)[:700]


def probe_sitereviews(page, out, publish_ours):
    goto(page, ADMIN + "?tab=sitreviews", 500)
    info = page.evaluate("""() => ({
        text: document.body.innerText.slice(0, 4000),
        forms: document.querySelectorAll('form:has(textarea[name=text])').length,
        publish: [...document.querySelectorAll('button')].filter(b =>
            /Опубликовать/.test((b.getAttribute('data-tooltip')||'')+
                                (b.getAttribute('aria-label')||''))).length,
        unpublish: [...document.querySelectorAll('button')].filter(b =>
            /Снять/.test((b.getAttribute('data-tooltip')||'')+
                         (b.getAttribute('aria-label')||''))).length,
        hasLong: document.body.innerText.includes('А'.repeat(200))
    })""")
    out["sitereviews"] = {k: v for k, v in info.items() if k != "text"}
    out["sitereviews"]["text_sample"] = info["text"][:900]
    if publish_ours and info["publish"]:
        # публикуем наш тестовый отзыв (id 19) — для #83 и #143
        clicked = page.evaluate("""() => {
          const btns = [...document.querySelectorAll('button')].filter(b =>
            /Опубликовать/.test((b.getAttribute('data-tooltip')||'')+
                                (b.getAttribute('aria-label')||'')));
          for (const b of btns) {
            const card = b.closest('.admin-card, article, tr, li, form') || b.parentElement;
            if (card && (card.innerText||'').includes('А'.repeat(100))) {
              b.click(); return true;
            }
          }
          return false;
        }""")
        page.wait_for_timeout(800)
        out["sitereviews"]["published_clicked"] = clicked
        out["sitereviews"]["after_text"] = body_text(page, 1500)[:400]
        out["sitereviews"]["db_status"] = rows(
            "SELECT status, published_at IS NOT NULL FROM site_reviews WHERE id=19")


def probe_complaints(page, out):
    goto(page, ADMIN + "?tab=complaints", 500)
    text = body_text(page, 4000)
    links = page.evaluate("""() => [...document.querySelectorAll('a[href]')]
        .filter(a => /переписк|спор/i.test(a.innerText||''))
        .map(a => ({text:a.innerText.trim().slice(0,80), href:a.getAttribute('href')}))""")
    out["complaints"] = {"links": links[:8], "text": text[:800]}
    if links:
        goto(page, ORIGIN + "/" + links[0]["href"].lstrip("/"), 600)
        out["complaints"]["page_text"] = body_text(page, 3000)[:900]
        out["complaints"]["url"] = page.url


def probe_payments(page, out):
    goto(page, ADMIN + "?tab=payments", 600)
    info = page.evaluate("""() => ({
        text: document.body.innerText.slice(0, 3500),
        fwd: [...document.querySelectorAll('button,a')]
             .filter(e => /Вперед|Назад/i.test(e.innerText||'')).length,
        pager: document.querySelectorAll('[class*=pager],[class*=pagination]').length,
        cards: document.querySelectorAll('.admin-card').length
    })""")
    out["payments"] = {k: v for k, v in info.items() if k != "text"}
    out["payments"]["text_sample"] = info["text"][:1100]


def main():
    pw, br = su.launch()
    out = {}
    try:
        # 1)_MODERATOR: страница отзывов о сайте
        ctx, page, ok = session(br, "qa_moderator")
        out["moderator_login"] = ok
        if ok:
            try:
                probe_sitereviews(page, out, publish_ours=True)
            except Exception as e:
                out["sitereviews_error"] = str(e)[:250]
            out["shot_sitereviews"] = shot(page, "probe_sitereviews")
        ctx.close()

        # 2) ADMIN: лот на модерации, жалобы, платежи
        ctx, page, ok = session(br, "admin")
        out["admin_login"] = ok
        if ok:
            for name, fn in (("41", probe_admin_items),
                             ("88", probe_complaints),
                             ("131", probe_payments)):
                try:
                    fn(page, out)
                except Exception as e:
                    out[f"error_{name}"] = str(e)[:250]
        ctx.close()

        # 3) ANNA: отзывы о площадке после публикации
        ctx, page, ok = session(br, "anna")
        if ok:
            goto(page, ACCOUNT + "?tab=reviews&sub=site", 600)
            out["site_tab"] = page.evaluate("""() => ({
                text: document.body.innerText.slice(0,2500),
                cards: document.querySelectorAll(
                  'article.manage-row,.review-card,[class*=review-item]').length
            })""")
        ctx.close()

        # 4) ГОСТЬ: профиль продавца, отзывы
        ctx, page, ok = session(br, None)
        goto(page, ORIGIN + "/item/53", 500)
        href = page.evaluate("""() => {
            const a=[...document.querySelectorAll('a[href]')].find(e=>
              /profile|seller|user/i.test(e.getAttribute('href')||'') ||
              /профиль|продавц/i.test(e.innerText||''));
            return a ? a.getAttribute('href') : '';
        }""")
        out["profile_href"] = href
        if href:
            url = href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/")
            goto(page, url + ("&tab=reviews" if "?" in url else "?tab=reviews"), 600)
            out["profile_reviews"] = page.evaluate("""() => ({
                text: document.body.innerText.slice(0,3000),
                cards: document.querySelectorAll(
                  'article.manage-row,.review-card,[class*=review-item]').length
            })""")
        ctx.close()

        # 5) authorized: настройки с подтверждённым телефоном
        ctx, page, ok = session(br, "authorized")
        if ok:
            goto(page, ACCOUNT + "?tab=settings", 600)
            card = page.locator(".phone-verify-card")
            out["phone"] = {"card": card.inner_text()[:500] if card.count() else "",
                            "change_btn": page.locator(
                                "button:has-text('Изменить номер')").count()}
        ctx.close()

        # 6) qa-avatar: аватар и длинное имя на главной
        ctx, page, ok = session(br, "qa_avatar", {"width": 768, "height": 1024})
        if ok:
            goto(page, CFG["base_url"], 500)
            out["avatar"] = page.evaluate("""() => {
              const av=document.querySelector('[class*=avatar], .avatar');
              const nm=document.querySelector('.nav-user-name,[class*=burger] [class*=user-name],[class*=nav] [class*=user-name]');
              return {avatar: !!av, avatarTag: av?.tagName||'', avatarSrc: av?.src||'',
                      name: nm?.innerText||'', nameFound: !!nm};
            }""")
        ctx.close()

        # 7) поиск: 120 'А' в header-q
        ctx, page, ok = session(br, None)
        goto(page, CFG["base_url"], 500)
        inp = page.locator("#header-q")
        if inp.count():
            inp.fill(LONG)
            page.wait_for_timeout(700)
            out["search"] = page.evaluate("""() => ({
                suggest: document.querySelectorAll('.search-suggest').length,
                chips: document.querySelectorAll('.active-filters,.filter-chip').length,
                qValue: (document.querySelector('#header-q')||{}).value?.length||0,
                text: document.body.innerText.slice(0,1200)
            })""")
        ctx.close()

        # 8) сравнение: 4 лота -> compare.php
        ctx, page, ok = session(br, None)
        goto(page, CATALOG, 500)
        toggles = page.locator("[data-compare-toggle]")
        n = min(toggles.count(), 4)
        for i in range(n):
            toggles.nth(i).click(timeout=3000)
            page.wait_for_timeout(120)
        goto(page, ORIGIN + "/compare.php", 500)
        out["compare"] = {"clicked": n,
                          "table": page.locator(".compare-table").count(),
                          "text": body_text(page, 900)[:500]}
        ctx.close()
    finally:
        br.close()
        pw.stop()

    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    for k, v in out.items():
        print(k, "=", json.dumps(v, ensure_ascii=False)[:280])
    print("итог:", RESULT)


if __name__ == "__main__":
    main()
