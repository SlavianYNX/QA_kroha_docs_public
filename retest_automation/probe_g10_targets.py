#!/usr/bin/env python3
"""DOM-пробник для ещё BLOCKED версточных кейсов (только GET/локальные клики)."""
import json
import sys

import sweep_utils as su
from sweep_utils import OUT, body_text, goto

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
CATALOG = su.CFG["catalog_url"]
ACCOUNT = su.CFG["account_url"]
ADMIN = ORIGIN + "/admin.php"
RESULT = OUT / "probe_g10_targets.json"


def session(br, who, vp):
    ctx = br.new_context(viewport=vp, ignore_https_errors=True)
    p = ctx.new_page()
    p.set_default_timeout(12000)
    if who:
        ok = su.login(p, who)
        print("login", who, ok)
    return ctx, p


def rects(page, selectors):
    return page.evaluate("""(sels) => sels.map(sel =>
      [...document.querySelectorAll(sel)].slice(0,4).map(e => {
        const r=e.getBoundingClientRect(), cs=getComputedStyle(e);
        return {sel, tag:e.tagName, cls:(''+e.className).slice(0,80),
          t:(e.innerText||'').trim().slice(0,90),
          rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
          sw:e.scrollWidth, cw:e.clientWidth, display:cs.display,
          vis:cs.visibility, overflow:cs.overflowWrap, wb:cs.wordBreak};
      }))""", selectors)


def main():
    pw, br = su.launch()
    out = {}
    try:
        # --- #186: аватар в бургер-меню ---
        ctx, p = session(br, "qa_avatar", {"width": 768, "height": 1024})
        goto(p, su.CFG["base_url"], 500)
        out["186_before"] = rects(p, ["#navBurger", ".avatar", ".user-name"])
        p.evaluate("() => document.querySelector('#navBurger').click()")
        p.wait_for_timeout(400)
        out["186_after"] = rects(p, ["#navBurger", ".user-avatar", ".avatar.user-avatar",
                                     ".user-name", ".nav-user-name", ".burger-menu .user-name"])
        out["186_html"] = p.evaluate("""() => {
          const n=document.querySelector('.user-name');
          const a=document.querySelector('.user-avatar');
          return {name:n?n.outerHTML.slice(0,700):'', avatar:a?a.outerHTML.slice(0,900):''};
        }""")
        ctx.close()

        # --- #73: сравнение ---
        ctx, p = session(br, None, {"width": 768, "height": 1024})
        goto(p, CATALOG, 500)
        out["73_toggles"] = p.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
          .slice(0,6).map(b => ({html:b.outerHTML.slice(0,280),
            pressed:b.getAttribute('aria-pressed'), cls:(''+b.className)}))""")
        p.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
          .slice(0,4).forEach(b => { if (!b.classList.contains('is-active') &&
            b.getAttribute('aria-pressed') !== 'true') b.click(); })""")
        p.wait_for_timeout(500)
        out["73_bar"] = body_text(p, 3500)[-700:]
        goto(p, ORIGIN + "/compare.php", 600)
        out["73_table"] = p.evaluate("""() => {
          const t=document.querySelector('.compare-table');
          return {found:!!t, head:t?t.outerHTML.slice(0,1600):'',
                  text:document.body.innerText.replace(/\\s+/g,' ').slice(0,900)};
        }""")
        out["73_long"] = rects(p, [".compare-table th", ".compare-table td",
                                   ".compare-table a", ".compare-table h3"])
        ctx.close()

        # --- #88–90: разбор спора ---
        ctx, p = session(br, "admin", {"width": 768, "height": 1024})
        for rv, sels in ((3, ["p.dispute-meta a"]), (4, ["p.dispute-quote"]),
                         (2, ["div.dispute-msg p"])):
            goto(p, ORIGIN + f"/review_dispute.php?review={rv}", 550)
            out[f"dispute{rv}"] = rects(p, sels + ["section.dispute", "article.dispute-card"])
            out[f"dispute{rv}_url"] = p.url
        ctx.close()

        # --- #131: пейджер платежей ---
        ctx, p = session(br, "admin", {"width": 768, "height": 1024})
        goto(p, ADMIN, 400)
        link = p.locator("a:has-text('Платежи')").first
        if link.count():
            link.click(timeout=5000)
            p.wait_for_timeout(650)
        out["131_url"] = p.url
        out["131_pager"] = rects(p, [".admin-pager", ".admin-pager-btn",
                                     ".admin-pager-info"])
        out["131_btns"] = p.evaluate("""() => [...document.querySelectorAll('button,a,summary')]
          .filter(e => /Вперёд|Вперед|Назад/.test(e.innerText||''))
          .map(e => ({t:e.innerText.trim(), cls:(''+e.className).slice(0,60),
                      href:e.getAttribute('href')||''}))""")
        ctx.close()

        # --- #53/#69/#77/#78/#83: карточки отзывов ---
        ctx, p = session(br, None, {"width": 768, "height": 1024})
        goto(p, ORIGIN + "/item/53", 400)
        href = p.evaluate("""() => {const a=[...document.querySelectorAll('a[href]')]
          .find(e=>/profile\\.php/.test(e.getAttribute('href')||'')); return a?a.getAttribute('href'):'';}""")
        out["profile_href"] = href
        if href:
            goto(p, ORIGIN + "/" + href.lstrip("/") + "&tab=reviews", 550)
            out["profile"] = {"url": p.url,
                              "name": rects(p, ["article.review-row .review-who strong"]),
                              "topic": rects(p, ["article.review-row .review-topic a"]),
                              "text": rects(p, ["article.review-row p.review-text.longtext"])}
        ctx.close()
        ctx, p = session(br, "anna", {"width": 768, "height": 1024})
        goto(p, ACCOUNT + "?tab=reviews&sub=site", 550)
        out["83"] = {"url": p.url,
                     "text": rects(p, ["article.review-row p.review-text.longtext",
                                       "p.review-text.longtext.is-clamped"])}
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("итог:", RESULT)
    for k in out:
        if k in ("186_before", "186_after", "73_toggles", "73_table", "131_pager",
                 "131_btns", "profile", "83"):
            print("===", k, json.dumps(out[k], ensure_ascii=False)[:900])


if __name__ == "__main__":
    main()
