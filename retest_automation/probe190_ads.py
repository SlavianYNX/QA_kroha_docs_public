#!/usr/bin/env python3
"""Осмотр раздела «Мои объявления» продавца после отмены заявки."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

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
        for tab in ("ads", "items"):
            goto(p, CFG["account_url"] + "?tab=" + tab, 800)
            print("\nTAB", tab, "URL:", p.url)
            text = body_text(p, 9000)
            for line in text.split("\n"):
                if any(k in line.lower() for k in ("заявк", "без покупател", "tell", "тест даром")):
                    print("LINE:", line.strip()[:180])
            print("DROPDOWNS:", p.evaluate("""() => [...document.querySelectorAll('details,select')]
                .slice(0,12).map(e => ({tag:e.tagName,text:(e.innerText||'').trim().slice(0,90)}))"""))
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
