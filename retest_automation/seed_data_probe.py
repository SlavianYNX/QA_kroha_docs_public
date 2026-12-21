#!/usr/bin/env python3
"""Разведка UI перед созданием минимальных тестовых данных (данные не меняет)."""
import json
import sys
from pathlib import Path

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
DUMP = {}


def dump_controls(page):
    return page.evaluate("""() => ({
        inputs: [...document.querySelectorAll('input,select,textarea,button')]
            .filter(e => e.getBoundingClientRect().width || e.type === 'file')
            .map(e => ({
                tag: e.tagName.toLowerCase(), type: e.type || '', id: e.id,
                name: e.name || '', value: String(e.value || '').slice(0, 40),
                ph: e.placeholder || '', required: !!e.required,
                text: (e.innerText || '').trim().slice(0, 50),
                cls: String(e.className || '').slice(0, 60),
                options: e.tagName === 'SELECT' ? [...e.options].slice(0, 12)
                    .map(o => ({v: o.value, t: o.text.trim().slice(0, 40)})) : undefined
            })),
        links: [...document.querySelectorAll('a')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => ({t: (e.innerText || '').trim().slice(0, 60),
                        href: (e.getAttribute('href') || '').slice(0, 140),
                        cls: String(e.className || '').slice(0, 50)})).slice(0, 80),
        headings: [...document.querySelectorAll('h1,h2,h3,h4')]
            .map(e => (e.innerText || '').trim().slice(0, 80)).slice(0, 30)
    })""")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True,
                                  viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(12000)

        print("login masha:", su.login(page, "masha"))
        su.goto(page, su.CFG["account_url"], 500)
        DUMP["account"] = dump_controls(page)
        DUMP["account_text"] = su.body_text(page, 2500)

        form_url = su.CFG["base_url"].replace("index.php", "post_form.php") + "?fragment=1"
        su.goto(page, form_url, 800)
        DUMP["form_url"] = page.url
        DUMP["form"] = dump_controls(page)
        DUMP["form_text"] = su.body_text(page, 2000)

        su.goto(page, su.CFG["catalog_url"], 700)
        DUMP["catalog"] = dump_controls(page)
        DUMP["catalog_text"] = su.body_text(page, 1800)

        su.goto(page, su.CFG["account_url"] + "?tab=searches", 600)
        DUMP["searches"] = dump_controls(page)
        DUMP["searches_text"] = su.body_text(page, 1600)

        su.goto(page, su.CFG["account_url"] + "?tab=messages", 600)
        DUMP["messages"] = dump_controls(page)
        DUMP["messages_text"] = su.body_text(page, 1600)

        # карточка первого лота в каталоге
        su.goto(page, su.CFG["catalog_url"], 500)
        hrefs = page.evaluate("""() => [...document.querySelectorAll('a[href*="/item/"]')]
            .map(a => a.getAttribute('href')).filter(Boolean).slice(0, 5)""")
        DUMP["item_hrefs"] = hrefs
        if hrefs:
            try:
                su.goto(page, hrefs[0] if hrefs[0].startswith("http")
                        else su.CFG["base_url"].replace("index.php", "") .rstrip("/") + hrefs[0], 700)
                DUMP["item"] = dump_controls(page)
                DUMP["item_text"] = su.body_text(page, 2500)
            except Exception as exc:
                DUMP["item_error"] = str(exc)[:300]

        ctx.close()
    except Exception as exc:
        DUMP["fatal"] = str(exc)[:500]
        print("fatal:", str(exc)[:300])
    finally:
        try:
            browser.close()
        finally:
            p.stop()
        (OUT / "seed_probe_dump.json").write_text(
            json.dumps(DUMP, ensure_ascii=False, indent=2), encoding="utf-8")
        print("dump:", OUT / "seed_probe_dump.json")


if __name__ == "__main__":
    main()
