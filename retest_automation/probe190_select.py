#!/usr/bin/env python3
"""Найти select для бесплатного лота и его варианты после отмены заявки."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "masha")
        goto(p, CFG["account_url"] + "?tab=items", 800)
        rows = p.evaluate("""() => [...document.querySelectorAll('select')].map((s,i) => {
            const card = s.closest('article,.card,.manage-row,tr,li') || s.parentElement.parentElement;
            return {i, options:[...s.options].map(o => o.textContent.trim()),
                    card:(card.innerText||'').trim().replace(/\\n/g,' | ').slice(0,160),
                    html:s.outerHTML.slice(0,220)};
        })""")
        for r in rows:
            print(r["i"], r["options"], "|", r["card"])
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
