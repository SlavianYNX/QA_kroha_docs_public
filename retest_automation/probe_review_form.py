#!/usr/bin/env python3
"""Осмотр формы «Отзыв о Крохе» после завершённой сделки."""
import sys

from sweep_utils import CFG, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "anna")
        goto(p, CFG["account_url"] + "?tab=reviews&sub=site", 900)
        print("FORMS:", p.evaluate("""() => [...document.querySelectorAll('form')].map(f => ({
            action:f.getAttribute('action'), method:f.getAttribute('method'),
            html:f.outerHTML.slice(0,1400)}))"""))
        print("INPUTS:", p.evaluate("""() => [...document.querySelectorAll('input,textarea,select,button')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => ({tag:e.tagName, name:e.getAttribute('name'), type:e.getAttribute('type'),
                        value:(e.value||'').slice(0,40), text:(e.innerText||'').trim().slice(0,50),
                        cls:(e.className||'').toString().slice(0,50)}))"""))
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
