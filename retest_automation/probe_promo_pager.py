#!/usr/bin/env python3
"""Диагностика пагинации и карточек каталога после второй порции данных."""
import json
import sys

from sweep_utils import CFG, OUT, body_text, goto, launch, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ACCOUNT = CFG["account_url"]
CATALOG = CFG["catalog_url"]


def probe_history(p):
    goto(p, ACCOUNT + "?tab=history", 600)
    print("HISTORY URL:", p.url)
    print("HISTORY HEAD:", body_text(p, 1400)[:700].replace("\n", " | "))
    print("HISTORY PAGER:", p.evaluate("""() => [...document.querySelectorAll('nav,a,button')]
        .filter(e => /Вперёд|Вперед|назад|pagination|pager/i.test((e.innerText||'')+' '+(e.className||'')))
        .slice(0,15).map(e => ({tag:e.tagName, cls:(e.className||'').toString().slice(0,50),
                                text:(e.innerText||'').trim().slice(0,40), href:e.getAttribute('href')||''}))"""))
    print("HISTORY ROWS:", p.locator(".manage-row").count())


def probe_searches(p):
    goto(p, ACCOUNT + "?tab=searches", 600)
    print("SEARCHES URL:", p.url)
    print("SEARCHES PAGER:", p.evaluate("""() => [...document.querySelectorAll('nav,a,button')]
        .filter(e => /Вперёд|Вперед|pagination|pager/i.test((e.innerText||'')+' '+(e.className||'')))
        .slice(0,15).map(e => ({tag:e.tagName, cls:(e.className||'').toString().slice(0,50),
                                text:(e.innerText||'').trim().slice(0,40), href:e.getAttribute('href')||''}))"""))


def probe_catalog(p):
    goto(p, CATALOG, 700)
    print("CATALOG URL:", p.url)
    print("CARD COUNTS:", p.evaluate("""() => Object.fromEntries(
        ['.card','article.card','.lot-card','.item-card','[data-lot-id]','[data-compare-toggle]','article']
        .map(s => [s, document.querySelectorAll(s).length]))"""))
    print("FIRST CARDS:", p.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
        .slice(0,6).map(e => {const c=e.closest('.card,article,[data-lot-id]')||e;
          return {cls:(c.className||'').toString().slice(0,60), text:(c.innerText||'').trim().slice(0,120)};})"""))
    print("SORTS:", p.evaluate("""() => [...document.querySelectorAll('select,button,a')]
        .filter(e => /новые|дешевле|дороже|сортиров/i.test((e.innerText||'')))
        .slice(0,12).map(e => ({tag:e.tagName, text:(e.innerText||'').trim().slice(0,40),
                                value:e.getAttribute('value')||'', cls:(e.className||'').toString().slice(0,40)}))"""))
    print("PROMO MARK:", p.evaluate("""() => [...document.querySelectorAll('*')]
        .filter(e => (e.className||'').toString().includes('promo'))
        .slice(0,8).map(e => ({tag:e.tagName, cls:(e.className||'').toString().slice(0,60),
                              text:(e.innerText||'').trim().slice(0,90)}))"""))


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "masha")
        probe_history(p)
        probe_searches(p)
        probe_catalog(p)
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
