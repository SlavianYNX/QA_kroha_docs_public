#!/usr/bin/env python3
"""Осмотр карточки бесплатного лота глазами продавца после отмены заявки."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

URL = "https://cu890693.tw1.ru/item/17-test-darom-retest-20261125174416"


def main():
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        login(p, "masha")
        goto(p, CFG["base_url"].replace("index.php", "item/17"), 800)
        print("URL:", p.url)
        text = body_text(p, 6000)
        for line in text.split("\n"):
            if any(k in line.lower() for k in ("заявк", "хочу купить", "отдам даром", "покупател")):
                print("LINE:", line.strip()[:160])
        ctx.close()
    finally:
        br.close()
        pw.stop()


if __name__ == "__main__":
    main()
