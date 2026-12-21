#!/usr/bin/env python3
"""Проверка порядка карточек при сортировках после продвижения."""
import sys

from sweep_utils import CFG, goto, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def cards(p):
    return p.evaluate("""() => [...document.querySelectorAll('article.card')]
        .slice(0,6).map(e => ({cls:(e.className||'').toString(),
                              text:(e.innerText||'').trim().replace(/\\n/g,' | ').slice(0,110)}))""")


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        goto(p, CFG["catalog_url"], 700)
        sel = p.locator("select.sort-select").first
        print("OPTIONS:", sel.locator("option").evaluate_all(
            "(els) => els.map(e => ({text:e.textContent.trim(), value:e.value}))"))
        for label in ("Сначала новые", "Сначала дешевле", "Сначала дороже"):
            try:
                sel.select_option(label=label)
            except Exception as e:
                print("select error:", e)
                sel.evaluate("(e,l) => {e.value=[...e.options].find(o=>o.textContent.includes(l)).value; e.dispatchEvent(new Event('change',{bubbles:true}))}", label)
            p.wait_for_timeout(700)
            print("\nSORT:", label, "URL:", p.url)
            for c in cards(p):
                print(" ", c["cls"], "|", c["text"])
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
